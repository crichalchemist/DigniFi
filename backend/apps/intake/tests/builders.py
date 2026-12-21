"""Synthetic household answers for intake, eligibility and forms tests.

Every value here is invented. answer_household's defaults make a session that passes 3e1's new
checks: not married, no one else in the home or supported ([]), and Cook County. The 3e2
defaults answer the other four: income not now different, no business or rental ([]), no other
government assistance, and $0 taken out of pay. answer_household also chooses to pay the filing
fee in full (Form 101 line 8), so a forms test meets no refusal for a missing answer;
payment_choice=None leaves the answer as it is. The claim answers default to no debts, and No on
contracts, codebtors and H line 2. Schedule I's answers default to not employed and No on lines
11, 13 and Schedule J line 24 (SCHEDULE_I_DEFAULTS). Form 101 line 16 defaults to consumer debts,
with No to Form 122A-1Supp's two military questions (DEBT_NATURE_DEFAULTS). Step 10's lines
default to No (FINANCIAL_AFFAIRS_DEFAULTS), and so do step 11's (PROPERTY_AFFAIRS_DEFAULTS).
"""

import json
from collections.abc import Iterable, Mapping, Sequence
from datetime import timedelta
from decimal import Decimal
from types import MappingProxyType

from apps.districts.dated_tables import fill_date
from apps.eligibility.means_inputs import counted_debts, vehicle_rows
from apps.forms.services.answer_records import branch_of
from apps.intake.asset_lines import shown_lines
from apps.intake.business_days import next_business_day
from apps.intake.claims import is_form_108_lease
from apps.intake.means_test import PER_DEBT_KEYS
from apps.intake.models import (
    AssetInfo,
    AssetLineAnswers,
    ClaimAnswers,
    Codebtor,
    DebtInfo,
    ExecutoryContract,
    ExemptionAnswers,
    ExpenseInfo,
    FilingFee,
    FinancialAffairsAnswers,
    Household,
    IntentionAnswers,
    MeansTestAnswers,
    PetitionAnswers,
    PropertyAffairsAnswers,
    ScheduleIAnswers,
    SecuredDebtAnswers,
    SpouseIncome,
)
from apps.intake.petition import STEP_1_GATES
from apps.intake.schedule_i import married_together

# Schedule I's and Schedule J line 24's answers that leave no gap (4c-R13): not employed, and No
# on lines 11, 13 and 24. answer_household adds the spouse's "not employed" for a filer married
# with the spouse at home (`married_together`).
SCHEDULE_I_DEFAULTS = MappingProxyType(
    {
        "employment_status": "not_employed",
        "line_11_answer": "no",
        "line_13_answer": "no",
        "schedule_j_line_24_answer": "no",
    }
)

# The Amounts Owed step's Form 101 line 16 and Form 122A-1Supp answers that leave no gap and route
# to Form 122A-2 (4d-R22): debts mainly consumer debts, and No to both military questions.
DEBT_NATURE_DEFAULTS = MappingProxyType(
    {"debt_nature": "consumer", "disabled_veteran": "no", "reservist": "no"}
)

# Step 10's answers that leave no gap (4f-ii, R-47, CODE-2): every line Form 107 asks on it, 2 and
# 4-12, answered No. answer_household stores line 6 with the branch of the stored Form 101 line 16
# answer, and leaves it out while line 16 is unanswered (P2).
FINANCIAL_AFFAIRS_DEFAULTS = MappingProxyType(
    {f"l{n}_answer": "no" for n in (2, 4, 5, 6, 7, 8, 9, 10, 11, 12)}
)

# Step 11's answers that leave no gap (4g-ii, H6): every line Form 107 asks on it, 13-28, answered
# No.
PROPERTY_AFFAIRS_DEFAULTS = MappingProxyType({f"l{n}_answer": "no" for n in range(13, 29)})


