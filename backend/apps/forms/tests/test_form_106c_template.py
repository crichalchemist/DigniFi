"""
The court's Schedule C (Official Form 106C, 12/26) template and its index (forms step 4i-c).

Business intent: a filer's claims print in the court's own boxes, thirteen claim rows to the
schedule, each with four one-line boxes for the law. Every one of the template's 145 widgets is
indexed by a tool that reads a hand table by page and rectangle, checked against the tagged render.
The boxes are only 8.64 pt tall (13 of them 8.52), so they print below 6 pt (owner ruling R3); a
page whose bytes drifted, or an index row that points at the wrong box, would put a filer's
exemption in the wrong place on a court filing.
"""

import hashlib
import importlib.util
import json
import re
from collections import Counter

import fitz
import pytest
from django.conf import settings
from pypdf import PdfReader

from apps.forms.services.widgets import template_widgets

ROOT = settings.BASE_DIR.parent
TOOL = ROOT / "data/forms/field_index/tools/build_form_106c_index.py"
PDF_DIR = ROOT / "data/forms/pdfs"
TEMPLATE = "form-106c-final.pdf"
INDEX = ROOT / "data/forms/field_index/form-106c-final.index.json"

# The 13 text boxes 8.52 pt tall (a dagger beside each in the plan's table), as (page, full name):
# the law line that sits against the next line of the claim row. Task 3's every-box size test
# imports this.
DAGGER = frozenset(
    {
        (1, "3"),
        (1, "3_2"),
        (2, "3_3"),
        (2, "any applicable statutory limit_3"),
        (2, "3_4"),
        (2, "3_5"),
        (2, "any applicable statutory limit 3_2"),
        (2, "3_6"),
        (2, "3_7"),
        (2, "2_8"),
        (2, "2_9"),
        (2, "2_10"),
        (2, "undefined_44"),
    }
)

CELL_WORDS = {
    "description": "Brief description of the property",
    "line": "Line from Schedule A/B",
    "value": "Current value of the portion you own",
    "dollars": "Amount of the exemption you claim, $",
    "fair_market_value": "Amount of the exemption you claim, 100% of fair market value",
    "amount": "Amount of the exemption you claim, specific dollar amount",
    "law_1": "Specific laws that allow exemption, line 1",
    "law_2": "Specific laws that allow exemption, line 2",
    "law_3": "Specific laws that allow exemption, line 3",
    "law_4": "Specific laws that allow exemption, line 4",
}
WORDS_CELL = {words: cell for cell, words in CELL_WORDS.items()}


def _tool():
    spec = importlib.util.spec_from_file_location("build_form_106c_index", TOOL)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _rows():
    return json.loads(INDEX.read_text())


def _pdf_widget(doc, row):
    """The PyMuPDF widget an index row names, found by page, name and rectangle."""
    candidates = [
        w
        for w in doc[row["page"] - 1].widgets()
        if w.field_name == row["full_name"]
        and all(abs(a - b) <= 0.06 for a, b in zip(w.rect, row["rect"], strict=True))
    ]
    assert len(candidates) == 1, (row["page"], row["tag"], row["full_name"])
    return candidates[0]


def test_the_committed_index_is_what_the_tool_writes():
    # The index is never hand-edited; the tool reads it off the committed template.
    tool = _tool()
    assert INDEX.read_text() == tool.dumps(tool.index_rows(PDF_DIR / TEMPLATE))


def test_the_template_is_the_courts_12_26_form():
    data = (PDF_DIR / TEMPLATE).read_bytes()
    assert len(data) == 278814
    assert hashlib.sha256(data).hexdigest() == (
        "e15e4a5f13de36399cc267ff02b98bd11c57e7bfca1a8bd57350a990e97d3f42"
    )
    assert _tool().TEMPLATE_SHA256 == hashlib.sha256(data).hexdigest()
    with fitz.open(PDF_DIR / TEMPLATE) as doc:
        text = " ".join(doc[0].get_text().split())
    assert re.search(r"Schedule C: The Property You Claim as Exempt\s+12/26", text)


def test_the_index_refuses_another_template():
    # A tool pointed at a page whose bytes aren't the court's 12/26 form must stop, not index it.
    with pytest.raises(SystemExit, match="sha256"):
        _tool().index_rows(PDF_DIR / "form_b103a.pdf")


def test_every_widget_has_one_row():
    rows = _rows()
    assert len(rows) == 145
    assert Counter(row["type"] for row in rows) == Counter(
        {"Text": 112, "CheckBox": 31, "RadioButton": 2}
    )
    tags = [(row["page"], row["tag"]) for row in rows]
    assert len(set(tags)) == len(tags)
    with fitz.open(PDF_DIR / TEMPLATE) as doc:
        matched = {(row["page"], row["tag"]): _pdf_widget(doc, row) for row in rows}
    assert len({w.xref for w in matched.values()}) == 145
    labels = [row["label"] for row in rows]
    assert len(set(labels)) == len(labels)
    assert all(labels)


