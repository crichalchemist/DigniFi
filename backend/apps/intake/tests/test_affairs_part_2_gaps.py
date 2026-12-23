"""
Step 11 asks Form 107 lines 13-28, and `property_affairs_step_gaps` says what it still leaves
open (forms step 4g-ii, D§5.1-§5.2). A line left unanswered is a gate: Complete waits for it, since
the form has no blank for a Yes or No. Anything else a Yes leaves open (no row, a row missing a box
the form asks, a date, amount, last 4 or EIN the form can't print, line 27 with no connection
ticked, a text too long for its box) is a detail: the box prints blank, or Generate refuses the
text, and Complete lets it through. An EIN equal to the filer's own SSN or ITIN is named without
its digits (G14), and a too-long text names its row by its number where it prints (Review Focus).
"""

import json
import re
from datetime import date
from decimal import Decimal

import pytest
from django.conf import settings

from apps.forms.schema import load_schema
from apps.forms.services import affairs_fit
from apps.forms.services.explain_split import split_at_box
from apps.intake import affairs
from apps.intake.affairs import CAPS, REQUIRED_CELLS, property_affairs_step_gaps
from apps.intake.completion import completion_gaps
from apps.intake.models import (
    AFFAIRS_AMOUNT_CELLS,
    AFFAIRS_DATE_CELLS,
    DebtorInfo,
    IncomeInfo,
    PropertyAffairsAnswers,
)
from apps.intake.tests.builders import answer_household, answer_petition, answer_property_affairs

STEP = "last_few_years_2"
FORM_107 = "b_107_0425-form.pdf"
LIMITS = settings.BASE_DIR.parent / "data" / "forms" / "schemas" / "form_107.limits.json"
LINES = tuple(range(13, 29))
GATES = [getattr(affairs, f"AFFAIRS_GATE_L{n}") for n in LINES]
NONE = {n: getattr(affairs, f"AFFAIRS_DETAIL_L{n}_NONE") for n in LINES}
ROW = {n: getattr(affairs, f"AFFAIRS_DETAIL_L{n}_ROW") for n in LINES}
TOO_LONG = "Your answer for {label}, in {noun} {n}, is too long to fit on Form 107."

# Every line answered No; line 27's Yes needs one connection ticked, or its boxes detail comes
# first (G7), so one box is ticked throughout (it prints nothing under a No).
ALL_NO = {f"l{n}_answer": "no" for n in LINES}
TICK = {"l27_sole_proprietor": "yes"}

# A row holding every box step 11 requires of it on each list (G8, D§5.2), in synthetic Demo
# words short enough for every slot box and sheet column, and no address (PF-2).
ROWS = {
    "l13_rows": {
        "description": "Demo bicycle",
        "name": "Demo Friend",
        "date_1": "03/04/2025",
        "value_1": "700",
    },
    "l14_rows": {
        "description": "Demo clothes",
        "name": "Demo Shelter",
        "date_1": "05/06/2025",
        "value_1": "650",
    },
    "l15_rows": {"description": "Demo laptop stolen", "date": "02/03/2026", "value": "800"},
    "l16_rows": {"name": "Demo Counseling", "date_1": "09/25/2026", "amount_1": "25"},
    "l17_rows": {"name": "Demo Debt Help", "date_1": "01/02/2026", "amount_1": "40"},
    "l18_rows": {"name": "Demo Buyer", "description": "Demo truck", "date": "04/05/2025"},
    "l19_rows": {"trust": "Demo Family Trust", "description": "Demo cabin", "date": "06/07/2020"},
    "l20_rows": {"name": "Demo Bank", "checking": "yes", "date": "07/08/2026", "balance": "12.50"},
    "l21_rows": {"name": "Demo Bank", "contents": "Demo papers"},
    "l22_rows": {"name": "Demo Storage", "contents": "Demo furniture"},
    "l23_rows": {"name": "Demo Neighbor", "description": "Demo lawn mower", "value": "150"},
    "l24_rows": {"site_name": "Demo Lot", "unit_name": "Demo County Health", "date": "08/09/2024"},
    "l25_rows": {"site_name": "Demo Lot", "unit_name": "Demo County Health", "date": "08/09/2024"},
    "l26_rows": {"case_title": "Demo County v. Demo Filer", "status": "pending"},
    "l27_rows": {"name": "Demo Shop", "from": "01/02/2020"},
    "l28_rows": {"name": "Demo Bank", "date": "03/04/2025"},
}
# The lines whose rows give two dates and two values or amounts, any one of each counting
PAIRS = {
    13: ("date_2", "value_2"),
    14: ("date_2", "value_2"),
    16: ("date_2", "amount_2"),
    17: ("date_2", "amount_2"),
}