def answer_income_detail(
    row,
    *,
    income_now_different: str | None = "no",
    business_and_rental: Sequence[dict] | None = (),
    assistance_answer: str | None = "no",
    payroll_tax: Decimal | None = Decimal("0"),
) -> None:
    """Store the four 3e2 answers on an IncomeInfo or SpouseIncome row and save it.

    The list goes through store_entries as copies, so a caller's rows never gain an id. A test
    that builds a row by hand calls this on it.
    """
    row.income_now_different = income_now_different
    row.store_entries(
        None if business_and_rental is None else [dict(entry) for entry in business_and_rental]
    )
    row.assistance_answer = assistance_answer
    row.payroll_tax = payroll_tax
    row.save()


def answer_asset_lines(session, yes: Iterable[str] = ()) -> None:
    """Store "yes" for the named Schedule A/B lines and "no" for every other line shown.

    A gate named in yes shows its lines (37 and 46), which then store "no". A line whose
    gate isn't answered "yes" is hidden and stores nothing, as the wizard stores it.
    """
    answers = dict.fromkeys(yes, "yes")
    for line in shown_lines(answers):
        answers.setdefault(line.key, "no")
    row = getattr(session, "asset_lines", None) or AssetLineAnswers(session=session)
    row.answers = json.dumps(answers)
    row.save()


