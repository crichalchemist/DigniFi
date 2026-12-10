"""Tests for factual derivations and section predicates."""

import json
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from django.conf import settings
from django.contrib.auth import get_user_model

from apps.districts.models import District
from apps.eligibility.cmi import IncomeStepGap
from apps.forms.services.derivations import DERIVATIONS, PREDICATES, RULE_FIXES
from apps.intake.models import DebtorInfo, IncomeInfo, IntakeSession
from apps.intake.tests.builders import answer_household

User = get_user_model()

HOUSEHOLD_LIST = (
    "List the people in your home and the people you support on the Income step, "
    "or tell us no one does."
)
# Lives with the filer, not claimed or supported.
ROOMMATE_29 = {
    "relationship": "roommate",
    "age": 29,
    "lives_with_you": True,
    "claimed_or_supported": False,
}


@pytest.fixture
def session(db):
    user = User.objects.create_user(username="testuser", password="pw")
    d = District.objects.create(
        code="ilnd",
        name="Northern District of Illinois",
        court_name="x",
        state="IL",
    )
    s = IntakeSession.objects.create(user=user, district=d, status="completed", current_step=9)
    DebtorInfo.objects.create(
        session=s,
        first_name="Maria",
        middle_name="",
        last_name="Torres",
        ssn="000-00-0000",
        date_of_birth=date(1985, 6, 1),
        phone="555-0100",
        email="maria@example.com",
        street_address="123 Main St",
        city="Chicago",
        state="IL",
        zip_code="60601",
        household_size=3,
    )
    return s


def test_full_name_collapses_blank_middle(session):
    assert DERIVATIONS["full_name"](session) == "Maria Torres"


def test_full_name_includes_middle(session):
    session.debtor_info.middle_name = "A."
    session.debtor_info.save()
    assert DERIVATIONS["full_name"](session) == "Maria A. Torres"


def test_family_size_counts_the_filer_and_everyone_at_home_not_the_old_box(session):
    IncomeInfo.objects.create(session=session, monthly_gross_wages=Decimal("100.00"))
    answer_household(session, members=[ROOMMATE_29])
    assert DERIVATIONS["family_size"](session) == "2"


def test_family_size_refuses_until_the_household_list_is_answered(session):
    # no Household: the list was never answered
    with pytest.raises(IncomeStepGap) as refused:
        DERIVATIONS["family_size"](session)
    assert (str(refused.value), refused.value.step) == (HOUSEHOLD_LIST, "income_info")


def test_the_fixed_combined_label_is_gone():
    # 6d and 15d print the filer's own Specify text; no rule prints words the filer didn't type.
    from apps.forms.services import derivations

    assert not hasattr(derivations, "_expense_label")
    source = Path(derivations.__file__).read_text(encoding="utf-8")
    assert "Utilities (combined)" not in source
    assert "Insurance (combined)" not in source


def _schema_reads():
    rules, predicates = set(), set()

    def walk(node):
        if isinstance(node, dict):
            if isinstance(node.get("rule"), str):
                rules.add(node["rule"])
            if isinstance(node.get("conditional_on"), str):
                predicates.add(node["conditional_on"])
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)

    for path in sorted(Path(settings.FORM_SCHEMAS_DIRECTORY).glob("*.json")):
        if not path.name.endswith(".limits.json"):
            walk(json.loads(path.read_text()))
    return rules, predicates


def test_every_registered_rule_and_predicate_is_read_by_a_form():
    rules, predicates = _schema_reads()
    assert (set(DERIVATIONS) - rules, set(PREDICATES) - predicates) == (set(), set())


def test_district_name(session):
    assert DERIVATIONS["district_name"](session) == "Northern District of Illinois"


# ---------------------------------------------------------------------------
# Income rules read the Income step's ten amounts (forms step 2 spec §5.5, §7.7)
# ---------------------------------------------------------------------------

# Each source gets a distinct power of two, so every sum of sources is unique and a rule
# that reads the wrong source, or adds one too many, returns a different figure.
TEN_SOURCES = {
    "monthly_gross_wages": Decimal("1.00"),
    "monthly_overtime": Decimal("2.00"),
    "monthly_tips": Decimal("4.00"),
    "monthly_interest_and_dividends": Decimal("8.00"),
    "monthly_pension": Decimal("16.00"),
    "monthly_social_security": Decimal("32.00"),
    "monthly_unemployment": Decimal("64.00"),
    "monthly_child_support": Decimal("128.00"),
    "monthly_alimony": Decimal("256.00"),
    "monthly_other_income": Decimal("512.00"),
}

# The legacy net rental figure, still read by the rental rules until Tasks 12-13 remove them.
LEGACY_RENTAL = {"monthly_rental_income": Decimal("1024.00")}
AMOUNTS = {**TEN_SOURCES, **LEGACY_RENTAL}