def test_no_row_is_stacked_and_every_row_is_adjudicated():
    widgets = template_widgets(TEMPLATE)
    assert len(widgets) == 145
    assert not any(w.stacked for w in widgets)
    assert all(w.printed for w in widgets)
    assert {row["basis"] for row in _rows()} == {"adjudicated"}


def test_each_claim_row_sits_in_one_band_and_its_law_lines_run_down_the_row():
    # Reading the PDF's own rectangles (the index keeps one decimal), each claim row's ten boxes
    # sit on one page, inside the band its four law lines span, and the law lines run down it.
    claim = {}
    for row in _rows():
        match = re.fullmatch(r"Row (\d+): (.+)", row["label"])
        if match:
            claim.setdefault(int(match[1]), {})[WORDS_CELL[match[2]]] = row
    assert sorted(claim) == list(range(1, 14))
    assert all(set(cells) == set(CELL_WORDS) for cells in claim.values())
    owner_of = Counter(
        (row["page"], row["tag"]) for cells in claim.values() for row in cells.values()
    )
    assert max(owner_of.values()) == 1  # no box in two rows
    assert not any(
        r["full_name"] == "undefined_7" and r["label"].startswith("Row") for r in _rows()
    )
    with fitz.open(PDF_DIR / TEMPLATE) as doc:
        for number, cells in claim.items():
            assert len({row["page"] for row in cells.values()}) == 1, number
            rects = {cell: _pdf_widget(doc, row).rect for cell, row in cells.items()}
            tops = [rects[f"law_{k}"].y0 for k in (1, 2, 3, 4)]
            assert tops == sorted(set(tops)), (number, tops)  # strictly increasing
            pitches = [b - a for a, b in zip(tops, tops[1:], strict=False)]
            assert all(9.0 <= p <= 9.4 for p in pitches), (number, pitches)
            low, high = tops[0] - 1, rects["law_4"].y1 + 1
            for cell, rect in rects.items():
                centre = (rect.y0 + rect.y1) / 2
                assert low <= centre <= high, (number, cell, centre)


def test_one_box_stands_for_every_description_and_every_law_line():
    # R-13: one size covers all 13 description boxes and all 52 law boxes, so one planned size
    # per kind is a true statement about the page. Raw rectangles differ in their last digits.
    with fitz.open(PDF_DIR / TEMPLATE) as doc:
        boxes = {}
        for row in _rows():
            match = re.fullmatch(r"Row (\d+): (.+)", row["label"])
            if match:
                boxes[(int(match[1]), WORDS_CELL[match[2]])] = _pdf_widget(doc, row)
    descriptions = [w for (n, cell), w in boxes.items() if cell == "description"]
    laws = [w for (n, cell), w in boxes.items() if cell.startswith("law_")]
    assert len(descriptions) == 13 and len(laws) == 52
    assert {(round(w.rect.width, 2), round(w.rect.height, 2)) for w in descriptions} == {
        (97.32, 8.64)
    }
    assert {round(w.rect.width, 2) for w in laws} == {124.56}
    heights = {round(w.rect.height, 2) for w in laws}
    assert heights <= {8.64, 8.52}
    box_1 = boxes[(1, "law_1")]
    assert round(box_1.rect.height, 2) == max(heights) == 8.64


def _has_background(path):
    """True when any widget of the PDF has a /MK /BG of its own, read with pypdf."""
    for page in PdfReader(path).pages:
        for annot in page.get("/Annots") or []:
            node = annot.get_object()
            while node is not None:
                if "/BG" in node.get("/MK", {}):
                    return True
                parent = node.get("/Parent")
                node = parent.get_object() if parent is not None else None
    return False


def test_no_box_has_a_background_of_its_own():
    # So nothing hides the page's printed words under a box, and Schedule C needs no ruled-line
    # cover: the fact behind dropping Schedule C from the forms that paint a district background.
    assert not _has_background(PDF_DIR / TEMPLATE)


def test_the_short_text_boxes_are_exactly_the_thirteen_dagger_law_lines():
    with fitz.open(PDF_DIR / TEMPLATE) as doc:
        short = {
            (number, w.field_name)
            for number, page in enumerate(doc, start=1)
            for w in page.widgets()
            if w.field_type_string == "Text" and w.rect.height < 8.6
        }
    assert short == DAGGER
    assert len(DAGGER) == 13