@pytest.fixture
def session(filer):
    _, session = filer
    IncomeInfo.objects.create(
        session=session, marital_status="not_married", monthly_gross_wages=Decimal("3000.00")
    )
    # No step 10 record, and no step 11 record but each test's own
    answer_household(session, financial_affairs=None, property_affairs=None)
    return session


def _list(line: int) -> str:
    return f"l{line}_rows"


def _line(list_name: str) -> int:
    return int(list_name[1:].split("_")[0])


def _messages(session) -> list[str]:
    return [gap.message for gap in property_affairs_step_gaps(session)]


def _yes(line: int, **answers) -> dict:
    """Every line No but this one Yes, one line 27 box ticked, with the answers given."""
    return {**ALL_NO, **TICK, f"l{line}_answer": "yes", **answers}


def _too_long(session) -> list[str]:
    return [m for m in _messages(session) if m.endswith("is too long to fit on Form 107.")]


def _wide(key: str) -> str:
    """Within the cell's cap (a cap counts digit-wide letters), too wide for its slot box."""
    return ("WW " * 200)[: CAPS[key]].rstrip()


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


def test_an_unanswered_step_11_lists_sixteen_gates_in_line_order(session):
    # With no record, every line is a gate, in the form's order; each is Complete's own and shows
    # on no form's card
    gaps = property_affairs_step_gaps(session)

    assert [gap.message for gap in gaps] == GATES
    assert all(gap.kind == "gate" and gap.step == STEP and gap.forms == () for gap in gaps)

    # A record holding nothing reads the same, and an answer of either kind closes its own gate
    answer_property_affairs(session, l13_answer=None)
    assert _messages(session) == GATES
    answer_property_affairs(session, l13_answer="no", l28_answer="no")
    assert _messages(session) == GATES[1:-1]


def test_line_27_yes_with_no_box_ticked_is_its_first_detail(session):
    # G7: a Yes to line 27 with none of its five connections ticked leaves every box blank, so the
    # line's own details start by asking for one
    answer_property_affairs(session, **{**ALL_NO, "l27_answer": "yes"}, l27_rows=[ROWS["l27_rows"]])
    gaps = property_affairs_step_gaps(session)

    assert [gap.message for gap in gaps] == [affairs.AFFAIRS_DETAIL_L27_BOXES]
    assert gaps[0].kind == "detail"
    assert gaps[0].forms == ("form_107",)
    assert gaps[0].step == STEP

    # Before the line's "add one" detail too
    answer_property_affairs(session, l27_rows=None)
    assert _messages(session) == [affairs.AFFAIRS_DETAIL_L27_BOXES, NONE[27]]

    # Any one of the five answers it
    for key in PropertyAffairsAnswers.TICK_KEYS:
        ticks = {tick: None for tick in PropertyAffairsAnswers.TICK_KEYS} | {key: "yes"}
        answer_property_affairs(session, **ticks, l27_rows=[ROWS["l27_rows"]])
        assert _messages(session) == [], key


@pytest.mark.parametrize("line", LINES)
def test_a_yes_with_no_row_asks_for_one(session, line):
    answer_property_affairs(session, **_yes(line))
    assert _messages(session) == [NONE[line]]

    # A row of only spaces is no row
    first = PropertyAffairsAnswers.LIST_CELLS[_list(line)][0]
    answer_property_affairs(session, **{_list(line): [{first: "   "}]})
    assert _messages(session) == [NONE[line]]


@pytest.mark.parametrize("line", LINES)
def test_a_row_missing_a_required_box_is_named_once(session, line):
    list_name = _list(line)
    full = ROWS[list_name]
    # Two rows, each without a different box the form asks: one sentence for the line
    short = [
        {cell: value for cell, value in full.items() if cell not in group}
        for group in REQUIRED_CELLS[list_name][:2]
    ]

    answer_property_affairs(session, **_yes(line, **{list_name: short}))
    assert _messages(session) == [ROW[line]]

    answer_property_affairs(session, **{list_name: [full, full]})
    assert _messages(session) == []


