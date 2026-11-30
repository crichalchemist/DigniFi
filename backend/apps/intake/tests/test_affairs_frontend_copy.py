"""
Steps 10 and 11 ask Form 107 lines 2 and 4-28 in the browser and the server judges them, so a
few things are typed on both sides: the gap sentences Continue and Review show (copy.ts, mirrored
in affairs.py), the row nouns and the boxes each row needs (affairsGaps.ts), the record's keys and
cells a save sends (affairsGaps.ts, from FinancialAffairsAnswers), the too-long caps and labels
(affairsLimits.ts, from form_107.limits.json), and the cases both sides' gap helpers run
(affairsGapCases.json for step 10, propertyGapCases.json for step 11; their too-long cases are
length cases only, since the browser can't run check()). A sentence worded differently on one side
tells the filer one thing on the step and another on Review; a key or cell spelled differently
makes every save of the step a 400.
"""

import json
import re
import shutil
from decimal import Decimal
from pathlib import Path

import pytest
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

from apps.intake import affairs
from apps.intake.models import (
    AFFAIRS_AMOUNT_CELLS,
    AFFAIRS_DATE_CELLS,
    FinancialAffairsAnswers,
    IncomeInfo,
    IntakeSession,
    PropertyAffairsAnswers,
)
from apps.intake.tests.builders import (
    answer_financial_affairs,
    answer_household,
    answer_property_affairs,
)
from apps.intake.tests.test_petition_frontend_copy import FRONTEND, _copy_sentences, _record_body

AFFAIRS_DIR = FRONTEND / "components" / "wizard" / "steps" / "affairs"
GAPS_TS = AFFAIRS_DIR / "affairsGaps.ts"
PROPERTY_GAPS_TS = AFFAIRS_DIR / "propertyGaps.ts"
CASES = AFFAIRS_DIR / "affairsGapCases.json"
PROPERTY_CASES = AFFAIRS_DIR / "propertyGapCases.json"
LIMITS_TS = FRONTEND / "constants" / "affairsLimits.ts"
LIMITS = settings.BASE_DIR.parent / "data" / "forms" / "schemas" / "form_107.limits.json"
PREFIXES = ("AFFAIRS_GATE_", "AFFAIRS_DETAIL_")
# One constant each for OC's per-line sentences, compared filled (COV-19)
PER_LINE = ("AFFAIRS_DETAIL_DATE", "AFFAIRS_DETAIL_AMOUNT")
# A sentence in copy.ts that the browser never shows, so no case holds it: the browser never sees
# the filer's stored SSN or ITIN, so only the server can tell an EIN equals one (G14, 4gii-2)
SERVER_ONLY_SENTENCES = frozenset({"AFFAIRS_DETAIL_L27_EIN_SAME"})


@pytest.fixture(autouse=True)
def _frontend_is_here():
    if not FRONTEND.is_dir():
        pytest.skip("the frontend's source isn't here (compose's backend mounts backend/ only)")


def _server_sentences() -> dict[str, str]:
    return {
        name: value
        for name, value in vars(affairs).items()
        if name.startswith(PREFIXES) and isinstance(value, str)
    }


def test_the_gap_sentences_are_the_browsers():
    browser = _copy_sentences("AFFAIRS_GATE_") | _copy_sentences("AFFAIRS_DETAIL_")
    server = _server_sentences()
    # Both directions, so a sentence one side adds and the other lacks fails
    assert set(browser) == set(server)
    for name, words in server.items():
        if name in PER_LINE:
            assert browser[name].format(line=6) == words.format(line=6), name
        else:
            assert browser[name] == words, name
    # Step 10's 11 gates and 22 details, and step 11's 16 gates and 37 details, so a reader that
    # matched nothing can't pass
    assert len(server) == 86


def _string_lists(text: str) -> list[list[str]]:
    """Each innermost `[...]` of single-quoted strings, in order."""
    return [re.findall(r"'(\w+)'", inner) for inner in re.findall(r"\[([^\[\]]*)\]", text)]


def _entries(name: str, path: Path = GAPS_TS) -> dict[str, str]:
    """A record of plain keys in affairsGaps.ts (or `path`), each key to its value's text, however
    prettier wraps it."""
    body = _record_body(path, name)
    parts = re.split(r"^  (\w+):", body, flags=re.M)
    return dict(zip(parts[1::2], parts[2::2], strict=True))


def test_the_row_nouns_and_required_cells_are_the_browsers():
    nouns = {
        key: re.search(r"['\"]([^'\"]+)['\"]", value)[1]
        for key, value in _entries("AFFAIRS_ROW_NOUNS").items()
    }
    assert nouns == affairs.AFFAIRS_ROW_NOUNS
    # Step 10's 10 lists and step 11's 16
    assert len(nouns) == 26

    required = {
        key: tuple(tuple(group) for group in _string_lists(value))
        for key, value in _entries("AFFAIRS_REQUIRED_CELLS").items()
    }
    assert required == affairs.REQUIRED_CELLS
    assert set(required) == set(nouns)


