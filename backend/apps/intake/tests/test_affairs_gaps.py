"""
Step 10 asks Form 107 lines 2 and 4-12, and `affairs_step_gaps` says what it still leaves open
(forms step 4f-ii, PD §4.1). A line left unanswered is a gate: Complete waits for it, since the
form has no blank for a Yes or No. Anything else a Yes leaves open (no row, a row missing a box
the form asks, a date or amount the form can't read, a text too long for its box) is a detail:
the box prints blank, or Generate refuses the text, and Complete lets it through. A too-long text
names its row by its number where it prints, so a filer who deletes a row is told which one to
shorten now (Review Focus 3).
"""

import re
from decimal import Decimal

import pytest

from apps.forms.schema import load_schema
from apps.forms.services import affairs_fit
from apps.forms.services.explain_split import split_at_box
from apps.forms.services.fill_resolver import _key
from apps.intake import affairs
from apps.intake.affairs import CAPS, affairs_step_gaps
from apps.intake.models import IncomeInfo
from apps.intake.tests.builders import answer_financial_affairs, answer_household, answer_petition

STEP = "last_few_years_1"
FORM_107 = "b_107_0425-form.pdf"
LINES = (2, 4, 5, 6, 7, 8, 9, 10, 11, 12)
GATES = [
    affairs.AFFAIRS_GATE_L2,
    affairs.AFFAIRS_GATE_L4,
    affairs.AFFAIRS_GATE_L5,
    affairs.AFFAIRS_GATE_L6,
    affairs.AFFAIRS_GATE_L7,
    affairs.AFFAIRS_GATE_L8,
    affairs.AFFAIRS_GATE_L9,
    affairs.AFFAIRS_GATE_L10,
    affairs.AFFAIRS_GATE_L11,
    affairs.AFFAIRS_GATE_L12,
]
# Every line answered No, line 6 under the consumer branch answer_household's line 16 gives.
ALL_NO = {f"l{n}_answer": "no" for n in LINES} | {"l6_branch": "consumer"}
# Every line but line 6 answered No: the builder gives a lone line 6 answer line 16's branch.
ALL_NO_BUT_6 = {f"l{n}_answer": "no" for n in LINES if n != 6}

# A row holding every box the form asks of it on each list (R-23), in synthetic Demo words.
PAYMENT = {"date_1": "09/01/2026", "paid": "900"}
ROWS = {
    "l2_rows": {
        "street": "1 Demo St",
        "city": "Chicago",
        "state": "IL",
        "zip": "60601",
        "from": "01/01/2024",
        "to": "06/30/2025",
    },
    "l5_current_rows": {"source": "Demo gift", "amount": "200"},
    "l6_rows": {"name": "Demo Bank", **PAYMENT},
    "l7_rows": {"name": "Demo Relative", **PAYMENT},
    "l8_rows": {"name": "Demo Partner", **PAYMENT},
    "l9_rows": {"case_title": "Demo v. Demo", "status": "pending"},
    "l10_rows": {
        "property": "Demo car",
        "name": "Demo Credit",
        "date": "05/01/2026",
        "value": "4000",
    },
    "l11_rows": {
        "name": "Demo Bank",
        "action": "Set off a deposit",
        "date": "08/01/2026",
        "amount": "120",
    },
}
# (line, its list, no row, a row missing a box)
ROW_LINES = [
    (2, "l2_rows", affairs.AFFAIRS_DETAIL_L2_NONE, affairs.AFFAIRS_DETAIL_L2_ROW),
    (5, "l5_current_rows", affairs.AFFAIRS_DETAIL_L5_NONE, affairs.AFFAIRS_DETAIL_L5_ROW),
    (6, "l6_rows", affairs.AFFAIRS_DETAIL_L6_NONE, affairs.AFFAIRS_DETAIL_L6_ROW),
    (7, "l7_rows", affairs.AFFAIRS_DETAIL_L7_NONE, affairs.AFFAIRS_DETAIL_L7_ROW),
    (8, "l8_rows", affairs.AFFAIRS_DETAIL_L8_NONE, affairs.AFFAIRS_DETAIL_L8_ROW),
    (9, "l9_rows", affairs.AFFAIRS_DETAIL_L9_NONE, affairs.AFFAIRS_DETAIL_L9_ROW),
    (10, "l10_rows", affairs.AFFAIRS_DETAIL_L10_NONE, affairs.AFFAIRS_DETAIL_L10_ROW),
    (11, "l11_rows", affairs.AFFAIRS_DETAIL_L11_NONE, affairs.AFFAIRS_DETAIL_L11_ROW),
]
TOO_LONG = "Your answer for {label}, in {noun} {n}, is too long to fit on Form 107."


