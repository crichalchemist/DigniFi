# ruff: noqa: F811
"""The 122A-2 page reads and saves its answers for the filer alone, under the session's lock, and
a save reopens a completed intake, since Complete waits for this step (DIG-623)."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from apps.districts.means_standards import NO_MEANS_TEST_TABLE, NoMeansTestTable
from apps.eligibility.cmi import income_step_gaps
from apps.eligibility.means_lines import SUPP_OUTCOMES, MeansTableKeyMissing
from apps.forms import registry
from apps.forms.tests.test_means_hold import (  # noqa: F401, F811
    above,
    district,
    session_with_debtor,
    user,
)
from apps.intake.claims import NAMELESS_DEBT
from apps.intake.means_page import (
    DEBT_NAMED_TWICE,
    NOT_A_COUNTED_DEBT,
    NOT_A_LINE_11_VEHICLE,
    NOT_AN_OPEN_DEBT,
)
from apps.intake.means_test import (
    ANSWER_KEYS,
    MEANS_EXPLANATION_LETTER,
    MEANS_EXPLANATION_TOO_LONG,
    MEANS_GAP_PAYMENTS_LEFT,
    MEANS_GAP_SPOUSE_LOAN_SECURED_BY,
    MEANS_LETTER,
    MEANS_TOO_LONG,
)
from apps.intake.models import (
    IntakeSession,
    MeansTestAnswers,
    SecuredDebtAnswers,
)
from apps.intake.petition import GATE_DEBT_NATURE
from apps.intake.tests.builders import (
    answer_household,
    answer_means_test,
    answer_petition,
    complete_debt,
    finish_intake,
    linked_loan,
    linked_row,
)
from apps.intake.tests.test_means_test_serializer import (
    _HIDDEN_BOXES,
    _UNFIT_CREDITOR,
    _UNFIT_DESCRIPTION,
)

User = get_user_model()

STAMP = "2026-10-16"
STALE = "2026-09-30"
# the calculator's lines for the `filer` fixture with every page answer "No" (line 35 is skipped:
# the fixture has no priority debt past due, so it reads null; see
# test_line_35s_figure_is_the_past_due_total_the_filer_entered for a figure)
EXPECTED_LINES = {"line_7g": "90.00", "line_8": "691.00", "line_35": None, "line_39c": "5074.00"}


@dataclass
class Filer:
    client: APIClient
    session: IntakeSession
    car: object
    loan: object


@pytest.fixture
def filer(user, above):
    client = APIClient()
    client.force_authenticate(user=user)
    car = linked_row(above, "3", description="Demo car")
    loan = linked_loan(above, car, Decimal("450.00"), creditor_name="Demo Auto Finance")
    return Filer(client, above, car, loan)


def _url(session):
    return f"/api/intake/sessions/{session.pk}/means-test/"


def _get(filer):
    return filer.client.get(_url(filer.session))


def _put(filer, body):
    return filer.client.put(_url(filer.session), body, format="json")


def _fresh(session):
    return IntakeSession.objects.get(pk=session.pk)


def _stored(session):
    """Everything the endpoint stores, read fresh, for a 'nothing changed' check."""
    record = MeansTestAnswers.objects.filter(session=session).first()
    per_debt = sorted(
        (
            row.debt_id,
            row.payments_left,
            row.payment_changes,
            row.total_60_months,
            row.taxes_or_insurance,
            row.necessary_for_support,
            row.cure,
        )
        for row in SecuredDebtAnswers.objects.filter(debt__session=session)
    )
    return (
        (
            None
            if record is None
            else (
                record.answers,
                record.debts_answered_on,
                record.next_spouse_vehicle_id,
                record.next_spouse_loan_id,
            )
        ),
        per_debt,
    )


def _answered_on(session):
    return MeansTestAnswers.objects.get(session=session).debts_answered_on


def _set_answered_on(session, day):
    record = MeansTestAnswers.objects.get(session=session)
    record.debts_answered_on = day
    record.save()


def _debt_body(loan, **over):
    return {
        "id": loan.pk,
        "payments_left": "60_or_more",
        "payment_changes": "no",
        "total_60_months": None,
        "taxes_or_insurance": "no",
        "necessary_for_support": None,
        "cure": None,
    } | over


def _stored_loan(**over):
    """A spouse loan as the record stores it (strings), not as a PUT sends it."""
    return {
        "ref": "spouse-1",
        "on_amounts_owed": "no",
        "debt": None,
        "creditor": "Demo Lender",
        "secured_by": "home",
        "property": None,
        "payment": "100.00",
        "payments_left": "12",
        "payment_changes": "no",
        "total_60_months": "3600.00",
        "taxes_or_insurance": "no",
        "necessary_for_support": None,
        "cure": None,
    } | over


def _sent_loan(**over):
    """The same loan as a PUT sends it."""
    return _stored_loan(payments_left=12) | over


def _put_body(page):
    """What the page sends back from a GET (Task 10's toPutBody): every key of `answers`, and
    each of `debts` as its id and per-debt answers, nulls and all. The GET's display keys
    (ref, creditor, property, monthly_payment, secured_by, on_home) are refused on a PUT."""
    keys = (
        "payments_left",
        "payment_changes",
        "total_60_months",
        "taxes_or_insurance",
        "necessary_for_support",
        "cure",
    )
    return {
        **page["answers"],
        "debts": [{"id": debt["id"], **{key: debt[key] for key in keys}} for debt in page["debts"]],
    }


def _other_filers_rows(district):
    other = User.objects.create_user(username="otherfiler", password="pw")
    session = IntakeSession.objects.create(user=other, district=district, status="completed")
    car = linked_row(session, "3", description="Other car")
    loan = linked_loan(session, car, Decimal("100.00"))
    card = complete_debt(session)
    return other, session, car, loan, card


def _married(session, spouse_wages="0.00"):
    answer_household(
        session,
        marital_status="married_together",
        members=[
            {
                "relationship": "spouse",
                "age": 40,
                "lives_with_you": True,
                "claimed_or_supported": False,
                "spouse_is_dependent": False,
            }
        ],
        spouse_income={"monthly_gross_wages": Decimal(spouse_wages)},
    )


@pytest.mark.django_db
def test_an_above_median_filer_reads_their_vehicles_debts_and_every_answer_unanswered(filer):
    page = _get(filer).json()

    assert page["applies"] is True
    assert page["applies_gap"] is None
    assert page["married_together"] is False
    assert page["vehicles"] == [
        {"ref": f"asset-{filer.car.pk}", "name": "Demo car", "leased": False}
    ]
    assert page["debts"] == [
        {
            "id": filer.loan.pk,
            "ref": f"debt-{filer.loan.pk}",
            "creditor": "Demo Auto Finance",
            "property": "Demo car",
            "monthly_payment": "450.00",
            "secured_by": f"asset-{filer.car.pk}",
            "on_home": False,
            "payments_left": None,
            "payment_changes": None,
            "total_60_months": None,
            "taxes_or_insurance": None,
            "necessary_for_support": None,
            "cure": None,
        }
    ]
    assert set(page["answers"]) == set(ANSWER_KEYS)
    for key, value in page["answers"].items():
        if key in ("line_3_rows", "spouse_vehicles", "spouse_loans", "line_43_circumstances"):
            assert value == []
        elif key == "vehicle_claims":
            assert value == {}
        elif key == "vehicle_choice":
            assert value == [None, None]
        else:
            assert value is None, key
    assert page["debt_lines"] == {f"debt-{filer.loan.pk}": None}
    assert page["fill_date"] == "2026-10-16"
    assert page["debts_answered_on"] is None
    assert page["information"]["multiplier"] == "6.9"
    assert page["amounts_owed_loans"] == []
    assert page["gap"] == "Answer whether you claim an expense for Demo car."


@pytest.mark.django_db
def test_the_loans_line_shows_once_the_car_is_claimed(filer):
    reply = _put(filer, {"vehicle_claims": {f"asset-{filer.car.pk}": "yes"}})

    assert reply.status_code == 200
    assert reply.json()["debt_lines"] == {f"debt-{filer.loan.pk}": "13b"}


@pytest.mark.django_db
def test_a_below_median_filer_reads_applies_false(filer):
    income = filer.session.income_info
    income.monthly_gross_wages = Decimal("1000.00")
    income.save()

    page = _get(filer).json()

    assert page["applies"] is False
    assert page["applies_gap"] is None
    assert page["debt_lines"] is None
    assert page["information"] is None


@pytest.mark.django_db
@pytest.mark.parametrize(
    "answers",
    [
        {"debt_nature": "business"},
        {"debt_nature": "consumer", "disabled_veteran": "yes", "debts_on_duty": "yes"},
        {
            "debt_nature": "consumer",
            "disabled_veteran": "no",
            "reservist": "yes",
            "called_to_duty": "yes",
            "duty_category": "1",
        },
    ],
    ids=["not_consumer", "veteran_exemption", "military_exclusion"],
)
def test_the_page_doesnt_ask_a_non_consumer_or_excluded_filer(filer, answers):
    # Form 122A-1Supp takes Form 122A-2's place (D1), so the page has no question to ask and
    # replaces itself with the next page (4d-R12), above the median too.
    answer_petition(filer.session, **answers)

    page = _get(filer).json()

    assert page["outcome"] in SUPP_OUTCOMES
    assert page["applies"] is False
    assert page["gap"] is None
    assert page["open_on"] is None


@pytest.mark.django_db
def test_the_page_holds_continue_on_the_amounts_owed_question(filer):
    # While line 16 or a military question is open, the result waits on Amounts Owed (4d-R27):
    # the page's gap says so in the server's words and names that step, so Continue holds with
    # the real reason, never the page's own first question.
    answer_petition(filer.session, debt_nature=None, disabled_veteran=None, reservist=None)
    assert "debt_nature" not in filer.session.petition_answers.get_answers()
    unanswered = _get(filer).json()
    assert (unanswered["outcome"], unanswered["open_on"]) == ("cannot_work_out", "debts")
    assert unanswered["gap"] == GATE_DEBT_NATURE

    answer_petition(filer.session, debt_nature="consumer", disabled_veteran="yes", reservist="no")
    military = _get(filer).json()
    assert (military["outcome"], military["open_on"]) == ("cannot_work_out", "debts")
    assert military["gap"] == registry.FORM_122A2_MILITARY_OPEN

    answer_petition(filer.session, disabled_veteran="no")
    answered = _get(filer).json()
    assert answered["open_on"] is None
    assert answered["gap"] == "Answer whether you claim an expense for Demo car."


@pytest.mark.django_db
def test_an_unfinished_intake_gets_applies_null_with_the_income_steps_sentence(filer):
    answer_household(filer.session, members=None)
    sentence = str(income_step_gaps(_fresh(filer.session))[0])

    reply = _get(filer)

    assert reply.status_code == 200
    page = reply.json()
    assert page["applies"] is None
    assert page["applies_gap"] == sentence
    assert sentence
    assert page["debt_lines"] is None


@pytest.mark.django_db
def test_the_figures_beside_lines_follow_the_map(filer, monkeypatch):
    income = filer.session.income_info
    income.payroll_tax = Decimal("0")
    income.payroll_insurance = Decimal("620.00")
    income.payroll_support = None
    income.save()
    finish_intake(
        filer.session,
        childcare=Decimal("1200.00"),
        life_insurance=Decimal("0"),
    )

    info = _get(filer).json()["information"]

    assert info["schedule_i"]["you"]["5a"] == "0.00"
    assert info["schedule_i"]["you"]["5e"] == "620.00"
    assert "5f" not in info["schedule_i"]["you"]
    assert info["schedule_i"]["spouse"] is None
    assert info["schedule_j"]["8"] == "1200.00"
    assert "15a" not in info["schedule_j"]
    assert info["line_30_people"] == 1
    assert info["line_30_cap"] == "30.00"

    def no_table(on=None):
        raise NoMeansTestTable("IRS expense standards", date(2026, 10, 16))

    monkeypatch.setattr("apps.intake.means_page.read_tables", no_table)
    page = _get(filer).json()
    assert page["information"] is None
    assert page["information_gap"] == "no_table"
    assert page["applies"] is True


@pytest.mark.django_db
def test_the_page_is_sent_the_split_insurance_lines_and_not_vehicle_insurance(filer):
    # One distinct value in every mapped column, so a swapped key or column changes the dict.
    from apps.districts.dated_tables import fill_date
    from apps.districts.means_standards import section_104_in_force
    from apps.eligibility.means_inputs import read_tables

    _married(filer.session)
    income = _fresh(filer.session).income_info
    for n, column in enumerate(
        (
            "payroll_tax",
            "payroll_mandatory_retirement",
            "payroll_retirement_loan",
            "payroll_insurance",
            "payroll_support",
            "payroll_union_dues",
        ),
        start=1,
    ):
        setattr(income, column, Decimal(f"{n}.11"))
    income.save()
    spouse = _fresh(filer.session).spouse_income
    for n, column in enumerate(
        (
            "payroll_tax",
            "payroll_mandatory_retirement",
            "payroll_retirement_loan",
            "payroll_insurance",
            "payroll_support",
            "payroll_union_dues",
        ),
        start=1,
    ):
        setattr(spouse, column, Decimal(f"{n + 10}.22"))
    spouse.save()
    finish_intake(
        filer.session,
        food_and_groceries=Decimal("101.01"),
        childcare=Decimal("102.01"),
        clothing=Decimal("103.01"),
        medical_expenses=Decimal("104.01"),
        charitable_contributions=Decimal("105.01"),
        vehicle_insurance=Decimal("106.01"),
        insurance_not_deducted=Decimal("107.01"),
        taxes_not_deducted=Decimal("108.01"),
        child_support_paid=Decimal("109.01"),
        life_insurance=Decimal("110.01"),
        health_insurance=Decimal("111.01"),
        phone_internet_cable=Decimal("112.01"),
    )

    answer_means_test(filer.session)
    info = _get(filer).json()["information"]
    tables, _ = read_tables(fill_date())
    limits = section_104_in_force(fill_date())

    assert info["schedule_i"] == {
        "you": {
            "5a": "1.11",
            "5b": "2.11",
            "5d": "3.11",
            "5e": "4.11",
            "5f": "5.11",
            "5g": "6.11",
        },
        "spouse": {
            "5a": "11.22",
            "5b": "12.22",
            "5d": "13.22",
            "5e": "14.22",
            "5f": "15.22",
            "5g": "16.22",
        },
    }
    assert info["schedule_j"] == {
        "7": "101.01",
        "8": "102.01",
        "9": "103.01",
        "11": "104.01",
        "14": "105.01",
        "15a": "110.01",
        "15b": "111.01",
        "15d": "107.01",
        "16": "108.01",
        "18": "109.01",
    }
    assert "6c" not in info["schedule_j"]
    assert info["limits"]["unsecured"] == str(
        limits.chapter_13_unsecured_limit.quantize(Decimal("0.01"))
    )
    assert info["limits"]["secured"] == str(
        limits.chapter_13_secured_limit.quantize(Decimal("0.01"))
    )
    assert info["limits"]["unsecured"] != info["limits"]["secured"]
    assert info["line_15_cap"] == str(tables.public_transport.quantize(Decimal("0.01")))
    assert info["line_29_per_child"] == str(tables.education_per_child.quantize(Decimal("0.01")))
    # the calculator's own lines, pinned whole (values read off the worked-out page)
    assert {k: info[k] for k in ("line_7g", "line_8", "line_35", "line_39c")} == EXPECTED_LINES


@pytest.mark.django_db
def test_a_filer_with_no_expenses_row_has_no_schedule_j_figures(filer):
    assert _get(filer).json()["information"]["schedule_j"] == {}


@pytest.mark.django_db
def test_a_spouses_schedule_i_figures_show_only_under_married_together(filer):
    _married(filer.session)
    spouse = _fresh(filer.session).spouse_income
    spouse.payroll_union_dues = Decimal("12.00")
    spouse.save()

    page = _get(filer).json()

    assert page["applies_gap"] is None
    assert page["married_together"] is True
    assert page["information"]["schedule_i"]["spouse"] == {
        "5a": "0.00",  # answer_household stores payroll_tax $0 for the spouse too
        "5g": "12.00",
    }


@pytest.mark.django_db
def test_line_36s_totals_are_schedule_e_f_and_schedule_d(filer):
    complete_debt(
        filer.session,
        creditor_name="Demo Tax Office",
        debt_type="taxes",
        amount_owed=Decimal("3000.00"),
        priority_answer="taxes",
        priority_amount=Decimal("3000.00"),
        nonpriority_amount=Decimal("0.00"),
        past_due_amount=Decimal("3000.00"),
    )
    complete_debt(filer.session, amount_owed=Decimal("500.00"))
    answers = {
        "line_36_answer": "yes",
        "line_36_payment": "1000.00",
    }
    reply = _put(filer, answers).json()["information"]

    assert reply["totals"] == {"unsecured": "3500.00", "secured": "500.00"}
    assert reply["limits"]["effective_date"]
    assert reply["line_36_product"] == "69.00"


@pytest.mark.django_db
def test_a_save_sets_only_the_keys_sent_and_replies_with_the_page(filer):
    assert _stored(filer.session)[0] is None

    first = _put(filer, {"line_16": "12.00", "debts": [_debt_body(filer.loan, payments_left=5)]})

    assert first.status_code == 200
    body = first.json()
    # a first-ever save replies with the answers it just stored
    assert body["answers"]["line_16"] == "12.00"
    assert body["debts"][0]["payments_left"] == 5
    assert set(body) == set(_get(filer).json())

    assert _put(filer, {"line_17": "20.00"}).status_code == 200
    answers = _get(filer).json()["answers"]
    assert (answers["line_16"], answers["line_17"]) == ("12.00", "20.00")


@pytest.mark.django_db
def test_a_debts_only_save_creates_the_record(filer):
    assert _put(filer, {"debts": [_debt_body(filer.loan, payments_left=3)]}).status_code == 200

    assert MeansTestAnswers.objects.filter(session=filer.session).exists()


@pytest.mark.django_db
def test_a_save_reopens_a_completed_intake_because_complete_waits_for_this_step(filer):
    assert filer.session.status == "completed"

    assert _put(filer, {"line_16": "1.00"}).status_code == 200

    assert _fresh(filer.session).status == "in_progress"


@pytest.mark.django_db
def test_a_save_of_an_answer_equal_to_the_stored_one_still_reopens(filer):
    assert _put(filer, {"line_16": "1.00"}).status_code == 200
    IntakeSession.objects.filter(pk=filer.session.pk).update(status="completed")

    assert _put(filer, {"line_16": "1.00"}).status_code == 200

    assert _fresh(filer.session).status == "in_progress"


@pytest.mark.django_db
def test_an_empty_or_refused_save_reopens_nothing(filer):
    assert _put(filer, {}).status_code == 200
    assert _fresh(filer.session).status == "completed"

    refused = _put(filer, {"debts": [{**_debt_body(filer.loan), "id": 999999}]})
    assert refused.status_code == 400
    assert _fresh(filer.session).status == "completed"


@pytest.mark.django_db
def test_another_filers_session_is_not_found(filer, district):
    other = User.objects.create_user(username="intruder", password="pw")
    client = APIClient()
    client.force_authenticate(user=other)

    assert client.get(_url(filer.session)).status_code == 404
    assert client.put(_url(filer.session), {"line_16": "1.00"}, format="json").status_code == 404
    assert _stored(filer.session)[0] is None


@pytest.mark.django_db
def test_a_save_refuses_a_reference_to_a_row_that_isnt_this_sessions(filer, district):
    _, _, other_car, other_loan, other_card = _other_filers_rows(district)
    card = complete_debt(filer.session)
    other_ref = f"asset-{other_car.pk}"
    cases = [
        (
            {"debts": [_debt_body(other_loan)]},
            {"debts": {"0": {"id": [NOT_A_COUNTED_DEBT]}}},
        ),
        ({"debts": [_debt_body(card)]}, {"debts": {"0": {"id": [NOT_A_COUNTED_DEBT]}}}),
        (
            {"debts": [{**_debt_body(filer.loan), "id": 999999}]},
            {"debts": {"0": {"id": [NOT_A_COUNTED_DEBT]}}},
        ),
        (
            {"vehicle_claims": {other_ref: "yes"}},
            {"vehicle_claims": {other_ref: [NOT_A_LINE_11_VEHICLE]}},
        ),
        (
            {"spouse_loans": [{"ref": "new-1", "on_amounts_owed": "yes", "debt": filer.loan.pk}]},
            {"spouse_loans": {"0": {"debt": [NOT_AN_OPEN_DEBT]}}},
        ),
        (
            {"spouse_loans": [{"ref": "new-1", "on_amounts_owed": "yes", "debt": other_card.pk}]},
            {"spouse_loans": {"0": {"debt": [NOT_AN_OPEN_DEBT]}}},
        ),
        (
            {
                "spouse_loans": [
                    {"ref": "new-1", "on_amounts_owed": "yes", "debt": card.pk},
                    {"ref": "new-2", "on_amounts_owed": "yes", "debt": card.pk},
                ]
            },
            {"spouse_loans": {"1": {"debt": [DEBT_NAMED_TWICE]}}},
        ),
        (
            {"spouse_loans": [{"ref": "new-1", "on_amounts_owed": "no", "secured_by": other_ref}]},
            {"spouse_loans": {"0": {"secured_by": [NOT_A_LINE_11_VEHICLE]}}},
        ),
        (
            {"vehicle_choice": [other_ref, f"asset-{filer.car.pk}"]},
            {"vehicle_choice": [NOT_A_LINE_11_VEHICLE]},
        ),
        (
            {
                "spouse_vehicles": [{"ref": "spouse-7", "description": "Demo truck"}],
                "spouse_loans": [
                    {"ref": "new-1", "on_amounts_owed": "no", "secured_by": "spouse-7"}
                ],
            },
            {"spouse_loans": {"0": {"secured_by": [NOT_A_LINE_11_VEHICLE]}}},
        ),
    ]
    before = _stored(filer.session)

    for body, errors in cases:
        reply = _put(filer, body)
        assert reply.status_code == 400, body
        assert reply.json() == errors
        assert _stored(filer.session) == before


@pytest.mark.django_db
def test_a_spouse_loan_with_no_debt_is_never_refused(filer):
    typed = {
        "ref": "new-1",
        "on_amounts_owed": "no",
        "debt": None,
        "creditor": "Demo Lender",
        "secured_by": "home",
    }

    assert _put(filer, {"spouse_loans": [typed]}).status_code == 200
    second = {**typed, "ref": "new-2", "creditor": "Another Demo Lender"}
    assert _put(filer, {"spouse_loans": [typed, second]}).status_code == 200


@pytest.mark.django_db
def test_new_spouse_rows_get_ids_and_the_loans_naming_them_follow(filer):
    _married(filer.session)
    first = _put(
        filer,
        {
            "spouse_vehicles_answer": "yes",
            "spouse_vehicles": [
                {"ref": "new-2", "description": "Demo van", "leased": "no"},
                {"ref": "new-1", "description": "Demo truck", "leased": "no", "claimed": "yes"},
            ],
            "spouse_loans_answer": "yes",
            "spouse_loans": [
                {"ref": "new-1", "on_amounts_owed": "no", "secured_by": "new-1", "creditor": "A"}
            ],
            "vehicle_choice": ["new-1", f"asset-{filer.car.pk}"],
        },
    )

    assert first.status_code == 200
    answers = first.json()["answers"]
    # the rows come back in the order sent, each with its id
    assert [row["description"] for row in answers["spouse_vehicles"]] == ["Demo van", "Demo truck"]
    assert [row["ref"] for row in answers["spouse_vehicles"]] == ["spouse-1", "spouse-2"]
    assert answers["spouse_loans"][0]["ref"] == "spouse-1"
    assert answers["spouse_loans"][0]["secured_by"] == "spouse-2"
    assert answers["vehicle_choice"] == ["spouse-2", f"asset-{filer.car.pk}"]

    kept = _put(
        filer,
        {"spouse_vehicles": [{"ref": "spouse-2", "description": "Demo truck", "leased": "no"}]},
    )
    assert kept.json()["answers"]["spouse_vehicles"][0]["ref"] == "spouse-2"

    later = _put(
        filer, {"spouse_vehicles": [{"ref": "new-1", "description": "Demo bus", "leased": "no"}]}
    )
    # an id is never reused
    assert later.json()["answers"]["spouse_vehicles"][0]["ref"] == "spouse-3"


@pytest.mark.django_db
def test_changing_a_debt_answer_stamps_the_day(filer):
    answer_means_test(filer.session)
    _set_answered_on(filer.session, STALE)

    _put(filer, {"debts": [_debt_body(filer.loan, payments_left=12)]})
    assert _answered_on(filer.session) == STAMP

    _set_answered_on(filer.session, STALE)
    answer_means_test(filer.session, spouse_loans_answer="yes", spouse_loans=[_stored_loan()])
    _set_answered_on(filer.session, STALE)
    changed = _sent_loan(total_60_months="3700.00")
    assert _put(filer, {"spouse_loans": [changed]}).status_code == 200
    assert _answered_on(filer.session) == STAMP

    _set_answered_on(filer.session, STALE)
    # a new loan that sends no per-debt answer changes nothing
    bare = {"ref": "new-1", "on_amounts_owed": "no", "creditor": "Demo"}
    assert _put(filer, {"spouse_loans": [changed, bare]}).status_code == 200
    assert _answered_on(filer.session) == STALE

    # a new loan that sends one does
    answered = {**bare, "payments_left": 3}
    assert _put(filer, {"spouse_loans": [changed, answered]}).status_code == 200
    assert _answered_on(filer.session) == STAMP


@pytest.mark.django_db
def test_a_continue_that_changes_no_debt_answer_keeps_the_stale_notice(filer):
    answer_means_test(filer.session, spouse_loans_answer="yes", spouse_loans=[_stored_loan()])
    _set_answered_on(filer.session, STALE)
    same = _debt_body(filer.loan)

    assert _put(filer, {"debts": [same]}).status_code == 200
    assert _answered_on(filer.session) == STALE
    assert _put(filer, {"line_16": "5.00"}).status_code == 200
    assert _answered_on(filer.session) == STALE
    assert _put(filer, {"debts": [{"id": filer.loan.pk}]}).status_code == 200
    assert _answered_on(filer.session) == STALE
    # a spouse loan sent back as stored, and its amount typed without the cents
    assert _put(filer, {"spouse_loans": [_sent_loan()]}).status_code == 200
    assert _answered_on(filer.session) == STALE
    assert _put(filer, {"spouse_loans": [_sent_loan(total_60_months="3600")]}).status_code == 200
    assert _answered_on(filer.session) == STALE
    # a loan left out of the list changes nothing either
    assert _put(filer, {"spouse_loans": []}).status_code == 200
    assert _answered_on(filer.session) == STALE


@pytest.mark.django_db
def test_the_result_turns_once_the_last_input_under_39d_is_answered(filer):
    answer_means_test(filer.session, line_16=None)

    assert _get(filer).json()["outcome"] == "cannot_work_out"

    reply = _put(filer, {"line_16": "0.00"}).json()

    assert reply["outcome"] == "presumption"
    packet = filer.client.get(f"/api/forms/packet/?session={filer.session.pk}").json()
    assert packet["outcome"] == reply["outcome"]


@pytest.mark.django_db
def test_changing_the_spouse_vehicles_answer_to_no_saves_with_a_loan_still_naming_the_row(filer):
    _married(filer.session)
    stored = _stored_loan(on_amounts_owed="no", secured_by="spouse-1")
    answer_means_test(
        filer.session,
        spouse_vehicles_answer="yes",
        spouse_vehicles=[
            {"ref": "spouse-1", "description": "Demo truck", "leased": "no", "claimed": "yes"}
        ],
        spouse_loans_answer="yes",
        spouse_loans=[stored],
    )

    reply = _put(
        filer, {"spouse_vehicles_answer": "no", "spouse_loans": [_sent_loan(secured_by="spouse-1")]}
    )

    assert reply.status_code == 200
    assert _get(filer).json()["answers"]["spouse_loans"][0]["secured_by"] == "spouse-1"


@pytest.mark.django_db
def test_a_spouse_loan_row_replaces_the_stored_row_whole(filer):
    card = complete_debt(filer.session)
    answer_means_test(
        filer.session,
        spouse_loans_answer="yes",
        spouse_loans=[_stored_loan(on_amounts_owed="yes", debt=card.pk, secured_by="home")],
    )

    reply = _put(
        filer,
        {"spouse_loans": [{"ref": "spouse-1", "secured_by": f"asset-{filer.car.pk}"}]},
    )

    assert reply.status_code == 200
    loans = MeansTestAnswers.objects.get(session=filer.session).get_answers()["spouse_loans"]
    # nothing of the stored Yes survives, so no merged check of it is needed
    assert loans == [{"ref": "spouse-1", "secured_by": f"asset-{filer.car.pk}"}]


@pytest.mark.django_db
def test_answers_stay_stored_when_the_form_stops_applying(filer):
    answer_means_test(filer.session, line_16="123.00")
    before = _stored(filer.session)
    income = filer.session.income_info
    income.monthly_gross_wages = Decimal("1000.00")
    income.save()

    page = _get(filer).json()

    assert page["applies"] is False
    assert page["debt_lines"] is None
    assert page["answers"]["line_16"] == "123.00"
    assert _stored(filer.session) == before


@pytest.mark.django_db
def test_a_save_after_the_intake_changed_sends_back_what_the_get_gave_and_succeeds(filer):
    _married(filer.session)
    card = complete_debt(filer.session, creditor_name="Demo Card")
    car_ref = f"asset-{filer.car.pk}"
    answer_means_test(
        filer.session,
        vehicle_claims={car_ref: "yes"},
        vehicle_choice=[car_ref, "spouse-1"],
        spouse_vehicles_answer="yes",
        spouse_vehicles=[
            {"ref": "spouse-1", "description": "Demo truck", "leased": "no", "claimed": "yes"}
        ],
        spouse_loans_answer="yes",
        spouse_loans=[
            _stored_loan(on_amounts_owed="yes", debt=card.pk, secured_by="home", creditor=None)
        ],
        debts={
            filer.loan.pk: {"payments_left": "10", "total_60_months": "4500.00", "cure": "0.00"}
        },
    )
    # the filer then deletes the car and lists the card as secured
    filer.car.delete()
    card.is_secured = True
    card.save()

    page = _get(filer).json()
    assert page["answers"]["vehicle_claims"] == {}
    assert page["answers"]["vehicle_choice"] == [None, "spouse-1"]
    assert page["answers"]["spouse_loans"][0]["debt"] is None

    reply = _put(filer, _put_body(page))

    assert reply.status_code == 200, reply.content


@pytest.mark.django_db
def test_the_reply_names_the_servers_first_gap_and_none_once_every_answer_is_given(filer):
    reply = _put(filer, {"vehicle_claims": {f"asset-{filer.car.pk}": "yes"}})

    assert reply.status_code == 200
    assert reply.json()["gap"] == "Answer the question on line 15."

    answer_means_test(filer.session)
    assert _get(filer).json()["gap"] is None


@pytest.mark.django_db
def test_the_reply_names_the_line_3_cap_gap(filer):
    _married(filer.session, spouse_wages="1800.00")

    reply = _put(
        filer,
        {"line_3_answer": "yes", "line_3_rows": [{"purpose": "Demo", "amount": "1800.01"}]},
    )

    assert reply.status_code == 200
    page = reply.json()
    assert page["gap"] == (
        "Line 3 can't be more than $1,800.00, your spouse's income on Form 122A-1, Column B."
    )
    assert page["information"]["spouse_cmi"] == "1800.00"


@pytest.mark.django_db
def test_a_filer_whose_spouse_income_isnt_entered_is_sent_to_the_income_step_not_line_3s_cap(
    user, above
):
    client = APIClient()
    client.force_authenticate(user=user)
    spouse = {
        "relationship": "spouse",
        "age": 40,
        "lives_with_you": True,
        "claimed_or_supported": False,
        "spouse_is_dependent": False,
    }
    answer_household(above, marital_status="married_together", members=[spouse], spouse_income={})
    answer_means_test(
        above,
        line_3_answer="yes",
        line_3_rows=[{"purpose": "Demo", "amount": "5000.00"}],
    )
    sentence = str(income_step_gaps(_fresh(above))[0])

    reply = client.post(
        "/api/forms/generate/",
        {"session_id": above.pk, "form_type": "form_122a2"},
        format="json",
    )
    page = client.get(_url(above))

    assert sentence
    assert reply.status_code == 422
    assert reply.data["error"] == sentence
    assert reply.data["step"] == "income_info"
    assert page.status_code == 200
    assert page.json()["applies"] is None
    assert page.json()["applies_gap"] == sentence


@pytest.mark.django_db
def test_a_day_with_no_median_table_answers_200_with_the_tables_sentence(filer, monkeypatch):
    # the median table runs to March 31, 2027, and nothing starts after it
    monkeypatch.setattr("apps.districts.dated_tables._today", lambda: date(2027, 4, 1))

    reply = _get(filer)

    assert reply.status_code == 200
    page = reply.json()
    assert page["applies"] is None
    assert page["applies_gap"] == (
        "DigniFi doesn't have the income figures for today's date yet, so it can't "
        "prepare your forms. Please try again later."
    )
    assert page["gap"] is None


def _missing_key(*args, **kwargs):
    raise MeansTableKeyMissing("housing")


@pytest.mark.django_db
def test_a_means_table_key_the_set_lacks_in_the_routing_never_traps_the_step(filer, monkeypatch):
    monkeypatch.setattr("apps.intake.means_page.MeansTestCalculator.calculate", _missing_key)

    reply = _get(filer)

    assert reply.status_code == 200
    page = reply.json()
    assert page["applies"] is None
    assert page["applies_gap"] == NO_MEANS_TEST_TABLE
    assert page["gap"] is None


@pytest.mark.django_db
def test_a_means_table_key_the_set_lacks_beside_the_lines_never_holds_continue(filer, monkeypatch):
    monkeypatch.setattr("apps.intake.means_page._information", _missing_key)

    reply = _get(filer)

    assert reply.status_code == 200
    page = reply.json()
    assert page["applies"] is True
    assert page["information"] is None
    assert page["information_gap"] == "no_table"
    assert page["gap"] is None


@pytest.mark.django_db
def test_a_save_keeps_its_answers_when_the_reply_meets_a_table_key_the_set_lacks(
    filer, monkeypatch
):
    monkeypatch.setattr("apps.intake.means_page._information", _missing_key)

    reply = _put(filer, {"line_16": "12.00"})

    assert reply.status_code == 200
    assert reply.json()["information_gap"] == "no_table"
    assert _get(filer).json()["answers"]["line_16"] == "12.00"


@pytest.mark.django_db
def test_the_builder_moves_the_spouse_id_counters_past_every_ref_it_stores(filer):
    answer_means_test(
        filer.session,
        spouse_vehicles_answer="yes",
        spouse_vehicles=[
            {"ref": "spouse-3", "description": "Demo truck", "leased": "no", "claimed": "no"}
        ],
        spouse_loans_answer="yes",
        spouse_loans=[_stored_loan(ref="spouse-7")],
    )

    record = MeansTestAnswers.objects.get(session=filer.session)

    assert (record.next_spouse_vehicle_id, record.next_spouse_loan_id) == (4, 8)


# F1: the server measures only the boxes a row's own answers show; a refusal names its box.
@pytest.mark.django_db
@pytest.mark.parametrize("body", _HIDDEN_BOXES.values(), ids=_HIDDEN_BOXES.keys())
def test_a_box_the_page_hides_saves_whatever_its_words(filer, body):
    reply = _put(filer, body)

    assert reply.status_code == 200, reply.content


@pytest.mark.django_db
def test_rows_sent_without_their_answer_are_measured_under_the_stored_answer(filer):
    _married(filer.session)
    vehicle = {"spouse_vehicles": [{"ref": "new-1", "description": _UNFIT_DESCRIPTION}]}
    explanation = {"line_43_circumstances": [{"explanation": "Demo □"}]}
    answer_means_test(filer.session, spouse_vehicles_answer="yes", line_43_answer="yes")
    before = _stored(filer.session)

    refused = _put(filer, vehicle)
    assert refused.status_code == 400
    assert refused.json() == {"spouse_vehicles": {"0": {"description": [MEANS_TOO_LONG]}}}
    refused = _put(filer, explanation)
    assert refused.status_code == 400
    assert refused.json() == {
        "line_43_circumstances": {"0": {"explanation": [MEANS_EXPLANATION_LETTER]}}
    }
    assert _stored(filer.session) == before

    answer_means_test(filer.session, spouse_vehicles_answer="no", line_43_answer="no")
    assert _put(filer, vehicle).status_code == 200
    assert _put(filer, explanation).status_code == 200


@pytest.mark.django_db
def test_a_yes_sent_without_its_rows_measures_the_rows_stored_under_no(filer):
    _married(filer.session)
    loan = {"ref": "new-1", "on_amounts_owed": "no", "creditor": _UNFIT_CREDITOR}
    assert _put(filer, {"spouse_loans_answer": "no", "spouse_loans": [loan]}).status_code == 200
    before = _stored(filer.session)

    refused = _put(filer, {"spouse_loans_answer": "yes"})

    assert refused.status_code == 400
    assert refused.json() == {"spouse_loans": {"0": {"creditor": [MEANS_TOO_LONG]}}}
    assert _stored(filer.session) == before


# F1: the four fit checks the serializer used to run, now under the lock with the stored marital
# answer (DIG-513): a spouse's boxes and line 3's are measured only for a married together filer.
def _refusal_of(filer, data):
    """Marry the filer, PUT `data` and return the 400's body."""
    _married(filer.session)
    reply = _put(filer, data)
    assert reply.status_code == 400, reply.content
    return reply.json()


@pytest.mark.django_db
def test_a_line_3_purpose_too_long_for_its_box_is_refused(filer):
    errors = _refusal_of(
        filer, {"line_3_answer": "yes", "line_3_rows": [{"purpose": "Demo " * 30}]}
    )

    assert errors["line_3_rows"]["0"]["purpose"] == [MEANS_TOO_LONG]


@pytest.mark.django_db
def test_a_box_its_answers_show_is_measured_beside_it(filer):
    errors = _refusal_of(
        filer,
        {
            "spouse_vehicles_answer": "yes",
            "spouse_vehicles": [{"ref": "new-1", "description": _UNFIT_DESCRIPTION}],
            "spouse_loans_answer": "yes",
            "spouse_loans": [
                {
                    "ref": "new-2",
                    "on_amounts_owed": "no",
                    "creditor": _UNFIT_CREDITOR,
                    "secured_by": "home",
                    "property": _UNFIT_DESCRIPTION,
                }
            ],
        },
    )

    assert errors["spouse_vehicles"]["0"]["description"] == [MEANS_TOO_LONG]
    loan = errors["spouse_loans"]["0"]
    assert loan["creditor"] == [MEANS_TOO_LONG]
    assert loan["property"] == [MEANS_TOO_LONG]


@pytest.mark.django_db
def test_a_letter_the_form_cant_print_is_told_apart_from_a_box_too_small(filer):
    _married(filer.session)

    def sentence(creditor):
        reply = _put(
            filer,
            {
                "spouse_loans_answer": "yes",
                "spouse_loans": [{"ref": "new-1", "on_amounts_owed": "no", "creditor": creditor}],
            },
        )
        assert reply.status_code == 400, reply.content
        return reply.json()["spouse_loans"]["0"]["creditor"]

    assert sentence("Demo Lễ Bank") == [MEANS_LETTER]
    assert sentence(_UNFIT_CREDITOR) == [MEANS_TOO_LONG]
    # a letter is named first, even in words that are also too long
    assert sentence(_UNFIT_CREDITOR + " ễ") == [MEANS_LETTER]
    purpose = _put(
        filer, {"line_3_answer": "yes", "line_3_rows": [{"purpose": "Demo □ tax"}]}
    ).json()
    assert purpose["line_3_rows"]["0"]["purpose"] == [MEANS_LETTER]


@pytest.mark.django_db
def test_words_that_do_not_fit_a_box_the_loan_could_print_in_are_refused(filer):
    _married(filer.session)
    vehicle = _put(
        filer,
        {
            "spouse_vehicles_answer": "yes",
            "spouse_vehicles": [{"ref": "new-1", "description": "2019 Toyota Sienna LE minivan"}],
        },
    )
    assert vehicle.status_code == 400
    assert vehicle.json()["spouse_vehicles"]["0"]["description"] == [MEANS_TOO_LONG]
    loan = _put(
        filer,
        {
            "spouse_loans_answer": "yes",
            "spouse_loans": [
                {
                    "ref": "new-1",
                    "on_amounts_owed": "no",
                    "secured_by": "other",
                    "creditor": "Demo Prairie Credit Union of Illinois",
                    "property": "2019 Toyota Sienna LE minivan",
                }
            ],
        },
    )
    assert loan.status_code == 400
    row = loan.json()["spouse_loans"]["0"]
    assert row["creditor"] == [MEANS_TOO_LONG]
    assert row["property"] == [MEANS_TOO_LONG]


@pytest.mark.django_db
def test_a_together_filers_over_long_line_3_purpose_is_still_refused_under_the_lock(filer):
    errors = _refusal_of(
        filer, {"line_3_answer": "yes", "line_3_rows": [{"purpose": "Demo " * 30}]}
    )

    assert errors == {"line_3_rows": {"0": {"purpose": [MEANS_TOO_LONG]}}}


@pytest.mark.django_db
def test_a_not_married_filers_stale_line_3_rows_never_stick_a_save(filer):
    # the rows were typed while the filer was married; the Income step changed the answer since
    stale = [{"purpose": "Demo " * 30, "amount": "10.00"}]
    answer_means_test(filer.session, line_3_answer="yes", line_3_rows=stale)
    assert _fresh(filer.session).income_info.marital_status != "married_together"

    assert _put(filer, {"line_16": "0.00"}).status_code == 200
    reply = _put(filer, {"line_3_answer": "yes", "line_3_rows": stale})

    assert reply.status_code == 200, reply.content


@pytest.mark.django_db
def test_a_spouse_vehicle_link_survives_a_no_a_reload_and_a_save(filer):
    _married(filer.session)
    answer_means_test(
        filer.session,
        spouse_vehicles_answer="yes",
        spouse_vehicles=[
            {"ref": "spouse-1", "description": "Demo truck", "leased": "no", "claimed": "yes"}
        ],
        spouse_loans_answer="yes",
        spouse_loans=[_stored_loan(on_amounts_owed="no", secured_by="spouse-1")],
    )

    reply = _put(
        filer, {"spouse_vehicles_answer": "no", "spouse_loans": [_sent_loan(secured_by="spouse-1")]}
    )

    assert reply.status_code == 200, reply.content
    page = _get(filer).json()
    assert page["answers"]["spouse_loans"][0]["secured_by"] == "spouse-1"
    # what the reader and the gaps see is unchanged: under No the vehicle is gone, so the
    # loan's "What secures the loan?" is unanswered
    assert page["gap"] == MEANS_GAP_SPOUSE_LOAN_SECURED_BY.format(name="Demo Lender")
    again = _put(filer, _put_body(page))
    assert again.status_code == 200, again.content
    stored = MeansTestAnswers.objects.get(session=filer.session).get_answers()
    assert stored["spouse_loans"][0]["secured_by"] == "spouse-1"


@pytest.mark.django_db
def test_a_gap_names_a_debt_with_no_creditor_as_one_amount_owed(filer):
    filer.loan.creditor_name = ""
    filer.loan.save()
    answer_means_test(filer.session, debts={filer.loan.pk: {"payments_left": None}})

    gap = _get(filer).json()["gap"]

    assert gap == MEANS_GAP_PAYMENTS_LEFT.format(name=NAMELESS_DEBT)


# F2: rows typed before a No are kept, and change no line and raise no gap.
@pytest.mark.django_db
def test_circumstances_and_line_3_rows_saved_under_no_come_back(filer):
    circumstance = {
        "happened": "Demo happened",
        "change": "Demo change",
        "choices": "Demo choices",
        "papers": "Demo papers",
        "amount": "250.00",
        "explanation": "Demo explanation",
        "original_explanation": "Demo original",
    }
    row = {"purpose": "Demo tax debt", "amount": "40.00"}

    reply = _put(
        filer,
        {
            "line_3_answer": "no",
            "line_3_rows": [row],
            "line_43_answer": "no",
            "line_43_circumstances": [circumstance],
        },
    )

    assert reply.status_code == 200, reply.content
    answers = _get(filer).json()["answers"]
    assert answers["line_3_rows"] == [row]
    assert answers["line_43_circumstances"] == [circumstance]


@pytest.mark.django_db
def test_a_circumstance_saved_before_3h4_comes_back_without_the_key(filer):
    # An earlier filer's row has no original_explanation: the page reads it as it was stored, so
    # nothing claims a rewrite touched words that never met one
    before_3h4 = {
        "happened": "Demo happened",
        "change": "Demo change",
        "choices": "Demo choices",
        "papers": "Demo papers",
        "amount": "250.00",
        "explanation": "Demo explanation",
    }
    answer_means_test(filer.session, line_43_answer="yes", line_43_circumstances=[before_3h4])

    row = _get(filer).json()["answers"]["line_43_circumstances"][0]

    assert row == before_3h4
    assert "original_explanation" not in row


@pytest.mark.django_db
def test_an_approved_rewrite_saves_with_the_original_beside_it_through_the_same_checks(filer):
    # What the filer approved prints, so it meets the fit checks the filer's own words meet; the
    # filer's own words go beside it unmeasured
    original = "Demo original words"
    rewrite = "Demo rewrite words"

    reply = _put(
        filer,
        {
            "line_43_answer": "yes",
            "line_43_circumstances": [{"explanation": rewrite, "original_explanation": original}],
        },
    )

    assert reply.status_code == 200, reply.content
    stored = MeansTestAnswers.objects.get(session=filer.session).get_answers()
    assert stored["line_43_circumstances"][0]["explanation"] == rewrite
    assert stored["line_43_circumstances"][0]["original_explanation"] == original
    before = _stored(filer.session)

    too_long = _put(
        filer,
        {
            "line_43_answer": "yes",
            "line_43_circumstances": [
                {"explanation": "\n".join(["Demo"] * 37), "original_explanation": original}
            ],
        },
    )
    assert too_long.status_code == 400
    assert too_long.json()["line_43_circumstances"]["0"]["explanation"] == [
        MEANS_EXPLANATION_TOO_LONG
    ]
    letter = _put(
        filer,
        {
            "line_43_answer": "yes",
            "line_43_circumstances": [{"explanation": "Demo □", "original_explanation": original}],
        },
    )
    assert letter.status_code == 400
    assert letter.json()["line_43_circumstances"]["0"]["explanation"] == [MEANS_EXPLANATION_LETTER]
    assert _stored(filer.session) == before


@pytest.mark.django_db
def test_rows_stored_under_no_change_no_line_and_raise_no_gap(filer):
    _married(filer.session)
    answer_means_test(filer.session)
    keys = ("outcome", "gap", "debt_lines", "information", "vehicles", "family_size")
    before = {key: value for key, value in _get(filer).json().items() if key in keys}

    reply = _put(
        filer,
        {
            "line_3_answer": "no",
            "line_3_rows": [{"purpose": "Demo tax debt", "amount": "900.00"}],
            "spouse_vehicles_answer": "no",
            "spouse_vehicles": [
                {"ref": "new-1", "description": "Demo truck", "leased": "no", "claimed": "yes"}
            ],
            "spouse_loans_answer": "no",
            "spouse_loans": [_sent_loan(ref="new-2", secured_by="new-1")],
            "vehicle_choice": [f"asset-{filer.car.pk}", "new-1"],
            "line_43_answer": "no",
            "line_43_circumstances": [{"explanation": "Demo", "amount": "500.00"}],
        },
    )

    assert reply.status_code == 200, reply.content
    after = {key: value for key, value in _get(filer).json().items() if key in keys}
    assert after == before
    assert before["gap"] is None


# F6: line 35's sentence names what the filer entered, the past due total.
@pytest.mark.django_db
def test_line_35s_figure_is_the_past_due_total_the_filer_entered(filer):
    complete_debt(
        filer.session,
        creditor_name="Demo Tax Office",
        debt_type="taxes",
        amount_owed=Decimal("3000.00"),
        priority_answer="taxes",
        priority_amount=Decimal("3000.00"),
        nonpriority_amount=Decimal("0.00"),
        past_due_amount=Decimal("3000.00"),
    )

    assert _get(filer).json()["information"]["line_35"] == "3000.00"


# F12: the reply carries the outcome of the answers it saved, not a row another read rewrote.
@pytest.mark.django_db
def test_the_reply_carries_the_outcome_its_own_calculation_gave(filer, monkeypatch):
    from apps.eligibility.models import MeansTest
    from apps.eligibility.services import MeansTestCalculator

    answer_means_test(filer.session)
    real = MeansTestCalculator.calculate

    def then_a_stale_read_saves(self):
        result = real(self)
        # a GET in another tab, read before this save, saves its older result now
        row = MeansTest.objects.get(session=self.intake_session)
        row.outcome = "cannot_work_out"
        row.save()
        return result

    monkeypatch.setattr(MeansTestCalculator, "calculate", then_a_stale_read_saves)

    reply = _put(filer, {"line_16": "0.00"})

    assert reply.status_code == 200
    assert reply.json()["outcome"] == "presumption"
