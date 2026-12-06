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
    "FORM_107_PART_5": 6,
    "FORM_107_PART_6": 7,
    "FORM_107_PART_7": 7,
    "FORM_107_PART_8": 9,
    "FORM_107_PART_9": 10,
    "FORM_107_PART_10": 10,
    "FORM_107_PART_11": 11,
    "FORM_107_LINE_13": 6,
    "FORM_107_LINE_13_YES": 6,
    "FORM_107_LINE_14": 7,
    "FORM_107_LINE_14_YES": 7,
    "FORM_107_LINE_15": 7,
    "FORM_107_LINE_16": 7,
    "FORM_107_LINE_16_INCLUDE": 7,
    "FORM_107_LINE_17": 8,
    "FORM_107_LINE_17_INCLUDE": 8,
    "FORM_107_LINE_18": 8,
    "FORM_107_LINE_18_INCLUDE": 8,
    "FORM_107_LINE_19": 9,
    "FORM_107_LINE_20": 9,
    "FORM_107_LINE_20_INCLUDE": 9,
    "FORM_107_LINE_21": 9,
    "FORM_107_LINE_22": 10,
    "FORM_107_LINE_23": 10,
    "FORM_107_LINE_24": 10,
    "FORM_107_LINE_25": 11,
    "FORM_107_LINE_26": 11,
    "FORM_107_LINE_27": 11,
    "FORM_107_LINE_27_NO": 11,
    "FORM_107_LINE_27_YES": 11,
    "FORM_107_LINE_28": 12,
    "FORM_107_LINE_28_YES": 12,
    "FORM_107_PART_10_LEAD": 10,
    "FORM_107_DEF_ENVIRONMENTAL_LAW": 10,
    "FORM_107_DEF_SITE": 10,
    "FORM_107_DEF_HAZARDOUS": 10,
    "FORM_107_PART_10_REPORT": 10,
    "FORM_107_GIFTS_HEAD": 6,
    "FORM_107_CHARITY_HEAD": 7,
    "FORM_107_GIFT_PERSON": 6,
    "FORM_107_COL_GIFTS": 6,
    "FORM_107_COL_GIFT_DATES": 6,
    "FORM_107_VALUE": 6,
    "FORM_107_RELATIONSHIP": 6,
    "FORM_107_CHARITY_NAME": 7,
    "FORM_107_COL_CONTRIBUTED": 7,
    "FORM_107_COL_CONTRIBUTED_DATE": 7,
    "FORM_107_COL_LOSS": 7,
    "FORM_107_COL_INSURANCE": 7,
    "FORM_107_INSURANCE_HELP": 7,
    "FORM_107_COL_LOSS_DATE": 7,
    "FORM_107_COL_LOSS_VALUE": 7,
    "FORM_107_PERSON_PAID": 7,
    "FORM_107_EMAIL": 7,
    "FORM_107_COL_TRANSFERRED": 7,
    "FORM_107_COL_PAYMENT_DATE": 7,
    "FORM_107_COL_PAYMENT_AMOUNT": 7,
    "FORM_107_PAYER": 7,
    "FORM_107_TRANSFEREE": 8,
    "FORM_107_COL_PROPERTY_TRANSFERRED": 8,
    "FORM_107_COL_EXCHANGE": 8,
    "FORM_107_COL_TRANSFER_DATE": 8,
    "FORM_107_TRUST_NAME": 9,
    "FORM_107_COL_TRUST_PROPERTY": 9,
    "FORM_107_INSTITUTION_NAME": 9,
    "FORM_107_COL_ACCOUNT_TYPE": 9,
    "FORM_107_L20_KINDS": 9,
    "FORM_107_COL_ACCOUNT_DATE": 9,
    "FORM_107_COL_LAST_BALANCE": 9,
    "FORM_107_ACCESS_21": 9,
    "FORM_107_COL_CONTENTS": 9,
    "FORM_107_STILL_HAVE": 9,
    "FORM_107_STORAGE_NAME": 10,
    "FORM_107_ACCESS_22": 10,
    "FORM_107_OWNER_NAME": 10,
    "FORM_107_WHERE_PROPERTY": 10,
    "FORM_107_SITE_NAME": 10,
    "FORM_107_GOVERNMENTAL_UNIT": 10,
    "FORM_107_ENVIRONMENTAL_LAW": 10,
    "FORM_107_NOTICE_DATE": 10,
    "FORM_107_L26_STATUSES": 11,
    "FORM_107_L27_CONNECTIONS": 11,
    "FORM_107_BUSINESS_NAME": 11,
    "FORM_107_COL_BUSINESS_NATURE": 11,
    "FORM_107_EIN": 11,
    "FORM_107_EIN_WARNING": 11,
    "FORM_107_ACCOUNTANT": 11,
    "FORM_107_DATES_EXISTED": 11,
    "FORM_107_NAME": 12,
    "FORM_107_DATE_ISSUED": 12,
    "FORM_107_DATE_FORMAT": 12,
    "FORM_107_ATTACHED_PAGES": 12,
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


def test_line_20s_kinds_on_the_step_are_the_ones_form_107_prints():
    # The step ticks a kind by its words; the sheet prints KIND_WORDS: one list, one order
    from apps.forms.services.answer_records import KIND_WORDS

    assert _form_text_strings("FORM_107_L20_KINDS") == list(KIND_WORDS.values())


def test_line_26s_statuses_on_the_step_are_the_ones_form_107_prints():
    # PF-63: the step ticks a status by its words; the sheet prints STATUS_WORDS, in the record's order
    from apps.forms.services.answer_records import STATUS_WORDS
    from apps.intake.models import AFFAIRS_STATUSES

    assert _form_text_strings("FORM_107_L26_STATUSES") == [
        STATUS_WORDS[s] for s in AFFAIRS_STATUSES
    ]


def test_line_27s_connections_on_the_step_are_the_boxes_form_107_ticks():
    # R2-4, FR-TESTS: the step pairs each key with the form's words by position, and the form
    # ticks the box the schema binds that key to. Each key's words on the step are that box's own,
    # in the record's order, so a reordered list can't store and print an LLC as a partnership
    from apps.forms.field_index import load_index
    from apps.forms.schema import load_schema
    from apps.intake.models import PropertyAffairsAnswers

    keys = list(PropertyAffairsAnswers.TICK_KEYS)
    step = (FRONTEND / "components" / "wizard" / "steps" / "LastFewYears2Step.tsx").read_text()
    paired = re.search(r"^const L27_TICKS = \(\s*\[(.*?)\] as const", step, re.M | re.S)
    assert paired, "LastFewYears2Step.tsx has no L27_TICKS"
    assert re.findall(r"'(\w+)'", paired[1]) == keys
    boxes = {f.binding: f.pdf_field for f in load_schema("form_107").fields}
    index = load_index(TEMPLATE.name)
    printed = [index[boxes[f"affairs.{key}"]][0].option_text for key in keys]
    assert _form_text_strings("FORM_107_L27_CONNECTIONS") == printed
    assert len(printed) == 5
