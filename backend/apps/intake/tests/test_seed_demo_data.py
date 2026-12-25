"""The demo seed checks for a median table in force before it deletes anything (3a1 spec §3).

Business intent: the demo personas carry the partner demos and the E2E journeys. A reseed
that can't work their means tests out must leave the existing personas as they are and tell
the operator where to find how to load the missing table.

Every seeded persona answers 3e2's questions as the persona targets settle them (3e2 spec
section 11), so the demos and the journeys meet no gap, and no figure the means test reads
moves.
"""

import json
import re
from datetime import date, datetime, timedelta
from decimal import Decimal
from io import StringIO

import pytest
from django.conf import settings
from django.core.management import call_command

from apps.districts.dated_tables import fill_date
from apps.districts.models import District, MedianIncome
from apps.eligibility.cmi import is_above_median
from apps.eligibility.means_inputs import read_inputs, read_tables
from apps.eligibility.means_lines import work_out
from apps.eligibility.models import MeansTest
from apps.forms.registry import build_parts, packet
from apps.forms.services.exemption_items import exemption_items
from apps.forms.services.pdf_filler import PDFFormFiller
from apps.intake.affairs import affairs_step_gaps, property_affairs_step_gaps
from apps.intake.asset_lines import LINE_BY_KEY, ordered_assets, rows_on, shown_lines
from apps.intake.claim_rows import claim_rows
from apps.intake.claims import claim_step_gaps, total_monthly_expenses
from apps.intake.completion import Gap, completion_gaps
from apps.intake.installments import schedule_gaps
from apps.intake.intentions import claim_text_gaps, intention_step_gaps
from apps.intake.management.commands.seed_demo_data import (
    BUSINESS_DAYS_BEFORE,
    COUNSELING_DAYS_BEFORE,
    DEMO_PASSWORD,
    PERSONAS,
    _schedule,
    affairs_picked,
    asset_at,
    claim_links,
    debts_by_name,
)
from apps.intake.models import (
    AssetInfo,
    DebtInfo,
    FilingFee,
    IncomeInfo,
    IntakeSession,
    PetitionAnswers,
    SpouseIncome,
)
from apps.intake.petition import STEP_1_GATES, petition_step_gaps
from apps.intake.schedule_i import DETAIL_EMPLOYER, schedule_i_step_gaps
from apps.intake.tests.builders import answer_petition, default_installments, finish_intake
from apps.intake.tests.test_installments import h5_rows
from apps.users.models import User


@pytest.mark.django_db
def test_a_reseed_with_no_median_table_in_force_keeps_the_demo_personas_and_points_to_the_runbook():
    call_command("loaddata", "ilnd_2025_data", verbosity=0)
    call_command("seed_demo_data", persona="james", stdout=StringIO())
    james = User.objects.get(username="demo_james").pk
    MedianIncome.objects.all().delete()
    err = StringIO()

    call_command("seed_demo_data", "--reset", stdout=StringIO(), stderr=err)

    assert User.objects.get(username="demo_james").pk == james
    assert "docs/REFERENCE_TABLES.md" in err.getvalue()


def _row(id, relationship, age, lives_with_you, claimed_or_supported, **spouse):
    return {
        "id": id,
        "relationship": relationship,
        "age": age,
        "lives_with_you": lives_with_you,
        "claimed_or_supported": claimed_or_supported,
        **spouse,
    }


DEDUCTIONS = {
    "maria": (
        {"payroll_tax": "400.00", **dict.fromkeys(IncomeInfo.DEDUCTION_FIELDS[1:], "0.00")},
        None,
    ),
    "james": ({"payroll_tax": "1288.00", "payroll_union_dues": "45.00"}, None),
    "priya": (
        {
            "payroll_tax": "2450.00",
            "payroll_voluntary_retirement": "600.00",
            "payroll_insurance": "620.00",
        },
        {"payroll_tax": "250.00"},
    ),
    "deshawn": ({"payroll_tax": "450.00"}, {"payroll_tax": "115.00"}),
    "sarah": ({"payroll_tax": "250.00"}, None),
    "andres": ({}, None),
}
LINE_3 = {
    "maria": "no",
    "james": "no",
    "priya": "yes",
    "deshawn": "yes",
    "sarah": "no",
    "andres": "no",
}
CMI = {
    "maria": "3200.00",
    "james": "5833.00",
    "priya": "13800.00",
    "deshawn": "4500.00",
    "sarah": "2000.00",
    "andres": "3370.00",
}


def _deductions(row):
    return {f: getattr(row, f) for f in IncomeInfo.DEDUCTION_FIELDS if getattr(row, f) is not None}


MARIA_LINE_5 = (
    "I support two children on what I earn. After rent, food, the car and the children's "
    "costs, there is not enough left each month to pay the fee, even in parts."
)
SARAH_LINE_5 = (
    "I have no savings. My pay covers rent, food and my bus pass, and what is left each "
    "month goes to bills I already owe."
)
LINE_8 = {
    "maria": "waiver",
    "sarah": "waiver",
    "deshawn": "installments",
    "andres": "installments",
    "james": "pay_in_full",
    "priya": "pay_in_full",
}
PACKET_SIZE = {"maria": 16, "sarah": 16, "deshawn": 17, "andres": 17, "james": 16, "priya": 17}


EXPENSE_TOTAL = {
    "maria": "2600.00",
    "james": "3210.00",
    "priya": "7050.00",
    "deshawn": "2410.00",
    "sarah": "1280.00",
    "andres": "3034.00",
}


@pytest.mark.django_db
@pytest.mark.parametrize(
    "persona, marital_status, members, spouse_wages, county",
    [
        (
            "maria",
            "not_married",
            [_row(1, "son", 8, True, True), _row(2, "daughter", 5, True, True)],
            None,
            "Cook",
        ),
        ("james", "not_married", [], None, "Cook"),
        (
            "priya",
            "married_together",
            [
                _row(1, "spouse", 45, True, True, spouse_is_dependent=False),
                _row(2, "daughter", 10, True, True),
                _row(3, "son", 7, True, True),
            ],
            "1800.00",
            "Cook",
        ),
        (
            "deshawn",
            "married_together",
            [_row(1, "spouse", 44, True, True, spouse_is_dependent=False)],
            "1000.00",
            "Cook",
        ),
        ("sarah", "not_married", [_row(1, "roommate", 29, True, False)], None, "Cook"),
        ("andres", "not_married", [_row(1, "daughter", 9, True, True)], None, "Kane"),
    ],
)
def test_the_seed_gives_each_persona_their_stored_answers(
    persona, marital_status, members, spouse_wages, county
):
    call_command("loaddata", "ilnd_2025_data", verbosity=0)
    call_command("seed_demo_data", persona=persona, stdout=StringIO())
    session = IntakeSession.objects.get(user__username=f"demo_{persona}")

    # household, spouse income and county
    assert session.income_info.marital_status == marital_status
    assert session.household.county == county
    assert session.household.get_members() == members
    if spouse_wages is None:
        assert not SpouseIncome.objects.filter(session=session).exists()
    else:  # the spouse's wages, and $0.00 typed in the other nine boxes (§11)
        assert {f: getattr(session.spouse_income, f) for f in SpouseIncome.SOURCE_FIELDS} == {
            **dict.fromkeys(SpouseIncome.SOURCE_FIELDS, Decimal("0.00")),
            "monthly_gross_wages": Decimal(spouse_wages),
        }

    # each new income question
    filer_deductions, spouse_deductions = DEDUCTIONS[persona]
    filer = session.income_info
    rows = [(filer, filer_deductions)]
    if spouse_deductions is not None:
        rows.append((session.spouse_income, spouse_deductions))
    for row, deductions in rows:
        assert len(row.get_entries()) == (1 if persona == "andres" and row is filer else 0)
        assert row.income_now_different == "no"
        assert row.monthly_interest_and_dividends == Decimal("0.00")
        assert row.monthly_rental_income is None
        assert _deductions(row) == {k: Decimal(v) for k, v in deductions.items()}
    if persona == "maria":
        assert (
            filer.assistance_answer,
            filer.noncash_assistance_kind,
            filer.noncash_assistance_value,
            filer.cash_assistance_kind,
            filer.cash_assistance_amount,
        ) == ("yes", "SNAP (food stamps)", Decimal("350.00"), "", None)
    else:
        assert all(r.assistance_answer == "no" for r, _ in rows)
    assert session.expense_info.expenses_include_others == LINE_3[persona]
    assert filer.income_period_end == date(2026, 9, 30)

    # the new answers move no means test or packet
    means_test = MeansTest.objects.get(session=session)
    assert means_test.calculated_cmi == Decimal(CMI[persona])
    assert is_above_median(means_test.calculated_cmi, means_test.median_income_threshold) is (
        persona == "priya"
    )
    # Priya is above the median and her answers work the form out to a presumption (3h2)
    assert means_test.outcome == ("presumption" if persona == "priya" else "at_or_below_median")
    forms = packet(session)
    assert ("form_122a2" in forms) is (persona == "priya")
    assert ("form_103b" in forms) is (persona in {"maria", "sarah"})
    assert ("form_103a" in forms) is (persona in {"deshawn", "andres"})

    # their own answer to how they will pay the fee
    fee = FilingFee.objects.get(session=session)
    line_5 = {"maria": MARIA_LINE_5, "sarah": SARAH_LINE_5}.get(persona)
    # 103B lines 4, 5, 7 and 9, then lines 17-19 (owner H4: No, No, No)
    waiver = ("no", line_5, "no", "no", "no", "no", "no") if line_5 else (None, "", *[None] * 5)
    assert (
        fee.payment_choice,
        fee.income_change_answer,
        fee.installments_explanation,
        fee.others_covered_answer,
        fee.expense_change_answer,
        fee.paid_anyone_answer,
        fee.promised_to_pay_answer,
        fee.someone_paid_answer,
    ) == (LINE_8[persona], *waiver)
    assert (
        fee.income_change_explanation,
        fee.others_covered_who,
        fee.expense_change_explanation,
    ) == ("", "", "")

    # the sworn monthly total adds the 29 typed lines and the payments linked on Amounts Owed
    # and Contracts & Leases
    assert total_monthly_expenses(session) == Decimal(EXPENSE_TOTAL[persona])