def answer_household(
    session,
    *,
    marital_status: str | None = "not_married",
    members: Sequence[dict] | None = (),
    county: str | None = "Cook",
    spouse_income: Mapping[str, Decimal | None] | None = None,
    income_now_different: str | None = "no",
    business_and_rental: Sequence[dict] | None = (),
    assistance_answer: str | None = "no",
    payroll_tax: Decimal | None = Decimal("0"),
    payment_choice: str | None = "pay_in_full",
    asset_lines: Iterable[str] | None = (),
    claims: Mapping[str, object] | None = MappingProxyType({}),
    exemptions: Mapping[str, object] | None = MappingProxyType({}),
    schedule_i: Mapping[str, object] | None = SCHEDULE_I_DEFAULTS,
    debt_nature: Mapping[str, str | None] | None = DEBT_NATURE_DEFAULTS,
    financial_affairs: Mapping[str, object] | None = FINANCIAL_AFFAIRS_DEFAULTS,
    property_affairs: Mapping[str, object] | None = PROPERTY_AFFAIRS_DEFAULTS,
) -> Household:
    """Store the marriage answer, the county and the household list, and the spouse's amounts
    when given, through the session's own relations, so a test holding the session reads them.

    The session needs an income row. A second call replaces the answer, the county and the
    list. spouse_income={} stores all ten amounts empty; None leaves any stored row alone.

    The four 3e2 answers (defaults: "no", [], "no", $0) go to the filer's row, and to the
    spouse's row when spouse_income is given.

    payment_choice goes to the session's FilingFee, created if missing; None leaves any stored
    row alone.

    asset_lines names the Schedule A/B lines answered Yes (default none: every shown line No);
    None leaves the stored answers alone.

    claims overrides the claim answers answer_claims stores (3c3), which default to no_debts true
    while the session has no debt rows, and No on contracts, codebtors and H line 2; claims=None
    leaves them alone.

    exemptions overrides the Schedule C answers answer_exemptions stores (3g1), which default to
    line 1 answered, line 3 No and "not claiming" while the session has no stored claim (False
    once it has one); exemptions=None leaves them alone.

    schedule_i answers Schedule I lines 1, 11 and 13 and Schedule J line 24 (4c). The default,
    SCHEDULE_I_DEFAULTS (plus the spouse's "not employed" under married_together), gives way to
    any key already stored, so a second call keeps what a test stored; a mapping passed is
    applied whole, through answer_schedule_i; None leaves the record alone.

    debt_nature answers the Amounts Owed step's Form 101 line 16 and Form 122A-1Supp questions
    (4d) in the session's PetitionAnswers, made if missing. The default, DEBT_NATURE_DEFAULTS,
    writes only those keys and gives way to any key already stored; a mapping passed is merged
    whole (a None in it removes the key); None leaves the record alone. It never goes through
    answer_petition, so step 1's gates stay unanswered for a test that asserts them.

    financial_affairs answers step 10, Form 107 lines 2 and 4-12 (4f-ii), after debt_nature, through
    answer_financial_affairs, which gives line 6 the branch of the stored line 16 answer (R-47).
    The default, FINANCIAL_AFFAIRS_DEFAULTS, gives way to any key already stored and leaves line 6
    out while line 16 is unanswered (P2); a mapping passed is applied whole; None leaves the record
    alone. A test that changes line 16 afterwards answers line 6 again, or meets its stale gate.

    property_affairs answers step 11, Form 107 lines 13-28 (4g-ii), through answer_property_affairs.
    The default, PROPERTY_AFFAIRS_DEFAULTS, gives way to any key already stored; a mapping passed
    is applied whole; None leaves the record alone.
    """
    session.income_info.marital_status = marital_status
    session.income_info.save(update_fields=["marital_status"])
    detail = {
        "income_now_different": income_now_different,
        "business_and_rental": business_and_rental,
        "assistance_answer": assistance_answer,
        "payroll_tax": payroll_tax,
    }
    answer_income_detail(session.income_info, **detail)

    household = getattr(session, "household", None) or Household(session=session)
    # Copies, so a caller's module-level rows never gain an id.
    household.store_members(None if members is None else [dict(row) for row in members])
    household.county = county
    household.save()

    if spouse_income is not None:
        row = getattr(session, "spouse_income", None) or SpouseIncome(session=session)
        for field in SpouseIncome.SOURCE_FIELDS:
            setattr(row, field, spouse_income.get(field))
        row.save()
        answer_income_detail(row, **detail)
        row.refresh_from_db()  # the Decimals the encrypted column returns
    if asset_lines is not None:
        answer_asset_lines(session, asset_lines)
    if payment_choice is not None:
        fee = getattr(session, "filing_fee", None) or FilingFee(session=session)
        fee.payment_choice = payment_choice
        fee.save()
    if claims is not None:
        answer_claims(
            session, **{"no_debts": True if not session.debts.exists() else None, **claims}
        )
    if exemptions is not None:
        answer_exemptions(session, **exemptions)
    if schedule_i is SCHEDULE_I_DEFAULTS:
        defaults = dict(SCHEDULE_I_DEFAULTS)
        if married_together(session):
            defaults["spouse_employment_status"] = "not_employed"
        record = getattr(session, "schedule_i_answers", None)
        stored = record.get_answers() if record else {}
        answer_schedule_i(session, **{k: v for k, v in defaults.items() if k not in stored})
    elif schedule_i is not None:
        answer_schedule_i(session, **schedule_i)
    if debt_nature is not None:
        record = getattr(session, "petition_answers", None) or PetitionAnswers(session=session)
        sent = dict(debt_nature)
        if debt_nature is DEBT_NATURE_DEFAULTS:
            stored = record.get_answers()
            sent = {key: value for key, value in sent.items() if key not in stored}
        record.merge(sent)
        record.save()
    if financial_affairs is FINANCIAL_AFFAIRS_DEFAULTS:
        record = getattr(session, "financial_affairs", None)
        stored = record.get_answers() if record else {}
        petition = getattr(session, "petition_answers", None)
        asked = (petition.get_answers() if petition else {}).get("debt_nature") is not None
        defaults = {
            key: value
            for key, value in FINANCIAL_AFFAIRS_DEFAULTS.items()
            if key not in stored and (key != "l6_answer" or asked)
        }
        if defaults:
            answer_financial_affairs(session, **defaults)
    elif financial_affairs is not None:
        answer_financial_affairs(session, **financial_affairs)
    if property_affairs is PROPERTY_AFFAIRS_DEFAULTS:
        record = getattr(session, "property_affairs", None)
        stored = record.get_answers() if record else {}
        defaults = {k: v for k, v in PROPERTY_AFFAIRS_DEFAULTS.items() if k not in stored}
        if defaults:
            answer_property_affairs(session, **defaults)
    elif property_affairs is not None:
        answer_property_affairs(session, **property_affairs)
    return household