@pytest.mark.parametrize(("line", "pair"), PAIRS.items())
def test_the_second_box_of_a_pair_meets_its_group(session, line, pair):
    # The form gives two date boxes and two value boxes; a filer who used only the second of each
    # gave a date and a value
    date_2, amount_2 = pair
    full = ROWS[_list(line)]
    row = {
        **{cell: value for cell, value in full.items() if not cell.endswith("_1")},
        date_2: "07/08/2025",
        amount_2: "75",
    }
    assert not any(cell.endswith("_1") for cell in row)

    answer_property_affairs(session, **_yes(line, **{_list(line): [row]}))

    assert _messages(session) == []


@pytest.mark.parametrize("to", ["", "   "])
def test_line_27_with_a_blank_to_raises_nothing(session, to):
    # A business still running has no To date (G8: the To box is never required)
    answer_property_affairs(session, **_yes(27, l27_rows=[{**ROWS["l27_rows"], "to": to}]))

    assert _messages(session) == []


ADDRESS_CELL = re.compile(r"(?:^|_)(?:street|street_2|city|state|zip)$")


def test_no_address_box_is_ever_required(session):
    # PF-2: no address box on lines 13-28 is a box the form can't do without
    addresses = {
        cell
        for cells in PropertyAffairsAnswers.LIST_CELLS.values()
        for cell in cells
        if ADDRESS_CELL.search(cell)
    }
    assert {"street", "site_street_2", "access_city", "where_zip", "court_state"} <= addresses
    for list_name in PropertyAffairsAnswers.LIST_CELLS:
        for group in REQUIRED_CELLS[list_name]:
            assert not set(group) & addresses, (list_name, group)

    # Every line Yes with a row that gives no address raises nothing
    assert not any(set(row) & addresses for row in ROWS.values())
    every_yes = {f"l{n}_answer": "yes" for n in LINES}
    answer_property_affairs(session, **every_yes, **TICK, **{k: [r] for k, r in ROWS.items()})

    assert _messages(session) == []


def test_line_20_other_without_words_is_a_detail(session):
    # Like line 6's: a tick beside an empty "Other ____" is a Yes with nothing under it
    row = {**ROWS["l20_rows"], "other": "yes", "other_text": "   "}
    answer_property_affairs(session, **_yes(20, l20_rows=[row]))
    assert _messages(session) == [affairs.AFFAIRS_DETAIL_L20_OTHER]

    # Words left blank behind an unticked Other ask nothing
    answer_property_affairs(session, l20_rows=[{**ROWS["l20_rows"], "other_text": "   "}])
    assert _messages(session) == []


SHAPED = [
    (list_name, cell)
    for list_name, cells in PropertyAffairsAnswers.LIST_CELLS.items()
    for cell in cells
    if cell in AFFAIRS_DATE_CELLS | AFFAIRS_AMOUNT_CELLS
]


@pytest.mark.parametrize(("list_name", "cell"), SHAPED)
def test_every_malformed_part_2_date_or_amount_is_a_detail_on_its_own_line(
    session, list_name, cell
):
    # B47, R1-12: stored as typed, printed blank, and named on the line it was typed on; another
    # script's digits are no date or amount the form prints (DIG-561)
    line = _line(list_name)
    if cell in AFFAIRS_DATE_CELLS:
        sentence, typed = affairs.AFFAIRS_DETAIL_DATE, ("13/40/2026", "01/02/٢٠٢٦")
    else:
        sentence, typed = affairs.AFFAIRS_DETAIL_AMOUNT, ("12.345", "١٢٫٥")

    for value in typed:
        row = {**ROWS[list_name], cell: value}
        answer_property_affairs(session, **_yes(line, **{list_name: [row]}))
        assert _messages(session) == [sentence.format(line=line)], value


def test_line_20s_last_4_and_line_27s_ein_are_checked(session):
    answer_property_affairs(session, **_yes(20, l20_rows=[{**ROWS["l20_rows"], "last_4": "12a4"}]))
    assert _messages(session) == [affairs.AFFAIRS_DETAIL_L20_LAST_4]
    answer_property_affairs(session, l20_rows=[{**ROWS["l20_rows"], "last_4": "1234"}])
    assert _messages(session) == []

    # R-21: an EIN prints only as nine ASCII digits, bare or as NN-NNNNNNN; anything else prints
    # blank, so an SSN typed as 3-2-4 never reaches the public form
    for ein in ("12-345678", "ab123456789", "123-45-6789", "12 3456789", "١٢-٣٤٥٦٧٨٩"):
        answer_property_affairs(session, **_yes(27, l27_rows=[{**ROWS["l27_rows"], "ein": ein}]))
        assert _messages(session) == [affairs.AFFAIRS_DETAIL_L27_EIN], ein
    for ein in ("12-3456789", "123456789"):
        answer_property_affairs(session, **_yes(27, l27_rows=[{**ROWS["l27_rows"], "ein": ein}]))
        assert _messages(session) == [], ein