# Form 103A's schedules (H5) at the pinned fill date, Friday 2026-10-16, read from the case file
# the page and the server share (PF-85): every target is a Friday and a business day, so none
# moves (D§0.2).
H5_PERSON = {"deshawn": "DeShawn", "andres": "Andrés"}
# The 2023 Chapter 7 fee the schedules add up to.
FEE = Decimal("338.00")


def _schedule_dates(rows):
    return [
        datetime.strptime(r["on"], "%m/%d/%Y").date() for r in rows if r["on"] != "with_petition"
    ]


@pytest.mark.django_db
@pytest.mark.parametrize("persona", list(H5_PERSON))
def test_deshawn_and_andres_seed_the_schedules_h5_names(persona):
    expected = h5_rows(H5_PERSON[persona])
    session = _seed(persona)

    rows = FilingFee.objects.get(session=session).get_json("installments")

    assert rows == expected
    assert all(day <= fill_date() + timedelta(days=120) for day in _schedule_dates(rows))
    assert schedule_gaps(rows, fill_date(), FEE) == []


@pytest.mark.parametrize(
    "today",
    [
        date(2026, 11, 19),  # +7 is Thanksgiving
        date(2026, 12, 6),  # a Sunday
        date(2026, 12, 18),  # +7 is Christmas, a Friday, so the Monday after
        date(2027, 1, 11),  # +7 is Martin Luther King, Jr. Day
        date(2027, 6, 11),  # +7 is the day off for Juneteenth
    ],
)
def test_the_seeded_schedules_stay_valid_on_any_fill_date(monkeypatch, today):
    # The schedules are built from the day the seed or the test runs, so a demo seeded on any
    # day stands Form 103A's check that day (R-37, R1-13).
    monkeypatch.setattr("apps.districts.dated_tables._today", lambda: today)

    for rows in (
        _schedule(True, (7, 14, 21)),
        _schedule(False, (14, 28, 42, 56)),
        default_installments(),
    ):
        assert schedule_gaps(rows, today, FEE) == []
        assert all(today <= day <= today + timedelta(days=120) for day in _schedule_dates(rows))


# The owner's split of each persona's utilities and insurance across the form's lines (PF-4c2-E):
# 6a, 6b, 6c, 6d and its Specify text, 15a, 15b, 15d and its Specify text.
SPLIT_FIELDS = (
    "electricity_heat_gas",
    "water_sewer_garbage",
    "phone_internet_cable",
    "utilities",
    "utilities_specify",
    "life_insurance",
    "health_insurance",
    "insurance_not_deducted",
    "insurance_specify",
)
SPLIT = {
    "maria": ("95", "25", "60", "0", "", "120", "0", "0", ""),
    "james": ("60", "15", "45", "0", "", "0", "200", "0", ""),
    "priya": ("120", "40", "90", "0", "", "170", "0", "180", "Disability insurance"),
    "deshawn": ("95", "30", "55", "20", "Septic tank pumping", "0", "150", "0", ""),
    "sarah": ("45", "0", "35", "0", "", "0", "0", "0", ""),
    "andres": ("110", "0", "100", "0", "", "0", "0", "0", ""),
}


@pytest.mark.django_db
@pytest.mark.parametrize("persona", list(SPLIT))
def test_each_persona_splits_utilities_and_insurance_across_the_forms_lines(persona):
    call_command("loaddata", "ilnd_2025_data", verbosity=0)
    call_command("seed_demo_data", persona=persona, stdout=StringIO())
    expenses = IntakeSession.objects.get(user__username=f"demo_{persona}").expense_info

    stored = tuple(getattr(expenses, f) for f in SPLIT_FIELDS)

    assert stored == tuple(
        v if f.endswith("_specify") else Decimal(v)
        for f, v in zip(SPLIT_FIELDS, SPLIT[persona], strict=True)
    )


@pytest.mark.django_db
@pytest.mark.parametrize("persona", list(SPLIT))
def test_no_persona_carries_the_words_saved_before_the_split(persona):
    call_command("loaddata", "ilnd_2025_data", verbosity=0)
    call_command("seed_demo_data", persona=persona, stdout=StringIO())
    expenses = IntakeSession.objects.get(user__username=f"demo_{persona}").expense_info

    assert expenses.utilities_specify != "Utilities (combined)"
    assert expenses.insurance_specify != "Insurance (combined)"


@pytest.mark.django_db
def test_the_fee_forms_follow_each_personas_line_8_answer():
    # Each persona's packet holds the fee form its line 8 answer names and no other (R2-14):
    # 103B under the waiver, 103A under installments, neither when paying in full. One test over
    # all six, so a packet that gains or loses a fee form fails on its size too.
    call_command("loaddata", "ilnd_2025_data", verbosity=0)
    packets = {}
    for persona in PACKET_SIZE:
        call_command("seed_demo_data", persona=persona, stdout=StringIO())
        forms = packet(IntakeSession.objects.get(user__username=f"demo_{persona}"))
        packets[persona] = (len(forms), "form_103b" in forms, "form_103a" in forms)
    assert packets == {
        persona: (size, LINE_8[persona] == "waiver", LINE_8[persona] == "installments")
        for persona, size in PACKET_SIZE.items()
    }


