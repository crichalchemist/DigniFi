"""
The signing and filing guide names places on the court's forms: the part a form is signed under,
the pages of Form 101's Part 7, the phone and email on page 8, line 15's four choices. Each is a
fact about a template, so each is read off the template here. If the court moves a box, the
guide's sentence is wrong and a test below fails (R-28).

The guide's data is typed in the browser (guideForms.ts, copy.ts), so the tests read those files
as text, as test_petition_frontend_copy.py does.
"""

import re

import fitz
import pytest

from apps.forms.field_index import load_index
from apps.forms.registry import FORM_REGISTRY, _always, get_all_form_types
from apps.forms.schema import load_schema
from apps.forms.tests.test_signing_lines import SIGNING_LINES
from apps.intake.tests.test_petition_frontend_copy import (
    FRONTEND,
    PDFS,
    _page_words,
    _record_body,  # noqa: F401  (R-27's import list names it)
    _string_record,
)

COPY = FRONTEND / "constants" / "copy.ts"
FORM_TEXT = FRONTEND / "constants" / "formText.ts"
GUIDE_FORMS = FRONTEND / "components" / "guide" / "guideForms.ts"


@pytest.fixture(autouse=True)
def _frontend_is_here():
    if not FRONTEND.is_dir():
        pytest.skip("the frontend's source isn't here (compose's backend mounts backend/ only)")


def _conditional_forms_the_guide_names() -> list[str]:
    """The items of guideForms.ts's `GUIDE_CONDITIONAL_FORMS`, one `'form_type',` a line."""
    text = GUIDE_FORMS.read_text()
    match = re.search(
        r"^export const GUIDE_CONDITIONAL_FORMS\b[^\n]*= \[\n(.*?)^\];", text, re.M | re.S
    )
    assert match, "guideForms.ts has no GUIDE_CONDITIONAL_FORMS array"
    body = match.group(1)
    items = re.findall(r"^  '(\w+)',$", body, re.M)
    lines = [line for line in body.splitlines() if line.strip()]
    assert len(items) == 6
    assert len(items) == len(lines), "each item sits on a line of its own"
    return items


def _heading(name: str) -> str:
    """One Form 101 heading constant of formText.ts; `\\s` spans prettier's line break (PF-3)."""
    match = re.search(rf"^export const {name}\s*=\s*'([^'\n]*)';", FORM_TEXT.read_text(), re.M)
    assert match, f"formText.ts has no {name}"
    return match.group(1)


def _widget(form: str, box: str):
    """The one index widget a box names, with its page (1-based) and rect."""
    widgets = load_index(load_schema(form).template_filename)[box]
    assert isinstance(widgets, tuple)
    assert len(widgets) == 1
    return widgets[0]


def test_the_guide_names_form_types_in_filing_order():
    assert list(_string_record(COPY, "GUIDE_FORM_NAMES")) == get_all_form_types()


def test_the_six_forms_the_guide_names_by_rule_are_the_registrys_conditional_forms():
    conditional = [t for t in get_all_form_types() if FORM_REGISTRY[t].applies is not _always]
    assert _conditional_forms_the_guide_names() == conditional


def test_every_form_held_blank_for_wet_ink_is_a_place_to_sign_in_the_guide():
    assert set(_string_record(COPY, "GUIDE_SIGN_PLACES")) == set(SIGNING_LINES)
    assert len(SIGNING_LINES) == 10


@pytest.mark.parametrize(
    ("form", "box"),
    [
        ("form_103a", "Debtor Sig.1"),
        ("form_103b", "undefined_38"),
        ("form_107", "Signature of Debtor 1"),
        ("form_108", "Signature of Debtor 1"),
        ("form_121", "Debtor1.signature"),
        ("form_122a1", "Debtor1.sig"),
        ("form_122a2", "Debtor1.sig"),
    ],
)
def test_each_named_part_is_the_one_its_form_is_signed_under(form, box):
    assert box in SIGNING_LINES[form]
    named = re.search(r"Part (\d+)", _string_record(COPY, "GUIDE_SIGN_PLACES")[form])
    assert named, f"the guide's place for {form} names no part"
    widget = _widget(form, box)
    with fitz.open(PDFS / load_schema(form).template_filename) as document:
        page = document[widget.page - 1]
        above = [
            (hit.y0, k)
            for k in range(1, 16)
            for hit in page.search_for(f"Part {k}:")
            if hit.y1 <= widget.rect[1]
        ]
    assert above, f"{form} prints no part heading above {box}"
    assert sorted(above)[-1][1] == int(named.group(1))


def test_form_101_is_signed_under_part_7_on_page_7_and_on_page_8():
    index = load_index(load_schema("form_101").template_filename)
    for box in ("MM", "DD", " YYYY"):
        assert {w.page for w in index[box]} == {7}
    for box in ("MM  DD_2", " YYYY_4", "undefined_23"):
        assert {w.page for w in index[box]} == {8}
    assert _heading("FORM_101_PART_7_HEADING") in _page_words("form_b101.pdf", 7)
    assert _heading("FORM_101_PAGE_8_HEADING") in _page_words("form_b101.pdf", 8)


def test_page_8_prints_the_phone_and_email_and_leaves_the_cell_phone_blank():
    schema = load_schema("form_101")
    index = load_index(schema.template_filename)
    bound = {field.pdf_field for field in schema.fields}
    for box in ("Contact phone_2", "Email address_2"):
        assert box in bound
        assert {w.page for w in index[box]} == {8}
    assert "Cell phone" not in bound
    assert "Cell phone_2" not in bound


def test_line_15s_third_and_fourth_choices_are_the_laws_exceptions():
    schema = load_schema("form_101")
    index = load_index(schema.template_filename)
    rule_of = {field.pdf_field: field.rule for field in schema.fields}
    boxes = [
        widget
        for widgets in index.values()
        for widget in widgets
        if widget.page == 5
        and widget.label.startswith("Debtor 1, line 15:")
        and "not required, " not in widget.label
    ]
    assert len(boxes) == 4
    boxes.sort(key=lambda widget: widget.rect[1])
    assert [rule_of[widget.full_name] for widget in boxes] == [
        "credit_counseling_certificate",
        "credit_counseling_no_certificate",
        "credit_counseling_exigent",
        "credit_counseling_not_required",
    ]
