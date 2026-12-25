"""
Complete lists every gap in the filing-fee answers, and Form 103A and Form 103B refuse with the
first of the same list, so the page that asks and the form that refuses never disagree.
"""

import pytest
from django.contrib.auth import get_user_model

from apps.districts.dated_tables import fill_date
from apps.districts.fee_schedule import NoFilingFee
from apps.districts.models import District, FilingFeeSchedule
from apps.intake.fee_gaps import (
    WAIVER_GAP_L17,
    WAIVER_GAP_L17_AMOUNT,
    WAIVER_GAP_L17_OTHER,
    WAIVER_GAP_L17_WHOM,
    WAIVER_GAP_L18,
    WAIVER_GAP_L18_AMOUNT,
    WAIVER_GAP_L18_OTHER,
    WAIVER_GAP_L18_WHOM,
    WAIVER_GAP_L19,
    WAIVER_GAP_L19_AMOUNT,
    WAIVER_GAP_L19_PAID_BY_OTHER,
    WAIVER_GAP_L19_WAS_PAID_OTHER,
    WAIVER_GAP_L19_WHO_PAID,
    WAIVER_GAP_L19_WHO_WAS_PAID,
    installment_gaps,
    waiver_gaps,
)
from apps.intake.installments import (
    FEE_ROW_AMOUNT_MISSING,
    FEE_ROW_AMOUNT_ZERO,
    FEE_TOO_MANY,
    FORM_103A_NO_SCHEDULE,
)
from apps.intake.models import FilingFee, IntakeSession
from apps.intake.tests.builders import answer_installments


@pytest.fixture
def session(db):
    user = get_user_model().objects.create_user(username="filer", password="pw")
    district = District.objects.create(
        code="ilnd",
        name="Northern District of Illinois",
        court_name="U.S. Bankruptcy Court, N.D. Ill.",
        state="IL",
    )
    return IntakeSession.objects.create(user=user, district=district)


def test_every_unanswered_103b_line_is_listed_in_the_forms_order():
    gaps = waiver_gaps(None)
    assert len(gaps) == 7  # lines 4, 5, 7, 9, 17, 18, 19
    assert gaps[-3:] == [WAIVER_GAP_L17, WAIVER_GAP_L18, WAIVER_GAP_L19]


def test_a_yes_lists_everything_it_asks_for(session):
    fee = FilingFee(session=session, paid_anyone_answer="yes")
    assert waiver_gaps(fee)[4:7] == [WAIVER_GAP_L17_WHOM, WAIVER_GAP_L17_AMOUNT, WAIVER_GAP_L18]


def test_a_ticked_someone_else_asks_for_a_name_before_the_amount(session):
    fee = FilingFee(session=session, paid_anyone_answer="yes")
    fee.set_json("paid_whom", ["someone_else"])
    assert waiver_gaps(fee)[4:7] == [WAIVER_GAP_L17_OTHER, WAIVER_GAP_L17_AMOUNT, WAIVER_GAP_L18]


def test_no_schedule_is_one_gap(session):
    fee = answer_installments(session, [])
    assert installment_gaps(fee, fill_date()) == [FORM_103A_NO_SCHEDULE]


def test_no_record_is_no_schedule():
    assert installment_gaps(None, fill_date()) == [FORM_103A_NO_SCHEDULE]


def test_each_payment_with_a_gap_is_listed(session):
    fee = answer_installments(session, [{"amount": ""}, {"amount": "0", "on": ""}])
    assert installment_gaps(fee, fill_date()) == [
        FEE_ROW_AMOUNT_MISSING.format(n=1),
        FEE_ROW_AMOUNT_ZERO.format(n=2),
    ]


def test_more_than_four_payments_is_one_gap(session):
    fee = answer_installments(session, [{"amount": "10.00", "on": ""}] * 5)
    assert installment_gaps(fee, fill_date()) == [FEE_TOO_MANY]


def test_row_gaps_are_listed_with_no_fee_in_force(session):
    FilingFeeSchedule.objects.all().delete()
    fee = answer_installments(session, [{"amount": ""}])
    assert installment_gaps(fee, fill_date()) == [FEE_ROW_AMOUNT_MISSING.format(n=1)]


def test_a_missing_fee_goes_through_when_the_rows_are_whole(session):
    FilingFeeSchedule.objects.all().delete()
    with pytest.raises(NoFilingFee):
        installment_gaps(answer_installments(session), fill_date())


def test_a_whole_schedule_has_no_gap(session, filing_fee_2023):
    assert installment_gaps(answer_installments(session), fill_date()) == []


def test_a_text_answer_of_only_spaces_counts_as_missing(session):
    # Line 5's words, and the text under a Yes, are blank once trimmed.
    fee = FilingFee(
        session=session,
        installments_explanation="   ",
        income_change_answer="yes",
        income_change_explanation="  \t ",
        others_covered_answer="yes",
        others_covered_who=" ",
        expense_change_answer="yes",
        expense_change_explanation="   ",
    )
    gaps = waiver_gaps(fee)
    for sentence in (
        "Explain how you expect your family's income to change.",
        "Tell the court why you can't pay the filing fee in installments.",
        "Say who else your expenses cover.",
        "Explain how you expect your expenses to change.",
    ):
        assert sentence in gaps


def test_a_yes_on_line_18_lists_whom_and_how_much_together(session):
    # The filer sees every open answer under line 18's Yes at once, not one per try.
    fee = FilingFee(session=session, promised_to_pay_answer="yes")
    assert waiver_gaps(fee)[5:] == [WAIVER_GAP_L18_WHOM, WAIVER_GAP_L18_AMOUNT, WAIVER_GAP_L19]


def test_line_18_asks_for_the_someone_elses_name_before_the_amount(session):
    # A tick of Someone else is asked about first, so the filer names them before pricing them.
    fee = FilingFee(session=session, promised_to_pay_answer="yes")
    fee.set_json("promised_whom", ["someone_else"])
    assert waiver_gaps(fee)[5:] == [WAIVER_GAP_L18_OTHER, WAIVER_GAP_L18_AMOUNT, WAIVER_GAP_L19]


def test_a_yes_on_line_19_lists_who_was_paid_who_paid_and_how_much(session):
    # An open first question never hides the second: the filer fixes them in one visit.
    fee = FilingFee(session=session, someone_paid_answer="yes")
    assert waiver_gaps(fee)[6:] == [
        WAIVER_GAP_L19_WHO_WAS_PAID,
        WAIVER_GAP_L19_WHO_PAID,
        WAIVER_GAP_L19_AMOUNT,
    ]


def test_line_19_asks_for_both_someone_else_names_in_the_forms_order(session):
    # Who was paid comes before who paid, as the form asks them.
    fee = FilingFee(session=session, someone_paid_answer="yes")
    fee.set_json("someone_paid_whom", ["someone_else"])
    fee.set_json("someone_paid_by", ["someone_else"])
    assert waiver_gaps(fee)[6:] == [
        WAIVER_GAP_L19_WAS_PAID_OTHER,
        WAIVER_GAP_L19_PAID_BY_OTHER,
        WAIVER_GAP_L19_AMOUNT,
    ]