@pytest.mark.django_db
def test_andres_is_seeded_with_his_driving_as_a_business():
    call_command("loaddata", "ilnd_2025_data", verbosity=0)
    call_command("seed_demo_data", persona="andres", stdout=StringIO())
    session = IntakeSession.objects.get(user__username="demo_andres")

    assert session.income_info.get_entries() == [
        {
            "id": 1,
            "kind": "business",
            "description": "Rideshare and delivery driving",
            "gross": "4200.00",
            "expenses": "830.00",
            "current_gross": None,
            "current_expenses": None,
        }
    ]
    assert session.income_info.monthly_other_income == Decimal("0.00")
    assert MeansTest.objects.get(session=session).calculated_cmi == Decimal("3370.00")


@pytest.mark.django_db
def test_a_gig_driver_with_a_business_entry_reaches_his_forms():
    call_command("loaddata", "ilnd_2025_data", verbosity=0)
    call_command("seed_demo_data", persona="andres", stdout=StringIO())
    session = IntakeSession.objects.get(user__username="demo_andres")

    assert len(packet(session)) == 17


@pytest.mark.django_db
@pytest.mark.parametrize("persona", list(PERSONAS))
def test_every_seeded_persona_has_finished_the_walk(persona):
    # Complete refuses a shown Schedule A/B line with no answer, so a persona must hold one for
    # every line shown, and a Yes on exactly the lines where it holds a row.
    call_command("loaddata", "ilnd_2025_data", verbosity=0)
    call_command("seed_demo_data", persona=persona, stdout=StringIO())
    session = IntakeSession.objects.get(user__username=f"demo_{persona}")

    answers = session.asset_lines.get_answers()

    assert {line.key for line in shown_lines(answers)} == set(answers)
    yes = {key for key, value in answers.items() if value == "yes"}
    gates = yes & {"37", "46"}
    assert yes == {row.ab_line for row in session.assets.all()} | gates
    assert all(row.ab_line in LINE_BY_KEY for row in session.assets.all())
    # Andres drives for a living (37 Yes, 46 No); Sarah says no to every line.
    if persona == "andres":
        assert (answers["37"], answers["46"]) == ("yes", "no")
    if persona == "sarah":
        assert yes == set()


@pytest.mark.django_db
def test_a_leased_car_is_seeded_at_zero_not_blank():
    # Andres typed $0 and $0 for the Corolla he leases; blank would read as "unanswered".
    call_command("loaddata", "ilnd_2025_data", verbosity=0)
    call_command("seed_demo_data", persona="andres", stdout=StringIO())
    session = IntakeSession.objects.get(user__username="demo_andres")

    corolla = next(
        a for a in session.assets.all() if a.get_details().get("model") == "Corolla Hybrid"
    )

    assert (corolla.current_value, corolla.entire_value) == (Decimal("0.00"), Decimal("0.00"))


@pytest.mark.django_db
@pytest.mark.parametrize("persona", list(PERSONAS))
def test_a_seeded_row_uses_no_old_asset_type(persona):
    # Old asset_type is read-only and dropped later; a seeded row names its line instead.
    call_command("loaddata", "ilnd_2025_data", verbosity=0)
    call_command("seed_demo_data", persona=persona, stdout=StringIO())

    rows = AssetInfo.objects.filter(session__user__username=f"demo_{persona}")

    assert all(row.asset_type is None and row.ab_line for row in rows)


@pytest.mark.parametrize("persona", list(PERSONAS))
def test_a_persona_brief_gives_line_31_the_company_name_the_seed_prints(persona):
    # Line 31's text box is the form's "Company name". A persona working from a brief that names
    # only a type of policy types that into the box, and its form no longer matches the seed's.
    directory = settings.BASE_DIR.parent / "docs" / "testing" / "persona-briefs"
    if not directory.is_dir():
        pytest.skip("the repo's docs aren't here (compose's backend mounts backend/ only)")
    brief = next(directory.glob(f"{persona}-*.md")).read_text()

    seeded = [
        (row["description"], row["details"].get("beneficiary"), row["current_value"])
        for row in PERSONAS[persona]()["assets"]
        if row["ab_line"] == "31"
    ]

    told = [
        (company, beneficiary, Decimal(value))
        for company, beneficiary, value in re.findall(
            r"^- Line 31, company name: (.+?) \(.+?\)(?:, beneficiary: (.+?))? — \$(\d+)$",
            brief,
            flags=re.MULTILINE,
        )
    ]
    assert told == [(company, who or "", value) for company, who, value in seeded]
    assert len(told) == len(re.findall(r"^- Line 31\b", brief, flags=re.MULTILINE))


# ── 3c3: every persona answers the questions Schedules D, E/F, G and H ask ──────────────────


def _seed(persona):
    call_command("loaddata", "ilnd_2025_data", verbosity=0)
    call_command("seed_demo_data", persona=persona, stdout=StringIO())
    return IntakeSession.objects.get(user__username=f"demo_{persona}")


def _debt(session, name):
    return next(d for d in session.debts.all() if d.creditor_name == name)


@pytest.mark.django_db
def test_priyas_seeded_answers_work_out_a_presumption():
    session = _seed("priya")
    assert IntakeSession.objects.get(pk=session.pk).means_test.outcome == "presumption"
    tables, _ = read_tables(fill_date())
    lines = work_out(read_inputs(session), tables)
    assert (lines.lines["39c"], lines.lines["39d"], lines.outcome) == (
        Decimal("2188.40"),
        Decimal("131304.00"),
        "presumption",
    )
    kestrel = _debt(session, "Kestrel Auto Finance")
    assert (kestrel.means_answers.payments_left, kestrel.means_answers.payment_changes) == (
        "37",
        "no",
    )
    record = IntakeSession.objects.get(pk=session.pk).means_test_answers
    assert record.answered_on() == fill_date()
    answers = record.get_answers()
    assert (answers["spouse_vehicles_answer"], answers["spouse_loans_answer"]) == ("no", "no")


@pytest.mark.django_db
@pytest.mark.parametrize("persona", list(PERSONAS))
def test_every_persona_answers_every_claim_question(persona):
    # Seeded before 3c3, a persona is refused until it is re-seeded; seeded now, none is.
    session = _seed(persona)
    assert [str(gap) for gap in claim_step_gaps(session)] == []


@pytest.mark.django_db
@pytest.mark.parametrize("persona", list(PERSONAS))
def test_every_unsecured_seeded_debt_answers_the_priority_question(persona):
    session = _seed(persona)
    assert session.debts.filter(is_secured=False).exists()
    for debt in session.debts.all():
        if debt.is_secured:
            assert debt.priority_answer is None
        elif debt.creditor_name == "Internal Revenue Service":
            assert debt.priority_answer == "taxes"
            assert debt.past_due_amount == debt.amount_owed
            assert debt.nonpriority_amount is None
            assert debt.priority_amount == (Decimal("3000.00") if persona == "priya" else None)
        elif debt.creditor_name == "Illinois State Toll Highway Authority":
            assert debt.priority_answer == "not_sure"
        else:
            assert debt.priority_answer == "no"


@pytest.mark.django_db
def test_priyas_car_loan_links_to_her_car():
    session = _seed("priya")
    kestrel = _debt(session, "Kestrel Auto Finance")
    car = rows_on(ordered_assets(session), "3")[0]
    assert kestrel.secured_by_id == car.pk
    assert (kestrel.amount_owed, kestrel.monthly_payment) == (
        Decimal("14900.00"),
        Decimal("450.00"),
    )
    assert car.get_details()["model"] == "CR-V EX"
    assert session.debts.count() == 4


@pytest.mark.django_db
def test_deshawns_mortgage_links_to_the_home_he_lives_in_as_its_first_mortgage():
    session = _seed("deshawn")
    home = rows_on(ordered_assets(session), "1")[0]
    mortgage = _debt(session, "Harrowgate Home Loans")
    assert mortgage.secured_by_id == home.pk
    assert home.get_details()["lives_here"] == "yes"
    assert mortgage.home_payment_line == "first"


