"""
time_packet times one session's Generate All and each form's download (spec §7, DIG-137).

It runs on the Eco dyno before a deploy, against a real filer's database, so it must
leave every row as it found it, and a budget it misses must say which.
"""

import json
import re
import time
import traceback
from datetime import date
from decimal import Decimal
from io import StringIO

import pytest
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError

from apps.districts.models import District
from apps.eligibility.models import MeansTest
from apps.forms.models import GeneratedForm
from apps.forms.registry import build_parts, packet
from apps.forms.services.pdf_filler import PDFFormFiller
from apps.intake.models import DebtorInfo, ExpenseInfo, IncomeInfo, IntakeSession
from apps.intake.tests.builders import answer_household, finish_intake

User = get_user_model()


def _printed_with_traceback(error):
    """What --traceback prints for the error: every exception chained to it, too."""
    return "".join(traceback.format_exception(error))


@pytest.fixture
def session(db):
    """A completed intake with no means test and no forms yet, so any row it wrote would show."""
    call_command("loaddata", "ilnd_2025_data", verbosity=0)
    session = IntakeSession.objects.create(
        user=User.objects.create_user(username="timed", password="pw"),
        district=District.objects.get(code="ilnd"),
        status="completed",
    )
    DebtorInfo.objects.create(
        session=session,
        first_name="Ana",
        last_name="Okafor",
        ssn="900-12-3456",  # IRS-reserved range: synthetic
        date_of_birth=date(1990, 1, 15),
        street_address="123 Main St",
        city="Chicago",
        state="IL",
        zip_code="60601",
    )
    IncomeInfo.objects.create(session=session, monthly_gross_wages=Decimal("3000.00"))
    answer_household(session)
    finish_intake(session)
    return session


def test_time_packet_refuses_an_unfinished_intake_and_writes_nothing(session):
    session.status = "in_progress"
    session.save()

    with pytest.raises(CommandError) as refused:
        call_command("time_packet", session=session.id, stdout=StringIO())

    assert str(refused.value) == "The session was refused: IntakeNotFinished"
    # Nothing chained: --traceback prints only the command's own error.
    assert (refused.value.__cause__, refused.value.__suppress_context__) == (None, True)
    assert (GeneratedForm.objects.count(), MeansTest.objects.count()) == (0, 0)


def test_time_packet_refuses_a_gate_gap_naming_its_step_and_nothing_else(session):
    # A session completed before a rule existed is refused as Generate All refuses it (4a-R1).
    # The message says which step is open, so operations can tell the gap from a fault, and
    # never the sentence, which can quote the filer's data.
    ExpenseInfo.objects.filter(session=session).delete()

    with pytest.raises(CommandError) as refused:
        call_command("time_packet", session=session.id, stdout=StringIO())

    message = str(refused.value)
    assert message == "The session was refused: Gap (expense_info)"
    assert "Expenses step" not in message
    assert (refused.value.__cause__, refused.value.__suppress_context__) == (None, True)
    assert (GeneratedForm.objects.count(), MeansTest.objects.count()) == (0, 0)


def test_time_packet_names_a_session_it_cannot_find(db):
    with pytest.raises(CommandError) as refused:
        call_command("time_packet", session=404, stdout=StringIO())

    assert str(refused.value) == "No session 404."
    assert (refused.value.__cause__, refused.value.__suppress_context__) == (None, True)


def test_time_packet_refusal_writes_nothing_and_keeps_the_filers_letter_out(session):
    # An invented surname: ą is outside the court form's font, which would print "?".
    debtor = session.debtor_info
    debtor.last_name = "Wąsowicz"
    debtor.save()

    with pytest.raises(CommandError) as refused:
        call_command("time_packet", session=session.id, stdout=StringIO())

    # The type only: a refusal's sentence quotes the filer's letter.
    message = str(refused.value)
    assert message == "form_101 was refused: UnprintableLetter"
    assert "ą" not in message
    assert "Wąsowicz" not in message
    # Not even chained to it, where --traceback, or Sentry, would print it.
    assert refused.value.__cause__ is None
    assert "ą" not in _printed_with_traceback(refused.value)
    # Even the means test it worked out before the refusal is rolled back.
    assert (GeneratedForm.objects.count(), MeansTest.objects.count()) == (0, 0)


def _file(session, form_type, values):
    return GeneratedForm.objects.create(
        session=session,
        form_type=form_type,
        status="filed",
        generated_by=session.user,
        field_values=json.dumps(values),
    )