def default_installments() -> list[dict[str, str]]:
    """Andrés's Form 103A schedule (H5) from the fill date of the call: $84.50 with the filing
    of the petition, then $84.50 on the first business day on or after 7, 14 and 21 days later.
    Built at call time, never at import, so it follows the tests' pinned day (R-47, R1-13)."""
    today = fill_date()
    later = [
        next_business_day(today + timedelta(days=days)).strftime("%m/%d/%Y") for days in (7, 14, 21)
    ]
    return [{"amount": "84.50", "on": "with_petition"}] + [
        {"amount": "84.50", "on": on} for on in later
    ]


def answer_installments(session, rows: list | None = None) -> FilingFee:
    """Choose installments on Form 101 line 8 and store Form 103A's schedule as given, with no
    check, so a test can store one the page would refuse (R-47). None stores
    default_installments(); [] stores no schedule, as the PUT stores [].

    The session's FilingFee is made if missing, through the session's own relation, and every
    other answer on it stays, so a test can read Form 101 under another choice and then build
    Form 103A from the same session object (PF-47).
    """
    fee = getattr(session, "filing_fee", None) or FilingFee(session=session)
    fee.payment_choice = "installments"
    fee.set_json("installments", (default_installments() if rows is None else rows) or None)
    fee.save()
    return fee


def finish_intake(session, **expense_over) -> None:
    """Give a session that answer_household finished the Expenses row Complete requires, and
    Form 101's answers (answer_petition's defaults; a stored answer is kept).

    answer_household's $0 payroll_tax already covers take-home pay, so the row and the petition
    answers are the last things a gate in completion_gaps asks of it. expenses_include_others is
    the form's own word, "no", never False: the column holds the string and Schedule J prints
    it, so a boolean would print "False", a No the filer did not give. update_or_create,
    because ExpenseInfo.session is one-to-one and a test may have made the row itself.
    """
    ExpenseInfo.objects.update_or_create(
        session=session, defaults={"expenses_include_others": "no", **expense_over}
    )
    answer_petition(session)


# Form 101's answers that finish its steps (4b-ii, 4d): every step 1 question No, the venue as
# "lived here", the hazard No, the rent No, line 16 consumer with both military questions No, and
# Review's answers as the personas give them (4i-i).
PETITION_DEFAULTS = MappingProxyType(
    {
        **dict.fromkeys(STEP_1_GATES, "no"),
        "venue_choice": "lived_here",
        "hazard_answer": "no",
        "rents_residence": "no",
        **DEBT_NATURE_DEFAULTS,
        # DRAFT: counsel C-40
        "credit_counseling": "certificate",
        # DRAFT: counsel C-40
        "aware_consequences": "yes",
        # DRAFT: counsel C-40
        "aware_fraud": "yes",
        # DRAFT: counsel C-43 (DIG-590), production-blocking
        "paid_preparer": "no",
        "upl_acknowledged": "yes",
    }
)


def answer_petition(session, **over) -> PetitionAnswers:
    """Store Form 101's asked answers (4b-ii), through the session's own relation.

    The record is made if missing. A stored answer beats a default, so a second call keeps what
    a test stored; `over` beats both, a None in it removes the key (unanswered), and an unknown
    key raises KeyError, as the record's own merge does. Never a fresh query, so the session a
    test holds never reads a stale copy.
    """
    record = getattr(session, "petition_answers", None) or PetitionAnswers(session=session)
    stored = record.get_answers()
    defaults = {key: value for key, value in PETITION_DEFAULTS.items() if key not in stored}
    record.merge({**defaults, **over})
    record.save()
    return record


def answer_schedule_i(session, **answers) -> ScheduleIAnswers:
    """Store Schedule I's and Schedule J line 24's answers (4c), through the session's own
    relation.

    The record is made if missing. A None removes the key (unanswered), and an unknown key raises
    KeyError, as the record's own merge does. Never a fresh query, so the session a test holds
    never reads a stale copy.
    """
    record = getattr(session, "schedule_i_answers", None) or ScheduleIAnswers(session=session)
    record.merge(answers)
    record.save()
    return record