@pytest.mark.django_db
def test_andres_lease_picks_the_corolla_and_copperline_picks_the_fit():
    session = _seed("andres")
    cars = rows_on(ordered_assets(session), "3")
    lease = next(c for c in session.executory_contracts.all() if c.lease_kind == "vehicle")
    copperline = _debt(session, "Copperline Auto Finance")
    assert lease.vehicle_asset_id == cars[0].pk
    assert lease.monthly_payment == Decimal("389.00")
    assert cars[0].get_details()["model"] == "Corolla Hybrid"
    assert copperline.secured_by_id == cars[1].pk
    assert copperline.monthly_payment == Decimal("0.00")
    mateo = next(c for c in session.codebtors.all() if c.name == "Mateo Kettleby")
    assert mateo.get_links() == [{"kind": "debt", "id": copperline.pk}]


@pytest.mark.django_db
@pytest.mark.parametrize("persona", list(PERSONAS))
def test_each_personas_dates_fit_their_boxes(persona):
    # A date too long for its box is ValueTooLong on the form it prints on (S16). D prints only
    # a secured debt's date, in its 50 pt box; E/F prints a debt answered with a kind in Part 1's
    # date box (row 2.1's `Date debt was incurred`) and the rest in Part 2's six date boxes, and a
    # row on a copy reuses page 4's three. Row 4's `Date debt was incurred_9` (page 4, 64.1 pt) is
    # the narrowest of the six.
    for debt in PERSONAS[persona]()["debts"]:
        if debt.get("is_secured"):
            form, key = "schedule_d", "Date debt was incurred@1:T31"
        elif debt["priority_answer"] in ("domestic_support", "taxes", "intoxicated", "other"):
            form, key = "schedule_e_f", "Date debt was incurred"
        else:
            form, key = "schedule_e_f", "Date debt was incurred_9@4:T7"
        PDFFormFiller().check(form, {key: debt["date_incurred"]})  # raises ValueTooLong


@pytest.mark.django_db
def test_asset_at_and_claim_links_name_rows_by_position_and_by_name():
    session = _seed("andres")
    assert asset_at(session, "3.2").get_details()["model"] == "Fit"
    with pytest.raises(LookupError):
        asset_at(session, "3.9")
    copperline = _debt(session, "Copperline Auto Finance")
    assert claim_links(session, [("debt", "Copperline Auto Finance")]) == [
        {"kind": "debt", "id": copperline.pk}
    ]
    with pytest.raises(LookupError):
        claim_links(session, [("debt", "No Such Creditor")])


def _a(letter):
    return f"il_735_5_12_1001_{letter}"


FMV = ("fair_market_value", None)


def _d(amount):
    return ("dollars", Decimal(amount))


# Spec section 6.4 and P2: what each persona claims, in claim order.
# (item name, A/B label, law, (amount kind, amount), short description)
EXPECTED_CLAIMS = {
    "maria": [
        ("Honda Civic 2015", "3.1", _a("c"), _d("3600.00"), None),
        ("Honda Civic 2015", "3.1", _a("b"), _d("2900.00"), None),
        ("Beds, sofa, kitchen table, dishes", "6", _a("b"), _d("520.00"), None),
        ("Old laptop, cell phone, 32-inch TV", "7", _a("b"), _d("200.00"), None),
        ("Everyday clothes and shoes", "11", _a("a"), FMV, None),
        ("Cash", "16", _a("b"), _d("40.00"), None),
        ("JPMorgan Chase", "17.1", _a("b"), _d("340.00"), None),
    ],
    "james": [
        ("Toyota Camry 2019", "3.1", _a("c"), _d("3600.00"), None),
        ("Toyota Camry 2019", "3.1", _a("b"), _d("1900.00"), None),
        (
            "Bed, couch, table, kitchenware (secondhand)",
            "6",
            _a("a"),
            FMV,
            "Bed, couch, table, kitchenware",
        ),
        ("TV, laptop, cell phone", "7", _a("a"), FMV, None),
        ("Everyday clothes and work clothes", "11", _a("a"), FMV, None),
        ("Cash", "16", _a("b"), _d("40.00"), None),
        ("Bank of America", "17.1", _a("b"), _d("1200.00"), None),
    ],
    "priya": [
        ("Honda CR-V EX 2021", "3.1", _a("c"), FMV, None),
        ("Clothes", "11", _a("a"), FMV, None),
        ("JPMorgan Chase", "17.1", _a("b"), _d("1900.00"), None),
        ("JPMorgan Chase", "17.3", _a("b"), _d("2100.00"), None),
        ("Vanguard", "21", "il_735_5_12_1006", FMV, None),
    ],
    "deshawn": [
        ("7823 S Sangamon St", "1.1", "il_735_5_12_901", _d("20000.00"), None),
        ("Ford F-150 2012", "3.1", _a("c"), _d("3600.00"), None),
        ("Ford F-150 2012", "3.1", _a("b"), _d("4000.00"), None),
        ("Everyday clothes and work boots", "11", _a("a"), FMV, None),
        ("Fidelity", "21", "il_735_5_12_1006", FMV, None),
    ],
    "sarah": [],
    "andres": [
        ("Honda Fit 2017", "3.2", _a("c"), FMV, None),
        ("Beds, couch, table, kitchen things", "6", _a("a"), _d("1200.00"), None),
        ("Phone, TV", "7", _a("a"), _d("400.00"), None),
        ("Clothes", "11", _a("a"), _d("300.00"), None),
        ("Cash", "16", _a("b"), _d("60.00"), None),
        ("Harborline Bank", "17.1", _a("b"), _d("412.00"), None),
        ("Prairie Line Credit Union", "17.3", _a("b"), _d("85.00"), None),
        (
            "Driving payouts already earned, not yet paid by the apps",
            "38",
            _a("b"),
            _d("310.00"),
            "Driving payouts earned",
        ),
        (
            "Insulated delivery bags, phone mount, dash camera",
            "40",
            _a("d"),
            _d("150.00"),
            "Delivery bags, mount, dash cam",
        ),
    ],
}


@pytest.mark.django_db
@pytest.mark.parametrize("persona", list(PERSONAS))
def test_each_persona_claims_the_property_the_spec_lists(persona):
    session = _seed(persona)
    items = {item.id: item for item in exemption_items(session)}
    claims = sorted(session.exemption_claims.all(), key=lambda claim: claim.pk)
    got = [
        (
            items[claim.asset_id].name,
            items[claim.asset_id].line_label,
            claim.law,
            (claim.amount_kind, claim.amount),
            claim.short_description,
        )
        for claim in claims
    ]
    assert got == EXPECTED_CLAIMS[persona]


@pytest.mark.django_db
@pytest.mark.parametrize("persona", list(PERSONAS))
def test_every_persona_answers_line_1_and_line_3(persona):
    session = _seed(persona)
    answers = session.exemption_answers
    assert (answers.line_1, answers.line_3, answers.line_3_1) == ("state_and_federal", "no", None)
    assert answers.no_claims is (persona == "sarah")


@pytest.mark.django_db
def test_every_persona_estimates_no_funds_for_unsecured_creditors():
    rows = [session.exemption_answers for session in _seed_all().values()]
    assert len(rows) == 6
    assert [row.funds_available for row in rows] == ["no"] * 6


@pytest.mark.django_db
@pytest.mark.parametrize("persona", list(PERSONAS))
def test_every_seeded_persona_passes_schedule_cs_gate(persona):
    from apps.forms.registry import FORM_REGISTRY

    session = _seed(persona)
    FORM_REGISTRY["schedule_c"].requires(session)


@pytest.mark.django_db
@pytest.mark.parametrize("persona", list(PERSONAS))
def test_the_seed_skips_no_form_for_any_persona(persona):
    call_command("loaddata", "ilnd_2025_data", verbosity=0)
    err = StringIO()
    call_command("seed_demo_data", persona=persona, stdout=StringIO(), stderr=err)

    skipped = sorted(
        line.split("Skipped ")[1].split(":")[0]
        for line in err.getvalue().splitlines()
        if "Skipped" in line
    )
    assert skipped == []


