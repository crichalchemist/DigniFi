"""
Every gap in the filing-fee answers Form 103A and Form 103B need, as lists in the form's order.

registry.py refuses with the first of a list (its `requires`); Complete lists them all (DIG-623).
This module imports no form code at the top: registry.py imports it, so the two step-gap
functions below import what they need inside.
"""

from datetime import date

from apps.districts.dated_tables import fill_date
from apps.districts.fee_schedule import filing_fee_in_force
from apps.intake.installments import FORM_103A_NO_SCHEDULE, row_gaps, total_gap
from apps.intake.models import FilingFee

FEE_CHOICE_GAP = "Choose how you will pay the filing fee."

# Form 103B lines 17-19's refusals (4h, H4, OC §2.5), in the form's order.
# DRAFT: counsel C-38
WAIVER_GAP_L17 = "Answer whether you have paid anyone for services for this case."
# DRAFT: counsel C-38
WAIVER_GAP_L17_WHOM = "Say whom you paid for services for this case."
# DRAFT: counsel C-38
WAIVER_GAP_L17_OTHER = "You checked Someone else as a person you paid. Say who it is."
# DRAFT: counsel C-38
WAIVER_GAP_L17_AMOUNT = "Say how much you paid for services for this case."
# DRAFT: counsel C-38
WAIVER_GAP_L18 = (
    "Answer whether you have promised to pay, or expect to pay, someone for services for your "
    "case."
)
# DRAFT: counsel C-38
WAIVER_GAP_L18_WHOM = "Say whom you expect to pay for services for your case."
# DRAFT: counsel C-38
WAIVER_GAP_L18_OTHER = "You checked Someone else as a person you expect to pay. Say who it is."
# DRAFT: counsel C-38
WAIVER_GAP_L18_AMOUNT = "Say how much you expect to pay for services for your case."
# DRAFT: counsel C-38
WAIVER_GAP_L19 = "Answer whether anyone has paid someone on your behalf for services for this case."
# DRAFT: counsel C-38
WAIVER_GAP_L19_WHO_WAS_PAID = "Say who was paid on your behalf."
# DRAFT: counsel C-38
WAIVER_GAP_L19_WAS_PAID_OTHER = (
    "You checked Someone else as a person paid on your behalf. Say who it is."
)
# DRAFT: counsel C-38
WAIVER_GAP_L19_WHO_PAID = "Say who paid on your behalf."
# DRAFT: counsel C-38
WAIVER_GAP_L19_PAID_BY_OTHER = (
    "You checked Someone else as the one who paid on your behalf. Say who it is."
)
# DRAFT: counsel C-38
WAIVER_GAP_L19_AMOUNT = "Say how much someone else paid on your behalf."


def _answer(fee: FilingFee | None, name: str) -> str | None:
    return getattr(fee, name) if fee is not None else None


def _blank(text: str | None) -> bool:
    return not (text or "").strip()


def _ticked(fee: FilingFee | None, name: str) -> list:
    # A stored [] and an unanswered null both mean nothing is ticked.
    return (fee.get_json(name) if fee is not None else None) or []


def _explained_gaps(
    fee: FilingFee | None, answer_name: str, unanswered: str, text_name: str, explain: str
) -> list[str]:
    """One of 103B lines 4, 7 and 9: the answer, then under its Yes the words it asks for."""
    answer = _answer(fee, answer_name)
    if answer is None:
        return [unanswered]
    if answer == "yes" and _blank(_answer(fee, text_name)):
        return [explain]
    return []


def _payment_line_gaps(
    fee: FilingFee | None,
    answer_name: str,
    unanswered: str,
    tick_groups: tuple[tuple[str, str, str, str], ...],
    amount_name: str,
    amount_gap: str,
) -> list[str]:
    """One of 103B lines 17-19: the answer, then under its Yes each tick group (ticks column,
    whom gap, "Someone else" name column, its gap) and how much."""
    answer = _answer(fee, answer_name)
    if answer is None:
        return [unanswered]
    if answer != "yes":
        return []
    gaps: list[str] = []
    for ticks, whom_gap, other_name, other_gap in tick_groups:
        ticked = _ticked(fee, ticks)
        if not ticked:
            gaps.append(whom_gap)
        if "someone_else" in ticked and _blank(_answer(fee, other_name)):
            gaps.append(other_gap)
    if _blank(_answer(fee, amount_name)):
        gaps.append(amount_gap)
    return gaps