@pytest.mark.parametrize(
    ("source", "typed", "ein"),
    [
        (source, typed, ein)
        for source, typed, dashed in (
            ("ssn", "123-45-6789", "12-3456789"),
            ("itin", "912-70-1234", "91-2701234"),
            ("other_ssn", "234-56-7890", "23-4567890"),
        )
        # the dashed row and the bare row alone, so neither hides the other's miss
        for ein in (dashed, dashed.replace("-", ""))
    ],
)
def test_an_ein_equal_to_your_ssn_is_named_without_its_digits(session, source, typed, ein):
    # G14: an EIN typed with the filer's own number prints blank, and Review says so in fixed
    # words, never quoting the number on a page or in a log
    if source == "ssn":
        _debtor(session, typed)
    else:
        answer_petition(session, **{source: typed})
    rows = [
        {**ROWS["l27_rows"], "ein": ein},
        {"name": "Demo Studio", "from": "03/04/2021", "ein": "98-7654321"},
    ]
    answer_property_affairs(session, **_yes(27, l27_rows=rows))
    gaps = property_affairs_step_gaps(session)

    assert [(g.message, g.kind, g.forms, g.step) for g in gaps] == [
        (affairs.AFFAIRS_DETAIL_L27_EIN_SAME, "detail", ("form_107",), STEP)
    ]
    for gap in gaps:
        assert re.search(r"[0-9]{4}", gap.message) is None, gap.message


def test_a_session_with_no_debtor_row_lists_no_ein_match(session):
    # As /gaps/ reads an unfinished intake: no SSN stored, so no EIN is the filer's own
    assert not DebtorInfo.objects.filter(session=session).exists()
    answer_property_affairs(
        session, **_yes(27, l27_rows=[{**ROWS["l27_rows"], "ein": "12-3456789"}])
    )

    assert _messages(session) == []


def _every_problem(list_name: str) -> dict:
    """A row with every flaw a row can have: a labelled text over its cap, every date and amount
    malformed, line 20's blank Other and bad last 4, line 27's SSN-shaped EIN; no other box."""
    cells = PropertyAffairsAnswers.LIST_CELLS[list_name]
    labelled = [cell for cell in cells if f"{list_name}.{cell}" in CAPS]
    key = f"{list_name}.{labelled[0]}"
    row = {labelled[0]: ("Ab " * 300)[: min(CAPS[key] + 1, PropertyAffairsAnswers.TEXT_CEILING)]}
    row |= {cell: "13/40/2026" for cell in cells if cell in AFFAIRS_DATE_CELLS}
    row |= {cell: "12.345" for cell in cells if cell in AFFAIRS_AMOUNT_CELLS}
    if list_name == "l20_rows":
        row |= {"other": "yes", "other_text": "  ", "last_4": "12a4"}
    if list_name == "l27_rows":
        row["ein"] = "123-45-6789"
    return row


def test_rows_under_a_no_are_judged_by_nothing(session):
    # A row behind Show prints nowhere, so Review asks nothing of it; under an unanswered line,
    # only the line itself is asked
    flawed = {_list(n): [_every_problem(_list(n))] for n in LINES}
    answer_property_affairs(session, **flawed)
    assert _messages(session) == GATES

    answer_property_affairs(session, **ALL_NO)
    assert _messages(session) == []
    assert affairs_fit.too_long(session, affairs.PART_2) == []

    # The same rows under a Yes are judged: each line's dates are named (lines 21-23 and 26 have
    # none), as a reader that skipped them couldn't show
    answer_property_affairs(session, **{f"l{n}_answer": "yes" for n in LINES})
    dated = {
        _line(k)
        for k, cells in PropertyAffairsAnswers.LIST_CELLS.items()
        if set(cells) & AFFAIRS_DATE_CELLS
    }
    assert {affairs.AFFAIRS_DETAIL_DATE.format(line=n) for n in dated} <= set(_messages(session))