@pytest.mark.django_db
def test_every_seeded_persona_has_no_gate_gap():
    # The E2E dashboard's Generate All is refused for a gate gap on a completed session (4a-R1),
    # so a persona seeded with one would break its journey with a 422.
    call_command("loaddata", "ilnd_2025_data", verbosity=0)
    call_command("seed_demo_data", stdout=StringIO())

    completed = IntakeSession.objects.filter(status="completed")

    assert completed.count() == len(PERSONAS)
    assert [
        (s.user.username, str(g))
        for s in completed
        for g in completion_gaps(s)
        if g.kind == Gap.GATE
    ] == []


@pytest.mark.django_db
def test_every_persona_answers_the_petition_questions():
    # Each persona answers what Form 101's steps ask (4b-ii), and says it rents exactly when it
    # has a residential lease, so the seed and the journeys' own answers can't disagree.
    call_command("loaddata", "ilnd_2025_data", verbosity=0)
    call_command("seed_demo_data", stdout=StringIO())

    sessions = list(IntakeSession.objects.filter(status="completed"))
    assert len(sessions) == len(PERSONAS)
    for session in sessions:
        name = session.user.username
        answers = session.petition_answers.get_answers()
        asked = (*STEP_1_GATES, "hazard_answer", "rents_residence")
        assert {key: answers.get(key) in ("yes", "no") for key in asked} == dict.fromkeys(
            asked, True
        ), name
        rents = any(c.lease_kind == "residential" for c in session.executory_contracts.all())
        assert answers["rents_residence"] == ("yes" if rents else "no"), name
        # Nothing left open, not even a line Form 101 would print blank.
        assert [str(g) for g in petition_step_gaps(session)] == [], name


def _employed(occupation, name, street, city, state, zip_code, how_long, prefix=""):
    return {
        f"{prefix}employment_status": "employed",
        f"{prefix}occupation": occupation,
        f"{prefix}employer_name": name,
        f"{prefix}employer_street": street,
        f"{prefix}employer_city": city,
        f"{prefix}employer_state": state,
        f"{prefix}employer_zip": zip_code,
        f"{prefix}time_employed": how_long,
    }


# The owner-approved persona drafts (4c owner copy §4, 2026-11-22): invented "Demo" employers,
# everyone No on lines 11, 13 and Schedule J line 24.
NO_CHANGES = {"line_11_answer": "no", "line_13_answer": "no", "schedule_j_line_24_answer": "no"}
SCHEDULE_I_OF = {
    "maria": {
        **_employed(
            "Cashier", "Demo Pharmacy", "200 Demo Ave", "Chicago", "IL", "60601", "6 years"
        ),
        **NO_CHANGES,
    },
    "james": {
        **_employed(
            "Maintenance technician",
            "Demo Hotel",
            "300 Demo Plaza",
            "Chicago",
            "IL",
            "60602",
            "9 years",
        ),
        **NO_CHANGES,
    },
    "priya": {
        **_employed(
            "Software engineer",
            "Demo Software LLC",
            "400 Demo Blvd",
            "Chicago",
            "IL",
            "60606",
            "4 years",
        ),
        **_employed(
            "Tutor",
            "Demo Tutoring Center",
            "410 Demo Blvd",
            "Chicago",
            "IL",
            "60606",
            "2 years",
            prefix="spouse_",
        ),
        **NO_CHANGES,
    },
    "deshawn": {
        **_employed(
            "Warehouse supervisor",
            "Demo Logistics",
            "500 Demo Rd",
            "Chicago",
            "IL",
            "60609",
            "11 years",
        ),
        **_employed(
            "Grocery clerk",
            "Demo Grocery",
            "510 Demo Rd",
            "Chicago",
            "IL",
            "60609",
            "3 years",
            prefix="spouse_",
        ),
        **NO_CHANGES,
    },
    "sarah": {
        **_employed(
            "Bookstore clerk", "Demo Books", "600 Demo St", "Chicago", "IL", "60622", "1 year"
        ),
        **NO_CHANGES,
    },
    # Self-employed: no employer name (P1), which leaves him one detail and no gate.
    "andres": {
        "employment_status": "employed",
        "occupation": "Rideshare and delivery driver",
        **NO_CHANGES,
    },
}


@pytest.mark.django_db
def test_every_persona_has_its_schedule_i_answers():
    # The seed, the journeys and the briefs carry the same answers, so a demo's Schedule I prints
    # what its persona would type, and no gate stands in the way of Generate All.
    assert set(SCHEDULE_I_OF) == set(PERSONAS)
    call_command("loaddata", "ilnd_2025_data", verbosity=0)
    call_command("seed_demo_data", stdout=StringIO())

    sessions = list(IntakeSession.objects.filter(status="completed"))
    assert len(sessions) == len(PERSONAS)
    for session in sessions:
        persona = session.user.username.removeprefix("demo_")
        record = session.schedule_i_answers
        assert record.get_answers() == SCHEDULE_I_OF[persona], persona
        assert record.answered_on == fill_date().isoformat(), persona
        details = [str(g) for g in schedule_i_step_gaps(session)]
        assert details == ([DETAIL_EMPLOYER] if persona == "andres" else []), persona


@pytest.mark.django_db
def test_every_persona_answers_line_16_and_both_military_gates():
    # D18 and 4d-R23: every persona's debts are mainly consumer debts, and each answers No to
    # Form 122A-1Supp's two military questions, so no persona's packet gains the Supp and Priya's
    # 122A-2 is still worked out (her presumption is pinned above).
    call_command("loaddata", "ilnd_2025_data", verbosity=0)
    call_command("seed_demo_data", stdout=StringIO())

    sessions = list(IntakeSession.objects.filter(status="completed"))
    assert len(sessions) == len(PERSONAS)
    for session in sessions:
        answers = session.petition_answers.get_answers()
        keys = ("debt_nature", "disabled_veteran", "reservist")
        assert {key: answers.get(key) for key in keys} == {
            "debt_nature": "consumer",
            "disabled_veteran": "no",
            "reservist": "no",
        }, session.user.username


@pytest.mark.django_db
def test_no_persona_gets_the_supp():
    # Form 108 joins four packets; the Supp joins none. Priya's presumption keeps 122A-2 and
    # every other persona is below the median. The counts are the ones pinned above.
    call_command("loaddata", "ilnd_2025_data", verbosity=0)
    call_command("seed_demo_data", stdout=StringIO())

    packets = {
        persona: packet(IntakeSession.objects.get(user__username=f"demo_{persona}"))
        for persona in PACKET_SIZE
    }

    assert {persona: len(forms) for persona, forms in packets.items()} == PACKET_SIZE
    assert [persona for persona, forms in packets.items() if "form_122a1_supp" in forms] == []
    assert [persona for persona, forms in packets.items() if "form_122a2" in forms] == ["priya"]


STEP_12_ANSWERS = {
    "credit_counseling": "certificate",
    "aware_consequences": "yes",
    "aware_fraud": "yes",
    "paid_preparer": "no",
    "upl_acknowledged": "yes",
}
STEP_12_ABSENT = ("exigent_text", "not_required_reason", "preparer_name")


@pytest.mark.django_db
def test_the_seed_and_the_builders_answer_step_12_as_drafted():
    # R-27: every seeded persona and every builder session answers line 15, page 8's two
    # awareness questions and the paid preparer as drafted for counsel, and writes none of the
    # keys that answer only a different choice. exigent_text is forbidden by name.
    call_command("loaddata", "ilnd_2025_data", verbosity=0)
    call_command("seed_demo_data", stdout=StringIO())
    seeded = [s.petition_answers.get_answers() for s in IntakeSession.objects.all()]
    assert len(seeded) == len(PERSONAS)

    user = User.objects.create_user(username="builder_filer", password="pw")
    built = IntakeSession.objects.create(user=user, district=District.objects.get(code="ilnd"))
    finished = IntakeSession.objects.create(user=user, district=built.district)
    answer_petition(built)
    finish_intake(finished)
    written = [
        *seeded,
        PetitionAnswers.objects.get(session=built).get_answers(),
        PetitionAnswers.objects.get(session=finished).get_answers(),
    ]

    assert all(written)
    assert [{key: answers.get(key) for key in STEP_12_ANSWERS} for answers in written] == [
        STEP_12_ANSWERS
    ] * len(written)
    assert [sorted(set(STEP_12_ABSENT) & set(answers)) for answers in written] == [[]] * len(
        written
    )


