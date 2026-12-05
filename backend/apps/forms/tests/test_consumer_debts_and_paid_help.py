"""
The filer's answers about consumer debts and paid help print on every form that asks
(step 2 spec §3 Q7 and Q12, §6.3).

Business intent: whether the debts are primarily consumer debts (Form 101 line 16a,
106Sum line 7, 107 line 6) and whether the filer paid someone who is not a lawyer to
help with the forms (101 Part 7, 106Dec, 107 Part 12, with that person's name) are the
filer's own sworn answers. DigniFi never answers them. Each form prints exactly what
the filer said, and a question the filer hasn't answered stays blank. Form 103B lines
17-19 ask three different payment questions, and each prints its own answer: they are asked on
the filing-fee page (4h), so their tests plant the answers on the filing-fee record, on a waiver
with lines 4, 5, 7 and 9 answered.

The consumer debts answer is Form 101 line 16, asked once on the Amounts Owed step and stored
in `PetitionAnswers`, which every form that asks reads (4d). The paid-help answer and the
helper's name are asked once on Review (4i-i) and stored in `PetitionAnswers` too, so Form 101,
106Dec and Form 107 all read that one record.
"""

from datetime import date
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.urls import reverse

from apps.districts.models import District
from apps.forms.schema import load_schema
from apps.forms.services.derivations import ANSWER_BOX_RULES
from apps.forms.services.fill_resolver import resolve
from apps.forms.services.pdf_filler import PDFFormFiller
from apps.forms.tests.pdf_readback import read_drawn
from apps.intake.models import (
    DebtorInfo,
    FilingFee,
    FormAnswer,
    IncomeInfo,
    IntakeSession,
    PetitionAnswers,
)
from apps.intake.tests.builders import answer_household, answer_petition

User = get_user_model()

# Form → the boxes that print line 16's answer: (the box that says "primarily consumer debts",
# the boxes that say otherwise), each box → the one state it ticks, from the index. Form 101
# (12/26) asks 16a and 16b as single boxes; 106Sum line 7 and Form 107 line 6 draw one name
# twice, each widget its own box, keyed "<name>@<page>:<tag>" as the engine fills it (4d-R7).
CONSUMER_DEBTS = {
    "form_101": (
        {"Yes Go to line 17": "/On"},
        {"No Go to line 16b": "/On", "Yes Go to line 17_2": "/On", "No Go to line 16c": "/On"},
    ),
    "form_106sum": ({"check7@2:T5": "/consumer"}, {"check7@2:T6": "/not consumer"}),
    "form_107": ({"check6@3:T6": "/yes"}, {"check6@3:T3": "/no"}),
}
# Line 16 answer → the boxes it ticks on each form (an unanswered line 16 ticks none).
LINE_16_TICKS = {
    "consumer": {
        "form_101": {"Yes Go to line 17"},
        "form_106sum": {"check7@2:T5"},
        "form_107": {"check6@3:T6"},
    },
    "business": {
        "form_101": {"No Go to line 16b", "Yes Go to line 17_2"},
        "form_106sum": {"check7@2:T6"},
        "form_107": {"check6@3:T3"},
    },
    "neither": {
        "form_101": {"No Go to line 16b", "No Go to line 16c"},
        "form_106sum": {"check7@2:T6"},
        "form_107": {"check6@3:T3"},
    },
    None: {"form_101": set(), "form_106sum": set(), "form_107": set()},
}
PAID_HELP = {
    "form_101": (("Yes Name of Person", "No_10"), "/On"),
    "form_106dec": ("check1", "/yes", "/no"),
    "form_107": ("check30", "/yes", "/no"),
}
HELPER_NAME = {
    "form_101": "undefined_22",
    "form_106dec": "Name of person payed to help file",
    "form_107": "Name of person agreed to pay",
}
# Form 103B line → (its answer on the filing-fee record, its box).
PAYMENT_LINES = {
    "17": ("paid_anyone_answer", "check_17"),
    "18": ("promised_to_pay_answer", "check_18"),
    "19": ("someone_paid_answer", "check_19"),
}
# Each line's details under its Yes: whom (a tick list) and how much.
PAYMENT_DETAILS = {
    "17": {"paid_whom": ["attorney"], "paid_amount": "150.00"},
    "18": {"promised_whom": ["preparer"], "promised_amount": "100.00"},
    "19": {
        "someone_paid_whom": ["attorney"],
        "someone_paid_by": ["parent"],
        "someone_paid_amount": "75.00",
    },
}
# 103B lines 4, 5, 7 and 9 answered on the waiver, as the filing-fee page saves them.
WAIVER = {
    "payment_choice": "waiver",
    "income_change_answer": "no",
    "installments_explanation": "I have no savings.",
    "others_covered_answer": "no",
    "expense_change_answer": "no",
}


