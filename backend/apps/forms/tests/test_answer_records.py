"""
The three answer namespaces (petition., schedule_i., affairs.) read one record each.

Forms step 4a registers them with nothing bound: a session with no record reads blank (a
scalar) or empty (a row list), never 0.00 and never a default, and a refusal that names a
binding of one of them links the filer to the wizard step that asks it.
"""

import re
from types import SimpleNamespace

import pytest
from django.conf import settings
from django.contrib.auth import get_user_model

from apps.districts.models import District
from apps.forms.schema import _LIST_BINDING
from apps.forms.services.answer_records import (
    LANDLORD_KEYS,
    NEW_STEP_KEYS,
    PETITION_STEP_OF_KEY,
    evicted_renter,
    is_counted_row,
    is_mm_dd_yyyy,
    landlord_missing,
    record_step,
    record_value,
)
from apps.forms.services.fill_resolver import binding_fix, resolve_binding
from apps.intake.models import IntakeSession

User = get_user_model()

FRONTEND = settings.BASE_DIR.parent / "frontend" / "src"


def _wizard_steps():
    """
    The keys of WIZARD_STEPS in frontend/src/constants/wizardSteps.ts: what /intake?step=
    opens.
    """
    if not FRONTEND.is_dir():
        pytest.skip("the frontend's source isn't here (compose's backend mounts backend/ only)")
    steps = (FRONTEND / "constants" / "wizardSteps.ts").read_text()
    return set(re.findall(r"key: '(\w+)'", steps))


@pytest.fixture
def session(db):
    user = User.objects.create_user(username="testuser", password="pw")
    d = District.objects.create(
        code="ilnd",
        name="N.D. Ill.",
        court_name="x",
        state="IL",
        filing_fee_chapter_7="338.00",
    )
    return IntakeSession.objects.create(user=user, district=d, status="in_progress", current_step=1)


def _stub(record, answers):
    return SimpleNamespace(**{record: SimpleNamespace(get_answers=lambda: answers)})


def test_a_leading_blank_row_never_takes_a_slot():
    # DIG-560: a row the filer gave nothing in prints nowhere, so the first real row takes
    # slot 1 and every cell of the list sees the same rows.
    stub = _stub(
        "financial_affairs",
        {"l7_rows": [{"name": " "}, {"name": "Northside Credit Union"}]},
    )
    assert record_value(stub, "affairs.l7_rows[].name") == ["Northside Credit Union"]


def test_a_tick_only_row_and_a_picked_only_row_count():
    # A row is counted when any cell the filer gave holds something; the browser's own
    # `_` keys and whitespace are not something (G10).
    assert is_counted_row({"car": "yes"}) is True
    assert is_counted_row({"debt_id": "5"}) is True
    assert is_counted_row({"_key": "new-1"}) is False
    assert is_counted_row({"name": "\t "}) is False
    assert is_counted_row("not a row") is False


def test_a_date_written_in_another_scripts_digits_prints_blank():
    # DIG-561: the sworn form prints a date only as the browser accepts it, MM/DD/YYYY in
    # ASCII digits; the typed value stays stored, and the gaps name it.
    assert is_mm_dd_yyyy("01/02/2026") is True
    assert is_mm_dd_yyyy("01/02/٢٠٢٦") is False
    stub = _stub("financial_affairs", {"l2_rows": [{"street": "1 Demo Way", "from": "01/02/٢٠٢٦"}]})
    assert record_value(stub, "affairs.l2_rows[].from") == [""]


def test_a_petition_case_date_in_another_scripts_digits_prints_blank():
    # Form 101 shares the function: an earlier case's date and a Supp service date
    # written so print blank too, as a date the form can't read does today (PF2-2, 4d-R9).
    rows = _stub(
        "petition_answers", {"prior_cases": [{"district": "Demo", "filed_on": "01/02/٢٠٢٦"}]}
    )
    assert record_value(rows, "petition.prior_cases[].filed_on") == [""]
    dated = _stub("petition_answers", {"duty_released_on": "01/02/٢٠٢٦"})
    assert record_value(dated, "petition.duty_released_on") == ""


def test_a_session_with_no_record_reads_blank_and_empty(session):
    assert resolve_binding("petition.name_suffix", session) == ""
    assert resolve_binding("petition.prior_cases[].district", session) == []
    assert resolve_binding("affairs.l13_answer", session) == ""


