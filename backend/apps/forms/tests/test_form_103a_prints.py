"""
What Form 103A prints from the stored payment schedule (forms step 4h, R-13, R2-8).

Business intent: Form 103A is the filer's sworn proposal to pay the filing fee in installments.
Each box prints only what the filer gave and the form can print: an amount to the cent, a date
as MM/DD/YYYY in ASCII digits, payment 1's box only for the choice the filer made, and a total
of the amounts that print. A stored value the form can't print leaves its own box blank and no
other, and none raises, since a form can be resolved without its preconditions. Every session
here is synthetic, its schedule stored through answer_installments with no check.
"""

from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model

from apps.districts.models import District
from apps.forms.services.derivations import DERIVATIONS, RULE_FIXES
from apps.intake.models import FilingFee, IntakeSession
from apps.intake.tests.builders import answer_installments

User = get_user_model()

AMOUNTS = [f"installment_amount_{n}" for n in range(1, 5)]
DATES = [f"installment_date_{n}" for n in range(1, 5)]
RULES = [*AMOUNTS, *DATES, "installment_with_petition", "installment_on_date", "installment_total"]

# H5's schedules at the pinned fill date, Friday 2026-10-16, as Task 4's case file spells them.
ANDRES = [
    {"amount": "84.50", "on": "with_petition"},
    {"amount": "84.50", "on": "10/23/2026"},
    {"amount": "84.50", "on": "10/30/2026"},
    {"amount": "84.50", "on": "11/06/2026"},
]
DESHAWN = [
    {"amount": "84.50", "on": "10/30/2026"},
    {"amount": "84.50", "on": "11/13/2026"},
    {"amount": "84.50", "on": "11/27/2026"},
    {"amount": "84.50", "on": "12/11/2026"},
]
# 10/23/2026 in Arabic-Indic digits: a real date the form's ASCII boxes can't print (DIG-561).
ARABIC_INDIC_DATE = "١٠/٢٣/٢٠٢٦"


@pytest.fixture
def session(db):
    user = User.objects.create_user(username="form103a", password="pass")
    district = District.objects.create(
        code="ilnd",
        name="Northern District of Illinois",
        state="IL",
        court_name="U.S. Bankruptcy Court",
        filing_fee_chapter_7=Decimal("338.00"),
    )
    return IntakeSession.objects.create(user=user, district=district)


def printed(session) -> dict[str, str]:
    return {name: DERIVATIONS[name](session) for name in RULES}


def test_a_refused_box_sends_the_filer_to_the_filing_fee_page():
    # The schedule is typed on /filing-fee, so a refusal of any of its boxes links there.
    assert {name: RULE_FIXES[name] for name in RULES} == dict.fromkeys(
        RULES, {"page": "/filing-fee"}
    )


def test_each_payment_prints_to_the_cent_and_the_total_adds_them(session):
    answer_installments(session, DESHAWN)

    shown = printed(session)

    assert [shown[name] for name in AMOUNTS] == ["84.50"] * 4
    assert [shown[name] for name in DATES] == [
        "10/30/2026",
        "11/13/2026",
        "11/27/2026",
        "12/11/2026",
    ]
    assert shown["installment_total"] == "338.00"
    assert shown["installment_on_date"] == "true"
    assert shown["installment_with_petition"] == ""


def test_row_1s_date_is_blank_when_paid_with_the_petition(session):
    answer_installments(session, ANDRES)

    shown = printed(session)

    assert shown["installment_date_1"] == ""
    assert shown["installment_with_petition"] == "true"
    assert shown["installment_on_date"] == ""
    assert [shown[name] for name in DATES[1:]] == ["10/23/2026", "10/30/2026", "11/06/2026"]


def test_a_shorter_schedule_leaves_its_later_rows_blank(session):
    answer_installments(
        session,
        [{"amount": "169.00", "on": "with_petition"}, {"amount": "169.00", "on": "10/23/2026"}],
    )

    shown = printed(session)

    assert [shown[name] for name in AMOUNTS] == ["169.00", "169.00", "", ""]
    assert [shown[name] for name in DATES] == ["", "10/23/2026", "", ""]
    assert shown["installment_total"] == "338.00"


