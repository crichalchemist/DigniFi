"""
The fee page shows the court's own words beside DigniFi's (forms step 4h): Form 103A's schedule
block, Form 103B's lines 17 to 19 and Form 101 line 8's attach sentence. They live in formText.ts,
unscored, because they are the form's words and not DigniFi's to simplify, so each must be found on
the page it names, as written: a word changed on the page would put words in the form's mouth.
"""

import re

import fitz
import pytest

from apps.intake.tests.test_petition_frontend_copy import FRONTEND, PDFS, _form_text_strings

TEMPLATE_103A = "form_b103a.pdf"
TEMPLATE_103B = "form_b103b.pdf"
TEMPLATE_101 = "form_b101.pdf"


@pytest.fixture(autouse=True)
def _frontend_is_here():
    if not FRONTEND.is_dir():
        pytest.skip("the frontend's source isn't here (compose's backend mounts backend/ only)")


def _page_words(template: str, number: int) -> str:
    """One page's text layer, every run of whitespace read as one space."""
    with fitz.open(PDFS / template) as doc:
        return " ".join(doc[number - 1].get_text().split())


def _exports(prefix: str) -> list[str]:
    source = (FRONTEND / "constants" / "formText.ts").read_text()
    return re.findall(rf"^export const ({prefix}\w*)\b", source, re.M)


def _assert_on_page(names: list[str], template: str, page: int) -> None:
    text = _page_words(template, page)
    for name in names:
        for words in _form_text_strings(name):
            assert (
                " ".join(words.split()) in text
            ), f"{name}: {words!r} is not on {template} p{page}"


def test_every_form_103a_string_is_on_page_1():
    names = _exports("FORM_103A_") + ["FORM_101_DATE_FORMAT"]
    # Eleven quotations of the form (the title to the Part 2 bullets) and the shared date format
    assert len(names) == 12
    _assert_on_page(names, TEMPLATE_103A, 1)


def test_every_line_17_to_19_string_is_on_103b_page_3():
    names = _exports("WAIVER_PART_4") + _exports("WAIVER_LINE_1") + _exports("WAIVER_CHECK_ALL")
    names += _exports("WAIVER_SERVICE_CHOICES") + _exports("WAIVER_PAYER_CHOICES")
    # The lines 4, 5, 7 and 9 questions are on page 2 and not this test's; WAIVER_LINE_1x only
    # matches lines 17 to 19, whose prefix is WAIVER_LINE_17, _18 and _19
    assert len(names) == 14
    _assert_on_page(names, TEMPLATE_103B, 3)


def test_line_8s_installments_sentence_is_on_form_101_page_3():
    _assert_on_page(["LINE_8_INSTALLMENTS_ATTACH"], TEMPLATE_101, 3)
