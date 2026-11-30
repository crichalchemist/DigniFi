"""
The three answer namespaces (petition., schedule_i., affairs.) read one record each.

Forms step 4a registers them with nothing bound: a session with no record reads blank (a
scalar) or empty (a row list), never 0.00 and never a default, and a refusal that names a
binding of one of them links the filer to the wizard step that asks it.
"""

import re
from datetime import date
from types import SimpleNamespace

import fitz
import pytest
from django.conf import settings
from django.contrib.auth import get_user_model

from apps.districts.models import District
from apps.forms.field_index import export_state, load_index, option_text
from apps.forms.schema import _LIST_BINDING
from apps.forms.services import sheets
from apps.forms.services.answer_records import (
    AFFAIRS_CELLS,
    KIND_WORDS,
    LANDLORD_KEYS,
    PETITION_STEP_OF_KEY,
    STATUS_WORDS,
    _secret_numbers,
    evicted_renter,
    is_counted_row,
    is_ein_shaped,
    is_mm_dd_yyyy,
    landlord_missing,
    record_step,
    record_value,
)
from apps.forms.services.explain_split import split_at_box
from apps.forms.services.fill_resolver import binding_fix, resolve_binding
from apps.intake.models import (
    AFFAIRS_AMOUNT_CELLS,
    AFFAIRS_DATE_CELLS,
    AFFAIRS_STATUSES,
    DebtorInfo,
    IntakeSession,
    PropertyAffairsAnswers,
)
from apps.intake.tests.builders import answer_petition, answer_property_affairs
from apps.intake.tests.test_petition_frontend_copy import PDFS

User = get_user_model()

FRONTEND = settings.BASE_DIR.parent / "frontend" / "src"
FORM_107 = "b_107_0425-form.pdf"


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
        ("affairs.l28_rows[].date", "last_few_years_2"),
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
def test_every_step_a_namespace_names_is_a_wizard_step(binding):
    wizard_keys = _wizard_steps()  # skips when FRONTEND is not a dir
    assert record_step(binding) in wizard_keys
    assert set(PETITION_STEP_OF_KEY.values()) <= wizard_keys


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


@pytest.mark.parametrize(
    "list_name,cell",
    [
        (key, cell)
        for key, cells in PropertyAffairsAnswers.LIST_CELLS.items()
        for cell in cells
        if cell in AFFAIRS_DATE_CELLS | AFFAIRS_AMOUNT_CELLS
    ],
)
def test_every_malformed_part_2_date_or_amount_prints_blank(list_name, cell):
    # B47: lines 13-28 store a date or an amount as typed, and the sworn form prints only one
    # it can read: never a guess, and never another script's digits (R1-12).
    malformed = ("13/40/2026", "01/02/٢٠٢٦") if cell in AFFAIRS_DATE_CELLS else ("12.345", "١٢٫٥")
    for typed in malformed:
        assert AFFAIRS_CELLS[list_name][cell]({cell: typed}) == "", typed


def test_a_joined_cell_leaves_out_what_prints_blank():
    # A sheet cell that joins two dates or two amounts prints only the parts the form can read.
    assert (
        AFFAIRS_CELLS["l13_rows"]["dates"]({"date_1": "13/40/2026", "date_2": "03/04/2026"})
        == "03/04/2026"
    )
    assert AFFAIRS_CELLS["l13_rows"]["values"]({"value_1": "12.345", "value_2": "700"}) == "700.00"
    assert AFFAIRS_CELLS["l16_rows"]["amounts"]({"amount_1": "١٢٫٥", "amount_2": "25"}) == "25.00"
    assert (
        AFFAIRS_CELLS["l27_rows"]["dates_existed"]({"from": "13/40/2026", "to": "03/04/2026"})
        == "To 03/04/2026"
    )