def waiver_gaps(fee: FilingFee | None) -> list[str]:
    """103B lines 4, 5, 7, 9 and 17-19, in the form's order; with no record every answer is
    unanswered."""
    gaps: list[str] = []

    gaps += _explained_gaps(
        fee,
        answer_name="income_change_answer",
        unanswered=(
            "Answer whether you expect your family's income to go up or down by more than 10%"
            " in the next 6 months."
        ),
        text_name="income_change_explanation",
        explain="Explain how you expect your family's income to change.",
    )
    if _blank(_answer(fee, "installments_explanation")):
        gaps.append("Tell the court why you can't pay the filing fee in installments.")
    gaps += _explained_gaps(
        fee,
        answer_name="others_covered_answer",
        unanswered="Answer whether your expenses cover anyone not counted in your family.",
        text_name="others_covered_who",
        explain="Say who else your expenses cover.",
    )
    gaps += _explained_gaps(
        fee,
        answer_name="expense_change_answer",
        unanswered=(
            "Answer whether you expect your expenses to go up or down by more than 10% in the"
            " next 6 months."
        ),
        text_name="expense_change_explanation",
        explain="Explain how you expect your expenses to change.",
    )
    # Lines 17-19 (H4, R-19): each line's answer, then under its Yes whom, the "Someone else"
    # name and how much; line 19 asks who was paid, then who paid. Under a No nothing is checked,
    # and a typed 0 is an amount.
    gaps += _payment_line_gaps(
        fee,
        answer_name="paid_anyone_answer",
        unanswered=WAIVER_GAP_L17,
        tick_groups=(("paid_whom", WAIVER_GAP_L17_WHOM, "paid_other_name", WAIVER_GAP_L17_OTHER),),
        amount_name="paid_amount",
        amount_gap=WAIVER_GAP_L17_AMOUNT,
    )
    gaps += _payment_line_gaps(
        fee,
        answer_name="promised_to_pay_answer",
        unanswered=WAIVER_GAP_L18,
        tick_groups=(
            ("promised_whom", WAIVER_GAP_L18_WHOM, "promised_other_name", WAIVER_GAP_L18_OTHER),
        ),
        amount_name="promised_amount",
        amount_gap=WAIVER_GAP_L18_AMOUNT,
    )
    gaps += _payment_line_gaps(
        fee,
        answer_name="someone_paid_answer",
        unanswered=WAIVER_GAP_L19,
        tick_groups=(
            (
                "someone_paid_whom",
                WAIVER_GAP_L19_WHO_WAS_PAID,
                "someone_paid_other_name",
                WAIVER_GAP_L19_WAS_PAID_OTHER,
            ),
            (
                "someone_paid_by",
                WAIVER_GAP_L19_WHO_PAID,
                "someone_paid_by_other_name",
                WAIVER_GAP_L19_PAID_BY_OTHER,
            ),
        ),
        amount_name="someone_paid_amount",
        amount_gap=WAIVER_GAP_L19_AMOUNT,
    )
    return gaps


def installment_gaps(fee: FilingFee | None, today: date) -> list[str]:
    """Form 103A's schedule, against today and the fee in force (H2).

    No schedule saved (no record, null or [], PF-21), or a stored value that isn't a list of
    objects (which only a stored value can be), is that one gap. Otherwise the rows' gaps come
    back alone when there are any; the fee is read only when there are none, and a missing one
    raises NoFilingFee. Then the total (PF-85: the rows, the fee in force, the total).
    """
    rows = fee.get_json("installments") if fee is not None else None
    if not rows or not isinstance(rows, list) or not all(isinstance(r, dict) for r in rows):
        return [FORM_103A_NO_SCHEDULE]
    gaps = row_gaps(rows, today)
    if gaps:
        return [gap.message for gap in gaps]
    gap = total_gap(rows, filing_fee_in_force(today).amount)
    return [gap.message] if gap is not None else []


def filing_fee_step_gaps(session) -> list:
    """The Filing fee step's gaps, every one a gate (DIG-623).

    No choice is that one gap. Under installments, Form 103A's schedule, unless the form is
    filed (a filed form prints what was filed) or no fee is in force (the step can't fix that).
    Under the waiver, 103B's lines.
    """
    # Imported here, as completion_gaps does: completion.py imports this module's neighbours.
    from apps.districts.fee_schedule import NoFilingFee
    from apps.intake.completion import GATE, Gap
    from apps.intake.filing_fee import form_103a_filed

    fee = getattr(session, "filing_fee", None)
    choice = fee.payment_choice if fee is not None else None
    if choice is None:
        messages = [FEE_CHOICE_GAP]
    elif choice == "installments":
        if form_103a_filed(session):
            return []
        try:
            # The fee first: with none in force the PUT refuses every schedule, so the step
            # could never clear a gap (R17).
            today = fill_date()
            filing_fee_in_force(today)
            messages = installment_gaps(fee, today)
        except NoFilingFee:
            return []
    elif choice == "waiver":
        messages = waiver_gaps(fee)
    else:
        return []
    return [Gap(message, "filing_fee", GATE) for message in messages]


def exemption_step_gaps(session) -> list:
    """The Exempt property step's gaps, every one a gate: Schedule C's, then Form 101 line 17's
    estimate. With no list of laws in force the claims' own laws stand in for it, so a missing
    list is never a gate (P5)."""
    from apps.districts.exemptions import NoExemptionCatalog, exemption_catalog_in_force
    from apps.forms.registry import FORM_101_NO_ESTIMATE
    from apps.forms.services.exemption_items import exemption_items
    from apps.intake.completion import GATE, Gap
    from apps.intake.exemptions import exemption_gaps

    claims = list(session.exemption_claims.all())
    law_keys = {claim.law for claim in claims if claim.law is not None}
    if law_keys:
        try:
            law_keys = {law.key for law in exemption_catalog_in_force().laws.all()}
        except NoExemptionCatalog:
            pass
    messages = exemption_gaps(session, exemption_items(session), law_keys)
    answers = getattr(session, "exemption_answers", None)
    if answers is None or answers.funds_available is None:
        messages.append(FORM_101_NO_ESTIMATE)
    return [Gap(message, "exemptions", GATE) for message in messages]