def test_a_too_long_part_2_text_names_its_row_as_it_prints(session):
    # DIG-560: a blank row stored in front (only an API client stores one) prints nowhere, so the
    # row after it is gift 1 on the form and on Review
    key = "l13_rows.name"
    label = json.loads(LIMITS.read_text())["cell_labels"][key]
    blank = {"description": "  ", "name": ""}
    over = ("Ab " * 40)[: CAPS[key] + 1]

    answer_property_affairs(
        session, **_yes(13, l13_rows=[blank, {**ROWS["l13_rows"], "name": over}])
    )
    assert _messages(session) == [TOO_LONG.format(label=label, noun="gift", n=1)]
    assert _messages(session) == [
        "Your answer for line 13's name of the person who got the gift, in gift 1, is too long to "
        "fit on Form 107."
    ]

    # Within its cap but too wide for the slot box it prints in: the measure names it
    wide = _wide(key)
    assert len(wide) <= CAPS[key]
    answer_property_affairs(session, l13_rows=[blank, {**ROWS["l13_rows"], "name": wide}])
    assert affairs_fit.too_long(session, affairs.PART_2) == [("l13_rows", "name", 1)]
    assert _too_long(session) == [TOO_LONG.format(label=label, noun="gift", n=1)]


def _every_labelled_cell_past_its_cap(session) -> None:
    """Every labelled cell of every list past its cap (or at the store's ceiling), on four rows a
    list, so each prints in its slot boxes and on its sheet."""
    answers = {f"l{n}_answer": "yes" for n in LINES} | TICK
    for list_name, cells in PropertyAffairsAnswers.LIST_CELLS.items():
        row = {
            cell: ("Ab " * 300)[: min(CAPS[key] + 1, PropertyAffairsAnswers.TEXT_CEILING)]
            for cell in cells
            if (key := f"{list_name}.{cell}") in CAPS
        }
        if list_name == "l20_rows":
            row["other"] = "yes"
        answers[list_name] = [dict(row) for _ in range(4)]
    answer_property_affairs(session, **answers)


def test_a_labelled_cell_with_no_slot_never_breaks_complete(session):
    # R-13: every labelled cell of every list, past its cap (or at the store's ceiling), on four
    # rows a list, so each prints in its slot boxes and on its sheet: the measure finds a box or
    # a column for every one and never raises
    _every_labelled_cell_past_its_cap(session)

    gaps = property_affairs_step_gaps(session)

    assert isinstance(gaps, list)
    messages = {gap.message for gap in gaps}
    # Every cell its cap leaves room past is named on each of its four rows
    for key, cap in CAPS.items():
        list_name, _ = key.split(".")
        if (
            list_name in PropertyAffairsAnswers.LIST_CELLS
            and cap < PropertyAffairsAnswers.TEXT_CEILING
        ):
            for n in range(1, 5):
                sentence = TOO_LONG.format(
                    label=affairs.CELL_LABELS[key], noun=affairs.AFFAIRS_ROW_NOUNS[list_name], n=n
                )
                assert sentence in messages, (key, n)


def test_a_labelled_cell_with_no_slot_never_breaks_complete_through_its_list(session):
    # PF-21: the same rows reach Complete's one list (completion_gaps, which Complete, Generate and
    # the gaps endpoint read): it returns, with step 11's details on its own step, as the step
    # lists them, and none of them holds Complete
    _every_labelled_cell_past_its_cap(session)

    gaps = completion_gaps(session)

    assert isinstance(gaps, list)
    own = [gap for gap in gaps if gap.step == STEP]
    assert own
    assert {gap.kind for gap in own} == {"detail"}
    assert [gap.message for gap in own] == _messages(session)