def answer_intentions(
    session, secured: dict | None = None, leases: dict | None = None
) -> IntentionAnswers:
    """Store Form 108's answers (4e), through the session's own relation, as a session save
    would: each top key given replaces its object (`{}` clears it, None leaves it alone), keyed
    by the debt's or lease's id as a string, then the ids out of scope are dropped (R-PRUNE), so
    build the rows first. The scope is _save_intention_answers' own: the confirmed secured
    debts and the leases Form 108 asks about.
    """
    record = getattr(session, "intention_answers", None) or IntentionAnswers(session=session)
    given = (("secured", secured), ("leases", leases))
    sent = {key: value for key, value in given if value is not None}
    secured_ids = {d.pk for d in session.debts.confirmed() if d.is_secured}
    lease_ids = {c.pk for c in session.executory_contracts.all() if is_form_108_lease(c)}
    record.merge(sent, secured_ids, lease_ids)
    record.save()
    return record


def answer_financial_affairs(session, **answers) -> FinancialAffairsAnswers:
    """Store Form 107 lines 1-12's answers (4f-i), through the session's own relation, as a
    session save would: each key given replaces its value (None removes it), picked debt ids
    that name no confirmed debt are dropped (R-9) and the line 4 year label follows its amounts
    (R-4), so build the debts first. There is no default.

    Line 6's answer travels with its branch (R-5, R-47): an `l6_answer` given alone takes the
    branch of the stored Form 101 line 16 answer (`ValueError` with none), `l6_answer=None`
    alone removes the branch too, and an `l6_branch` given alone is a `ValueError`.
    """
    if "l6_branch" in answers and "l6_answer" not in answers:
        raise ValueError("l6_branch travels with l6_answer")
    if "l6_answer" in answers and "l6_branch" not in answers:
        if answers["l6_answer"] is None:
            answers["l6_branch"] = None
        else:
            petition = getattr(session, "petition_answers", None)
            stored = petition.get_answers() if petition is not None else {}
            branch = branch_of(stored.get("debt_nature"))
            if branch is None:
                raise ValueError("answer debt_nature first")
            answers["l6_branch"] = branch
    record = getattr(session, "financial_affairs", None) or FinancialAffairsAnswers(session=session)
    record.merge(answers, {d.pk for d in session.debts.confirmed()}, fill_date().year)
    record.save()
    return record


def answer_property_affairs(session, **answers) -> PropertyAffairsAnswers:
    """Store Form 107 lines 13-28's answers (4g-i) through the session's own relation, as a
    session save would: each key given replaces its value, and None removes it. There is no
    default."""
    record = getattr(session, "property_affairs", None) or PropertyAffairsAnswers(session=session)
    record.merge(answers)
    record.save()
    return record


def answer_exemptions(
    session,
    *,
    line_1: str | None = "state_and_federal",
    line_3: str | None = "no",
    line_3_1: str | None = None,
    no_claims: bool | None = None,
    # DRAFT: counsel C-45
    funds_available: str | None = "no",
) -> ExemptionAnswers:
    """Store Schedule C's page answers (3g1), through the session's own relation. The defaults
    finish the page: line 1 answered, line 3 No, and "I'm not claiming any property as exempt"
    only while the session has no claim (the API refuses both together); with claims it is
    False, the column's unanswered. An explicit no_claims wins. Form 101 line 17's estimate
    defaults to "no" and is written on every call, as the other keys are:
    answer_household(exemptions={"funds_available": None}) is the opt-out, and a later call to
    either builder resets it to "no", so a test of the refusal opts out in its last call."""
    row = getattr(session, "exemption_answers", None) or ExemptionAnswers(session=session)
    if no_claims is None:
        no_claims = not session.exemption_claims.exists()
    row.line_1 = line_1
    row.line_3 = line_3
    row.line_3_1 = line_3_1
    row.funds_available = funds_available
    row.no_claims = no_claims
    row.save()
    return row