def test_a_record_is_read_through_get_answers():
    stub = SimpleNamespace(
        petition_answers=SimpleNamespace(
            get_answers=lambda: {
                "name_suffix": "Jr.",
                "itin": None,
                "prior_cases": [{"district": "Northern", "filed_on": None}],
            }
        )
    )
    assert record_value(stub, "petition.name_suffix") == "Jr."
    assert record_value(stub, "petition.itin") == ""  # a null is blank, never "None"
    assert record_value(stub, "petition.prior_cases[].district") == ["Northern"]
    assert record_value(stub, "petition.prior_cases[].filed_on") == [""]


def test_a_stored_zero_is_not_read_as_blank():
    # A figure the filer typed as 0 prints "0", never blank: blank means not answered (4a-R7).
    stub = _stub("schedule_i_answers", {"amount": 0, "rows": [{"amount": 0, "tick": False}]})
    assert record_value(stub, "schedule_i.amount") == "0"
    assert record_value(stub, "schedule_i.rows[].amount") == ["0"]
    assert record_value(stub, "schedule_i.rows[].tick") == ["False"]


def test_a_row_list_that_is_not_a_list_of_objects_reads_empty_or_blank():
    # A dict stored under a row key reads []; a row that is not an object reads "" (4a-R7),
    # never an AttributeError that would 500 the form.
    assert record_value(_stub("petition_answers", {"rows": {"a": 1}}), "petition.rows[].a") == []
    mixed = _stub("petition_answers", {"rows": ["text", {"x": "y"}]})
    assert record_value(mixed, "petition.rows[].x") == ["", "y"]


@pytest.mark.parametrize(
    "binding,step",
    [
        ("petition.name_suffix", "debtor_info"),
        ("petition.prior_cases[].district", "debtor_info"),
        ("petition.hazard_what", "assets"),
        ("petition.debt_nature", "debts"),
        ("petition.rents_residence", "contracts"),
        ("petition.landlord_zip", "contracts"),
        ("petition.paid_preparer", "review"),
        ("schedule_i.employer_name", "income_info"),
        ("schedule_i.schedule_j_line_24_answer", "expense_info"),
        ("affairs.l2_rows[].street", "last_few_years_1"),
        ("affairs.l12_statement", "last_few_years_1"),
        ("affairs.l13_answer", "last_few_years_2"),
        ("affairs.l28_rows[].amount", "last_few_years_2"),
    ],
)
def test_each_namespace_links_to_the_step_that_asks_it(binding, step):
    assert binding_fix(binding) == {"step": step}


def test_an_unlisted_petition_key_is_a_defect_not_a_wrong_step():
    with pytest.raises(ValueError, match="unrecognized binding"):
        binding_fix("petition.not_a_key")


def test_every_listed_petition_key_resolves_to_its_step():
    # Until a binding PR's tier 1 test lands, binding_fix's raise is reached while _failure
    # builds a 422, so a key missing from the table would 500 a refusal (4a-R8).
    for key, step in PETITION_STEP_OF_KEY.items():
        assert binding_fix(f"petition.{key}") == {"step": step}


def test_an_affairs_key_without_a_line_is_a_defect_not_a_wrong_step():
    # §14.4 spells line 6's rows `affairs.pay6[]`; §7.4 names them `l6_rows` (4a-R8, spec
    # correction 4).
    with pytest.raises(ValueError, match="unrecognized binding"):
        binding_fix("affairs.pay6[].creditor")
    with pytest.raises(ValueError, match="unrecognized binding"):
        record_value(SimpleNamespace(), "affairs.pay6[].creditor")


@pytest.mark.parametrize(
    "binding", ["affairs.l0_answer", "affairs.l29_answer", "affairs.l99_rows[].x"]
)
def test_an_affairs_line_the_form_does_not_have_is_a_defect_not_a_wrong_step(binding):
    # Form 107 has lines 1 to 28 (§7.4); `^l(\d+)_` alone would send l29 to last_few_years_2.
    with pytest.raises(ValueError, match="unrecognized binding"):
        binding_fix(binding)
    with pytest.raises(ValueError, match="unrecognized binding"):
        record_value(SimpleNamespace(), binding)