def _timed(session, out):
    """Each packet form's row of the table: check s, download s, PDF KB and template KB."""
    rows = [line.split() for line in out.getvalue().splitlines()]
    timed = {row[0]: row[1:] for row in rows if row and row[0] in packet(session)}
    assert set(timed) == set(packet(session))
    return timed


@pytest.mark.slow
def test_time_packet_times_a_session_with_a_filed_form_and_draws_what_was_filed(session):
    # Generate All returns a filed form untouched, and its download draws what was filed.
    filed = _file(session, "form_101", build_parts("form_101", session))
    # A form generated, not filed, is checked again, as Generate All checks it.
    generated = GeneratedForm.objects.create(
        session=session,
        form_type="form_121",
        status="generated",
        generated_by=session.user,
        field_values=json.dumps(build_parts("form_121", session)),
    )
    # Since filing, the filer's email became one Form 101, the one form that prints it,
    # can't print: drawn from the intake, Form 101 would be refused.
    debtor = session.debtor_info
    debtor.email = "ana.wąs@example.org"
    debtor.save()
    out = StringIO()

    call_command(
        "time_packet", session=session.id, budget_generate=600, budget_download=600, stdout=out
    )

    timed = _timed(session, out)
    assert "Generate All: " in out.getvalue()
    check, _, pdf_kb, _ = timed["form_101"]
    assert (check, float(pdf_kb) > 0) == ("filed", True)
    assert float(timed["form_121"][0]) >= 0  # a time, not "filed"
    # Each download drew its form: a check alone makes no PDF, which prints as 0 KB.
    assert all(
        float(pdf_kb) > 0 and float(template_kb) > 0 for _, _, pdf_kb, template_kb in timed.values()
    )
    assert sorted(GeneratedForm.objects.values_list("id", "status", "field_values")) == sorted(
        [
            (filed.id, "filed", filed.field_values),
            (generated.id, "generated", generated.field_values),
        ]
    )
    assert MeansTest.objects.count() == 0


@pytest.mark.slow
def test_generate_all_times_every_forms_check(session, monkeypatch):
    # Each check sleeps 0.2 s first, so a Generate All that runs every check it should
    # reports at least 0.2 s for each.
    delay = 0.2
    real_check = PDFFormFiller.check

    def slow_check(self, form_type, values):
        time.sleep(delay)
        return real_check(self, form_type, values)

    monkeypatch.setattr(PDFFormFiller, "check", slow_check)
    _file(session, "form_101", build_parts("form_101", session))
    out = StringIO()

    call_command(
        "time_packet", session=session.id, budget_generate=600, budget_download=600, stdout=out
    )

    # Generate All checks every packet form but a filed one, which it returns untouched.
    filed = set(GeneratedForm.objects.filter(status="filed").values_list("form_type", flat=True))
    checked = set(packet(session)) - filed
    timed = _timed(session, out)
    assert {form_type for form_type, row in timed.items() if row[0] != "filed"} == checked
    generate_all = float(re.search(r"^Generate All: ([\d.]+) s", out.getvalue(), re.M)[1])
    assert generate_all >= delay * len(checked)


@pytest.mark.slow
def test_each_timed_download_draws_the_filers_intake(session, monkeypatch):
    # A filed form whose values were never stored is drawn from the intake, as the download
    # view draws it, and so is every form not filed.
    filed = GeneratedForm.objects.create(
        session=session,
        form_type="form_101",
        status="filed",
        generated_by=session.user,
        field_values="",
    )
    real_fill = PDFFormFiller.fill
    drawn, intake = [], []

    def recording_fill(self, form_type, values):
        drawn.append((form_type, values))
        # Resolved here, inside the command's transaction, while the means test it worked
        # out is still there: Form 122A-1 needs it, and it's rolled back with the rest.
        current = IntakeSession.objects.get(id=session.id)
        intake.append((form_type, build_parts(form_type, current)))
        return real_fill(self, form_type, values)

    monkeypatch.setattr(PDFFormFiller, "fill", recording_fill)
    out = StringIO()

    call_command(
        "time_packet", session=session.id, budget_generate=600, budget_download=600, stdout=out
    )

    assert [form_type for form_type, _ in drawn] == packet(session)
    assert drawn == intake
    assert dict(drawn)["form_101"] != {}  # the filed form's intake, not a blank form
    assert _timed(session, out)["form_101"][0] == "filed"
    # The download view would store what it drew; the command leaves the row as it found it.
    assert list(GeneratedForm.objects.values_list("id", "status", "field_values")) == [
        (filed.id, "filed", "")
    ]
    assert MeansTest.objects.count() == 0