def test_an_amount_typed_short_prints_to_the_cent(session):
    # One decimal place and a leading zero are plain amounts (R2-4), so each prints to the cent.
    answer_installments(
        session,
        [{"amount": "84.5", "on": "with_petition"}, {"amount": "084.50", "on": "10/23/2026"}],
    )
    shown = printed(session)
    assert (shown["installment_amount_1"], shown["installment_amount_2"]) == ("84.50", "84.50")

    # The whole fee in one payment, typed with no cents (R1-28).
    answer_installments(session, [{"amount": "338", "on": "with_petition"}])
    shown = printed(session)
    assert shown["installment_amount_1"] == "338.00"
    assert shown["installment_total"] == "338.00"


def test_a_stored_date_the_form_cant_print_is_blank(session):
    answer_installments(
        session,
        [
            {"amount": "84.50", "on": "with_petition"},
            {"amount": "84.50", "on": "13/40/2026"},
            {"amount": "84.50", "on": ARABIC_INDIC_DATE},
            {"amount": "84.50"},
        ],
    )

    shown = printed(session)

    # Each rule judges its own cell: a bad date blanks only its date, and its amount still counts.
    assert [shown[name] for name in DATES] == ["", "", "", ""]
    assert [shown[name] for name in AMOUNTS] == ["84.50"] * 4
    assert shown["installment_total"] == "338.00"


@pytest.mark.parametrize(
    "first",
    [
        {"amount": "84.50", "on": ""},
        {"amount": "84.50", "on": "13/40/2026"},
        {"amount": "84.50"},
    ],
    ids=["on_blank", "on_not_a_date", "on_left_out"],
)
def test_row_1_ticks_no_first_payment_box_without_a_date_the_form_can_print(session, first):
    answer_installments(session, [first, *DESHAWN[1:]])

    shown = printed(session)

    assert shown["installment_with_petition"] == ""
    assert shown["installment_on_date"] == ""
    assert shown["installment_date_1"] == ""


def test_a_stored_amount_the_form_cant_print_is_blank_and_left_out_of_the_total(session):
    answer_installments(
        session,
        [{"amount": "84.555", "on": "with_petition"}, {"amount": "84.50", "on": "10/23/2026"}],
    )

    shown = printed(session)

    assert shown["installment_amount_1"] == ""
    assert shown["installment_amount_2"] == "84.50"
    assert shown["installment_total"] == "84.50"


def test_the_total_is_blank_when_no_amount_can_print(session):
    # PF-44: a total of no printed amount would be a 0.00 the filer never gave.
    answer_installments(
        session,
        [{"amount": "84.555", "on": "with_petition"}, {"amount": "$84.50", "on": "10/23/2026"}],
    )

    shown = printed(session)

    assert (shown["installment_amount_1"], shown["installment_amount_2"]) == ("", "")
    assert shown["installment_total"] == ""


def test_a_stored_row_that_is_not_an_object_prints_nothing_and_raises_nothing(session):
    # Only a stored value can hold one (the PUT refuses it); the row keeps its place.
    answer_installments(session, ["84.50", {"amount": "84.50", "on": "10/23/2026"}])

    shown = printed(session)

    assert (shown["installment_amount_1"], shown["installment_date_1"]) == ("", "")
    assert (shown["installment_with_petition"], shown["installment_on_date"]) == ("", "")
    assert (shown["installment_amount_2"], shown["installment_date_2"]) == ("84.50", "10/23/2026")
    assert shown["installment_total"] == "84.50"


def test_no_schedule_prints_nothing_and_raises_nothing(session):
    assert printed(session) == dict.fromkeys(RULES, "")

    answer_installments(session, [])  # stored as null, as the PUT stores []
    assert session.filing_fee.get_json("installments") is None
    assert printed(session) == dict.fromkeys(RULES, "")


def test_a_schedule_stored_after_another_choice_prints_through_the_same_session(session):
    # PF-47: a test reads Form 101 under another choice first, then stores the schedule on the
    # same session object and builds Form 103A from it.
    FilingFee.objects.create(
        session=session, payment_choice="pay_in_full", installments_explanation="Demo words"
    )
    assert DERIVATIONS["fee_choice_pay_in_full"](session) == "true"

    answer_installments(session)

    assert DERIVATIONS["fee_choice_installments"](session) == "true"
    shown = printed(session)
    assert shown["installment_with_petition"] == "true"  # the default is Andrés's schedule
    assert [shown[name] for name in DATES[1:]] == ["10/23/2026", "10/30/2026", "11/06/2026"]
    assert shown["installment_total"] == "338.00"
    stored = FilingFee.objects.get(session=session)
    assert stored.payment_choice == "installments"
    assert stored.get_json("installments") == ANDRES
    assert stored.installments_explanation == "Demo words"