@pytest.mark.parametrize(
    "list_name,amount",
    [("l13_rows", "value"), ("l14_rows", "value"), ("l16_rows", "amount"), ("l17_rows", "amount")],
)
def test_a_date_on_a_sheet_stays_beside_its_own_amount(list_name, amount):
    # Lines 13, 14, 16 and 17 give each date beside its own value or amount, and a sheet prints
    # the dates and the amounts in two columns. Here the one date is the second gift's: it must
    # not read as the first's, so each pair takes one line in both columns, a blank half a
    # blank line, and the sheet keeps that blank line.
    column = "values" if amount == "value" else "amounts"
    printers = AFFAIRS_CELLS[list_name]
    row = {f"{amount}_1": "500", "date_2": "03/04/2026", f"{amount}_2": "700"}
    dates, amounts = printers["dates"](row), printers[column](row)
    assert (dates, amounts) == ("\n03/04/2026", "500.00\n700.00")
    width = sheets.inner_width(100)
    assert sheets._lines(dates, width) == ["", "03/04/2026"]
    assert sheets._lines(amounts, width) == ["500.00", "700.00"]

    whole = {**row, "date_1": "01/02/2026"}
    assert printers["dates"](whole) == "01/02/2026\n03/04/2026"
    # A missing last half leaves nothing after it to line up with.
    first_dated = {"date_1": "01/02/2026", f"{amount}_1": "500", f"{amount}_2": "700"}
    assert printers["dates"](first_dated) == "01/02/2026"
    assert printers[column](first_dated) == "500.00\n700.00"


def test_an_unknown_part_2_cell_raises():
    # 4f-R48 on lines 13-28 too: a binding naming a cell or a list the record doesn't hold is a
    # defect, refused with or without a record, never a column of blanks.
    for binding in ("affairs.l13_rows[].amount", "affairs.l13_nmae[].street"):
        with pytest.raises(ValueError, match="unrecognized binding"):
            record_value(SimpleNamespace(), binding)


def test_a_blank_part_2_row_takes_no_slot_and_a_malformed_date_prints_blank(session):
    # Lines 13-28's rows print through the same printers and counted-row filter as lines 1-12:
    # the blank row takes no slot, and the unreadable date prints blank, stored as typed.
    answer_property_affairs(
        session,
        l13_answer="yes",
        l13_rows=[{"name": " "}, {"name": "Demo", "date_1": "13/40/2026"}],
    )
    session.refresh_from_db()
    assert record_value(session, "affairs.l13_rows[].date_1") == [""]
    assert record_value(session, "affairs.l13_rows[].name") == ["Demo"]


def test_line_26_status_ticks_only_its_own_box():
    # Each of line 26's three status boxes ticks only for its own answer; a status the form
    # doesn't offer ticks none.
    printers = AFFAIRS_CELLS["l26_rows"]
    boxes = ("status_pending", "status_on_appeal", "status_concluded")
    assert [printers[box]({"status": "on_appeal"}) for box in boxes] == ["", "true", ""]
    assert [printers[box]({"status": "open"}) for box in boxes] == ["", "", ""]


def test_line_26s_sheet_prints_the_status_in_the_forms_words():
    # Line 26 has one slot row, so a second case prints on the sheet, whose one status column
    # covers the three boxes: it prints the word beside the box the status ticks, never the
    # stored key ("on_appeal") on a sworn form.
    words = AFFAIRS_CELLS["l26_rows"]["status_words"]
    assert words({"status": "on_appeal"}) == "On appeal"
    assert words({"status": "pending"}) == "Pending"
    assert words({"status": "concluded"}) == "Concluded"
    assert words({"status": "open"}) == ""
    assert words({}) == ""


@pytest.mark.parametrize(
    "status,tag", [("pending", "T23"), ("on_appeal", "T25"), ("concluded", "T27")]
)
def test_line_26s_status_words_are_the_forms_own(status, tag):
    # Each word is read from the page 11 box that status ticks, through that box's own state,
    # and every status the record stores has one.
    box = next(w for w in load_index(FORM_107)["check26"] if (w.page, w.tag) == (11, tag))
    assert STATUS_WORDS[status] == option_text(FORM_107, "check26", export_state(box.on_state))
    assert tuple(STATUS_WORDS) == AFFAIRS_STATUSES


def test_line_19_trust_splits_at_its_own_first_box():  # Ruling 4gi-4
    name = "Demo Family Irrevocable Living Trust of Demo Filer, dated 2019"
    assert split_at_box(name, FORM_107, "Name of trust1 19")[1]  # it overflows its first box
    # The two boxes split this name differently, so the test can't pass on line 9's box.
    assert split_at_box(name, FORM_107, "Case title1 9a") != split_at_box(
        name, FORM_107, "Name of trust1 19"
    )
    printers = AFFAIRS_CELLS["l19_rows"]
    first = printers["trust_1"]({"trust": name})
    second = printers["trust_2"]({"trust": name})
    assert first == split_at_box(name, FORM_107, "Name of trust1 19")[0]
    assert first + " " + second == name