@pytest.fixture
def session(filer):
    _, session = filer
    IncomeInfo.objects.create(
        session=session, marital_status="not_married", monthly_gross_wages=Decimal("3000.00")
    )
    # Form 101 line 16 answered "consumer", and no step 10 record: each test stores its own
    answer_household(session, financial_affairs=None)
    return session


def _messages(session) -> list[str]:
    return [gap.message for gap in affairs_step_gaps(session)]


def _yes(line: int, **answers) -> dict:
    """Every line No but this one Yes, with the answers given."""
    return {**ALL_NO, f"l{line}_answer": "yes", **answers}


def _too_long(session) -> list[str]:
    return [m for m in _messages(session) if m.endswith("is too long to fit on Form 107.")]


def test_every_unanswered_line_is_a_gate_in_line_order(session):
    gaps = affairs_step_gaps(session)

    assert [gap.message for gap in gaps] == GATES
    assert all(gap.kind == "gate" and gap.forms == () and gap.step == STEP for gap in gaps)


def test_line_6_has_no_gate_of_its_own_while_the_debts_question_is_unanswered(session):
    # P2: Complete's own GATE_DEBT_NATURE (petition_step_gaps) asks line 16 first; line 6 can't
    # be asked until it knows which question to ask
    answer_petition(session, debt_nature=None)

    assert _messages(session) == [g for g in GATES if g != affairs.AFFAIRS_GATE_L6]


@pytest.mark.parametrize(
    ("given_under", "now"),
    [("consumer", "business"), ("consumer", "neither"), ("business", "consumer")],
)
def test_a_line_6_answer_given_under_the_other_branch_is_a_gate_to_answer_again(
    session, given_under, now
):
    # B51: line 6 asks one question for consumer debts and another for business debts or
    # neither, so an answer given to the other question is no answer to this one. A row missing
    # its paid box would be a detail under a matching branch; under a stale one only the gate
    answer_petition(session, debt_nature=given_under)
    answer_financial_affairs(
        session, **ALL_NO_BUT_6, l6_answer="yes", l6_rows=[{"name": "Demo Bank"}]
    )
    answer_petition(session, debt_nature=now)

    assert _messages(session) == [affairs.AFFAIRS_GATE_L6_STALE]


def test_a_line_6_answer_stands_unasked_once_the_debts_question_is_cleared(session):
    # P2: with line 16 unanswered, line 6 has nothing to say until line 16 is answered again
    answer_financial_affairs(
        session, **{**ALL_NO, "l6_answer": "yes", "l6_rows": [{"name": "Demo Bank"}]}
    )
    answer_petition(session, debt_nature=None)

    assert _messages(session) == []


@pytest.mark.parametrize(
    ("debt_nature", "branch"), [("consumer", "consumer"), ("business", "other"), (None, None)]
)
def test_the_default_line_6_answer_follows_the_stored_debts_answer(filer, debt_nature, branch):
    # CODE-2, R-47: answer_household's step 10 default answers every line No, and line 6 under the
    # question Form 101 line 16 asks, so a forms test meets no step 10 gate. With line 16
    # unanswered it leaves line 6 out (P2) rather than guess which question it answers.
    _, session = filer
    IncomeInfo.objects.create(
        session=session, marital_status="not_married", monthly_gross_wages=Decimal("3000.00")
    )

    answer_household(
        session, debt_nature=None if debt_nature is None else {"debt_nature": debt_nature}
    )

    expected = {f"l{n}_answer": "no" for n in LINES if n != 6}
    if branch is not None:
        expected |= {"l6_answer": "no", "l6_branch": branch}
    assert session.financial_affairs.get_answers() == expected
    assert _messages(session) == []


def test_the_step_10_default_gives_way_to_an_answer_already_stored(session):
    # A second answer_household call keeps what a test stored, and None leaves the record alone.
    answer_financial_affairs(session, l2_answer="yes", l2_rows=[{"street": "1 Demo St"}])

    answer_household(session)
    stored = session.financial_affairs.get_answers()
    assert stored["l2_answer"] == "yes"
    assert stored["l2_rows"] == [{"street": "1 Demo St"}]
    assert stored["l4_answer"] == "no"

    answer_financial_affairs(session, l4_answer=None)
    answer_household(session, financial_affairs=None)
    assert "l4_answer" not in session.financial_affairs.get_answers()