def test_time_packet_keeps_the_filers_letter_out_of_a_filed_forms_refusal(session):
    # Values filed before 3a2 were never checked; their download refuses a letter.
    _file(session, "form_101", {"Last name": "Wąsowicz"})

    with pytest.raises(CommandError) as refused:
        call_command("time_packet", session=session.id, stdout=StringIO())

    assert str(refused.value) == "form_101 was refused: UnprintableLetter"
    assert refused.value.__cause__ is None
    assert "ą" not in _printed_with_traceback(refused.value)
    assert MeansTest.objects.count() == 0


@pytest.mark.slow
def test_time_packet_names_the_budget_it_missed(session):
    with pytest.raises(CommandError) as missed:
        call_command(
            "time_packet",
            session=session.id,
            budget_generate=0,
            budget_download=0,
            stdout=StringIO(),
        )

    assert "Generate All took " in str(missed.value)
    assert "the download of form_101 took " in str(missed.value)
    assert (GeneratedForm.objects.count(), MeansTest.objects.count()) == (0, 0)


@pytest.mark.slow
def test_time_packet_times_priyas_above_median_packet(db, means_standards_2026, section_104_2025):
    # Priya is above the median, so her packet holds Form 122A-1 and Form 122A-2: both are
    # timed, and the timing run leaves what seeding left (no forms, the one means test).
    call_command("loaddata", "ilnd_2025_data", verbosity=0)
    call_command("seed_demo_data", persona="priya", reset=True)
    priya = IntakeSession.objects.get(user__username="demo_priya")
    out = StringIO()

    call_command(
        "time_packet", session=priya.pk, budget_generate=600, budget_download=600, stdout=out
    )

    timed = _timed(priya, out)
    assert {"form_122a1", "form_122a2"} <= set(timed)
    assert (GeneratedForm.objects.count(), MeansTest.objects.count()) == (0, 1)


@pytest.mark.slow
def test_timing_report_reads_in_filing_order_and_names_each_missed_budget_in_turn(session):
    # The operator reads the report top to bottom: forms as they are filed, then the totals.
    out = StringIO()

    with pytest.raises(CommandError) as missed:
        call_command(
            "time_packet", session=session.id, budget_generate=0, budget_download=0, stdout=out
        )

    forms = packet(session)
    assert forms != sorted(forms)  # otherwise a sorted table would pass too
    lines = out.getvalue().splitlines()
    assert [line.split()[0] for line in lines] == ["form", *forms, "Generate", "Downloads:"]
    message = str(missed.value)
    assert message.endswith(".")
    sentences = re.sub(r"took [\d.]+ s", "took N s", message.removesuffix(".")).split("; ")
    assert sentences == [
        "Generate All took N s, over its 0 s budget",
        *[f"the download of {form} took N s, over its 0 s budget" for form in forms],
    ]


@pytest.mark.slow
@pytest.mark.parametrize("missed_budget", ["generate_all", "download"])
def test_timing_run_judges_generate_all_and_downloads_each_against_its_own_budget(
    session, missed_budget
):
    # A deploy check that mixes up the two budgets would blame, or pass, the wrong one (DIG-412).
    budgets = {"budget_generate": 600, "budget_download": 600}
    budgets["budget_generate" if missed_budget == "generate_all" else "budget_download"] = 0

    out = StringIO()

    with pytest.raises(CommandError) as missed:
        call_command("time_packet", session=session.id, stdout=out, **budgets)

    # The report's two totals each name their own budget, too.
    totals = re.sub(r"[\d.]+\.\d\d s", "N s", "\n".join(out.getvalue().splitlines()[-2:]))
    assert re.sub(r"slowest, \w+,", "slowest, F,", totals).splitlines() == [
        f"Generate All: N s (budget {budgets['budget_generate']} s)",
        "Downloads: N s in all; the slowest, F, N s "
        f"(budget {budgets['budget_download']} s each)",
    ]
    message = str(missed.value)
    assert message.endswith(".")
    sentences = re.sub(r"took [\d.]+ s", "took N s", message.removesuffix(".")).split("; ")
    expected = {
        "generate_all": ["Generate All took N s, over its 0 s budget"],
        "download": [
            f"the download of {form} took N s, over its 0 s budget" for form in packet(session)
        ],
    }
    assert sentences == expected[missed_budget]
