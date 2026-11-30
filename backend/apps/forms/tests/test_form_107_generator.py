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
import re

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


# The heads of lines 21-26's second blocks: the table writes a box there as "<head>, <its caption>",
# and the crop reads the caption beside the box, the head printed once above the block.
BLOCK_HEADS = (
    "Governmental unit",
    "Who else had access to it?",
    "Who else has or had access to it?",
    "Where is the property?",
    "Court or agency",
)
# The boxes whose crop doesn't show the table's words beside them, each with the cell it holds,
# typed from its crop (viewed for FR-TESTS). Lines 13 and 14 caption the lower street box "Number
# Street" and leave the upper uncaptioned, and the upper takes the street so an address reads top
# to bottom (R-20). Line 14's and line 22's who-else blocks print City, State and ZIP Code bunched
# left of their boxes (Ruling T3-MIN), so the State and ZIP boxes sit right of every caption.
CROP_DIFFERS = {
    (6, "T26"): "affairs.l13_rows[].street_2",
    (6, "T38"): "affairs.l13_rows[].street_2",
    (7, "T12"): "affairs.l14_rows[].street_2",
    (7, "T14"): "affairs.l14_rows[].state",
    (7, "T15"): "affairs.l14_rows[].zip",
    (10, "T14"): "affairs.l22_rows[].access_state",
    (10, "T15"): "affairs.l22_rows[].access_zip",
}


def _caption(words: str) -> tuple[str, bool]:
    """The words a box's own caption prints, and whether the table names it a heading's second
    line: the table's ", first" and ", second" (and ", first line", ", second line", ", its words")
    say which of a heading's lines it is, and a column head before ": " or a block head before ", "
    prints once above the boxes it heads."""
    words = words.removesuffix(", its words")
    found = re.fullmatch(r"(.*), (first|second)(?: line)?", words)
    second = bool(found) and found[2] == "second"
    if found:
        words = found[1]
    words = words.rsplit(": ", 1)[-1]
    for head in BLOCK_HEADS:
        words = words.removeprefix(f"{head}, ")
    return words, second


def _says(seen: str, words: str) -> bool:
    return re.search(rf"(?<!\w){re.escape(words)}(?!\w)", seen) is not None


def test_each_lines_13_to_28_box_holds_the_words_its_crop_shows():
    # The table names each box by the form's words for its cell, and SEEN holds the words the
    # builder read off each box's crop: the two must agree, so swapping two boxes whose names don't
    # say which is which (line 15's Describe1 and Describe2, the description and the insurance)
    # fails here, not on a filer's sworn form (FR-TESTS).
    tool = _tool()
    crops = [
        crop
        for crop in tool._crops(tool._index())
        if crop.spec is not None
        and (crop.spec["repeat"] or "").startswith("f107_l")
        and int(crop.spec["repeat"].removeprefix("f107_l").split("_")[0]) >= 13
    ]
    # Every row box of lines 13-28, one crop a widget, so a reader that matched nothing can't pass
    assert len(crops) == 249

    wrong = []
    for crop in crops:
        place = (crop.widget["page"], crop.widget["tag"])
        seen = tool.SEEN[place]
        if place in CROP_DIFFERS:
            if crop.spec["binding"] != CROP_DIFFERS[place]:
                wrong.append((place, crop.spec["binding"], seen))
            continue
        caption, second = _caption(crop.spec["label"].split(": ", 1)[1])
        if not _says(seen, caption) or second != ("second line" in seen):
            wrong.append((place, crop.spec["label"], seen))
    assert wrong == []