# The rules switched in 2a commit 4 or created in 2b, with the sources each one adds up
# (spec §6.2's "Returns"). Moved rules keep names that describe their old lines (§6.1).
SWITCHED_RULES = {
    "cmi": [field for field in TEN_SOURCES if field != "monthly_social_security"],
    "filer_cmi": [field for field in TEN_SOURCES if field != "monthly_social_security"],
    "schedule_i_net_wages_debtor1": ["monthly_gross_wages", "monthly_tips"],
    "schedule_i_interest_debtor1": ["monthly_interest_and_dividends"],
    "schedule_i_take_home_pay_debtor1": ["monthly_gross_wages", "monthly_tips", "monthly_overtime"],
    "schedule_i_child_support_debtor1": ["monthly_child_support", "monthly_alimony"],
    "schedule_i_unemployment_debtor1": ["monthly_unemployment"],
    "schedule_i_social_security_debtor1": ["monthly_social_security"],
    "schedule_i_pension_debtor1": ["monthly_pension"],
    "schedule_i_other_income_debtor1": ["monthly_other_income"],
    "schedule_i_overtime_debtor1": ["monthly_overtime"],
    "schedule_i_gross_income_debtor1": ["monthly_gross_wages", "monthly_tips", "monthly_overtime"],
    "schedule_i_other_income_total_debtor1": [
        "monthly_interest_and_dividends",
        "monthly_child_support",
        "monthly_alimony",
        "monthly_unemployment",
        "monthly_social_security",
        "monthly_pension",
        "monthly_other_income",
    ],
    "line1_wages": ["monthly_gross_wages", "monthly_tips", "monthly_overtime"],
    "line6b_child_support_alimony": ["monthly_child_support"],
    "line6a_unemployment": ["monthly_unemployment"],
    "line5a_pension_retirement": ["monthly_pension"],
    "line7_other_income": ["monthly_other_income"],
    "line7_interest_and_dividends": ["monthly_interest_and_dividends"],
    "line3_alimony": ["monthly_alimony"],
    # Schedule I lines 10 and 12 and Schedule J 23a, which copies line 12: Social Security
    # included (C1). With no line 11 answer, line 12 adds nothing to line 10 (4c-R3).
    "schedule_i_income_total": list(TEN_SOURCES),
    "schedule_i_income_total_debtor1": list(TEN_SOURCES),
    "schedule_i_line_12": list(TEN_SOURCES),
    "schedule_j_total_income": list(TEN_SOURCES),
}


@pytest.mark.parametrize("rule,sources", list(SWITCHED_RULES.items()))
def test_each_switched_income_rule_returns_its_own_sources_figure(session, rule, sources):
    IncomeInfo.objects.create(session=session, **AMOUNTS)

    expected = sum((AMOUNTS[field] for field in sources), Decimal("0"))
    assert DERIVATIONS[rule](session) == f"{expected:.2f}"


ASKED_RULES = [rule for rule in SWITCHED_RULES if rule not in ("cmi", "filer_cmi")]


@pytest.mark.parametrize("rule", ASKED_RULES)
def test_an_asked_line_left_blank_prints_0_00_on_schedule_i_and_122a1(session, rule):
    # Every other source was given, so the rule must not borrow one of them (§9.6, Q27).
    given = {f: a for f, a in AMOUNTS.items() if f not in SWITCHED_RULES[rule]}
    IncomeInfo.objects.create(session=session, **given)

    assert DERIVATIONS[rule](session) == "0.00"


@pytest.mark.parametrize("rule", [rule for rule in SWITCHED_RULES if rule != "cmi"])
def test_an_income_source_typed_as_zero_prints_zero(session, rule):
    IncomeInfo.objects.create(session=session, **{field: Decimal("0") for field in AMOUNTS})

    assert DERIVATIONS[rule](session) == "0.00"


SPOUSE_AT_HOME = {
    "relationship": "spouse",
    "age": 45,
    "lives_with_you": True,
    "claimed_or_supported": True,
    "spouse_is_dependent": False,
}
# Each spouse rule and the filer rule it mirrors: the same sources, the spouse's row.
SPOUSE_TWINS = {
    "line1_wages_spouse": "line1_wages",
    "line3_alimony_spouse": "line3_alimony",
    "line6b_child_support_alimony_spouse": "line6b_child_support_alimony",
    "line6a_unemployment_spouse": "line6a_unemployment",
    "line5a_pension_retirement_spouse": "line5a_pension_retirement",
    "line7_other_income_spouse": "line7_other_income",
    "line7_interest_and_dividends_spouse": "line7_interest_and_dividends",
    "spouse_cmi": "filer_cmi",
    **{
        f"schedule_i_{n}_spouse": f"schedule_i_{n}_debtor1"
        for n in (
            "net_wages",
            "overtime",
            "gross_income",
            "interest",
            "take_home_pay",
            "child_support",
            "unemployment",
            "social_security",
            "pension",
            "other_income",
            "other_income_total",
            "income_total",
        )
    },
}


def _spouse_at_home(session, marital_status="married_together", **spouse):
    # The filer's ten are typed $0, so a spouse rule reading the filer's row prints 0.00.
    IncomeInfo.objects.create(session=session, **dict.fromkeys(AMOUNTS, Decimal("0")))
    answer_household(
        session, marital_status=marital_status, members=[SPOUSE_AT_HOME], spouse_income=spouse
    )
    # The builder stores the ten only; the legacy rental figure goes on the row after it.
    row = session.spouse_income
    row.monthly_rental_income = spouse.get("monthly_rental_income")
    row.save()


