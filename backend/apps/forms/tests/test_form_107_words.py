"""
Step 10 shows Form 107's own words beside DigniFi's (forms step 4f-ii, R-FORM-WORDS): the Part
headings, each line's question and help, the column heads and the ticks. They live in formText.ts,
unscored, because they are the form's words and not DigniFi's to simplify, so each must be found
on the page it names, as written: a word changed on the step would put words in the form's mouth.
"""

import re

import fitz
import pytest

from apps.intake.tests.test_petition_frontend_copy import (
    FRONTEND,
    PDFS,
    _form_text_strings,
    _string_record,
)

TEMPLATE = PDFS / "b_107_0425-form.pdf"

# Every formText.ts constant named FORM_107_ is a quotation of Form 107, with the first page it is
# found on, and must be listed here
PAGES = {
    "FORM_107_INSTRUCTION": 1,
    "FORM_107_PART_1": 1,
    "FORM_107_PART_2": 1,
    "FORM_107_PART_3": 3,
    "FORM_107_PART_4": 5,
    "FORM_107_LINE_2": 1,
    "FORM_107_LINE_2_YES": 1,
    "FORM_107_DATES_LIVED": 1,
    "FORM_107_FROM": 1,
    "FORM_107_TO": 1,
    "FORM_107_CREDITOR_NAME": 3,
    "FORM_107_INSIDER_NAME": 4,
    "FORM_107_COURT_NAME": 5,
    "FORM_107_LINE_4": 2,
    "FORM_107_LINE_4_HELP": 2,
    "FORM_107_PERIOD_CURRENT": 2,
    "FORM_107_PERIOD_LAST": 2,
    "FORM_107_PERIOD_PRIOR": 2,
    "FORM_107_WAGES": 2,
    "FORM_107_BUSINESS": 2,
    "FORM_107_LINE_5": 2,
    "FORM_107_LINE_5_HELP": 2,
    "FORM_107_LINE_5_LIST": 2,
    "FORM_107_COL_SOURCES": 2,
    "FORM_107_COL_GROSS_EACH": 2,
    "FORM_107_LINE_6_CONSUMER": 3,
    "FORM_107_LINE_6_CONSUMER_YES": 3,
    "FORM_107_LINE_6_OTHER": 3,
    "FORM_107_LINE_6_OTHER_YES": 3,
    "FORM_107_LINE_6_FOOTNOTE": 3,
    "FORM_107_PAID_FOR": 3,
    "FORM_107_L6_TICKS": 3,
    "FORM_107_COL_DATES": 3,
    "FORM_107_COL_PAID": 3,
    "FORM_107_COL_OWED": 3,
    "FORM_107_LINE_7": 4,
    "FORM_107_INSIDERS": 4,
    "FORM_107_LINE_7_INCLUDE": 4,
    "FORM_107_LINE_8": 4,
    "FORM_107_LINE_8_INCLUDE": 4,
    "FORM_107_COL_REASON": 4,
    "FORM_107_REASON_L8": 4,
    "FORM_107_LINE_9": 5,
    "FORM_107_LINE_9_LIST": 5,
    "FORM_107_COL_CASE_TITLE": 5,
    "FORM_107_COL_CASE_NUMBER": 5,
    "FORM_107_COL_NATURE": 5,
    "FORM_107_COL_COURT": 5,
    "FORM_107_COL_STATUS": 5,
    "FORM_107_STATUSES": 5,
    "FORM_107_LINE_10": 5,
    "FORM_107_LINE_10_HELP": 5,
    "FORM_107_COL_PROPERTY": 5,
    "FORM_107_COL_DATE": 5,
    "FORM_107_COL_VALUE": 5,
    "FORM_107_COL_WHAT_HAPPENED": 5,
    "FORM_107_L10_TICKS": 5,
    "FORM_107_LINE_11": 6,
    "FORM_107_COL_ACTION": 6,
    "FORM_107_COL_ACTION_DATE": 6,
    "FORM_107_COL_AMOUNT": 6,
    "FORM_107_COL_LAST_4": 6,
    "FORM_107_LINE_12": 6,
}

OWNED = re.compile(r"^export const (FORM_107_\w*)\b", re.M)


@pytest.fixture(autouse=True)
def _frontend_is_here():
    if not FRONTEND.is_dir():
        pytest.skip("the frontend's source isn't here (compose's backend mounts backend/ only)")


def _page_words(number: int) -> str:
    """One page's text layer, every run of whitespace read as one space."""
    with fitz.open(TEMPLATE) as doc:
        return " ".join(doc[number - 1].get_text().split())


def test_every_form_107_quote_is_pinned():
    # A new quotation of Form 107 can't reach the step unread against its template
    source = (FRONTEND / "constants" / "formText.ts").read_text()
    assert sorted(OWNED.findall(source)) == sorted(PAGES)


def test_each_form_107_constant_is_on_its_page():
    for name, page in PAGES.items():
        text = _page_words(page)
        for words in _form_text_strings(name):
            assert " ".join(words.split()) in text, f"{name}: {words!r} is not on page {page}"


def test_the_figures_are_the_forms_page_3_words():
    # F4: the $600 and $8,575 thresholds and their adjustment date are the form's, never DigniFi's
    page = _page_words(3)
    for words in ("During the 90 days", "$600", "$8,575*", "Subject to adjustment on 4/01/28"):
        assert words in page


def test_the_revision_the_wizard_names_is_the_one_form_107_prints():
    # S:792: PyMuPDF puts the edition on its own line, and the title's first occurrence, the header,
    # is followed by "page 1", so only the footer title matches
    mark = re.search(
        r"Statement of Financial Affairs for Individuals Filing for Bankruptcy\s+(\d{2}/\d{2})",
        _page_words(1),
    )
    assert mark, "Form 107's page 1 has no title line with an edition mark"
    revisions = _string_record(FRONTEND / "constants" / "formText.ts", "FORM_REVISIONS")
    assert revisions["form_107"] == mark.group(1) == "04/25"