def test_every_labelled_cell_has_a_slot_on_each_row_within_capacity_and_a_sheet_column():
    # R-13, PF-24: the measure finds a slot box, and a sheet column, by lookup that treats a
    # missing one as refusing nothing, for step 10's lists and step 11's alike. A labelled cell
    # with no box on a slot row, or no column on its group's sheet, would be measured nowhere
    # there, so its text would reach Generate unmeasured.
    slots, capacity, groups = affairs_fit._slot_index(load_schema("form_107"))
    missing = []
    no_column = []
    for key in CAPS:
        list_name, cell = key.split(".")
        assert cell in affairs._LIST_CELLS.get(list_name, ()), key
        printed = affairs_fit._PRINTED_AS.get((list_name, cell), cell)
        if affairs_fit._SPLIT.get(list_name) == cell:
            names = (f"{cell}_1", f"{cell}_2")
        else:
            names = (printed,)
        assert capacity.get(list_name, 0) >= 1, list_name
        assert list_name in groups, list_name
        for row in range(1, capacity[list_name] + 1):
            missing += [
                (list_name, name, row) for name in names if (list_name, name, row) not in slots
            ]
        binding = f"affairs.{list_name}[].{printed}"
        columns = groups[list_name].sheet.columns if groups[list_name].sheet else ()
        if not any(c.binding == binding or binding in (c.covers or ()) for c in columns):
            no_column.append(key)

    assert missing == []
    assert no_column == []


def test_line_19s_trust_is_measured_across_both_boxes(session):
    # R1-11: the first box takes the whole leading words that fit it and the second the rest, so
    # a name too wide for the first box alone still fits the two
    trust = "Demo Family Irrevocable Living Trust of Demo Filer, dated 2019"
    assert len(trust) <= CAPS["l19_rows.trust"]
    first, rest = split_at_box(trust, FORM_107, "Name of trust1 19")
    assert first and rest

    answer_property_affairs(session, **_yes(19, l19_rows=[{**ROWS["l19_rows"], "trust": trust}]))
    assert _messages(session) == []

    # One word more than both boxes take, still within the cap, is named by the measure
    sentence = TOO_LONG.format(label="line 19's name of the trust", noun="transfer", n=1)
    words = []
    while True:
        words.append("Demo")
        name = " ".join(words)
        assert len(name) <= CAPS["l19_rows.trust"], "the cap ran out before the boxes did"
        answer_property_affairs(session, l19_rows=[{**ROWS["l19_rows"], "trust": name}])
        if _messages(session):
            break
    assert _messages(session) == [sentence]
    answer_property_affairs(session, l19_rows=[{**ROWS["l19_rows"], "trust": " ".join(words[:-1])}])
    assert _messages(session) == []


def test_line_20s_other_words_are_measured_as_printed(session):
    # R-26, Ruling 4gii-9: the Other box prints the words trimmed, so spaces typed after words at
    # the cap never make Review call them too long
    words = "Demo trust acct."
    cap = CAPS["l20_rows.other_text"]
    assert len(words) == cap
    padded = words + " " * 6
    assert len(padded) > cap

    row = {**ROWS["l20_rows"], "other": "yes", "other_text": padded}
    answer_property_affairs(session, **_yes(20, l20_rows=[row]))

    assert affairs_fit.too_long(session, affairs.PART_2) == []
    assert _messages(session) == []

    # One letter more than the cap is named, whatever spaces follow
    answer_property_affairs(session, l20_rows=[{**row, "other_text": words + "s" + " " * 6}])
    assert _messages(session) == [
        TOO_LONG.format(label="line 20's other kind of account", noun="account", n=1)
    ]


def test_a_line_16_email_too_wide_for_its_sheet_column_is_named(session):
    # Task 3's hand-off: an email has no space to wrap at, so one within its cap (41) that fits
    # the form's box can still be wider than the 167 pt sheet column a third payment prints in
    email = "demo.credit.counseling@demo-services.org"
    assert len(email) <= CAPS["l16_rows.email"]
    row = {**ROWS["l16_rows"], "email": email}

    answer_property_affairs(session, **_yes(16, l16_rows=[row, row, row]))

    assert affairs_fit.too_long(session, affairs.PART_2) == [("l16_rows", "email", 3)]
    assert _too_long(session) == [
        TOO_LONG.format(label="line 16's email or website address", noun="payment", n=3)
    ]


def test_a_word_too_wide_for_line_16s_sheet_description_is_named(session):
    # Task 3's hand-off: line 16's description column on the sheet is 68 pt (FR-L16), so one
    # word of an ordinary description, such as "representation," (66.7 pt), can be wider than
    # its 64 pt of text room; the form's own box takes it (DIG-569)
    row = {**ROWS["l16_rows"], "description": "Legal representation, $500"}

    answer_property_affairs(session, **_yes(16, l16_rows=[row, row, row]))

    assert affairs_fit.too_long(session, affairs.PART_2) == [("l16_rows", "description", 3)]
    assert _too_long(session) == [
        TOO_LONG.format(
            label="line 16's description of the property transferred", noun="payment", n=3
        )
    ]