def test_a_line_spelled_with_a_leading_zero_is_a_defect_not_line_5():
    # §7.4 spells line 5 `l5_`; `l05_` would silently read line 5's record under a key no record
    # holds, so it is refused, while `l5_` and `l28_` keep their lines.
    with pytest.raises(ValueError, match="unrecognized binding"):
        binding_fix("affairs.l05_answer")
    with pytest.raises(ValueError, match="unrecognized binding"):
        record_value(SimpleNamespace(), "affairs.l05_answer")
    assert record_step("affairs.l5_answer") == "last_few_years_1"
    assert record_step("affairs.l28_answer") == "last_few_years_2"


def test_a_binding_outside_the_three_namespaces_is_unrecognized():
    # The readers are reached only through the namespaces fill_resolver routes to them; a binding
    # outside them is a defect named as one, never a StopIteration out of next().
    with pytest.raises(ValueError, match="unrecognized binding"):
        record_value(SimpleNamespace(), "means.line_5")
    with pytest.raises(ValueError, match="unrecognized binding"):
        record_step("means.line_5")


@pytest.mark.parametrize(
    "line,record,other,rows_key,cell,extra",
    [
        (2, "financial_affairs", "property_affairs", "l2_rows", "street", {}),
        (
            12,
            "financial_affairs",
            "property_affairs",
            "l12_statement",
            "text",
            {"l12_answer": "yes"},
        ),
        (13, "property_affairs", "financial_affairs", "l13_rows", "street", {}),
        (28, "property_affairs", "financial_affairs", "l28_rows", "street", {}),
    ],
)
def test_a_form_107_line_reads_the_record_that_asks_it(line, record, other, rows_key, cell, extra):
    # Lines 1 to 12 are asked in last_few_years_1 and stored in financial_affairs; lines 13 to
    # 28 in last_few_years_2 and property_affairs. Reading the wrong record prints another
    # line's answer, or blank, on the statement of financial affairs.
    key = f"affairs.l{line}_answer"
    asked = _stub(record, {f"l{line}_answer": "yes"})
    assert record_value(asked, key) == "yes"
    elsewhere = _stub(other, {f"l{line}_answer": "yes"})
    assert record_value(elsewhere, key) == ""
    rows = _stub(record, {**extra, rows_key: [{cell: "1 Demo St"}]})
    assert record_value(rows, f"affairs.{rows_key}[].{cell}") == ["1 Demo St"]


@pytest.mark.parametrize(
    "binding",
    [
        "petition.name_suffix",
        "petition.paid_preparer",
        "schedule_i.employer_name",
        "schedule_i.schedule_j_line_24_answer",
        "affairs.l2_answer",
        "affairs.l28_answer",
    ],
)
def test_every_step_a_namespace_names_is_a_wizard_step_or_a_reserved_key(binding):
    wizard_keys = _wizard_steps()  # skips when FRONTEND is not a dir
    assert record_step(binding) in wizard_keys | set(NEW_STEP_KEYS)
    assert set(PETITION_STEP_OF_KEY.values()) <= wizard_keys | set(NEW_STEP_KEYS)


@pytest.mark.parametrize(
    "binding",
    ["petition.prior_cases[].district", "affairs.l2_rows[].street"],
)
def test_a_row_binding_in_each_namespace_is_a_list_binding(binding):
    assert _LIST_BINDING.fullmatch(binding)
    assert not _LIST_BINDING.fullmatch("petition.name_suffix")
    assert not _LIST_BINDING.fullmatch("answer:x.y[].z")


@pytest.mark.parametrize("rent", ["yes", "no", None])
@pytest.mark.parametrize("eviction", ["yes", "no", None])
def test_the_pair_is_rent_yes_and_eviction_yes_and_nothing_else(rent, eviction):
    answers = {}
    if rent:
        answers["rents_residence"] = rent
    if eviction:
        answers["eviction_judgment"] = eviction
    assert evicted_renter(answers) is (rent == "yes" and eviction == "yes")


def test_a_missing_landlord_counts_only_under_the_pair():
    whole = dict.fromkeys(LANDLORD_KEYS, "x")
    pair = {"rents_residence": "yes", "eviction_judgment": "yes"}
    assert landlord_missing(pair) is True
    assert landlord_missing({**pair, **whole}) is False
    assert landlord_missing({**pair, **whole, "landlord_zip": " "}) is True
    assert landlord_missing({"rents_residence": "no", "eviction_judgment": "yes"}) is False
