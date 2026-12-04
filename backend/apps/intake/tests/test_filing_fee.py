"""Form 101 line 8 and 103B's own answers, kept on one encrypted record (3f spec §4, §6.5).

Business intent: how the filer will pay the filing fee is the filer's own answer. Nothing
starts answered, a save changes only what it sends, and a choice moved off the waiver keeps
the waiver answers for a return; Form 103A's schedule and Form 103B lines 17-19 are kept the same
way, stored only in shapes the forms can print. Every answer is filer data, so it is ciphertext
in the table.
The court's limit and the filer's own figure are shown beside the question as information
only: when either can't be worked out the page says why, and the answer still saves. Saving
never sends a completed intake back to be completed again, and another filer's session is
never found.
"""

import json
from datetime import date
from decimal import Decimal

import pytest
from django.conf import settings
from django.db import connection
from rest_framework.test import APIClient

from apps.districts.fee_schedule import NO_FILING_FEE
from apps.districts.models import District, FilingFeeSchedule, PovertyGuideline
from apps.forms.services.derivations import DERIVATIONS
from apps.forms.services.pdf_filler import PDFFormFiller, ValueTooLong
from apps.intake import serializers
from apps.intake.models import FilingFee, IncomeInfo, IntakeSession
from apps.intake.tests.builders import answer_household
from apps.users.models import User

ANSWER_FIELDS = (
    "payment_choice",
    "income_change_answer",
    "income_change_explanation",
    "installments_explanation",
    "others_covered_answer",
    "others_covered_who",
    "expense_change_answer",
    "expense_change_explanation",
    # Form 103A's schedule and Form 103B lines 17-19 (4h)
    "installments",
    "paid_anyone_answer",
    "paid_whom",
    "paid_other_name",
    "paid_amount",
    "promised_to_pay_answer",
    "promised_whom",
    "promised_other_name",
    "promised_amount",
    "someone_paid_answer",
    "someone_paid_whom",
    "someone_paid_other_name",
    "someone_paid_by",
    "someone_paid_by_other_name",
    "someone_paid_amount",
)
# Form 103B lines 17-19's 14 columns, as the fee page holds them
PAYMENT_LINE_FIELDS = ANSWER_FIELDS[ANSWER_FIELDS.index("paid_anyone_answer") :]
FRONTEND = settings.BASE_DIR.parent / "frontend" / "src"
# Andrés's schedule (owner H5): with the petition, then a week apart, each a business day after
# the pinned fill date, Friday 2026-10-16, and adding up to the $338.00 fee.
ANDRES_SCHEDULE = [
    {"amount": "84.50", "on": "with_petition"},
    {"amount": "84.50", "on": "10/23/2026"},
    {"amount": "84.50", "on": "10/30/2026"},
    {"amount": "84.50", "on": "11/06/2026"},
]
# Line 17 answered Yes: the filer paid an attorney $150.00.
LINE_17_PAID = {"paid_anyone_answer": "yes", "paid_whom": ["attorney"], "paid_amount": "150.00"}
# Maria's line 5, approved by the owner (spec §10); the text limits are measured with it.
LINE_5_DRAFT = (
    "I support two children on what I earn. After rent, food, the car and the children's "
    "costs, there is not enough left each month to pay the fee, even in parts."
)
ROOMMATE = {
    "relationship": "roommate",
    "age": 29,
    "lives_with_you": True,
    "claimed_or_supported": False,
}
# Every answer given, for the ciphertext check: (value, a piece that must not show in the table).
ANSWERS = {
    "payment_choice": ("installments", "installments"),
    "income_change_answer": ("yes", None),
    "income_change_explanation": ("My hours at the store drop in December.", "December"),
    "installments_explanation": (LINE_5_DRAFT, "children"),
    "others_covered_answer": ("yes", None),
    "others_covered_who": ("My mother, who stays with us each summer.", "mother"),
    "expense_change_answer": ("yes", None),
    "expense_change_explanation": ("My rent goes up $90 in March.", "March"),
    "installments": (ANDRES_SCHEDULE, "with_petition"),
    "paid_anyone_answer": ("yes", None),
    "paid_whom": (["attorney"], "attorney"),
    "paid_other_name": ("Demo Typing Service", "Typing"),
    "paid_amount": ("150.00", "150.00"),
    "promised_to_pay_answer": ("yes", None),
    "promised_whom": (["attorney"], "attorney"),
    "promised_other_name": ("Demo Helper", "Helper"),
    "promised_amount": ("75.00", "75.00"),
    "someone_paid_answer": ("yes", None),
    "someone_paid_whom": (["attorney"], "attorney"),
    "someone_paid_other_name": ("Demo Helper", "Helper"),
    "someone_paid_by": (["parent"], "parent"),
    "someone_paid_by_other_name": ("Demo Helper", "Helper"),
    "someone_paid_amount": ("75.00", "75.00"),
}