@pytest.mark.parametrize(("line", "list_name", "none", "row_gap"), ROW_LINES)
def test_details_name_what_each_line_is_missing_only_under_its_yes(
    session, line, list_name, none, row_gap
):
    answer_financial_affairs(session, **_yes(line))
    assert _messages(session) == [none]

    complete = ROWS[list_name]
    answer_financial_affairs(session, **{list_name: [complete]})
    assert _messages(session) == []

    for group in affairs.REQUIRED_CELLS[list_name]:
        missing = {cell: value for cell, value in complete.items() if cell not in group}
        answer_financial_affairs(session, **{list_name: [complete, missing]})
        assert _messages(session) == [row_gap], group

        # The same rows under a No print nothing and ask nothing (they wait behind Show)
        answer_financial_affairs(session, **{f"l{line}_answer": "no"})
        assert _messages(session) == [], group
        answer_financial_affairs(session, **{f"l{line}_answer": "yes"})


def test_line_6_rows_under_a_stale_branch_ask_only_the_gate(session):
    answer_financial_affairs(
        session, **_yes(6, l6_rows=[{"name": "Demo Bank", "date_1": "13/40/2026"}])
    )
    answer_petition(session, debt_nature="neither")

    assert _messages(session) == [affairs.AFFAIRS_GATE_L6_STALE]


def test_line_5_counts_a_row_in_any_of_its_three_years(session):
    answer_financial_affairs(
        session, **_yes(5, l5_prior_rows=[{"source": "Demo gift", "amount": "200"}])
    )
    assert _messages(session) == []

    answer_financial_affairs(session, l5_last_rows=[{"source": "Demo gift"}])
    assert _messages(session) == [affairs.AFFAIRS_DETAIL_L5_ROW]


def test_lines_4_and_12_ask_for_something_under_their_yes(session):
    answer_financial_affairs(session, **_yes(4, l12_answer="yes", l12_statement=[{"text": " "}]))
    assert _messages(session) == [affairs.AFFAIRS_DETAIL_L4_NONE, affairs.AFFAIRS_DETAIL_L12_NONE]

    answer_financial_affairs(
        session, l4_last_business="0", l12_statement=[{"text": "Demo Sheriff held my car."}]
    )
    assert _messages(session) == []


def test_a_row_of_only_spaces_is_no_row(session):
    answer_financial_affairs(session, **_yes(7, l7_rows=[{"name": "  ", "reason": " "}]))

    assert _messages(session) == [affairs.AFFAIRS_DETAIL_L7_NONE]


@pytest.mark.parametrize("state", ["Illinois", "I", "1L", "  "])
def test_an_earlier_address_whose_state_isnt_two_letters_is_unfinished(session, state):
    # PF-2: the claims rule for a state (two letters once trimmed), so Review asks for the state
    # line 2 prints in its two-letter box
    answer_financial_affairs(session, **_yes(2, l2_rows=[{**ROWS["l2_rows"], "state": state}]))

    assert _messages(session) == [affairs.AFFAIRS_DETAIL_L2_ROW]


def test_an_earlier_address_with_a_two_letter_state_is_finished(session):
    answer_financial_affairs(session, **_yes(2, l2_rows=[{**ROWS["l2_rows"], "state": " il "}]))

    assert _messages(session) == []


def test_a_malformed_date_or_amount_is_a_detail_and_never_a_gate(session):
    # B47: stored as typed, printed blank, and named on Review
    answer_financial_affairs(
        session, **_yes(6, l6_rows=[{**ROWS["l6_rows"], "date_1": "13/40/2026"}])
    )
    (gap,) = affairs_step_gaps(session)
    assert gap.message == "A date is written as MM/DD/YYYY. Check the dates on line 6."
    assert gap.kind == "detail"

    answer_financial_affairs(session, l6_rows=[{**ROWS["l6_rows"], "paid": "12.345"}])
    (gap,) = affairs_step_gaps(session)
    assert gap.message == "Check each amount you entered on line 6."
    assert gap.kind == "detail"