def test_the_record_keys_and_cells_are_the_browsers():
    source = GAPS_TS.read_text()
    keys = re.search(r"^export const AFFAIRS_KEYS = \[(.*?)\] as const;", source, re.M | re.S)
    assert keys, "affairsGaps.ts has no AFFAIRS_KEYS"
    # In line order; l4_year is the server's stamp, never sent
    assert re.findall(r"'(\w+)'", keys[1]) == [
        key for key in FinancialAffairsAnswers.KEYS if key != "l4_year"
    ]

    cells = {
        key: tuple(_string_lists(value)[0]) for key, value in _entries("AFFAIRS_LIST_CELLS").items()
    }
    assert cells == FinancialAffairsAnswers.LIST_CELLS


def test_the_part_2_keys_and_cells_are_the_browsers():
    # Step 11 sends these keys and cells (propertyGaps.ts); one spelled differently is a 400 on
    # every save of the step, and a key left out is an answer that never reaches the form
    source = PROPERTY_GAPS_TS.read_text()
    pattern = r"^export const PROPERTY_AFFAIRS_KEYS = \[(.*?)\] as const;"
    keys = re.search(pattern, source, re.M | re.S)
    assert keys, f"propertyGaps.ts has no match for {pattern}"
    assert re.findall(r"'(\w+)'", keys[1]) == list(PropertyAffairsAnswers.KEYS)
    assert len(PropertyAffairsAnswers.KEYS) == 37

    cells = {
        key: tuple(_string_lists(value)[0])
        for key, value in _entries("PROPERTY_LIST_CELLS", PROPERTY_GAPS_TS).items()
    }
    assert list(cells) == list(PropertyAffairsAnswers.LIST_CELLS)
    for name, listed in PropertyAffairsAnswers.LIST_CELLS.items():
        assert cells[name] == listed, name
    assert len(cells) == 16


def _quoted_strings(name: str, path: Path = GAPS_TS) -> list[str]:
    """The quoted strings of a constant `const NAME = …;` in affairsGaps.ts (or `path`), exported
    or not, in order, however prettier wraps it."""
    match = re.search(rf"^(?:export )?const {name} = (.*?);$", path.read_text(), re.M | re.S)
    assert match, f"{path.name} has no {name}"
    return re.findall(r"'(\w+)'", match[1])


def test_the_boxes_each_detail_reads_are_the_servers():
    # The step and Review would disagree on line 4 (one says "Enter your income…", the other
    # nothing) if the browser forgot one of its six amounts, and on a date or an amount line if
    # it checked a different set of boxes than the server does
    assert _quoted_strings("L4_AMOUNT_KEYS") == list(FinancialAffairsAnswers.L4_AMOUNT_KEYS)
    assert len(FinancialAffairsAnswers.L4_AMOUNT_KEYS) == 6
    assert set(_quoted_strings("DATE_CELLS")) == FinancialAffairsAnswers.DATE_CELLS
    assert set(_quoted_strings("AMOUNT_CELLS")) == FinancialAffairsAnswers.AMOUNT_CELLS


def test_the_browsers_ceilings_are_the_servers():
    # Steps 10 and 11 stop typing at these (AffairsRows.tsx) and the server refuses a whole save
    # past them, so a ceiling higher in the browser is a 400 on the filer's save (FR-MINORS M14)
    source = (AFFAIRS_DIR / "AffairsRows.tsx").read_text()
    found = {
        name: int(value)
        for name, value in re.findall(r"^const (\w+_CEILING) = (\d+);$", source, re.M)
    }
    shared = {"TEXT_CEILING", "SHAPED_CEILING", "ROW_CEILING"}
    assert set(found) == shared | {"STATEMENT_CEILING"}
    for record in (FinancialAffairsAnswers, PropertyAffairsAnswers):
        for name in shared:
            assert found[name] == getattr(record, name), (record.__name__, name)
    # Line 12's statement is step 10's alone
    assert found["STATEMENT_CEILING"] == FinancialAffairsAnswers.STATEMENT_CEILING


def test_the_line_27_boxes_the_step_counts_are_the_servers():
    # A box left off the browser's list would show "Check each kind of connection…" on step 11
    # to a filer who ticked only that box, while Review listed nothing (FR-MINORS M4)
    keys = _quoted_strings("L27_TICK_KEYS", PROPERTY_GAPS_TS)
    assert keys == list(PropertyAffairsAnswers.TICK_KEYS)
    assert len(keys) == 5


def _quoted_key_record(name: str) -> dict[str, str]:
    """A record of quoted dotted keys in affairsLimits.ts to a number or a string in either quote
    style (prettier writes one holding an apostrophe in double quotes), in order."""
    match = re.search(
        rf"^export const {name}\b[^\n]*= \{{\n(.*?)^\}};", LIMITS_TS.read_text(), re.M | re.S
    )
    assert match, f"affairsLimits.ts has no {name}"
    found = re.findall(r"^  '([\w.]+)':\s*(?:(\d+)|'([^'\n]*)'|\"([^\"\n]*)\"),$", match[1], re.M)
    return {key: number or single or double for key, number, single, double in found}