@pytest.fixture
def session(db):
    user = User.objects.create_user(username="filer_answers", password="pass")
    district = District.objects.create(
        code="ilnd",
        name="Northern District of Illinois",
        state="IL",
        court_name="U.S. Bankruptcy Court",
        filing_fee_chapter_7=Decimal("338.00"),
    )
    session = IntakeSession.objects.create(user=user, district=district)
    DebtorInfo.objects.create(
        session=session,
        first_name="Jane",
        middle_name="",
        last_name="Doe",
        ssn="900-12-3456",  # IRS-reserved range: synthetic
        date_of_birth=date(1990, 1, 15),
        phone="312-555-0100",
        email="jane@example.com",
        street_address="123 Main St",
        city="Chicago",
        state="IL",
        zip_code="60601",
    )
    # 106Sum line 8 prints CMI, which needs income entered by source.
    IncomeInfo.objects.create(session=session, monthly_gross_wages=Decimal("1200.00"))
    # Line 16 left unanswered (4d's builder default answers consumer): each test plants its own.
    answer_household(session, debt_nature=None)
    return session


def _answer(session, key, value, form_type="form_101"):
    FormAnswer.objects.create(session=session, form_type=form_type, field_key=key, value=value)


def _fee_page_says(session, **answers):
    """Form 103B's answers on the session's filing-fee record (the builder made it): the waiver
    with lines 4, 5, 7 and 9 answered, then the given lines 17-19 columns, a tick list as JSON."""
    fee = session.filing_fee
    for name, value in {**WAIVER, **answers}.items():
        if name in FilingFee.JSON_FIELDS:
            fee.set_json(name, value)
        else:
            setattr(fee, name, value)
    fee.save()


def _says(session, form_type, key, value):
    """
    The filer's line 16 answer (`debt_nature`) in the petition's record for every form, a None
    leaving it unanswered. Paid help goes through `answer_petition` in each test.
    """
    record, _ = PetitionAnswers.objects.get_or_create(session=session)
    record.merge({key: value})
    record.save()
    session.refresh_from_db()  # drops the record the session cached before this save


def _boxes(entry):
    """(yes box, yes state, no box, no state) of a table entry."""
    if isinstance(entry[0], tuple):
        (yes_box, no_box), state = entry
        return yes_box, state, no_box, state
    box, yes, no = entry
    return box, yes, box, no


def _shows(filled, form_type, entry, answer):
    """What the form prints in the box of its Yes and the box of its No, for one answer."""
    yes_box, yes, no_box, no = _boxes(entry)
    if yes_box == no_box:
        return filled.get(yes_box), {yes if answer == "yes" else no}
    own, other = (yes_box, no_box) if answer == "yes" else (no_box, yes_box)
    # Only the box of the filer's own answer is ticked; the other prints nothing.
    assert filled.get(other) == set(), (form_type, other)
    return filled.get(own), {yes if answer == "yes" else no}


def _filled(session, form_type):
    """
    Box → what the drawn form prints in it: the ticked states, or the text. A widget the schema
    binds by its tag is its own box, "<name>@<page>:<tag>".
    """
    schema = load_schema(form_type)
    values = resolve(schema, session)
    tagged = {(f.pdf_field, f.page, f.tag) for f in schema.fields if f.tag}
    shows = {}
    for widget in read_drawn(form_type, PDFFormFiller().fill(form_type, values)):
        box = widget.full_name
        if (widget.full_name, widget.page, widget.tag) in tagged:
            box = f"{widget.full_name}@{widget.page}:{widget.tag}"
        seen = shows.setdefault(box, set())
        if widget.state:
            if widget.state != "/Off":
                seen.add(widget.state)
        elif widget.value:
            seen.add(widget.value)
    return shows