def test_last_4_that_isnt_four_digits_is_a_detail(session):
    # R-24: the step masks it to four digits; an API client's other value prints blank
    answer_financial_affairs(session, **_yes(11, l11_rows=[{**ROWS["l11_rows"], "last_4": "12a4"}]))
    assert _messages(session) == [affairs.AFFAIRS_DETAIL_L11_LAST_4]

    answer_financial_affairs(session, l11_rows=[{**ROWS["l11_rows"], "last_4": "1234"}])
    assert _messages(session) == []


def test_line_6_other_ticked_with_no_words_is_a_detail(session):
    # R-25: a tick beside an empty "Other ____" is a Yes with nothing under it
    answer_financial_affairs(
        session, **_yes(6, l6_rows=[{**ROWS["l6_rows"], "other": "yes", "other_text": "  "}])
    )

    assert _messages(session) == [affairs.AFFAIRS_DETAIL_L6_OTHER]


def test_a_too_long_text_names_its_row_by_number_where_it_prints(session):
    # Within its cap (a cap counts digit-wide letters), too wide for line 7's name box at 6 pt
    wide = ("WW " * 200)[: CAPS["l7_rows.name"]].rstrip()
    assert len(wide) <= CAPS["l7_rows.name"]
    a, b, c = ({**ROWS["l7_rows"], "name": f"Demo Insider {x}"} for x in "ABC")
    sentence = TOO_LONG.format(label="line 7's insider's name", noun="insider payment", n="{n}")

    answer_financial_affairs(session, **_yes(7, l7_rows=[{**a, "name": wide}, b, c]))
    assert _too_long(session) == [sentence.format(n=1)]
    assert sentence.format(n=1) == (
        "Your answer for line 7's insider's name, in insider payment 1, is too long to fit on "
        "Form 107."
    )

    # Row 3 prints on the attached sheet, whose column wraps the same words
    answer_financial_affairs(session, l7_rows=[a, b, {**c, "name": wide}])
    assert _too_long(session) == []

    # Deleting row 1 moves the wide name into the form's second slot, and names it there
    answer_financial_affairs(session, l7_rows=[b, {**c, "name": wide}])
    assert _too_long(session) == [sentence.format(n=2)]

    # Over its cap by length, the sheet's row is listed too: the step's box would stop it
    answer_financial_affairs(
        session, l7_rows=[a, b, {**c, "name": "A" * (CAPS["l7_rows.name"] + 1)}]
    )
    assert _too_long(session) == [sentence.format(n=3)]
    short_words = ("Ab " * 40)[: CAPS["l7_rows.name"] + 1]
    answer_financial_affairs(session, l7_rows=[a, b, {**c, "name": short_words}])
    assert _too_long(session) == [sentence.format(n=3)]


def test_a_blank_row_in_front_moves_no_too_long_row(session):
    # DIG-560: the measure and the gap list number the same counted rows, so a blank row stored
    # in front (only an API client stores one) neither hides a name too wide for its box from
    # Review, leaving Generate to refuse it, nor moves it from its slot to the sheet.
    a, b = ({**ROWS["l7_rows"], "name": f"Demo Insider {x}"} for x in "AB")
    blank = {"name": "  "}
    wide = _wide("l7_rows.name")
    sentence = TOO_LONG.format(label="line 7's insider's name", noun="insider payment", n="{n}")

    answer_financial_affairs(session, **_yes(7, l7_rows=[blank, {**a, "name": wide}]))
    assert affairs_fit.too_long(session) == [("l7_rows", "name", 1)]
    assert _too_long(session) == [sentence.format(n=1)]

    # Counted row 2 prints in the form's last slot, so its box measures it, not the sheet
    answer_financial_affairs(session, l7_rows=[blank, a, {**b, "name": wide}])
    assert affairs_fit.too_long(session) == [("l7_rows", "name", 2)]
    assert _too_long(session) == [sentence.format(n=2)]


def _wide(key: str) -> str:
    """Within the cell's cap (a cap counts digit-wide letters), too wide for its slot box."""
    return ("WW " * 200)[: CAPS[key]].rstrip()


def _over_cap(key: str) -> str:
    """Short words one letter over the cell's cap: listed by length alone, since a sheet's
    column wraps them."""
    return ("Ab " * 200)[: CAPS[key] + 1]