MEANS_DEBT_ANSWERS = MappingProxyType(
    {"payments_left": "60_or_more", "payment_changes": "no", "taxes_or_insurance": "no"}
)


def answer_means_test(
    session, *, debts: Mapping = MappingProxyType({}), **over
) -> MeansTestAnswers:
    """Store every Form 122A-2 page answer (3h2), through the session's own relation. These are
    test answers, not defaults the app ever offers.

    The defaults answer No (or "0.00") to every question; line 3 and the spouse's two
    questions are answered only under married_together, and Vehicle 1 and 2 are left unset.
    Each call writes every default again, and each counted secured debt's, before `over` (a
    page key, replacing its answer whole; None stores null) and `debts` ({debt pk: per-debt
    answers}, merged over that debt's defaults), so pass the whole of both each time.

    The two spouse id counters move past every `spouse-N` ref stored. An unknown page key
    raises KeyError, and so does a `debts` key naming no counted debt or a per-debt key not
    in PER_DEBT_KEYS, before anything is written.
    """
    rows = vehicle_rows(session)
    counted = counted_debts(session)
    if any(pk not in {debt.pk for debt in counted} for pk in debts):
        raise KeyError("debts names a debt the page doesn't ask about.")
    if any(key not in PER_DEBT_KEYS for answers in debts.values() for key in answers):
        raise KeyError("debts names a per-debt answer the page doesn't ask.")
    income = getattr(session, "income_info", None)
    together = getattr(income, "marital_status", None) == "married_together"
    answers = {
        "line_3_answer": "no" if together else None,
        "spouse_vehicles_answer": "no" if together else None,
        "spouse_loans_answer": "no" if together else None,
        "vehicle_claims": {f"asset-{row.pk}": "no" for row in rows},
        "line_15_answer": "no",
        "line_22_answer": "no",
        "line_25_answer": "no",
        **{f"line_{n}_answer": "no" for n in range(26, 32)},
        **{f"line_{n}": "0.00" for n in (16, 17, 18, 19, 20, 21, 23)},
        "line_34_answer": "no",
        "line_36_answer": "no",
        "line_43_answer": "no",
    }
    record = getattr(session, "means_test_answers", None) or MeansTestAnswers(session=session)
    record.merge(answers | over)
    # a stored spouse row keeps its ref, so the next one a test sends starts past every stored ref
    stored = record.get_answers()
    for list_key, counter in (
        ("spouse_vehicles", "next_spouse_vehicle_id"),
        ("spouse_loans", "next_spouse_loan_id"),
    ):
        numbers = [
            int(row["ref"].removeprefix("spouse-"))
            for row in stored.get(list_key) or []
            if str(row.get("ref", "")).startswith("spouse-")
        ]
        setattr(record, counter, max([getattr(record, counter), *(n + 1 for n in numbers)]))
    record.debts_answered_on = fill_date().isoformat()
    record.save()
    for debt in counted:
        per_debt = {key: MEANS_DEBT_ANSWERS.get(key) for key in PER_DEBT_KEYS}
        per_debt |= debts.get(debt.pk, {})
        row = getattr(debt, "means_answers", None) or SecuredDebtAnswers(debt=debt)
        for key, value in per_debt.items():
            if key in ("total_60_months", "cure") and value is not None:
                value = Decimal(str(value))
            setattr(row, key, value)
        row.save()
    return record


DEMO_ADDRESS = {
    "street_address": "1 Demo Street",
    "city": "Demoville",
    "state": "IL",
    "zip_code": "60601",
}


def _claim_answers_row(session, *, create: bool) -> ClaimAnswers | None:
    """The session's ClaimAnswers through its own relation, never a fresh query, so the
    session a test holds never reads a stale copy. create=True makes a missing row."""
    row = getattr(session, "claim_answers", None)
    if row is None and create:
        row = ClaimAnswers(session=session)
        session.claim_answers = row
    return row


