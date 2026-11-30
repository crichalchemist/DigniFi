"""
Form 107's schema, its addendum rows and its caps are written by a tool, never by hand (forms step
4f-ii, Task 2).

Business intent: a hand edit to one of Form 107's bindings, or to a cap that decides whether a long
creditor name is flagged, would be undone by the next run of build_form_107.py, or kept while the
table it came from changed. These tests fail on any difference between what the tool writes and
what is committed. Where each box belongs is judged by test_form_107_schema.py and tier 1.
"""

import importlib.util
import json

from django.conf import settings

ROOT = settings.BASE_DIR.parent
TOOLS = ROOT / "data/forms/field_index/tools"
ADDENDUM = ROOT / "data/forms/field_index/audit/step2_verification.json"
SCHEMAS = ROOT / "data/forms/schemas"


def _tool():
    spec = importlib.util.spec_from_file_location("build_form_107", TOOLS / "build_form_107.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_form_107s_schema_is_what_the_tool_writes():
    tool = _tool()

    schema, _ = tool.build()

    committed = (SCHEMAS / "form_107.json").read_text()
    assert json.loads(committed) == schema
    # Bytes too: a hand reformat would pass the parsed comparison and churn the next run.
    assert committed == tool.dumps(schema)


def test_step2_verification_is_what_the_tool_writes():
    tool = _tool()

    _, rows = tool.build()

    addendum_text = ADDENDUM.read_text()
    committed = json.loads(addendum_text)
    assert [r for r in committed if tool.owned(r)] == rows
    # Lines 1-12's 218 bindings, the header's name, line 6's two check6 boxes (4d) and page 12's
    # paid-help pair, which PAGE_12_KEPT holds, lines 13-19's 107 bindings (4g-ii Task 3), lines
    # 20-24's 87 bindings (4g-ii Task 4) and lines 25-28's 75, line 26's derived No among them
    # (4g-ii Task 5).
    assert len(rows) == 492
    assert addendum_text == tool.merged_text(addendum_text, rows)
    # The run sits where Form 107's first row sat: after 106Sum's and before 103B's.
    schemas = [r["schema"] for r in committed]
    first = schemas.index("form_107")
    assert schemas[first - 1] == "form_106sum"
    assert schemas[first + len(rows)] == "form_103b"


def test_the_caps_are_what_the_tool_measures():
    tool = _tool()

    committed = (SCHEMAS / "form_107.limits.json").read_text()

    assert committed == tool.dumps(tool.limits())


def test_the_caps_and_labels_are_one_key_set_and_split_cells_sum_their_boxes():
    # Only a labelled cell is measured (4f-ii-R9), and a trust's name printed across line 19's two
    # boxes may fill both, so its cap is the two boxes' together (4f-ii-R10, R-11); so is line 26's
    # case title across its two.
    tool = _tool()
    limits = json.loads((SCHEMAS / "form_107.limits.json").read_text())

    trust = limits["caps"]["l19_rows.trust"]

    assert set(limits["caps"]) == set(limits["cell_labels"])
    # Lines 1-12's 37 and lines 13-28's 95 (OC §2.7)
    assert len(limits["caps"]) == len(limits["cell_labels"]) == 132
    built, _ = tool.build()
    halves = ("affairs.l19_rows[].trust_1", "affairs.l19_rows[].trust_2")
    assert trust == sum(tool._narrowest(built, half) for half in halves)
    halves = ("affairs.l26_rows[].case_title_1", "affairs.l26_rows[].case_title_2")
    assert limits["caps"]["l26_rows.case_title"] == sum(
        tool._narrowest(built, half) for half in halves
    )
