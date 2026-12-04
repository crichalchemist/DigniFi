"""
The court's Form 103A (Application for Individuals to Pay the Filing Fee in Installments, 12/15)
template and its index (forms step 4h).

Business intent: a filer's payment schedule prints in the court's own boxes on page 1, and the
court's order on page 2 stays the court's. Every one of the template's 51 widgets is indexed by a
tool that reads a hand table checked against the tagged render. Page 2 repeats page 1's names and
tooltips (`Application.Fee.Amt.1st.When`, "When are you sending 1st installment?"), yet its two
"[ ]" boxes are the judge's choice between the terms the filer proposed and terms the court sets;
a label taken from the name or tooltip would let a binding tick the judge's box for the filer.
A page whose bytes drifted is a form nobody checked.
"""

import hashlib
import importlib.util
import json
from collections import Counter

from django.conf import settings
from pypdf import PdfReader

from apps.forms.field_index import load_index
from apps.forms.services.widgets import _stacked

ROOT = settings.BASE_DIR.parent
TOOL = ROOT / "data/forms/field_index/tools/build_form_103a_index.py"
INDEX_DIR = ROOT / "data/forms/field_index"
PDF_DIR = ROOT / "data/forms/pdfs"
TEMPLATE = "form_b103a.pdf"
INDEX = INDEX_DIR / "form_b103a.index.json"
COURTS_ORDER = "Court's order: "


def _tool():
    spec = importlib.util.spec_from_file_location("build_form_103a_index", TOOL)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _rows():
    return json.loads(INDEX.read_text())


def _kids(name, page):
    return [row for row in _rows() if row["full_name"] == name and row["page"] == page]


def test_the_committed_index_is_what_the_tool_writes():
    # The index is never hand-edited; the tool reads it off the committed template.
    tool = _tool()
    assert INDEX.read_text() == tool.dumps(tool.index_rows(PDF_DIR / TEMPLATE))


def test_the_template_is_the_courts_12_15_form():
    data = (PDF_DIR / TEMPLATE).read_bytes()
    assert hashlib.sha256(data).hexdigest() == (
        "0f25f8fc11c6b562c551c3efdf326672f9dc3c8f9c4ec5cb51ba38651ea6ba5b"
    )
    assert len(data) == 101213
    reader = PdfReader(PDF_DIR / TEMPLATE)
    assert len(reader.pages) == 2
    assert "Official Form 103A" in reader.pages[0].extract_text()
    assert "12/15" in reader.pages[0].extract_text()


def test_every_widget_has_one_row():
    rows = _rows()
    assert len(rows) == 51
    assert Counter(row["type"] for row in rows) == Counter(
        {"Text": 32, "CheckBox": 13, "ComboBox": 2, "Button": 4}
    )
    assert Counter(row["page"] for row in rows) == Counter({1: 26, 2: 25})
    assert len({row["full_name"] for row in rows}) == 37
    tags = [(row["page"], row["tag"]) for row in rows]
    assert len(set(tags)) == len(tags)
    labels = [row["label"] for row in rows]
    assert len(set(labels)) == len(labels)
    assert all(label for label in labels)


def test_buttons_are_form_controls_and_the_rest_adjudicated():
    for row in _rows():
        expected = "form_control" if row["type"] == "Button" else "adjudicated"
        assert row["basis"] == expected, row["label"]


def test_page_1s_first_payment_choices_are_t10_and_t13():
    # The filer's own "when" for payment 1: with the petition, or on or before a date. Each is
    # one widget of a shared name, so a binding must name it by its tag.
    kids = _kids("Application.Fee.Amt.1st.When", 1)
    assert [(r["tag"], r["on_state"]) for r in kids] == [
        ("T10", "WithPetition"),
        ("T13", "OtherDate"),
    ]
    assert [r["option_text"] for r in kids] == [
        "With the filing of the petition",
        "On or before this date",
    ]
    assert all(r["line"] == "2" for r in kids)
    assert not any(r["label"].startswith(COURTS_ORDER) for r in kids)


def test_page_2s_order_choices_are_labelled_the_courts():
    # A trap: page 2's two "[ ]" boxes share page 1's name, states and tooltip, but they are
    # the judge's choice. Their labels and words are the order's, never the filer's question.
    kids = _kids("Application.Fee.Amt.1st.When", 2)
    assert [(r["tag"], r["on_state"]) for r in kids] == [
        ("T9", "WithPetition"),
        ("T10", "OtherDate"),
    ]
    assert all(r["tooltip"] == "When are you sending 1st installment?" for r in kids)
    assert all(r["label"].startswith(COURTS_ORDER) for r in kids)
    assert [r["option_text"] for r in kids] == [
        "The debtor(s) may pay the filing fee in installments on the terms proposed in the "
        "application.",
        "The debtor(s) must pay the filing fee according to the following terms:",
    ]
    # Below the caption (T1-T8: names, court, case number, chapter), every box on page 2 but the
    # buttons is the court's: the order's terms, its total, the judge's date and signature.
    for row in _rows():
        if row["page"] == 2 and int(row["tag"][1:]) > 8 and row["type"] != "Button":
            assert row["label"].startswith(COURTS_ORDER), row["label"]


def test_page_2s_chapter_boxes_overlap_but_none_is_stacked():
    # Page 2's four chapter boxes overlap their neighbours, but by less than half a box, so the
    # filler draws each of them; `_stacked` would skip the second of a pair as a duplicate. No
    # other widget of the form is stacked either.
    chapter = sorted(_kids("Filing Chapter1", 2), key=lambda r: r["rect"][1])
    assert [r["on_state"] for r in chapter] == ["7", "11", "12", "13"]
    for upper, lower in zip(chapter, chapter[1:], strict=False):
        assert lower["rect"][1] < upper["rect"][3], (upper["tag"], lower["tag"])
    widgets = [w for ws in load_index(TEMPLATE).values() for w in ws]
    assert len(widgets) == 51
    assert _stacked(widgets) == set()