@pytest.mark.slow
@pytest.mark.parametrize("answer", LINE_16_TICKS)
@pytest.mark.parametrize("form_type", CONSUMER_DEBTS)
def test_the_consumer_debts_answer_ticks_the_same_answer_on_every_form(session, form_type, answer):
    # One answer, stored once (4d), prints the same on every form that asks: each box that
    # names the filer's own answer is ticked, and every other box stays blank.
    _says(session, form_type, "debt_nature", answer)
    if answer is None:
        assert "debt_nature" not in session.petition_answers.get_answers()
    consumer, other = CONSUMER_DEBTS[form_type]
    boxes = {**consumer, **other}
    filled = _filled(session, form_type)
    ticked = LINE_16_TICKS[answer][form_type]
    assert {box: filled.get(box) for box in boxes} == {
        box: {state} if box in ticked else set() for box, state in boxes.items()
    }


def _field(form_type, box):
    """The schema field that fills a box: a bare name, or "<name>@<page>:<tag>"."""
    name, _, at = box.partition("@")
    page, _, tag = at.partition(":")
    found = [
        f
        for f in load_schema(form_type).fields
        if f.pdf_field == name and (not at or (str(f.page), f.tag) == (page, tag))
    ]
    assert len(found) == 1, f"{box!r} is bound {len(found)} times on {form_type}"
    return found[0]


@pytest.mark.parametrize("form_type", CONSUMER_DEBTS)
def test_only_the_filers_own_answer_can_tick_consumer_debts(form_type):
    # The answer decides whether the means test applies, and DigniFi never gives it for the
    # filer: the "primarily consumer debts" box is held for legal review, and prints only
    # through a rule that ticks exactly the filer's own stored "consumer" (ANSWER_BOX_RULES).
    # The boxes that say otherwise make no such claim.
    consumer, other = CONSUMER_DEBTS[form_type]
    for box in consumer:
        field = _field(form_type, box)
        assert (field.source, field.legal_review) == ("derived", True), box
        assert field.rule in ANSWER_BOX_RULES, box
    for box in other:
        field = _field(form_type, box)
        assert (field.source, field.legal_review) == ("derived", False), box
        assert field.rule not in ANSWER_BOX_RULES, box


@pytest.mark.slow
@pytest.mark.parametrize("form_type", PAID_HELP)
def test_a_filer_who_paid_a_non_lawyer_says_so_and_names_them_on_every_form_that_asks(
    session, form_type
):
    answer_petition(session, paid_preparer="yes", preparer_name="Pat Helper")
    filled = _filled(session, form_type)
    shown, expected = _shows(filled, form_type, PAID_HELP[form_type], "yes")
    assert shown == expected
    assert filled.get(HELPER_NAME[form_type]) == {"Pat Helper"}


@pytest.mark.slow
@pytest.mark.parametrize("form_type", PAID_HELP)
def test_a_filer_who_paid_no_one_says_no_and_names_no_one(session, form_type):
    answer_petition(session, paid_preparer="no")
    filled = _filled(session, form_type)
    shown, expected = _shows(filled, form_type, PAID_HELP[form_type], "no")
    assert shown == expected
    assert filled.get(HELPER_NAME[form_type]) == set()


@pytest.mark.slow
def test_a_name_kept_under_no_prints_on_none_of_the_three_forms(session):
    # The name is the filer's, kept under a No (Review's Delete is theirs to press), and prints
    # only beside a Yes.
    answer_petition(session, paid_preparer="no", preparer_name="Demo Typing Service")
    filled = {form_type: _filled(session, form_type) for form_type in PAID_HELP}
    assert filled["form_101"].get("No_10") == {"/On"}
    assert filled["form_101"].get("Yes Name of Person") == set()
    assert filled["form_101"].get("undefined_22") == set()
    for form_type, box in (("form_106dec", "check1"), ("form_107", "check30")):
        assert filled[form_type].get(box) == {"/no"}, form_type
        assert filled[form_type].get(HELPER_NAME[form_type]) == set(), form_type


def test_no_form_prints_an_answer_from_the_old_ask_pages():
    # Every answer a form prints is asked once, on a wizard step or Review (4i-i): no schema
    # still binds the old `answer:` ask pages.
    from apps.forms.registry import FORM_REGISTRY

    found = []
    for form_type in FORM_REGISTRY:
        schema = load_schema(form_type)
        bindings = [f.binding for f in schema.fields]
        for group in schema.groups.values():
            if group.sheet is not None:
                for column in group.sheet.columns:
                    bindings.append(column.binding)
                    bindings.extend(getattr(column, "covers", None) or [])
        found += [(form_type, b) for b in bindings if b and str(b).startswith("answer:")]
    assert found == []