def _filer(username):
    user = User.objects.create_user(username=username, password="pw")
    client = APIClient()
    client.force_authenticate(user=user)
    return client, user


@pytest.fixture
def sarah(db):
    """A completed intake shaped like Sarah's (spec §10): not married, a roommate she doesn't
    support, $2,000.00 in wages less $250.00 taken out of pay, and no line 8 answer yet."""
    district = District.objects.create(
        code="ILND",
        name="Illinois Northern",
        state="IL",
        court_name="U.S. Bankruptcy Court ILND",
        filing_fee_chapter_7=Decimal("338.00"),
    )
    client, user = _filer("filer")
    session = IntakeSession.objects.create(
        user=user, district=district, status="completed", current_step=9
    )
    IncomeInfo.objects.create(
        session=session, marital_status="not_married", monthly_gross_wages=Decimal("2000.00")
    )
    answer_household(
        session, members=[ROOMMATE], payroll_tax=Decimal("250.00"), payment_choice=None
    )
    return client, session


def _url(session):
    return f"/api/intake/sessions/{session.pk}/filing-fee/"


def _put(client, session, body):
    return client.put(_url(session), body, format="json")


def _sample(length):
    """Maria's line 5, repeated and cut at length."""
    text = LINE_5_DRAFT + " "
    return (text * (length // len(text) + 1))[:length]


def test_nothing_is_answered_until_the_filer_answers(sarah):
    client, session = sarah
    body = client.get(_url(session)).json()
    assert set(body) == {
        *ANSWER_FIELDS,
        "information",
        "information_gap",
        "fee",
        "fill_date",
        "form_103a_filed",
    }
    assert {name: body[name] for name in ANSWER_FIELDS} == {
        "payment_choice": None,
        "income_change_answer": None,
        "income_change_explanation": "",
        "installments_explanation": "",
        "others_covered_answer": None,
        "others_covered_who": "",
        "expense_change_answer": None,
        "expense_change_explanation": "",
        "installments": None,
        "paid_anyone_answer": None,
        "paid_whom": None,
        "paid_other_name": "",
        "paid_amount": "",
        "promised_to_pay_answer": None,
        "promised_whom": None,
        "promised_other_name": "",
        "promised_amount": "",
        "someone_paid_answer": None,
        "someone_paid_whom": None,
        "someone_paid_other_name": "",
        "someone_paid_by": None,
        "someone_paid_by_other_name": "",
        "someone_paid_amount": "",
    }
    assert not FilingFee.objects.filter(session=session).exists()  # reading stores nothing


def test_the_reply_carries_every_answer_and_the_fee_and_the_fill_date(sarah):
    client, session = sarah
    sent = {name: value for name, (value, _) in ANSWERS.items()}
    reply = _put(client, session, sent).json()
    assert {name: reply[name] for name in ANSWER_FIELDS} == sent
    # The page checks the schedule against the server's fee and day, never the browser's clock,
    # and counts its own last day from fill_date (R2-17): the reply sends no second ceiling.
    assert "last_date" not in reply
    assert reply["fee"] == {
        "amount": "338.00",
        "source_url": "https://www.ilnb.uscourts.gov/fee-schedule",
        "effective_date": "2023-12-01",
    }
    assert reply["fill_date"] == "2026-10-16"
    assert client.get(_url(session)).json() == reply  # the PUT's reply is the GET body


def test_the_reply_says_whether_form_103a_is_filed(sarah):
    """Once 103A is filed nothing reads its schedule again, so the page must know (FR-1 (c))."""
    from apps.forms.models import GeneratedForm

    client, session = sarah

    def both():
        got = client.get(_url(session)).json()["form_103a_filed"]
        put = _put(client, session, {"payment_choice": "installments"}).json()["form_103a_filed"]
        assert got == put
        return got

    assert both() is False
    GeneratedForm.objects.create(session=session, form_type="form_103a", status="generated")
    assert both() is False
    other_client, other_user = _filer("other")
    other = IntakeSession.objects.create(user=other_user, district=session.district)
    GeneratedForm.objects.create(session=other, form_type="form_103a", status="filed")
    assert both() is False
    GeneratedForm.objects.create(session=session, form_type="form_101", status="filed")
    assert both() is False
    GeneratedForm.objects.filter(session=session, form_type="form_103a").update(status="filed")
    assert both() is True


def test_a_body_carrying_form_103a_filed_is_refused_as_an_unknown_answer(sarah):
    client, session = sarah
    reply = _put(client, session, {"form_103a_filed": True})
    assert reply.status_code == 400
    assert reply.json() == {"form_103a_filed": [serializers.NOT_A_FILING_FEE_ANSWER]}


def test_the_reply_shows_no_fee_rather_than_failing_when_no_fee_is_in_force(sarah):
    client, session = sarah
    FilingFeeSchedule.objects.all().delete()
    read = client.get(_url(session))
    assert read.status_code == 200
    assert read.json()["fee"] is None
    saved = _put(client, session, {"payment_choice": "installments"})
    assert saved.status_code == 200
    assert saved.json()["fee"] is None


def test_the_court_limit_and_the_filers_own_figure_are_shown_beside_the_question(sarah):
    client, session = sarah
    body = client.get(_url(session)).json()
    guideline = PovertyGuideline.objects.get(effective_date=date(2026, 1, 15))
    # Exactly these four keys: the two figures and where the limit comes from, never a verdict.
    assert body["information"] == {
        "family_size": 1,
        "limit_monthly": "1995.00",
        "guideline": {
            "year": 2026,
            "effective_date": "2026-01-15",
            "source_url": guideline.source_url,
        },
        "family_income_monthly": "1750.00",
    }
    assert body["information_gap"] is None


def test_the_figure_shown_is_the_family_and_total_form_103b_prints(sarah):
    client, session = sarah
    information = client.get(_url(session)).json()["information"]
    assert information["family_size"] == int(DERIVATIONS["fee_waiver_family_size"](session))
    assert Decimal(information["family_income_monthly"]) == Decimal(
        DERIVATIONS["fee_waiver_income_total"](session)
    )


def test_a_save_changes_only_the_answers_it_sends_and_a_withdrawn_waiver_keeps_its_answers(sarah):
    client, session = sarah
    first = _put(
        client,
        session,
        {
            "payment_choice": "waiver",
            "income_change_answer": "no",
            "installments_explanation": LINE_5_DRAFT,
        },
    )
    assert first.status_code == 200
    assert first.json()["payment_choice"] == "waiver"
    assert first.json()["information"]["limit_monthly"] == "1995.00"  # the reply is the GET body

    moved = _put(client, session, {"payment_choice": "pay_in_full"}).json()
    assert (moved["payment_choice"], moved["income_change_answer"]) == ("pay_in_full", "no")
    assert moved["installments_explanation"] == LINE_5_DRAFT

    back = _put(client, session, {"payment_choice": "waiver"}).json()
    assert (back["income_change_answer"], back["installments_explanation"]) == ("no", LINE_5_DRAFT)


def test_a_yes_or_no_answer_can_be_left_unanswered_again(sarah):
    client, session = sarah
    _put(client, session, {"others_covered_answer": "yes"})
    reply = _put(client, session, {"others_covered_answer": None})
    assert reply.status_code == 200
    assert FilingFee.objects.get(session=session).others_covered_answer is None


def test_a_schedule_is_stored_and_read_back_as_rows(sarah):
    client, session = sarah
    body = {"payment_choice": "installments", "installments": ANDRES_SCHEDULE}
    assert _put(client, session, body).status_code == 200
    assert client.get(_url(session)).json()["installments"] == ANDRES_SCHEDULE
    assert FilingFee.objects.get(session=session).get_json("installments") == ANDRES_SCHEDULE


def test_an_empty_schedule_is_stored_as_none(sarah):
    client, session = sarah
    assert _put(client, session, {"installments": []}).json()["installments"] is None
    assert FilingFee.objects.get(session=session).installments is None

    _put(client, session, {"installments": ANDRES_SCHEDULE})
    cleared = _put(client, session, {"installments": None})
    assert cleared.status_code == 200
    assert cleared.json()["installments"] is None
    assert FilingFee.objects.get(session=session).installments is None


def test_a_schedule_and_lines_17_to_19_are_kept_when_the_choice_moves(sarah):
    # As the waiver's answers are kept for a return (3f spec §4), so are these.
    client, session = sarah
    _put(client, session, {"payment_choice": "installments", "installments": ANDRES_SCHEDULE})
    moved = _put(client, session, {"payment_choice": "waiver"}).json()
    assert moved["installments"] == ANDRES_SCHEDULE

    _put(client, session, LINE_17_PAID)
    back = _put(client, session, {"payment_choice": "installments"}).json()
    assert {name: back[name] for name in LINE_17_PAID} == LINE_17_PAID
    assert back["installments"] == ANDRES_SCHEDULE


@pytest.mark.parametrize(
    "row",
    [
        {"amount": "84.50", "on": "10/23/2026", "due": "x"},  # a key the form doesn't print
        "84.50",  # a row that isn't an object
        {"amount": 84.5, "on": "10/23/2026"},  # cells are strings (R-11)
        {"amount": "84.50", "on": None},  # an unchosen "when" is left out, never null (R-11)
    ],
)
def test_a_payment_row_holds_only_an_amount_and_a_date(sarah, row):
    client, session = sarah
    # The odd row is the second, so a check of row 1 alone would let it through.
    reply = _put(client, session, {"installments": [ANDRES_SCHEDULE[0], row]})
    assert reply.status_code == 400
    assert reply.json() == {"installments": ["This is not one of the filing-fee answers."]}
    assert "x" not in reply.content.decode()  # nothing the filer sent is echoed
    assert not FilingFee.objects.filter(session=session).exists()


def test_a_browser_only_key_is_dropped_from_a_row(sarah):
    client, session = sarah
    sent = [{"_key": "new-1", **ANDRES_SCHEDULE[0]}, *ANDRES_SCHEDULE[1:]]
    reply = _put(client, session, {"installments": sent})
    assert reply.status_code == 200
    assert reply.json()["installments"] == ANDRES_SCHEDULE
    assert FilingFee.objects.get(session=session).get_json("installments") == ANDRES_SCHEDULE


def _with_row_2_on(day):
    """Andrés's schedule with payment 2 moved to `day`."""
    return [ANDRES_SCHEDULE[0], {"amount": "84.50", "on": day}, *ANDRES_SCHEDULE[2:]]


def test_the_save_refuses_a_broken_schedule_row_by_row(sarah):
    # The PUT is the page's backstop (H3): a reason keyed by the row it belongs to, so the page
    # shows it beside that row. 10/17/2026 is the Saturday after the fill date.
    client, session = sarah
    reply = _put(client, session, {"installments": _with_row_2_on("10/17/2026")})
    assert reply.status_code == 400
    assert reply.json() == {
        "installments": {"1": ["Form 103A asks for business days. 10/17/2026 is a Saturday."]}
    }
    assert not FilingFee.objects.filter(session=session).exists()


def test_a_padded_amount_is_checked_as_sent_never_trimmed(sarah):
    # R1-7: the page trims before it sends, so only an API client sends a padded amount, and the
    # PUT refuses it beside its row in the page's words rather than storing what it trimmed.
    client, session = sarah
    padded = [ANDRES_SCHEDULE[0], {"amount": " 84.50 ", "on": "10/23/2026"}, *ANDRES_SCHEDULE[2:]]
    reply = _put(client, session, {"installments": padded})
    assert reply.status_code == 400
    assert reply.json() == {
        "installments": {
            "1": [
                "Check the amount for payment 2. Use only numbers, with a period before the cents."
            ]
        }
    }
    assert not FilingFee.objects.filter(session=session).exists()


def test_five_payments_are_refused_whole(sarah):
    # Only an API client sends a fifth row: the page stops at four, as Form 103A does.
    client, session = sarah
    days = ("with_petition", "10/23/2026", "10/30/2026", "11/06/2026", "11/13/2026")
    reply = _put(client, session, {"installments": [{"amount": "67.60", "on": d} for d in days]})
    assert reply.status_code == 400
    assert reply.json() == {"installments": ["Form 103A takes up to four payments."]}
    assert not FilingFee.objects.filter(session=session).exists()


def test_a_total_short_of_the_fee_names_both_figures(sarah):
    client, session = sarah
    reply = _put(client, session, {"installments": ANDRES_SCHEDULE[:3]})
    assert reply.status_code == 400
    assert reply.json() == {
        "installments": [
            "Your payments add up to $253.50. Form 103A asks for a total equal to the entire fee, "
            "$338.00."
        ]
    }
    assert not FilingFee.objects.filter(session=session).exists()


def test_a_schedule_is_refused_while_no_fee_is_in_force_but_an_empty_one_saves(sarah):
    # R1-10: with no fee to add up to, a schedule can't be checked, and the filer reads why
    # instead of a server error; clearing the schedule needs no fee.
    client, session = sarah
    FilingFeeSchedule.objects.all().delete()
    reply = _put(client, session, {"installments": ANDRES_SCHEDULE})
    assert reply.status_code == 400
    assert reply.json() == {"installments": [NO_FILING_FEE]}
    assert not FilingFee.objects.filter(session=session).exists()
    cleared = _put(client, session, {"installments": None})
    assert cleared.status_code == 200
    assert cleared.json()["installments"] is None


def test_payment_1_alone_may_be_paid_with_the_petition(sarah):
    client, session = sarah
    twice = [{"amount": "169.00", "on": "with_petition"}] * 2
    reply = _put(client, session, {"installments": twice})
    assert reply.status_code == 400
    assert reply.json() == {
        "installments": {
            "1": ["Form 103A offers With the filing of the petition for payment 1 only."]
        }
    }
    assert not FilingFee.objects.filter(session=session).exists()


def test_a_schedule_sent_with_another_choice_is_checked_and_kept(sarah):
    # The check reads no choice (R-10): a schedule kept for a return to installments is held to
    # the form's limits whenever it is sent.
    client, session = sarah
    body = {"payment_choice": "pay_in_full", "installments": ANDRES_SCHEDULE}
    assert _put(client, session, body).status_code == 200
    assert FilingFee.objects.get(session=session).get_json("installments") == ANDRES_SCHEDULE

    broken = {"payment_choice": "pay_in_full", "installments": _with_row_2_on("10/17/2026")}
    assert _put(client, session, broken).status_code == 400
    assert FilingFee.objects.get(session=session).get_json("installments") == ANDRES_SCHEDULE


@pytest.mark.parametrize(
    "rows,refusal",
    [
        # R-11: no "when" chosen for payment 1, against "On or before this date" with no date.
        (
            [{"amount": "338.00"}],
            "For payment 1, choose With the filing of the petition or On or before this date.",
        ),
        ([{"amount": "338.00", "on": ""}], "Type the date for payment 1."),
        # The server never drops a row: the page drops a blank one before it sends.
        ([{"amount": "", "on": ""}], "Type an amount for payment 1."),
    ],
    ids=["no_when", "no_date", "blank_row"],
)
def test_payment_1s_when_and_a_blank_row_are_checked_as_sent(sarah, rows, refusal):
    client, session = sarah
    reply = _put(client, session, {"installments": rows})
    assert reply.status_code == 400
    assert reply.json() == {"installments": {"0": [refusal]}}
    assert not FilingFee.objects.filter(session=session).exists()


def test_ticks_are_stored_once_in_the_forms_order(sarah):
    client, session = sarah
    reply = _put(client, session, {"paid_whom": ["someone_else", "attorney", "attorney"]})
    assert reply.status_code == 200
    assert reply.json()["paid_whom"] == ["attorney", "someone_else"]
    assert FilingFee.objects.get(session=session).get_json("paid_whom") == [
        "attorney",
        "someone_else",
    ]


def test_an_unknown_tick_is_refused(sarah):
    client, session = sarah
    reply = _put(client, session, {"someone_paid_by": ["accountant"]})
    assert reply.status_code == 400
    assert set(reply.json()) == {"someone_paid_by"}
    assert not FilingFee.objects.filter(session=session).exists()


@pytest.mark.parametrize(
    "amount",
    [
        "12.345",  # three places
        "١٢",  # Arabic-Indic digits, which the form can't print as a figure
        " 12.50",  # checked as sent (R1-7): the page trims, an API client may not
        "0" * 14 + "84.50",  # plain, but 19 characters: wider than the 16 the column holds
    ],
)
def test_a_payment_line_amount_the_form_cant_print_is_refused_in_the_pages_words(sarah, amount):
    client, session = sarah
    reply = _put(client, session, {"paid_anyone_answer": "yes", "paid_amount": amount})
    assert reply.status_code == 400
    assert reply.json() == {"paid_amount": [serializers.FEE_AMOUNT_SHAPE]}
    assert not FilingFee.objects.filter(session=session).exists()


def test_a_typed_zero_saves(sarah):
    # A typed $0 is an answer: Form 103B prints it as 0.00 (H9).
    client, session = sarah
    reply = _put(client, session, {"paid_anyone_answer": "yes", "paid_amount": "0"})
    assert reply.status_code == 200
    assert reply.json()["paid_amount"] == "0"
    assert FilingFee.objects.get(session=session).paid_amount == "0"


def _payment_line_cases() -> dict:
    """The page's lines 17-19 case file, read by path. Only compose's backend mount, which has no
    frontend, skips it; anywhere else a missing file fails, never an empty list (Ruling 4h-3)."""
    if not FRONTEND.is_dir():
        pytest.skip("the frontend's source isn't here (compose's backend mounts backend/ only)")
    case_file = FRONTEND / "pages" / "filingFee" / "paymentLinesCases.json"
    assert case_file.is_file(), case_file
    return json.loads(case_file.read_text())


def test_every_body_the_page_sends_for_lines_17_to_19_is_stored_as_it_reads_back(sarah):
    # No journey answers Yes on lines 17-19 (H11), so the page's literals meet the server's here:
    # each body the page builds (paymentLines.test.ts runs the same file) saves and reads back as
    # the case says (Ruling 4h-14).
    client, session = sarah
    cases = _payment_line_cases()["cases"]
    assert cases
    for case in cases:
        fresh = IntakeSession.objects.create(
            user=session.user, district=session.district, status="completed", current_step=9
        )
        reply = _put(client, fresh, {"payment_choice": "waiver", **case["body"]})
        assert reply.status_code == 200, case["name"]
        read = client.get(_url(fresh)).json()
        assert {name: read[name] for name in PAYMENT_LINE_FIELDS} == case["stored"], case["name"]


def test_every_amount_in_the_shared_file_is_refused_or_saved_as_the_page_expects(sarah):
    # The page trims a "How much" before it sends it and the server checks it as sent, so the page
    # never holds back what the server takes, and never sends what the server refuses.
    client, session = sarah
    amounts = _payment_line_cases()["amounts"]
    assert amounts
    for amount in amounts:
        reply = _put(client, session, {"paid_anyone_answer": "yes", "paid_amount": amount["value"]})
        if amount["server_error"]:
            assert reply.status_code == 400, amount["value"]
            assert reply.json() == {"paid_amount": [serializers.FEE_AMOUNT_SHAPE]}, amount["value"]
        else:
            assert reply.status_code == 200, amount["value"]
        if not amount["page_error"]:
            sent = {"paid_anyone_answer": "yes", "paid_amount": amount["value"].strip()}
            assert _put(client, session, sent).status_code == 200, amount["value"]


@pytest.mark.parametrize(
    "field,value",
    [
        ("payment_choice", "monthly"),
        ("payment_choice", None),  # a filer changes the answer; nothing takes it back
        ("payment_choice", ""),
        ("income_change_answer", "maybe"),
        ("others_covered_answer", True),
        ("expense_change_answer", ""),
        ("others_covered_who", None),
    ],
)
def test_an_answer_no_question_on_the_page_can_have_is_refused_and_nothing_is_stored(
    sarah, field, value
):
    client, session = sarah
    reply = _put(client, session, {field: value})
    assert reply.status_code == 400
    assert field in reply.json()
    assert not FilingFee.objects.filter(session=session).exists()


@pytest.mark.parametrize(
    "key,value",
    [("monthly_take_home_pay", "1750.00"), ("information", None), ("session", 1)],
)
def test_a_key_that_is_not_a_filing_fee_answer_is_refused_by_name_and_nothing_is_stored(
    sarah, key, value
):
    client, session = sarah
    reply = _put(client, session, {"payment_choice": "waiver", key: value})
    assert reply.status_code == 400
    assert set(reply.json()) == {key}
    assert not FilingFee.objects.filter(session=session).exists()


@pytest.mark.parametrize("field", sorted(FilingFee.TEXT_LIMITS))
def test_a_text_is_kept_up_to_its_limit_and_refused_past_it(sarah, field):
    client, session = sarah
    limit = FilingFee.TEXT_LIMITS[field]
    assert _put(client, session, {field: _sample(limit)}).status_code == 200
    assert getattr(FilingFee.objects.get(session=session), field) == _sample(limit).strip()
    assert _put(client, session, {field: _sample(limit + 1)}).status_code == 400


@pytest.mark.parametrize(
    "field,box,limit",
    [
        ("income_change_explanation", "4 type", 520),
        ("installments_explanation", "5 Type", 520),
        ("others_covered_who", "undefined_8", 420),
        ("expense_change_explanation", "undefined_10", 420),
    ],
)
def test_the_longest_text_the_page_takes_fits_its_box_on_form_103b(field, box, limit):
    assert FilingFee.TEXT_LIMITS[field] == limit
    PDFFormFiller().check("form_103b", {box: _sample(limit)})  # fits, at some size down to 6 pt
    with pytest.raises(ValueTooLong):
        # The next ten characters don't: the limit is the box's, rounded down to ten.
        PDFFormFiller().check("form_103b", {box: _sample(limit + 10)})


@pytest.mark.parametrize(
    "field,box,cap",
    [
        ("paid_other_name", "undefined_32", 40),
        ("promised_other_name", "undefined_34", 40),
        ("someone_paid_other_name", "paralegal or typing service", 20),
        ("someone_paid_by_other_name", "undefined_36", 20),
    ],
)
def test_each_someone_else_cap_is_its_boxs_width_in_digits_on_form_103b(field, box, cap):
    # 3f's method: the most digit-wide letters the box takes at 6 pt, rounded down to ten.
    assert FilingFee.TEXT_LIMITS[field] == cap
    PDFFormFiller().check("form_103b", {box: "0" * cap})
    with pytest.raises(ValueTooLong):
        PDFFormFiller().check("form_103b", {box: "0" * (cap + 10)})


@pytest.mark.parametrize(
    "field,box",
    [
        ("paid_other_name", "undefined_32"),
        ("promised_other_name", "undefined_34"),
        ("someone_paid_other_name", "paralegal or typing service"),
        ("someone_paid_by_other_name", "undefined_36"),
    ],
)
def test_an_ordinary_name_at_the_cap_fits_its_box_on_form_103b(field, box):
    # A cap counts digit-wide letters (R-18); an ordinary name of mixed-case words, with an
    # apostrophe, a hyphen, an ampersand and an accented letter, cut to the cap, still fits.
    name = "José O'Brien-Smith & Sons Paralegal Services"[: FilingFee.TEXT_LIMITS[field]]
    PDFFormFiller().check("form_103b", {box: name})


@pytest.mark.parametrize("box", ["undefined_31", "undefined_33", "undefined_35"])
def test_the_largest_amount_the_server_takes_fits_its_box_on_form_103b(box):
    # The amount check takes anything under $10,000,000,000 with two places: 13 characters.
    PDFFormFiller().check("form_103b", {box: "9999999999.99"})


@pytest.mark.parametrize(
    "body",
    [{"payment_choice": "pay_in_full"}, {"installments": ANDRES_SCHEDULE}, LINE_17_PAID],
    ids=["line_8", "schedule", "line_17"],
)
def test_a_filing_fee_save_never_sends_a_completed_intake_back(sarah, body):
    client, session = sarah
    assert _put(client, session, body).status_code == 200
    session.refresh_from_db()
    assert session.status == "completed"


def test_an_intake_reopened_with_an_income_gap_shows_no_figures_and_still_saves_the_answer(sarah):
    client, session = sarah
    reopened = client.patch(
        f"/api/intake/sessions/{session.pk}/",
        {"income_info": {"income_now_different": None}},
        format="json",
    )
    assert reopened.status_code == 200
    session.refresh_from_db()
    assert session.status == "in_progress"

    body = client.get(_url(session)).json()
    assert (body["information"], body["information_gap"]) == (None, "income")

    saved = _put(client, session, {"payment_choice": "waiver"})
    assert saved.status_code == 200
    assert (saved.json()["payment_choice"], saved.json()["information_gap"]) == ("waiver", "income")
    assert FilingFee.objects.get(session=session).payment_choice == "waiver"


def test_with_no_poverty_table_in_force_the_page_says_so_logs_and_still_saves_the_answer(
    sarah, monkeypatch, caplog
):
    client, session = sarah
    # The day before the 2026 guideline was published: none of DigniFi's rows is in force.
    monkeypatch.setattr("apps.districts.dated_tables._today", lambda: date(2026, 1, 14))
    body = client.get(_url(session)).json()
    assert (body["information"], body["information_gap"]) == (None, "no_table")
    assert [r.getMessage() for r in caplog.records if r.name == "apps.districts.dated_tables"] == [
        "No HHS poverty guidelines table in force on 2026-01-14 for district -"
    ]

    assert _put(client, session, {"payment_choice": "installments"}).status_code == 200
    assert FilingFee.objects.get(session=session).payment_choice == "installments"


def test_another_filers_session_is_not_found(sarah):
    _, session = sarah
    stranger, _ = _filer("stranger")
    assert stranger.get(_url(session)).status_code == 404
    assert _put(stranger, session, {"payment_choice": "waiver"}).status_code == 404
    assert not FilingFee.objects.filter(session=session).exists()


def test_every_filing_fee_answer_is_ciphertext_in_the_table(sarah):
    client, session = sarah
    body = {name: value for name, (value, _) in ANSWERS.items()}
    assert _put(client, session, body).status_code == 200
    for field in ANSWER_FIELDS:
        with connection.cursor() as cursor:
            cursor.execute(f"SELECT {field} FROM filing_fees WHERE session_id = %s", [session.pk])
            raw = cursor.fetchone()[0]
        plain = ANSWERS[field][1]
        # a Fernet token
        assert raw.startswith("gAAAAA") and (plain is None or plain not in raw), field


def test_the_shared_test_household_pays_in_full_so_forms_tests_meet_no_new_refusal(sarah):
    _, session = sarah
    answer_household(session, members=[ROOMMATE], payroll_tax=Decimal("250.00"))
    assert FilingFee.objects.get(session=session).payment_choice == "pay_in_full"
    answer_household(session, payment_choice=None)  # leaves the stored answer alone
    assert FilingFee.objects.get(session=session).payment_choice == "pay_in_full"