def test_line_26_title_splits_at_line_26s_box_not_line_9s():  # Ruling 4gi-4, R1-11
    title = "Northside Demo Community Credit Union v. Demo Filer"
    # The two boxes split this title differently, so the test can't pass on line 9's box.
    assert split_at_box(title, FORM_107, "Case title1 9a") != split_at_box(
        title, FORM_107, "Case title1 26"
    )
    printers = AFFAIRS_CELLS["l26_rows"]
    first = printers["case_title_1"]({"case_title": title})
    second = printers["case_title_2"]({"case_title": title})
    assert first == split_at_box(title, FORM_107, "Case title1 26")[0]
    assert first + " " + second == title
    line_9 = AFFAIRS_CELLS["l9_rows"]["case_title_1"]({"case_title": title})
    assert line_9 == split_at_box(title, FORM_107, "Case title1 9a")[0]


def test_an_ein_prints_only_when_ein_shaped():  # R-21, R1-4
    # Line 27's EIN prints as nine ASCII digits, typed with the step's dash or without; any
    # other shape stays stored as typed and prints blank.
    ein = AFFAIRS_CELLS["l27_rows"]["ein"]
    for typed in ("12-3456789", "123456789"):
        assert ein({"ein": typed}) == "123456789", typed
        assert is_ein_shaped(typed) is True, typed
    for typed in ("12-345678", "ab123456789", "123-45-6789", "12 3456789", "١٢-٣٤٥٦٧٨٩"):
        assert ein({"ein": typed}) == "", typed
        assert is_ein_shaped(typed) is False, typed


def _debtor(session, ssn):
    return DebtorInfo.objects.create(
        session=session,
        first_name="Demo",
        last_name="Filer",
        ssn=ssn,
        date_of_birth=date(1990, 1, 15),
        phone="312-555-0100",
        email="demo@example.com",
        street_address="1 Demo Street",
        city="Chicago",
        state="IL",
        zip_code="60601",
    )


@pytest.mark.parametrize(
    "source,typed,ein",
    [
        ("ssn", "123-45-6789", "12-3456789"),
        ("itin", "912-70-1234", "91-2701234"),
        ("other_ssn", "234-56-7890", "23-4567890"),
    ],
)
def test_an_ein_equal_to_the_filers_ssn_or_itin_prints_blank(session, source, typed, ein):
    # G14, R-49: a business's EIN typed with the filer's own SSN or ITIN digits would put that
    # number on a public, sworn form. It stays stored as typed and prints blank; any other EIN
    # in the same list still prints.
    if source == "ssn":
        _debtor(session, typed)
    else:
        answer_petition(session, **{source: typed})
    rows = [
        {"name": "Demo Shop", "from": "01/02/2020", "ein": ein},
        {"name": "Demo Studio", "from": "03/04/2021", "ein": "98-7654321"},
    ]
    answer_property_affairs(session, l27_answer="yes", l27_rows=rows)

    assert record_value(session, "affairs.l27_rows[].ein") == ["", "987654321"]


def test_only_record_value_reads_the_ein_printer():
    # G14 is applied in record_value, after AFFAIRS_CELLS["l27_rows"]["ein"] has run, so a reader
    # that called the table's printers itself would print the filer's own SSN as a business's EIN
    # with every print test green (FR-MINORS M0). The table is read by record_value and by
    # affairs_fit._printed, which reads only the computed cells _PRINTED_AS names, never the EIN.
    import ast

    from apps.forms.services.affairs_fit import _PRINTED_AS

    apps = settings.BASE_DIR / "apps"
    readers = set()
    for path in apps.rglob("*.py"):
        if "tests" in path.relative_to(apps).parts:
            continue
        tree = ast.parse(path.read_text())
        for function in ast.walk(tree):
            if not isinstance(function, ast.FunctionDef | ast.AsyncFunctionDef):
                continue
            for node in ast.walk(function):
                if isinstance(node, ast.Name) and node.id == "AFFAIRS_CELLS":
                    readers.add((path.relative_to(apps).as_posix(), function.name))
    assert readers == {
        ("forms/services/answer_records.py", "record_value"),
        ("forms/services/affairs_fit.py", "_printed"),
    }
    assert "ein" not in set(_PRINTED_AS.values())