@pytest.mark.django_db
def test_a_seeded_persona_prints_its_step_12_answers_and_line_17():
    # R2-19: the seeded answers reach the forms' boxes: line 15's certificate, page 8's two
    # awareness answers, the paid preparer's No on Form 101, 106Dec and Form 107, and line 17's No.
    session = _seed("priya")
    schema = json.loads((settings.BASE_DIR.parent / "data/forms/schemas/form_101.json").read_text())
    certificate = next(
        f["pdf_field"] for f in schema["fields"] if f.get("rule") == "credit_counseling_certificate"
    )

    form_101 = build_parts("form_101", session)["parts"][0]["values"]
    assert form_101[certificate] == "/On"
    assert form_101["consequences"] == "/Yes_6"
    assert form_101["inaccurate or incomplete you could be fined or imprisoned"] == "/Yes_7"
    assert form_101["No_10"] == "/On"
    line_17 = (
        "administrative expenses are paid that funds will be available to distribute to unsecured "
        "creditors"
    )
    assert form_101[line_17] == "/No_7"

    form_106dec = build_parts("form_106dec", session)["parts"][0]["values"]
    assert form_106dec["check1"] == "/no"
    assert form_106dec.get("Name of person payed to help file", "") == ""
    form_107 = build_parts("form_107", session)["parts"][0]["values"]
    assert form_107["check30"] == "/no"
    assert form_107.get("Name of person agreed to pay", "") == ""


# The owner's Form 108 choices (4e, E5), by creditor or counterparty name. None surrenders the
# property, and Maria and Sarah, who hold no secured debt and no lease Form 108 asks about, have
# no record.
FORM_108_CHOICES = {
    "james": {"secured": {"Crestway Auto Credit": {"intention": "retain_reaffirm"}}},
    "priya": {"secured": {"Kestrel Auto Finance": {"intention": "retain_redeem"}}},
    "deshawn": {
        "secured": {
            "Harrowgate Home Loans": {
                "intention": "retain_explain",
                "explain": "I am current on the mortgage and will keep paying as agreed",
            }
        }
    },
    "andres": {
        "secured": {
            "Copperline Auto Finance": {
                "intention": "retain_explain",
                "explain": "My brother Mateo, the co-owner, keeps paying the loan.",
            }
        },
        "leases": {"Northlight Auto Leasing": {"assumed": "yes"}},
    },
    "maria": None,
    "sarah": None,
}


@pytest.mark.django_db
def test_each_persona_makes_the_owners_form_108_choice():
    # The choice is the filer's own: the seed stores what each persona's brief says, against the
    # creditor named, and no persona surrenders the property.
    assert set(FORM_108_CHOICES) == set(PERSONAS)
    call_command("loaddata", "ilnd_2025_data", verbosity=0)
    call_command("seed_demo_data", stdout=StringIO())

    for persona, expected in FORM_108_CHOICES.items():
        session = IntakeSession.objects.get(user__username=f"demo_{persona}")
        record = getattr(session, "intention_answers", None)
        if expected is None:
            assert record is None, persona
            continue
        wanted = {}
        for key, entries in expected.items():
            kind = "debt" if key == "secured" else "contract"
            wanted[key] = {
                claim_links(session, [(kind, name)])[0]["id"]: entry
                for name, entry in entries.items()
            }
        stored = {
            key: {int(row_id): entry for row_id, entry in entries.items()}
            for key, entries in record.get_answers().items()
        }
        assert stored == wanted, persona
        assert record.answered_on == fill_date().isoformat(), persona
        assert "surrender" not in json.dumps(stored), persona


@pytest.mark.django_db
def test_no_personas_explanation_is_too_long():
    # DeShawn's 59 characters and Andres's 54 sit under the tool's cap of about 62 (4e-R5), so a
    # cap below 59 fails here. Every persona is checked on every step (ruling F2): none meets a
    # claims text detail on any of them.
    call_command("loaddata", "ilnd_2025_data", verbosity=0)
    call_command("seed_demo_data", stdout=StringIO())

    sessions = list(IntakeSession.objects.filter(status="completed"))
    assert len(sessions) == len(PERSONAS)
    for session in sessions:
        assert claim_text_gaps(session) == [], session.user.username


@pytest.mark.django_db
def test_every_personas_form_108_row_has_a_printed_choice():
    # E5: the owner set a choice for every row, so a secured debt or a lease of personal property
    # a later seed edit adds without one would print its Form 108 row blank and fail here (F8)
    call_command("loaddata", "ilnd_2025_data", verbosity=0)
    call_command("seed_demo_data", stdout=StringIO())

    printed = {"surrender", "retain_redeem", "retain_reaffirm", "retain_explain"}
    sessions = list(IntakeSession.objects.filter(status="completed"))
    assert len(sessions) == len(PERSONAS)
    rows_seen = 0
    for session in sessions:
        name = session.user.username
        assert intention_step_gaps(session) == [], name
        record = getattr(session, "intention_answers", None)
        answers = record.get_answers() if record is not None else {}
        rows = claim_rows(session)
        for row in rows.secured:
            entry = answers.get("secured", {}).get(str(row.debt.pk), {})
            assert entry.get("intention") in printed, (name, row.debt.creditor_name)
            if entry["intention"] == "retain_explain":
                assert entry.get("explain", "").strip(), (name, row.debt.creditor_name)
        for row in rows.leases:
            entry = answers.get("leases", {}).get(str(row.contract.pk), {})
            assert entry.get("assumed") in {"yes", "no"}, (name, row.contract.counterparty_name)
        rows_seen += len(rows.secured) + len(rows.leases)
    # Four secured debts and Andrés's vehicle lease, so a reader that found no row can't pass
    assert rows_seen == 5


# ── 4f-ii: every persona answers step 10, Form 107 lines 2 and 4-12 ─────────────────────────────

# Worked by hand from the briefs (R-32, R-33, F1, F8, 4f-ii-R5, 4f-ii-R6) with the tests' fill date,
# 2026-10-16, never read from the seed: line 4 is Yes with this year's nine months and twelve for
# each year before; line 6 is Yes with three monthly payments to each creditor named, on
# 10/02/2026, 09/02/2026 and 08/03/2026, or No (Maria's 90-day totals sit under $600, F1, and
# Andrés pays $0 a month); every other line is No.
STEP_10_LINE_4 = {
    "maria": ("wages", "28800.00", "38400.00"),
    "james": ("wages", "52497.00", "69996.00"),
    "priya": ("wages", "108000.00", "144000.00"),
    "deshawn": ("wages", "31500.00", "42000.00"),
    "sarah": ("wages", "18000.00", "24000.00"),
    "andres": ("business", "37800.00", "50400.00"),
}
# (creditor, tick, paid, owed), owed being the amount owed on Amounts Owed
STEP_10_LINE_6 = {
    "maria": [],
    "james": [
        ("Meridale National Bank", "credit_card", "600.00", "9800.00"),
        ("Crestway Auto Credit", "car", "1050.00", "8500.00"),
    ],
    "priya": [
        ("Kestrel Auto Finance", "car", "1350.00", "14900.00"),
        ("Silverpine Card Services", "credit_card", "1500.00", "22000.00"),
    ],
    "deshawn": [("Harrowgate Home Loans", "mortgage", "3600.00", "160000.00")],
    "sarah": [],
    "andres": [],
}