@pytest.mark.parametrize("rule,twin", list(SPOUSE_TWINS.items()))
def test_a_spouse_at_home_prints_their_own_figure_on_each_line_the_filer_does(session, rule, twin):
    _spouse_at_home(session, **AMOUNTS)
    expected = sum((AMOUNTS[f] for f in SWITCHED_RULES[twin]), Decimal("0"))
    assert DERIVATIONS[rule](session) == f"{expected:.2f}"


@pytest.mark.parametrize("rule", [r for r in SPOUSE_TWINS if r != "spouse_cmi"])
def test_a_spouse_at_home_prints_0_00_on_an_asked_line_left_blank_on_schedule_i_and_122a1(
    session, rule
):
    _spouse_at_home(
        session,
        **{f: a for f, a in AMOUNTS.items() if f not in SWITCHED_RULES[SPOUSE_TWINS[rule]]},
    )
    assert DERIVATIONS[rule](session) == "0.00"


@pytest.mark.parametrize("rule", list(SPOUSE_TWINS))
def test_a_spouse_source_typed_as_zero_prints_zero(session, rule):
    _spouse_at_home(session, **dict.fromkeys(AMOUNTS, Decimal("0")))
    assert DERIVATIONS[rule](session) == "0.00"


@pytest.mark.parametrize("answer", ["married_separately", "not_married"])
@pytest.mark.parametrize("rule", list(SPOUSE_TWINS))
def test_a_spouse_not_at_home_prints_nothing_in_their_column(session, rule, answer):
    _spouse_at_home(session, marital_status=answer, **AMOUNTS)  # saved, not counted (§5.1)
    assert DERIVATIONS[rule](session) == ""


def test_an_income_sum_counts_an_empty_source_as_zero(session):
    # Alimony given, child support left empty: Schedule I's support line still prints.
    IncomeInfo.objects.create(session=session, monthly_alimony=Decimal("300.00"))

    assert DERIVATIONS["schedule_i_child_support_debtor1"](session) == "300.00"


@pytest.mark.parametrize(
    "other_income,named",
    [(Decimal("0.01"), "Other income"), (Decimal("0"), ""), (None, "")],
)
def test_other_income_is_named_only_when_the_filer_has_some(session, other_income, named):
    # 122A-1 line 10 asks what the other income is (Appendix E 5); Schedule I 8h uses
    # schedule_i_other_income_label.
    IncomeInfo.objects.create(
        session=session, monthly_gross_wages=Decimal("100.00"), monthly_other_income=other_income
    )

    assert DERIVATIONS["other_income_label"](session) == named


def test_other_income_is_not_named_before_the_filer_gives_any_income(session):
    assert DERIVATIONS["other_income_label"](session) == ""


def test_cmi_refuses_a_session_with_no_income_by_source(session):
    from apps.eligibility.cmi import IncomeNotSplit

    with pytest.raises(IncomeNotSplit):
        DERIVATIONS["cmi"](session)
    IncomeInfo.objects.create(session=session, monthly_income=json.dumps([2500] * 6))
    with pytest.raises(IncomeNotSplit):
        DERIVATIONS["cmi"](session)


def test_the_rental_rules_are_gone():
    gone = {
        "schedule_i_rental_debtor1",
        "schedule_i_rental_spouse",
        "line3_real_property_income",
        "line3_real_property_income_spouse",
    }
    assert gone & (DERIVATIONS.keys() | RULE_FIXES.keys()) == set()


# Each rule that reads the filer's own identity from DebtorInfo, one per way it is read (4c-R11):
# a column as it is, a digit of the SSN, a street's Street box and a header's name part.
IDENTITY_RULES = (
    "first_name",
    "middle_name",
    "last_name",
    "city",
    "state",
    "zip_code",
    "phone",
    "email",
    "ssn_last4_digit_1",
    "home_street",
    "header_last_name",
)
IDENTITY_COLUMNS = (
    "first_name",
    "middle_name",
    "last_name",
    "city",
    "state",
    "zip_code",
    "phone",
    "email",
    "ssn",
    "street_address",
)


@pytest.mark.parametrize("rule", IDENTITY_RULES)
def test_an_identity_box_with_no_value_prints_blank_not_none(session, rule):
    # A box the filer left empty prints nothing, never the word "None" (4c-R11).
    for column in IDENTITY_COLUMNS:
        setattr(session.debtor_info, column, None)
    assert DERIVATIONS[rule](session) == ""


@pytest.mark.parametrize("rule", IDENTITY_RULES)
def test_an_identity_rule_on_a_session_without_debtor_info_raises(session, rule):
    # Complete refuses a session with no name and address, so a form reaching one is DigniFi's
    # defect: it fails loudly instead of printing a blank identity (4c-R11).
    bare = IntakeSession.objects.create(user=session.user, district=session.district)
    with pytest.raises(DebtorInfo.DoesNotExist):
        DERIVATIONS[rule](bare)