def test_a_session_with_no_debtor_row_matches_no_ein(session):
    # With no SSN, ITIN or other SSN stored, no EIN is the filer's own: it prints as typed.
    answer_property_affairs(
        session,
        l27_answer="yes",
        l27_rows=[{"name": "Demo Shop", "from": "01/02/2020", "ein": "12-3456789"}],
    )

    assert _secret_numbers(session) == frozenset()
    assert record_value(session, "affairs.l27_rows[].ein") == ["123456789"]


def test_still_have_prints_only_a_given_answer():
    # R-23: "Do you still have it?" prints the filer's own Yes or No, never a No they didn't give.
    still_have = AFFAIRS_CELLS["l21_rows"]["still_have"]
    assert still_have({}) == ""
    assert still_have({"still_have": "no"}) == "no"
    assert still_have({"still_have": "yes"}) == "yes"
    assert still_have({"still_have": "maybe"}) == ""


def test_line_20_kinds_print_in_the_forms_words():
    row = {"savings": "yes", "other": "yes", "other_text": "Crypto wallet"}
    assert AFFAIRS_CELLS["l20_rows"]["kinds"](row) == "Savings, Other: Crypto wallet"
    assert AFFAIRS_CELLS["l20_rows"]["other_words"](row) == "Crypto wallet"
    unticked = {"savings": "yes", "other_text": "Crypto wallet"}
    assert AFFAIRS_CELLS["l20_rows"]["other_words"](unticked) == ""
    assert AFFAIRS_CELLS["l20_rows"]["kinds"](unticked) == "Savings"


@pytest.mark.parametrize(
    "cell,box",
    [
        ("checking", "check Checking 20a"),
        ("savings", "check Savings 20a"),
        ("money_market", "check Money market 20a"),
        ("brokerage", "check brokerage 20a"),
        ("other", "check other 20a"),
    ],
)
def test_line_20s_kind_words_are_the_forms_own(cell, box):
    # R-22: each word is read from its own box's on-state. Savings' and Brokerage's is "no", so a
    # reading that took "checked" to mean "yes" would fail here.
    state = next(w for w in load_index(FORM_107)[box]).on_state
    assert KIND_WORDS[cell] == option_text(FORM_107, box, export_state(state))
    assert list(KIND_WORDS) == ["checking", "savings", "money_market", "brokerage", "other"]


def test_a_prefixed_party_block_composes_like_a_name_and_address():  # R-12
    access = {
        "access_name": "Pat Lee",
        "access_street": "2 Demo Plaza",
        "access_city": "Chicago",
        "access_state": "IL",
        "access_zip": "60601",
    }
    printed = AFFAIRS_CELLS["l21_rows"]["access_name_and_address"](access)
    assert printed == "Pat Lee, 2 Demo Plaza, Chicago, IL 60601"
    plain = {cell.removeprefix("access_"): value for cell, value in access.items()}
    assert AFFAIRS_CELLS["l28_rows"]["name_and_address"](plain) == printed
    where = {
        "where_street": "3 Demo Rd",
        "where_street_2": "Unit 4",
        "where_city": "Joliet",
        "where_state": "IL",
        "where_zip": "60432",
    }
    assert (
        AFFAIRS_CELLS["l23_rows"]["where_address"](where) == "3 Demo Rd, Unit 4, Joliet, IL 60432"
    )
    site = {"site_name": "Demo Lot", "site_street": "5 Demo Ave", "site_city": "Aurora"}
    assert (
        AFFAIRS_CELLS["l24_rows"]["site_name_and_address"](site) == "Demo Lot, 5 Demo Ave, Aurora"
    )
    unit = {"unit_name": "Demo County Office", "unit_state": "IL", "unit_zip": "60505"}
    assert (
        AFFAIRS_CELLS["l24_rows"]["unit_name_and_address"](unit) == "Demo County Office, IL 60505"
    )


def test_dates_existed_prints_only_the_parts_given():
    dates_existed = AFFAIRS_CELLS["l27_rows"]["dates_existed"]
    assert dates_existed({"from": "10/17/2023"}) == "From 10/17/2023"
    assert (
        dates_existed({"from": "10/17/2023", "to": "10/16/2026"})
        == "From 10/17/2023, To 10/16/2026"
    )
    # "From" and "To" are the form's own words beside line 27's dates, on page 11.
    with fitz.open(PDFS / FORM_107) as doc:
        page_11 = " ".join(doc[10].get_text().split())
    assert re.search(r"Dates business existed\s+From\b.*?\bTo\b", page_11)