def _step_10_expected(session, persona) -> dict:
    kind, this_year, a_year = STEP_10_LINE_4[persona]
    expected = {f"l{n}_answer": "no" for n in (2, 5, 7, 8, 9, 10, 11, 12)}
    expected |= {
        "l4_answer": "yes",
        f"l4_current_{kind}": this_year,
        f"l4_last_{kind}": a_year,
        f"l4_prior_{kind}": a_year,
        "l4_year": 2026,
        "l6_answer": "yes" if STEP_10_LINE_6[persona] else "no",
        "l6_branch": "consumer",
    }
    rows = []
    for name, tick, paid, owed in STEP_10_LINE_6[persona]:
        debt = _debt(session, name)
        rows.append(
            {
                # the creditor's own confirmed debt, found by name (CODE-16)
                "debt_id": str(debt.pk),
                "name": name,
                "street": debt.street_address,
                "street_2": debt.street_2,
                "city": debt.city,
                "state": debt.state,
                "zip": debt.zip_code,
                "owed": owed,
                "date_1": "10/02/2026",
                "date_2": "09/02/2026",
                "date_3": "08/03/2026",
                "paid": paid,
                tick: "yes",
            }
        )
    if rows:
        expected["l6_rows"] = rows
    return expected


@pytest.mark.django_db
def test_each_persona_answers_step_10_from_their_brief():
    call_command("loaddata", "ilnd_2025_data", verbosity=0)
    call_command("seed_demo_data", stdout=StringIO())

    for persona in PERSONAS:
        session = IntakeSession.objects.get(user__username=f"demo_{persona}")
        record = session.financial_affairs
        stored = record.get_answers()
        assert stored == _step_10_expected(session, persona), persona
        for row in stored.get("l6_rows", []):
            assert row["debt_id"] in {str(d.pk) for d in session.debts.confirmed()}, persona
        assert record.answered_on == fill_date().isoformat(), persona
    assert sum(len(rows) for rows in STEP_10_LINE_6.values()) == 5


@pytest.mark.django_db
def test_every_seeded_persona_leaves_no_affairs_detail():
    # Every seeded row is complete, so step 10 adds nothing to a persona's gap list: Sarah's
    # dashboard still reads "1 answer is blank" (CR §2.3).
    call_command("loaddata", "ilnd_2025_data", verbosity=0)
    call_command("seed_demo_data", stdout=StringIO())

    sessions = list(IntakeSession.objects.filter(status="completed"))
    assert len(sessions) == len(PERSONAS)
    for session in sessions:
        assert hasattr(session, "financial_affairs"), session.user.username
        assert affairs_step_gaps(session) == [], session.user.username
        assert [
            str(g) for g in completion_gaps(session) if g.step == "last_few_years_1"
        ] == [], session.user.username


# ── 4g-ii: step 11, Form 107 lines 13-28 (G1) ───────────────────────────────────────────────

# The four personas who paid the credit counseling course's fee (line 16); Demo Credit Counseling
# waived Maria's and Sarah's
PAID_FOR_COUNSELING = ("james", "priya", "deshawn", "andres")
REPO = settings.BASE_DIR.parent
PERSONAS_TS = REPO / "frontend" / "e2e" / "fixtures" / "personas.ts"
WIZARD_PAGE_TS = REPO / "frontend" / "e2e" / "pages" / "wizard.page.ts"
BRIEFS = REPO / "docs" / "testing" / "persona-briefs"


def _seed_all():
    call_command("loaddata", "ilnd_2025_data", verbosity=0)
    call_command("seed_demo_data", stdout=StringIO())
    return {
        persona: IntakeSession.objects.get(user__username=f"demo_{persona}") for persona in PERSONAS
    }


@pytest.mark.django_db
def test_no_seeded_persona_has_a_step_11_detail():
    # Every seeded line 16 and line 27 row holds each box step 11 asks, so step 11 adds nothing to
    # a persona's gap list: Sarah's dashboard still reads "1 answer is blank" (CR §2.3).
    sessions = _seed_all()

    for persona, session in sessions.items():
        assert hasattr(session, "property_affairs"), persona
        assert property_affairs_step_gaps(session) == [], persona
        assert [
            str(g) for g in completion_gaps(session) if g.step == "last_few_years_2"
        ] == [], persona


@pytest.mark.django_db
def test_the_counseling_payment_is_three_weeks_before_the_fill_date():
    # Line 16 asks about payments in the year before filing: the course is taken shortly before,
    # so a seeded date three weeks back stays inside that year on any run date.
    sessions = _seed_all()
    assert COUNSELING_DAYS_BEFORE == 21

    for persona in PAID_FOR_COUNSELING:
        stored = sessions[persona].property_affairs.get_answers()
        assert stored["l16_answer"] == "yes", persona
        (row,) = stored["l16_rows"]
        assert row["date_1"] == (fill_date() - timedelta(days=21)).strftime("%m/%d/%Y"), persona
        assert row["date_1"] == "09/25/2026", persona  # the tests' fill date is 2026-10-16
        assert row["amount_1"] == "25", persona


@pytest.mark.django_db
def test_maria_and_sarah_paid_nothing_for_counseling():
    # Their course fee was waived, so line 16 is No: a $25 row would swear to a payment never made.
    sessions = _seed_all()

    for persona in ("maria", "sarah"):
        stored = sessions[persona].property_affairs.get_answers()
        assert stored["l16_answer"] == "no", persona
        assert "l16_rows" not in stored, persona


@pytest.mark.django_db
def test_andres_has_owned_his_business_for_three_years():
    # His sole proprietorship (Form 101 line 12) is line 27's one business, still running: no end
    # date, and no EIN or accountant he never gave. 1095 days, so February 29 makes no bad date.
    stored = _seed_all()["andres"].property_affairs.get_answers()
    assert BUSINESS_DAYS_BEFORE == 1095

    assert stored["l27_answer"] == "yes"
    assert stored["l27_sole_proprietor"] == "yes"
    for box in ("l27_llc", "l27_partner", "l27_officer", "l27_owner"):
        assert box not in stored, box
    (row,) = stored["l27_rows"]
    assert row["from"] == (fill_date() - timedelta(days=1095)).strftime("%m/%d/%Y")
    assert row["from"] == "10/17/2023"
    assert {"to", "ein", "accountant"} & set(row) == set()


def _ts_strings(text: str) -> dict[str, str]:
    """Each `<field>: '<value>'` of a TypeScript object literal."""
    return dict(re.findall(r"(\w+): '([^']*)'", text))