def test_a_row_under_a_no_is_never_named_too_long(session):
    # A row behind Show prints nowhere, so Review never asks the filer to shorten it
    a, b, c = ({**ROWS["l7_rows"], "name": f"Demo Insider {x}"} for x in "ABC")
    rows = [{**a, "name": _wide("l7_rows.name")}, b, {**c, "name": _over_cap("l7_rows.name")}]
    sentence = TOO_LONG.format(label="line 7's insider's name", noun="insider payment", n="{n}")

    answer_financial_affairs(session, **_yes(7, l7_rows=rows))
    assert _too_long(session) == [sentence.format(n=1), sentence.format(n=3)]
    assert affairs_fit.too_long(session) == [("l7_rows", "name", 1)]

    answer_financial_affairs(session, l7_answer="no")
    assert _messages(session) == []
    assert affairs_fit.too_long(session) == []


def test_line_6_rows_under_a_stale_branch_are_never_named_too_long(session):
    # Line 6's rows print only for the question they were given to (R-5); under the other one
    # the filer is asked line 6 again, and nothing about rows that print nowhere
    a, b, c = ({**ROWS["l6_rows"], "name": f"Demo Bank {x}"} for x in "ABC")
    rows = [{**a, "name": _wide("l6_rows.name")}, b, {**c, "name": _over_cap("l6_rows.name")}]
    sentence = TOO_LONG.format(label="line 6's creditor's name", noun="creditor", n="{n}")

    answer_financial_affairs(session, **_yes(6, l6_rows=rows))
    assert _too_long(session) == [sentence.format(n=1), sentence.format(n=3)]
    assert affairs_fit.too_long(session) == [("l6_rows", "name", 1)]

    answer_petition(session, debt_nature="neither")
    assert _messages(session) == [affairs.AFFAIRS_GATE_L6_STALE]
    assert affairs_fit.too_long(session) == []


def test_line_6s_other_words_are_measured_only_beside_the_other_tick(session):
    # The sheet prints "Other: <words>" only under the Other tick (answer_records._paid_for), so
    # words left behind an unticked Other are no box's text and Review names none of them
    a, b, c = ({**ROWS["l6_rows"], "name": f"Demo Bank {x}"} for x in "ABC")
    ticked_wide = {"other": "yes", "other_text": _wide("l6_rows.other_text")}
    ticked_long = {"other": "yes", "other_text": _over_cap("l6_rows.other_text")}
    sentence = TOO_LONG.format(
        label="line 6's other reason for the payment", noun="creditor", n="{n}"
    )

    # Row 1 in the form's first slot, row 4 on the attached sheet
    rows = [{**a, **ticked_wide}, b, c, {**a, **ticked_long}]

    answer_financial_affairs(session, **_yes(6, l6_rows=rows))
    assert _too_long(session) == [sentence.format(n=1), sentence.format(n=4)]
    assert affairs_fit.too_long(session) == [("l6_rows", "other_text", 1)]

    answer_financial_affairs(session, l6_rows=[{**row, "other": None} for row in rows])
    assert _messages(session) == []
    assert affairs_fit.too_long(session) == []


def test_line_6s_other_words_are_measured_as_they_print_trimmed(session):
    # The Other box prints the words trimmed (answer_records._other_words), so spaces typed after
    # words that fit it never make Review call them too long
    words = "W" * 9 + " " * 4
    assert len(words) <= CAPS["l6_rows.other_text"]
    (other_1,) = [
        field
        for field in load_schema("form_107").fields
        if field.binding == "affairs.l6_rows[].other_words" and field.row == 1
    ]
    # The spaces are what the box would refuse, were they printed
    assert affairs_fit._refused({_key(other_1): words})
    assert not affairs_fit._refused({_key(other_1): words.strip()})

    row = {**ROWS["l6_rows"], "other": "yes", "other_text": words}
    answer_financial_affairs(session, **_yes(6, l6_rows=[row]))

    assert affairs_fit.too_long(session) == []
    assert _messages(session) == []