def test_the_browsers_caps_and_labels_are_the_tools():
    limits = json.loads(LIMITS.read_text())
    caps = {key: int(cap) for key, cap in _quoted_key_record("AFFAIRS_TEXT_LIMITS").items()}
    assert caps == limits["caps"] == affairs.CAPS
    labels = _quoted_key_record("AFFAIRS_CELL_LABELS")
    assert labels == limits["cell_labels"] == affairs.CELL_LABELS
    # 4f-ii-R9: only a labelled cell is capped, measured or named
    assert set(caps) == set(labels)
    # Lines 1-12's 37, lines 13-19's 34 (4g-ii Task 3), lines 20-24's 37 (4g-ii Task 4) and lines
    # 25-28's 24 (4g-ii Task 5)
    assert len(caps) == 132


def test_a_limits_file_whose_caps_and_labels_differ_is_refused(settings, tmp_path):
    # A cap with no label would be measured and named by no words; a label with no cap never
    # measured. Either is the tool's mistake, refused before any filer meets it
    limits = json.loads(LIMITS.read_text())
    limits["caps"]["l2_rows.state"] = 2
    (tmp_path / "form_107.limits.json").write_text(json.dumps(limits))
    settings.FORM_SCHEMAS_DIRECTORY = str(tmp_path)

    with pytest.raises(ImproperlyConfigured, match=r"l2_rows\.state"):
        affairs._read_affairs_limits()

    shutil.copy(LIMITS, tmp_path / "form_107.limits.json")
    assert affairs._read_affairs_limits()["caps"] == affairs.CAPS


def _built(user, district, debt_nature: str | None, answers: dict):
    session = IntakeSession.objects.create(user=user, district=district)
    IncomeInfo.objects.create(
        session=session, marital_status="not_married", monthly_gross_wages=Decimal("3000.00")
    )
    # No step 10 record but the case's own
    answer_household(session, debt_nature={"debt_nature": debt_nature}, financial_affairs=None)
    if answers:
        answer_financial_affairs(session, **answers)
    return session


def test_the_case_file_is_what_the_server_says(filer):
    _, first = filer
    cases = json.loads(CASES.read_text())
    assert len(cases) >= 30
    for case in cases:
        session = _built(first.user, first.district, case["debt_nature"], case["answers"])
        gaps = [{"message": g.message, "kind": g.kind} for g in affairs.affairs_step_gaps(session)]
        assert gaps == case["gaps"], case["name"]
    # Every sentence is pinned by some case on both sides, in one of the two steps' files: each
    # gate, each detail, and the date and amount sentences on every line that asks a date or an
    # amount (FR-MINORS M7)
    both = cases + json.loads(PROPERTY_CASES.read_text())
    seen = {gap["message"] for case in both for gap in case["gaps"]}
    for name, words in _server_sentences().items():
        if name in SERVER_ONLY_SENTENCES or name in PER_LINE:
            continue
        assert words in seen, name
    lists = {**FinancialAffairsAnswers.LIST_CELLS, **PropertyAffairsAnswers.LIST_CELLS}
    lines_with = {
        sentence: {
            int(re.match(r"l(\d+)_", list_name)[1])
            for list_name, cells in lists.items()
            if set(cells) & kind
        }
        for sentence, kind in (
            (affairs.AFFAIRS_DETAIL_DATE, AFFAIRS_DATE_CELLS),
            (affairs.AFFAIRS_DETAIL_AMOUNT, AFFAIRS_AMOUNT_CELLS),
        )
    }
    lines_with[affairs.AFFAIRS_DETAIL_AMOUNT].add(4)  # line 4's six amounts are the record's own
    assert len(lines_with[affairs.AFFAIRS_DETAIL_DATE]) > 10
    for sentence, lines in lines_with.items():
        missing = [n for n in sorted(lines) if sentence.format(line=n) not in seen]
        assert missing == [], sentence
    assert any(case["gaps"] == [] for case in cases)


def _built_part_2(user, district, answers: dict):
    session = IntakeSession.objects.create(user=user, district=district)
    IncomeInfo.objects.create(
        session=session, marital_status="not_married", monthly_gross_wages=Decimal("3000.00")
    )
    # No step 10 record, and no step 11 record but the case's own
    answer_household(session, financial_affairs=None, property_affairs=None)
    if answers:
        answer_property_affairs(session, **answers)
    return session


def test_the_part_2_case_file_is_what_the_server_says(filer):
    _, first = filer
    cases = json.loads(PROPERTY_CASES.read_text())
    assert len(cases) >= 40
    for case in cases:
        session = _built_part_2(first.user, first.district, case["answers"])
        found = affairs.property_affairs_step_gaps(session)
        gaps = [{"message": g.message, "kind": g.kind} for g in found]
        assert gaps == case["gaps"], case["name"]
        # R2-7: every gap is step 11's; a gate shows on no form's card, a detail on Form 107's
        for gap in found:
            assert gap.step == "last_few_years_2", case["name"]
            assert gap.forms == (() if gap.kind == "gate" else ("form_107",)), case["name"]
    assert any(case["gaps"] == [] for case in cases)