@pytest.mark.django_db
def test_each_personas_step_11_agrees_with_its_journey_and_brief():
    # R-34, R2-24: the seed, the persona's journey and the brief the AI persona reads give one set
    # of step 11 answers, so a persona's journey types what the seeded persona's forms print.
    if not all(path.exists() for path in (PERSONAS_TS, WIZARD_PAGE_TS, BRIEFS)):
        pytest.skip("the frontend or the docs aren't here (compose's backend mounts backend/ only)")
    personas_ts = PERSONAS_TS.read_text()
    fee = re.search(r"export const LINE_16_COUNSELING_FEE = \{(.*?)\n\};", personas_ts, re.S)
    fee = _ts_strings(fee[1])
    sessions = _seed_all()

    for persona, session in sessions.items():
        # the persona's own object literal, then its lastFewYears2 block up to the next key or the
        # literal's end, failing with the persona's name when either is missing (FR-MINORS M20)
        start = rf"^export const {persona.upper()}: PersonaData = \{{\n"
        literal = re.search(start + r"(.*?)^\};", personas_ts, re.S | re.M)
        assert literal, f"personas.ts has no {persona.upper()} literal"
        block = re.search(r"^  lastFewYears2: (.*?)(?=^  \w+:|\Z)", literal[1], re.S | re.M)
        assert block, f"{persona.upper()} in personas.ts has no lastFewYears2 block"
        block = block[1]
        paid = re.search(r"counselingFeePaid: (true|false)", block)[1] == "true"
        assert paid is (persona in PAID_FOR_COUNSELING), persona
        expected = {f"l{n}_answer": "no" for n in range(13, 29)}
        if paid:
            row = {key: value for key, value in fee.items() if key != "amount"}
            expected["l16_answer"] = "yes"
            expected["l16_rows"] = [{**row, "amount_1": fee["amount"], "date_1": "09/25/2026"}]
        business = re.search(r"business: \{(.*?)\}", block, re.S)
        if persona == "andres":
            expected["l27_answer"] = "yes"
            expected["l27_sole_proprietor"] = "yes"
            expected["l27_rows"] = [{**_ts_strings(business[1]), "from": "10/17/2023"}]
        else:
            assert business is None and "business: null" in block, persona
        assert session.property_affairs.get_answers() == expected, persona

        brief = next(BRIEFS.glob(f"{persona}-*.md")).read_text()
        (part_2,) = re.findall(r"^\*\*The last few years, part 2 .*$", brief, re.M)
        if paid:
            assert "$25 fee" in brief, persona
            for key in ("name", "street", "city", "zip", "email", "description"):
                assert fee[key] in part_2, (persona, key)
        else:
            assert "waived its fee" in brief, persona
            assert "$25 fee" not in brief and "$25" not in part_2, persona
        if persona == "andres":
            for value in _ts_strings(business[1]).values():
                assert value in part_2, value

    walk = re.search(r"async walkLastFewYears2\(.*?\n  \}\n", WIZARD_PAGE_TS.read_text(), re.S)[0]
    days = {int(n) for n in re.findall(r"daysBefore\((\d+)\)", walk)}
    assert days == {COUNSELING_DAYS_BEFORE, BUSINESS_DAYS_BEFORE}


@pytest.mark.django_db
@pytest.mark.parametrize("persona", ["james", "priya", "deshawn"])
@pytest.mark.parametrize(
    "run_date", [date(2026, 10, 16), date(2027, 1, 5)], ids=["october", "across_the_year"]
)
def test_every_seeded_payment_date_falls_within_90_days_of_the_fill_date(
    persona, run_date, monkeypatch
):
    # Line 6 asks about payments in the 90 days before filing (Review Focus 5): a seeded date
    # outside them would put a payment on the form that the question doesn't ask about, on any
    # run date, a January one whose payments fall in the year before included.
    monkeypatch.setattr("apps.districts.dated_tables._today", lambda: run_date)
    session = _seed(persona)

    rows = session.financial_affairs.get_answers()["l6_rows"]
    assert rows
    for row in rows:
        for cell in ("date_1", "date_2", "date_3"):
            paid_on = datetime.strptime(row[cell], "%m/%d/%Y").date()
            assert row[cell] == paid_on.strftime("%m/%d/%Y"), (row["name"], cell)
            assert 0 < (fill_date() - paid_on).days <= 90, (row["name"], cell)


def test_a_line_6_pick_fills_its_row_from_the_creditor_it_names():
    # CODE-16, PF-3: a row takes the id and address of the debt its creditor's name names,
    # whatever order the debts come in; an amount owed of $0 is a blank box on Amounts Owed, so
    # it is never copied as 0.00; and a name that names no debt is refused without repeating the
    # filer's creditor.
    debt = {"street_address": "1 Demo Way", "street_2": "", "city": "Chicago", "state": "IL"}
    debts = {
        "Demo Card Services": {**debt, "pk": 7, "zip_code": "60601", "amount_owed": Decimal("0")},
        "Demo Auto Credit": {**debt, "pk": 3, "zip_code": "60602", "amount_owed": Decimal("950")},
    }
    rows = [{"name": "Demo Auto Credit", "car": "yes"}, {"name": "Demo Card Services"}]
    answers = {"l6_answer": "yes", "l6_rows": rows}

    picked = affairs_picked(answers, debts)

    assert picked["l6_rows"] == [
        {
            "name": "Demo Auto Credit",
            "car": "yes",
            "debt_id": "3",
            "street": "1 Demo Way",
            "street_2": "",
            "city": "Chicago",
            "state": "IL",
            "zip": "60602",
            "owed": "950.00",
        },
        {
            "name": "Demo Card Services",
            "debt_id": "7",
            "street": "1 Demo Way",
            "street_2": "",
            "city": "Chicago",
            "state": "IL",
            "zip": "60601",
        },
    ]
    assert answers["l6_rows"] is rows and "debt_id" not in rows[0]  # the answers given stay
    with pytest.raises(LookupError) as refused:
        affairs_picked({"l6_rows": [{"name": "Demo Unlisted Lender"}]}, debts)
    assert "Demo Unlisted Lender" not in str(refused.value)


def test_two_debts_of_one_name_give_the_first_as_the_links_do(filer):
    # A line 6 row filled by name takes the first confirmed debt of that name, the one a seeded
    # codebtor's link names (claim_links), so the two never point at different debts
    _, session = filer
    first, _second = (
        DebtInfo.objects.create(
            session=session, creditor_name="Demo Card Services", amount_owed=Decimal(amount)
        )
        for amount in ("100.00", "200.00")
    )

    assert debts_by_name(session)["Demo Card Services"]["pk"] == first.pk
    assert claim_links(session, [("debt", "Demo Card Services")]) == [
        {"kind": "debt", "id": first.pk}
    ]


@pytest.mark.django_db
def test_a_january_fill_types_zero_for_this_year_and_it_ticks(monkeypatch):
    # R-33, B17: in January no month of this year has passed, so this year's box holds a typed
    # $0, which ticks its box and prints 0.00, never blank; the year label is the new year's.
    monkeypatch.setattr("apps.districts.dated_tables._today", lambda: date(2027, 1, 5))
    call_command("loaddata", "ilnd_2025_data", verbosity=0)
    call_command("seed_demo_data", persona="maria", stdout=StringIO())
    session = IntakeSession.objects.get(user__username="demo_maria")

    stored = session.financial_affairs.get_answers()
    assert stored["l4_current_wages"] == "0.00"
    assert stored["l4_year"] == 2027

    values = build_parts("form_107", session)["parts"][0]["values"]
    assert values["check4a Debtor 1"] == "/no"  # the box's on-state is "no"
    assert values["Income 4a Debtor 1"] == "0.00"


@pytest.mark.django_db
@pytest.mark.parametrize("persona", list(PERSONAS))
def test_every_seeded_persona_is_a_finished_intake_the_demo_can_sign_in_to(persona):
    # Demos and journeys sign in as the persona and expect a finished intake, dated today.
    session = _seed(persona)
    data = PERSONAS[persona]()
    user = session.user

    assert (session.status, session.current_step) == ("completed", 7)
    assert (user.email, user.first_name, user.last_name) == (
        data["email"],
        data["first_name"],
        data["last_name"],
    )
    assert user.check_password(DEMO_PASSWORD)
    assert session.petition_answers.answered_on == fill_date().isoformat()


@pytest.mark.django_db
def test_a_persona_that_fails_part_way_leaves_no_half_made_account(monkeypatch):
    # A rerun skips a username that exists, so a half-seeded persona would stay broken.
    built = []

    class FailingMeansTest:
        def __init__(self, session):
            self.session = session

        def calculate(self):
            built.append(IntakeSession.objects.filter(pk=self.session.pk).exists())
            raise RuntimeError("means test failed")

    monkeypatch.setattr(
        "apps.intake.management.commands.seed_demo_data.MeansTestCalculator", FailingMeansTest
    )
    call_command("loaddata", "ilnd_2025_data", verbosity=0)

    with pytest.raises(RuntimeError, match="means test failed"):
        call_command("seed_demo_data", persona="james", stdout=StringIO())

    assert built == [True]
    assert not User.objects.filter(username="demo_james").exists()
    assert not IntakeSession.objects.filter(user__username="demo_james").exists()