@pytest.mark.parametrize("form_type", ["form_106dec", "form_107"])
def test_106dec_and_107_measure_only_the_paid_help_pair(form_type):
    from apps.forms.services.petition_fit import _KEY_OF_RULE, _measured

    keys = set()
    for field in load_schema(form_type).fields:
        measured = _measured(field)
        if measured is not None:
            keys.add(measured[0])
    assert keys == {"paid_preparer", "preparer_name"}
    assert not set(_KEY_OF_RULE) & {f.rule for f in load_schema(form_type).fields}


PAID_HELP_ROWS = {
    ("form_106dec", "check1"): "asked:petition.paid_preparer",
    ("form_106dec", "Name of person payed to help file"): "asked:petition.preparer_name",
    ("form_107", "check30"): "asked:petition.paid_preparer",
    ("form_107", "Name of person agreed to pay"): "asked:petition.preparer_name",
}


@pytest.mark.parametrize("schema_pdf_field", sorted(PAID_HELP_ROWS))
def test_the_four_paid_help_rows_read_petition_answers(schema_pdf_field):
    import json

    from django.conf import settings

    path = settings.BASE_DIR.parent / "data/forms/field_index/audit/step2_verification.json"
    rows = [
        r for r in json.loads(path.read_text()) if (r["schema"], r["pdf_field"]) == schema_pdf_field
    ]
    assert len(rows) == 1, schema_pdf_field
    assert rows[0]["producer"] == PAID_HELP_ROWS[schema_pdf_field]
    assert "PetitionAnswers" in rows[0]["evidence"]


@pytest.mark.parametrize(
    "form_type,box,helper",
    [
        ("form_106dec", "check1", "Name of person payed to help file"),
        ("form_107", "check30", "Name of person agreed to pay"),
    ],
)
def test_a_filed_106dec_or_107_keeps_its_stored_paid_help_boxes(
    db, form_type, box, helper, django_user_model
):
    # A filed form draws what it was filed with, whatever Review says now (R8): the record says
    # No, the stored part says Yes and a name, and the download prints the stored ones.
    import json

    from rest_framework.test import APIClient

    from apps.forms.models import GeneratedForm
    from apps.intake.tests.builders import finish_intake

    user = django_user_model.objects.create_user(username="filed_help", password="pass")
    # The real ILND data: a completed intake's forms work the means test out against its median.
    call_command("loaddata", "ilnd_2025_data", verbosity=0)
    district = District.objects.get(code="ilnd")
    session = IntakeSession.objects.create(user=user, district=district, status="completed")
    DebtorInfo.objects.create(
        session=session,
        first_name="Jane",
        last_name="Doe",
        middle_name="",
        ssn="900-12-3456",  # IRS-reserved range: synthetic
        date_of_birth=date(1990, 1, 15),
        phone="312-555-0100",
        email="jane@example.com",
        street_address="123 Main St",
        city="Chicago",
        state="IL",
        zip_code="60601",
    )
    IncomeInfo.objects.create(session=session, monthly_gross_wages=Decimal("1200.00"))
    answer_household(session)
    finish_intake(session)
    answer_petition(session, paid_preparer="no")
    values = {box: "/yes", helper: "Demo Typing Service"}
    row = GeneratedForm.objects.create(
        session=session,
        form_type=form_type,
        status="filed",
        generated_by=user,
        template_version=load_schema(form_type).template_version,
        field_values=json.dumps({"version": 2, "parts": [{"kind": "form", "values": values}]}),
    )
    client = APIClient()
    client.force_authenticate(user=user)
    resp = client.get(reverse("generated-forms-download", kwargs={"pk": row.pk}))
    assert resp.status_code == 200, getattr(resp, "data", resp.content[:200])
    shown = {}
    for widget in read_drawn(form_type, resp.content):
        if widget.full_name in (box, helper):
            shown[widget.full_name] = widget.state if widget.state else widget.value
    assert shown == {box: "/yes", helper: "Demo Typing Service"}