def test_line_9s_case_title_is_measured_across_its_two_boxes(session):
    # COV-10, 4f-ii-R10: the first box takes the whole leading words that fit it, the second the
    # rest, so a title too wide for the first box alone still fits the two
    title = "Demo Collections LLC v. Demo Okonkwo-Fitzgerald"
    assert len(title) <= CAPS["l9_rows.case_title"]
    first, rest = split_at_box(title, FORM_107, "Case title1 9a")
    assert first and rest

    row = {**ROWS["l9_rows"], "case_title": title}
    answer_financial_affairs(session, **_yes(9, l9_rows=[row]))
    assert _too_long(session) == []

    wide = ("WW " * 200)[: CAPS["l9_rows.case_title"]].rstrip()
    answer_financial_affairs(session, l9_rows=[{**row, "case_title": wide}])
    assert _too_long(session) == [
        "Your answer for line 9's case title, in case 1, is too long to fit on Form 107."
    ]

    # On the attached sheet the whole title wraps in its column
    answer_financial_affairs(session, l9_rows=[row, row, {**row, "case_title": wide}])
    assert _too_long(session) == []


def test_a_third_lawsuits_ordinary_case_number_is_never_called_too_long(session):
    # FR-L9-WIDTH: rows 1 and 2 print the number in their own boxes and row 3 on the attached
    # sheet, whose column takes an ordinary court number whole, so Review never asks the filer to
    # rewrite the number a court gave a case
    row = {**ROWS["l9_rows"], "case_number": "2024-CH-0012345"}
    assert len(row["case_number"]) <= CAPS["l9_rows.case_number"]

    answer_financial_affairs(session, **_yes(9, l9_rows=[row, row, row]))

    assert _too_long(session) == []


# Every line Yes with nothing given: each line's "add one" detail
NOTHING_GIVEN = {f"l{n}_answer": "yes" for n in LINES} | {"l6_branch": "consumer"}
# Every line Yes with rows that leave every other detail open
EVERY_OTHER_DETAIL = {
    **NOTHING_GIVEN,
    "l2_rows": [{"street": "1 Demo St", "from": "13/40/2026"}],
    "l4_current_wages": "12.345",
    "l5_last_rows": [{"source": "Demo gift", "amount": "1,000"}, {"source": "Demo prize"}],
    "l6_rows": [
        {"name": "Demo Bank", "date_1": "13/40/2026", "paid": "x", "other": "yes"},
        {"name": "Demo Store"},
    ],
    "l7_rows": [
        {"name": "Demo Relative", "date_2": "2026-09-01", "paid": "-5"},
        {"name": ("WW " * 200)[: CAPS["l7_rows.name"]].rstrip()},
    ],
    "l8_rows": [{"name": "Demo Partner", "date_3": "9/1/2026", "owed": "$40"}],
    "l9_rows": [{"case_title": "Demo v. Demo"}],
    "l10_rows": [{"property": "Demo car", "date": "1/1/2026", "value": "$4,000"}],
    "l11_rows": [
        {
            "name": "Demo Bank",
            "action": "Set off",
            "date": "13/13/2026",
            "amount": "1.2.3",
            "last_4": "12345",
        },
        {"name": "Demo Lender"},
    ],
}


def _every_detail(session) -> list:
    answer_financial_affairs(session, **NOTHING_GIVEN)
    nothing = affairs_step_gaps(session)
    answer_financial_affairs(session, **EVERY_OTHER_DETAIL)
    return nothing + affairs_step_gaps(session)


def test_no_affairs_detail_ever_holds_complete(session):
    gaps = _every_detail(session)

    assert all(gap.kind == "detail" for gap in gaps)
    # Every step 10 detail sentence is among them, so a reader that listed nothing can't pass;
    # step 11's (lines 13-28) are its own gap function's
    expected = {
        value
        for name, value in vars(affairs).items()
        if (line := re.fullmatch(r"AFFAIRS_DETAIL_L(\d+)_\w+", name)) and int(line[1]) <= 12
    }
    expected |= {affairs.AFFAIRS_DETAIL_DATE.format(line=n) for n in (2, 6, 7, 8, 10, 11)}
    expected |= {affairs.AFFAIRS_DETAIL_AMOUNT.format(line=n) for n in (4, 5, 6, 7, 8, 10, 11)}
    expected.add(TOO_LONG.format(label="line 7's insider's name", noun="insider payment", n=2))
    assert {gap.message for gap in gaps} == expected


def test_every_detail_names_form_107_and_every_gate_names_none(session):
    # CR §2.2: a detail shows on Form 107's card; a gate is Complete's and shows on none
    gates = affairs_step_gaps(session)
    assert gates and all(g.kind == "gate" and g.forms == () and g.step == STEP for g in gates)

    details = _every_detail(session)
    assert details
    assert all(g.forms == ("form_107",) and g.step == STEP for g in details)