def _merge_claim_answers(session, **sent) -> ClaimAnswers:
    row = _claim_answers_row(session, create=True)
    row.merge(sent)
    row.save()
    return row


def answer_claims(
    session,
    *,
    no_debts: bool | None = None,
    contracts_answer: str | None = "no",
    codebtors_answer: str | None = "no",
    community_lived: str | None = "no",
    **more,
) -> ClaimAnswers:
    """Store the filer's claim answers (3c3): by default no contracts, no codebtors and no
    community property state, and no_debts unanswered. A None clears an answer.

    Call it after the rows a test builds, as answer_household is.
    """
    return _merge_claim_answers(
        session,
        no_debts=no_debts,
        contracts_answer=contracts_answer,
        codebtors_answer=codebtors_answer,
        community_lived=community_lived,
        **more,
    )


def complete_debt(session, **over) -> DebtInfo:
    """A confirmed, unsecured credit card debt with every answer a gap could ask for.

    Overridable by field. lien and claim_status are Python values, dumped here;
    notice_parties goes through store_notice_parties. A session that says it has no debts
    stops saying so (when it has a ClaimAnswers row).
    """
    fields = {
        "creditor_name": "Demo Card Services",
        "debt_type": "credit_card",
        "amount_owed": Decimal("500.00"),
        **DEMO_ADDRESS,
        "claim_status": [],
        "offset_answer": "no",
        "priority_answer": "no",
        "notice_parties": [],
        "is_draft": False,
        "is_secured": False,
    } | over
    notice_parties = fields.pop("notice_parties")
    for key in DebtInfo.JSON_ANSWERS:
        if fields.get(key) is not None:
            fields[key] = json.dumps(fields[key])
    debt = DebtInfo(session=session, **fields)
    debt.store_notice_parties(notice_parties)
    debt.save()
    row = _claim_answers_row(session, create=False)
    if row is not None:
        row.merge({"no_debts": None})
        row.save()
    return debt


def complete_contract(session, **over) -> ExecutoryContract:
    """A residential lease with every answer, which also answers Yes to "any contracts"."""
    fields = {
        "counterparty_name": "Demo Property Management LLC",
        **DEMO_ADDRESS,
        "contract_type": "lease",
        "lease_kind": "residential",
        "description": "Apartment lease",
        "owes_now": "no",
    } | over
    contract = ExecutoryContract.objects.create(session=session, **fields)
    _merge_claim_answers(session, contracts_answer="yes")
    return contract


def complete_codebtor(session, links=None, **over) -> Codebtor:
    """A codebtor on the session's first debt (build it first, with complete_debt), which also
    answers Yes to "any codebtors". links is a list of {kind, id}, dumped here."""
    if links is None:
        links = [{"kind": "debt", "id": session.debts.order_by("pk").first().pk}]
    fields = {"name": "Demo Codebtor", **DEMO_ADDRESS} | over
    codebtor = Codebtor.objects.create(session=session, links=json.dumps(links), **fields)
    _merge_claim_answers(session, codebtors_answer="yes")
    return codebtor


def linked_row(session, line, lives_here=None, description="Demo item") -> AssetInfo:
    """An A/B row on a line with its "Do you live here?" answer (3c4's payment mapping)."""
    row = AssetInfo(session=session, ab_line=line, description=description)
    row.set_details({"lives_here": lives_here})
    row.save()
    return row


def linked_loan(session, row, payment, **over) -> DebtInfo:
    """A secured debt on a row, paying the given monthly figure."""
    return complete_debt(
        session,
        **(
            {
                "is_secured": True,
                "secured_by": row,
                "monthly_payment": Decimal(payment),
                "collateral_description": "Demo",
                "lien": {"kinds": ["agreement"], "other": ""},
            }
            | over
        ),
    )


def linked_lease(session, row, payment, **over) -> ExecutoryContract:
    """A vehicle lease on a row, paying the given monthly figure."""
    return complete_contract(
        session,
        **(
            {"lease_kind": "vehicle", "vehicle_asset": row, "monthly_payment": Decimal(payment)}
            | over
        ),
    )