@pytest.mark.slow
def test_form_107_names_the_helper_the_filer_named_once_for_every_form(session):
    # A separate Form 107 answer could name someone the petition doesn't. Under the Yes only
    # (petition_paid_preparer_yes) the name prints, so a name alone prints nothing.
    _answer(session, "Name_of_person_agreed_to_pay", "Someone Else", form_type="form_107")
    answer_petition(session, paid_preparer="yes", preparer_name="Pat Helper")
    assert _filled(session, "form_107").get("Name of person agreed to pay") == {"Pat Helper"}


@pytest.mark.parametrize("yes_line", PAYMENT_LINES)
def test_each_form_103b_payment_question_prints_its_own_answer(session, yes_line):
    # Lines 17-19 ask three different things, so a "yes" to one ticks Yes on that line only.
    answers = {key: "yes" if line == yes_line else "no" for line, (key, _) in PAYMENT_LINES.items()}
    _fee_page_says(session, **answers, **PAYMENT_DETAILS[yes_line])
    filled = _filled(session, "form_103b")
    assert {line: filled.get(box) for line, (_, box) in PAYMENT_LINES.items()} == {
        line: {"/yes" if line == yes_line else "/no"} for line in PAYMENT_LINES
    }


# Form 101 line 9 and Form 103B line 20 ask the same question: (the answer's box and its Yes
# state, then each case's district, when and case number boxes), from each form's index, all on
# page 3. Form 101's "District" is also the court on page 1, so a box is read on its page.
PRIOR_CASES = {
    "form_101": (
        ("bankruptcy within the", "/Yes"),
        (("District", "When", "Case number"), ("District_2", "When_2", "Case number_2")),
    ),
    "form_103b": (
        ("check_20", "/yes"),
        (("undefined_37", "When", "Case number_2"), ("District", "When_2", "Case number_3")),
    ),
}


@pytest.mark.slow
def test_the_prior_cases_print_the_same_on_form_101_and_103b(session):
    # One answer, stored once in the petition record, prints the same on both forms that ask.
    cases = [
        {"district": "Demo Northern Illinois", "filed_on": "03/02/2018", "case_number": "18-01"},
        {"district": "Demo Central Illinois", "filed_on": "11/20/2019", "case_number": "19-02"},
    ]
    record, _ = PetitionAnswers.objects.get_or_create(session=session)
    record.merge({"prior_bankruptcy_answer": "yes", "prior_cases": cases})
    record.save()
    session.refresh_from_db()
    for form_type, ((answer_box, yes), rows) in PRIOR_CASES.items():
        values = resolve(load_schema(form_type), session)
        on_page_3 = {}
        for widget in read_drawn(form_type, PDFFormFiller().fill(form_type, values)):
            if widget.page == 3 and widget.state not in (None, "", "/Off"):
                on_page_3.setdefault(widget.full_name, set()).add(widget.state)
            elif widget.page == 3 and not widget.state:
                on_page_3.setdefault(widget.full_name, set()).add(widget.value)
        assert on_page_3.get(answer_box) == {yes}, form_type
        printed = [tuple(on_page_3.get(box) for box in row) for row in rows]
        assert printed == [
            ({case["district"]}, {case["filed_on"]}, {case["case_number"]}) for case in cases
        ], form_type


@pytest.mark.slow
def test_a_question_the_filer_has_not_answered_prints_nothing(session):
    # A waiver filer with 103B lines 4, 5, 7 and 9 answered, and lines 17-19 not yet.
    _fee_page_says(session)
    boxes = {
        "form_101": [
            *CONSUMER_DEBTS["form_101"][0],
            *CONSUMER_DEBTS["form_101"][1],
            *PAID_HELP["form_101"][0],
            HELPER_NAME["form_101"],
        ],
        "form_103b": [box for _, box in PAYMENT_LINES.values()],
        "form_106dec": ["check1", HELPER_NAME["form_106dec"]],
        "form_106sum": [*CONSUMER_DEBTS["form_106sum"][0], *CONSUMER_DEBTS["form_106sum"][1]],
        "form_107": [
            *CONSUMER_DEBTS["form_107"][0],
            *CONSUMER_DEBTS["form_107"][1],
            "check30",
            HELPER_NAME["form_107"],
        ],
    }
    for form_type, names in boxes.items():
        filled = _filled(session, form_type)
        # A box name that is no box on the form reads None here, not blank.
        assert {box: filled.get(box) for box in names} == {box: set() for box in names}
