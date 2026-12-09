"""
Step 1 asks Form 101's questions in the browser and the server judges them, so a few things are
typed on both sides: the gap sentences Continue shows (copy.ts, mirrored from petition.py), the
character caps the boxes stop at (petitionLimits.ts, from form_101.limits.json), the keys the
step's body names (IntakeWizard.tsx), the choices it offers and the form's revision it names
(formText.ts). A sentence worded differently on one side tells the filer one thing on step 1 and
another on Review; a key or choice spelled differently makes every step 1 save a 400.
"""

import json
import re

import fitz
import pypdf
import pytest
from django.conf import settings

from apps.forms.registry import get_all_form_types
from apps.forms.services.answer_records import LANDLORD_KEYS, PETITION_STEP_OF_KEY
from apps.intake import petition
from apps.intake.models import PetitionAnswers

FRONTEND = settings.BASE_DIR.parent / "frontend" / "src"
LIMITS = settings.BASE_DIR.parent / "data" / "forms" / "schemas" / "form_101.limits.json"
LIMITS_101A = settings.BASE_DIR.parent / "data" / "forms" / "schemas" / "form_101a.limits.json"
TEMPLATE = settings.BASE_DIR.parent / "data" / "forms" / "pdfs" / "form_b101.pdf"
TEMPLATE_101A = settings.BASE_DIR.parent / "data" / "forms" / "pdfs" / "form_b101a_fillable.pdf"
PETITION_DIR = FRONTEND / "components" / "wizard" / "steps" / "petition"


@pytest.fixture(autouse=True)
def _frontend_is_here():
    if not FRONTEND.is_dir():
        pytest.skip("the frontend's source isn't here (compose's backend mounts backend/ only)")


def _record_body(path, name: str) -> str:
    """The body of one `export const NAME … = {` record, between its braces."""
    match = re.search(
        rf"^export const {name}\b[^\n]*= \{{\n(.*?)^\}};", path.read_text(), re.M | re.S
    )
    assert match, f"{path.name} has no {name}"
    return match.group(1)


def _string_record(path, name: str) -> dict[str, str]:
    """A record of plain keys to single-quoted strings, in order."""
    return dict(re.findall(r"^  (\w+): '([^'\n]+)',$", _record_body(path, name), re.M))


def _numeric_record(path, name: str) -> dict[str, int]:
    """A record of plain keys to whole numbers, in order (E-7: `_keys` reads only strings)."""
    pairs = re.findall(r"^  (\w+): (\d+),$", _record_body(path, name), re.M)
    return {key: int(value) for key, value in pairs}


def _copy_sentences(prefix: str) -> dict[str, str]:
    """Every `export const <prefix>…` string in copy.ts, single- or double-quoted."""
    source = (FRONTEND / "constants" / "copy.ts").read_text()
    found = re.findall(rf"^export const ({prefix}\w+) =\s*(['\"])(.*?)\2;", source, re.M | re.S)
    return {name: text for name, _, text in found}


def _server_sentences(prefix: str) -> dict[str, str]:
    return {
        name: value
        for name, value in vars(petition).items()
        if name.startswith(prefix) and isinstance(value, str)
    }


@pytest.mark.parametrize("kind", ["GATE_", "DETAIL_"])
def test_every_petition_sentence_the_browser_shows_is_the_servers(kind):
    # Both directions (PF2-T8-2): a sentence the server added and the browser lacks fails, and so
    # does one the browser keeps after the server dropped it. DETAIL_TOO_LONG and
    # DETAIL_TOO_LONG_ROW are compared as templates (F-16, owner ruling Q5).
    server = {f"PETITION_{name}": text for name, text in _server_sentences(kind).items()}
    browser = _copy_sentences(f"PETITION_{kind}")
    assert browser == server


def test_only_the_too_long_templates_take_placeholders_and_each_only_its_own():
    # The server fills these in and the browser compares the templates (F-16): {label} in both
    # text templates (Form 101's and, 4b2-R3, Form 101A's), {noun} and {n} for the row (owner
    # ruling Q5), and {forms}, the forms whose box refuses the row's cell (owner ruling Q10).
    found = {
        name: set(re.findall(r"\{(\w+)\}", text))
        for kind in ("GATE_", "DETAIL_")
        for name, text in _server_sentences(kind).items()
        if "{" in text
    }
    assert found == {
        "DETAIL_TOO_LONG": {"label"},
        "DETAIL_TOO_LONG_101A": {"label"},
        "DETAIL_TOO_LONG_ROW": {"label", "noun", "n", "forms"},
    }


def test_the_mirror_has_every_sentence_the_server_has_today():
    # The counts as petition.py holds them after 4d (13 gates, 24 details: 10 and 18 as 4b2 left
    # them, with 7c's row template and owner ruling Q7's DETAIL_ITIN_NINE, the landlord's detail
    # and Form 101A's too-long template among them, plus Amounts Owed's 3 gates and 6 details),
    # so a reader that silently matched nothing can't pass the test above
    assert len(_server_sentences("GATE_")) == 13
    assert len(_server_sentences("DETAIL_")) == 24


def test_the_row_nouns_the_browser_names_are_the_servers():
    assert _string_record(PETITION_DIR / "petitionGaps.ts", "PETITION_ROW_NOUNS") == (
        petition.ROW_NOUNS
    )


def test_each_text_box_stops_at_the_cap_the_server_measures():
    # The union of both forms' caps (4b2-R1): Form 101's file and Form 101A's.
    limits = (
        json.loads(LIMITS.read_text())["limits"] | json.loads(LIMITS_101A.read_text())["limits"]
    )
    path = FRONTEND / "constants" / "petitionLimits.ts"
    assert _numeric_record(path, "PETITION_TEXT_LIMITS") == limits
    assert limits == PetitionAnswers.TEXT_LIMITS


def test_no_key_has_a_cap_in_both_limits_files():
    # A key measured on two forms' boxes would have two caps and one record (4b2-R1).
    first = set(json.loads(LIMITS.read_text())["limits"])
    second = set(json.loads(LIMITS_101A.read_text())["limits"])
    assert first and second
    assert first & second == set()


def test_a_row_cell_stops_at_the_servers_ceiling():
    # PF2-10b: no per-cell cap; a cell stops where the server stops storing text
    text = (FRONTEND / "constants" / "petitionLimits.ts").read_text()
    match = re.search(r"^export const PETITION_ROW_CELL_MAX_LENGTH = (\d+);$", text, re.M)
    assert match, "petitionLimits.ts has no PETITION_ROW_CELL_MAX_LENGTH"
    assert int(match.group(1)) == PetitionAnswers.TEXT_CEILING == 500


def _record_keys(path, name: str) -> list[str]:
    """A record's plain keys, in order, whatever their values (prettier wraps a long one)."""
    return re.findall(r"^  (\w+):", _record_body(path, name), re.M)


def test_the_choices_step_1_offers_are_the_servers():
    form_text = FRONTEND / "constants" / "formText.ts"
    assert _record_keys(form_text, "FORM_101_BUSINESS_KINDS") == list(
        PetitionAnswers.CHOICE_KEYS["business_kind"]
    )
    assert _record_keys(form_text, "FORM_101_VENUE_CHOICES") == list(
        PetitionAnswers.CHOICE_KEYS["venue_choice"]
    )


def test_the_choices_step_6_offers_are_the_servers():
    # A choice spelled differently is a 400 for the whole Amounts Owed save. Line 16's three come
    # from DEBT_NATURE_CHOICES; the Supp's four categories are the record's unquoted keys, then
    # DigniFi's "none applies" (D9, Ruling G), which the form doesn't print.
    source = (PETITION_DIR / "petitionGaps.ts").read_text()
    match = re.search(
        r"^export const DEBT_NATURE_CHOICES = \[(.*?)\] as const;", source, re.M | re.S
    )
    assert match, "petitionGaps.ts has no DEBT_NATURE_CHOICES"
    assert tuple(re.findall(r"'(\w+)'", match.group(1))) == (
        PetitionAnswers.CHOICE_KEYS["debt_nature"]
    )
    form_text = FRONTEND / "constants" / "formText.ts"
    categories = _record_keys(form_text, "FORM_122A1SUPP_CATEGORIES")
    assert categories == ["1", "2", "3", "4"]
    assert (*categories, "none") == PetitionAnswers.CHOICE_KEYS["duty_category"]


def test_the_step_1_body_names_exactly_the_keys_step_1_asks():
    # One wrong key is a 400 for the whole step 1 save. The secrets go only when typed.
    source = (FRONTEND / "pages" / "IntakeWizard.tsx").read_text()
    match = re.search(r"^const STEP_1_PETITION_KEYS = \[\n(.*?)^\] as const;", source, re.M | re.S)
    assert match, "IntakeWizard.tsx has no STEP_1_PETITION_KEYS"
    keys = re.findall(r"^  '(\w+)',$", match.group(1), re.M)
    assert keys == [
        key
        for key, step in PETITION_STEP_OF_KEY.items()
        if step == "debtor_info" and key not in PetitionAnswers.SECRET_KEYS
    ]


# (form type, template, title) of the forms whose edition mark follows the title on page 1
# (4i-iii); each is matched with the mark after it on the whitespace-collapsed page text
PAGE_1_TITLES = (
    ("form_106dec", "form_b106dec.pdf", r"Declaration About an Individual Debtor’s Schedules"),
    ("form_106sum", "form_b106sum.pdf", r"Certain Statistical Information"),
    ("form_121", "form_b121.pdf", r"Statement About Your Social Security Numbers"),
    ("form_122a1", "b_122a-1.pdf", r"Chapter 7 Statement of Your Current Monthly Income"),
    ("form_122a2", "b_122a-2_0425-form.pdf", r"Chapter 7 Means Test Calculation"),
    ("schedule_a_b", "form_b106ab.pdf", r"Schedule A/B: Property"),
    ("schedule_d", "form_b106d.pdf", r"Schedule D: Creditors Who Have Claims Secured by Property"),
    ("schedule_e_f", "form_b106ef.pdf", r"Schedule E/F: Creditors Who Have Unsecured Claims"),
    (
        "schedule_g",
        "form_b106g.pdf",
        r"Schedule G: Executory Contracts and Unexpired Leases",
    ),
    ("schedule_h", "form_b106h.pdf", r"Schedule H: Your Codebtors"),
    ("schedule_i", "form_b106i.pdf", r"Schedule I: Your Income"),
    ("schedule_j", "form_b106j.pdf", r"Schedule J: Your Expenses"),
)


def test_the_revision_the_wizard_names_is_the_one_the_template_prints():
    # 4b-R9, PF2-11: the whole record, against the edition mark on page 1's title line
    page = pypdf.PdfReader(TEMPLATE).pages[0].extract_text()
    mark = re.search(
        r"^Voluntary Petition for Individuals Filing for Bankruptcy (\d{2}/\d{2}) *$", page, re.M
    )
    assert mark, "page 1 has no title line with an edition mark"
    page_101a = pypdf.PdfReader(TEMPLATE_101A).pages[0].extract_text()
    mark_101a = re.search(
        r"^Initial Statement About an Eviction Judgment Against You (\d{2}/\d{2}) *$",
        page_101a,
        re.M,
    )
    assert mark_101a, "Form 101A's page 1 has no title line with an edition mark"
    page_supp = pypdf.PdfReader(PDFS / SUPP_TEMPLATE).pages[0].extract_text()
    mark_supp = re.search(
        r"^Statement of Exemption from Presumption of Abuse Under § 707\(b\)\(2\) (\d{2}/\d{2}) *$",
        page_supp,
        re.M,
    )
    assert mark_supp, "Form 122A-1Supp's page 1 has no title line with an edition mark"
    page_108 = pypdf.PdfReader(PDFS / "form_b108.pdf").pages[0].extract_text()
    mark_108 = re.search(
        r"^Statement of Intention for Individuals Filing Under Chapter 7 (\d{2}/\d{2}) *$",
        page_108,
        re.M,
    )
    assert mark_108, "Form 108's page 1 has no title line with an edition mark"
    with fitz.open(PDFS / "b_107_0425-form.pdf") as doc_107:
        page_107 = " ".join(doc_107[0].get_text().split())
    mark_107 = re.search(
        r"Statement of Financial Affairs for Individuals Filing for Bankruptcy\s+(\d{2}/\d{2})",
        page_107,
    )
    assert mark_107, "Form 107's page 1 has no title line with an edition mark"
    # The title is printed once beside "page 1" with no mark, so the pattern takes the title
    # followed by the mark (4h)
    with fitz.open(PDFS / "form_b103a.pdf") as doc_103a:
        page_103a = " ".join(doc_103a[0].get_text().split())
    mark_103a = re.search(
        r"Application for Individuals to Pay the Filing Fee in Installments\s+(\d{2}/\d{2})",
        page_103a,
    )
    assert mark_103a, "Form 103A's page 1 has no title line with an edition mark"
    with fitz.open(PDFS / "form_b103b.pdf") as doc_103b:
        page_103b = " ".join(doc_103b[0].get_text().split())
    mark_103b = re.search(
        r"Application to Have the Chapter 7 Filing Fee Waived\s+(\d{2}/\d{2})", page_103b
    )
    assert mark_103b, "Form 103B's page 1 has no title line with an edition mark"
    with fitz.open(PDFS / "form-106c-final.pdf") as doc_c:
        page_c = " ".join(doc_c[0].get_text().split())
    mark_c = re.search(r"Schedule C: The Property You Claim as Exempt\s+(\d{2}/\d{2})", page_c)
    assert mark_c, "Schedule C's page 1 has no title line with an edition mark"
    marks = {}
    for form_type, template, title in PAGE_1_TITLES:
        with fitz.open(PDFS / template) as doc:
            page_one = " ".join(doc[0].get_text().split())
        found = re.search(rf"{title}\s+(\d{{2}}/\d{{2}})", page_one)
        assert found, f"{form_type}'s page 1 has no title line with an edition mark"
        marks[form_type] = found.group(1)
    form_text = FRONTEND / "constants" / "formText.ts"
    assert _string_record(form_text, "FORM_REVISIONS") == {
        "form_101": mark.group(1),
        "form_101a": mark_101a.group(1),
        "form_122a1_supp": mark_supp.group(1),
        "form_108": mark_108.group(1),
        "form_107": mark_107.group(1),
        "form_103a": mark_103a.group(1),
        "form_103b": mark_103b.group(1),
        "schedule_c": mark_c.group(1),
        **marks,
    }


def test_every_form_type_but_the_list_of_creditors_has_an_edition():
    form_text = FRONTEND / "constants" / "formText.ts"
    assert set(_string_record(form_text, "FORM_REVISIONS")) == set(get_all_form_types()) - {
        "list_of_creditors"
    }


def test_the_list_of_creditors_prints_no_edition():
    # It is the one form with no mark, so FORM_REVISIONS has no key for it
    with fitz.open(PDFS / "ilnb_list_of_creditors.pdf") as doc:
        for number, page in enumerate(doc, start=1):
            text = " ".join(page.get_text().split())
            assert not re.search(r"\d\d/\d\d", text), f"page {number} prints an edition mark"
            assert "Rev" not in text, f"page {number} prints Rev"


PDFS = settings.BASE_DIR.parent / "data" / "forms" / "pdfs"


def _page_words(template: str, page: int) -> str:
    """One page's text layer with its line breaks and runs of spaces read as one space."""
    return " ".join(pypdf.PdfReader(PDFS / template).pages[page - 1].extract_text().split())


FORM_TEXT_STRING = re.compile(r"'((?:[^'\\]|\\.)*)'|\"((?:[^\"\\]|\\.)*)\"")


def _form_text_strings(name: str) -> list[str]:
    """A formText.ts constant: one string, or each string of an array or record, unescaped.

    Either quote style (prettier writes a string holding an apostrophe in double quotes), and
    nothing quoted left unread, so a string this reader can't parse fails instead of going
    unchecked."""
    source = (FRONTEND / "constants" / "formText.ts").read_text()
    match = re.search(rf"^export const {name}\b[^=]*=\s*(.*?);$", source, re.M | re.S)
    assert match, f"formText.ts has no {name}"
    found = FORM_TEXT_STRING.findall(match.group(1))
    assert found, f"{name} holds no string"
    rest = FORM_TEXT_STRING.sub("", match.group(1))
    assert not re.search(r"['\"`]", rest), f"{name} holds a string this test can't read: {rest!r}"
    return [(single or double).replace("\\'", "'").replace('\\"', '"') for single, double in found]


# The eviction, hazard, debt-kind and line 4 quotes this test owns: every formText.ts constant with
# one of these prefixes is a quotation and must be listed below
OWNED_PREFIXES = re.compile(
    r"^export const (FORM_101_LINE_(?:1[134567]|4|7)\w*|FORM_101_PART_7_\w*|FORM_101_PAGE_8_\w*|FORM_101[AB]_\w*)\b",
    re.M,
)

QUOTES = [
    ("FORM_101_LINE_4", "form_b101.pdf", 2),
    ("FORM_101_LINE_4_WARNING", "form_b101.pdf", 2),
    ("FORM_101_LINE_7_CHAPTER_7", "form_b101.pdf", 3),
    ("FORM_101_LINE_13_NO", "form_b101.pdf", 4),
    ("FORM_101_LINE_15", "form_b101.pdf", 5),
    ("FORM_101_LINE_15_LEAD", "form_b101.pdf", 5),
    ("FORM_101_LINE_15_CERTIFICATE", "form_b101.pdf", 5),
    ("FORM_101_LINE_15_CERTIFICATE_NOTE", "form_b101.pdf", 5),
    ("FORM_101_LINE_15_NO_CERTIFICATE", "form_b101.pdf", 5),
    ("FORM_101_LINE_15_NO_CERTIFICATE_NOTE", "form_b101.pdf", 5),
    ("FORM_101_LINE_15_EXIGENT", "form_b101.pdf", 5),
    ("FORM_101_LINE_15_EXIGENT_SHEET", "form_b101.pdf", 5),
    ("FORM_101_LINE_15_EXIGENT_NOTE", "form_b101.pdf", 5),
    ("FORM_101_LINE_15_NOT_REQUIRED", "form_b101.pdf", 5),
    ("FORM_101_LINE_15_INCAPACITY", "form_b101.pdf", 5),
    ("FORM_101_LINE_15_DISABILITY", "form_b101.pdf", 5),
    ("FORM_101_LINE_15_ACTIVE_DUTY", "form_b101.pdf", 5),
    ("FORM_101_LINE_15_MOTION", "form_b101.pdf", 5),
    ("FORM_101_LINE_17", "form_b101.pdf", 6),
    ("FORM_101_LINE_17_CHAPTER_7", "form_b101.pdf", 6),
    ("FORM_101_PART_7_HEADING", "form_b101.pdf", 7),
    ("FORM_101_PAGE_8_HEADING", "form_b101.pdf", 8),
    ("FORM_101_PAGE_8_AWARE_CONSEQUENCES", "form_b101.pdf", 8),
    ("FORM_101_PAGE_8_AWARE_FRAUD", "form_b101.pdf", 8),
    ("FORM_101_PAGE_8_PAID_PREPARER", "form_b101.pdf", 8),
    ("FORM_101_PAGE_8_PREPARER_NAME", "form_b101.pdf", 8),
    ("FORM_101_PAGE_8_FORM_119", "form_b101.pdf", 8),
    ("FORM_101_LINE_16", "form_b101.pdf", 6),
    ("FORM_101_LINE_16A", "form_b101.pdf", 6),
    ("FORM_101_LINE_16B", "form_b101.pdf", 6),
    ("FORM_101_LINE_16C", "form_b101.pdf", 6),
    ("FORM_101_LINE_11_RENT", "form_b101.pdf", 3),
    ("FORM_101_LINE_11_EVICTION", "form_b101.pdf", 3),
    ("FORM_101_LINE_11_NOTICE", "form_b101.pdf", 3),
    ("FORM_101_LINE_14", "form_b101.pdf", 4),
    ("FORM_101_LINE_14_EXAMPLE", "form_b101.pdf", 4),
    ("FORM_101_LINE_14_PROMPTS", "form_b101.pdf", 4),
    ("FORM_101A_SERVICE_SENTENCE", "form_b101a_0.pdf", 1),
    ("FORM_101A_SERVICE_CONDITIONS", "form_b101a_0.pdf", 1),
    ("FORM_101A_CERTIFICATION_HEADING", "form_b101a_0.pdf", 1),
    ("FORM_101A_CERTIFICATION_SENTENCE", "form_b101a_0.pdf", 1),
    ("FORM_101A_CERTIFICATION_BOX_1", "form_b101a_0.pdf", 1),
    ("FORM_101A_CERTIFICATION_BOX_2", "form_b101a_0.pdf", 1),
    ("FORM_101A_STAY_HEADING_A", "form_b101a_0.pdf", 1),
    ("FORM_101A_STAY_SENTENCE_A", "form_b101a_0.pdf", 1),
    ("FORM_101A_STAY_HEADING_B", "form_b101a_0.pdf", 1),
    ("FORM_101B_STAY_SENTENCE", "form_b101a_0.pdf", 1),
    ("FORM_101A_LANDLORD_NAME", "form_b101a_0.pdf", 1),
    ("FORM_101A_LANDLORD_ADDRESS", "form_b101a_0.pdf", 1),
    ("FORM_101A_GATE_SENTENCE", "form_b101a_0.pdf", 1),
]

# What may sit on either side of a whole quotation on the page: the page's edge; before it, the end
# of a sentence, a line number ("11.") or an edition mark ("12/15"), or a heading this test pins
# (HEADINGS: the certification's sentence follows its heading); after it, a capital starting a new
# sentence, a heading ("(b) Stay…") or the next line's number (line 16's question is followed by
# "16a."); on either side a check box or bullet glyph (the templates
# draw them from a private-use font, U+F000 to U+F8FF) or an answer line's underscores
WHOLE_BEFORE = re.compile(r"(?:^|[.?:\uf000-\uf8ff_]|\d{2}/\d{2})$")
WHOLE_AFTER = re.compile(r"^(?:$|[A-Z(\uf000-\uf8ff_]|\d+[a-z]?\.\s)")

# Headings printed without a closing mark, each a quotation pinned above in its own right
HEADINGS = ("FORM_101A_CERTIFICATION_HEADING",)

# The form's own labels that end the text before a quotation, as the page prints them (4b2-R10):
# the gate sentence follows the address block's last label. Line 4's question follows the Debtor 2
# column head and its own bare number (12/26).
LABELS_BEFORE = ("City State ZIP Code", "Joint Case): 4")

# The two quotes that may start right after a page's footer mark: page 7's heading follows "page 7"
# and page 8's heading follows "page 8" in the text layer. Each is scoped to its own page's mark, so
# no other quote may start after "page 7" or "page 8".
QUOTE_AFTER = {
    "FORM_101_PART_7_HEADING": "page 7",
    "FORM_101_PAGE_8_HEADING": "page 8",
    # Page 8's second and third questions start right after the question above's No and Yes
    # boxes (the glyph is the template's check box), a sentence start in the layer's order
    "FORM_101_PAGE_8_AWARE_FRAUD": "No  Yes",
    "FORM_101_PAGE_8_PAID_PREPARER": "No  Yes",
}


def test_the_step_6_body_names_exactly_the_keys_step_6_asks():
    # One wrong key is a 400 for the whole Amounts Owed save; the order is PETITION_STEP_OF_KEY's
    # (E16), not models.py's, which lists debt_nature_text among the text keys
    source = (PETITION_DIR / "petitionGaps.ts").read_text()
    match = re.search(r"^export const DEBT_NATURE_KEYS = \[(.*?)\] as const;", source, re.M | re.S)
    assert match, "petitionGaps.ts has no DEBT_NATURE_KEYS"
    assert tuple(re.findall(r"'(\w+)'", match.group(1))) == tuple(
        key for key, step in PETITION_STEP_OF_KEY.items() if step == "debts"
    )


def test_the_landlord_keys_the_browser_sends_are_the_servers():
    # One wrong key is a 400 for the whole Contracts & Leases save
    source = (PETITION_DIR / "petitionGaps.ts").read_text()
    match = re.search(r"^export const LANDLORD_KEYS = \[(.*?)\] as const;", source, re.M | re.S)
    assert match, "petitionGaps.ts has no LANDLORD_KEYS"
    assert tuple(re.findall(r"'(\w+)'", match.group(1))) == LANDLORD_KEYS


def test_every_eviction_and_hazard_quote_is_pinned():
    # A new quotation can't reach the notice unread against its template
    source = (FRONTEND / "constants" / "formText.ts").read_text()
    assert sorted(OWNED_PREFIXES.findall(source)) == sorted(name for name, _, _ in QUOTES)


@pytest.mark.parametrize("name, template, page", QUOTES)
def test_the_eviction_and_hazard_words_are_the_forms_own(name, template, page):
    # Owner answer Q2: the Contracts & Leases notice quotes the forms and never a DigniFi summary
    # shown as theirs, so each sentence is found word for word on its template's page, and whole:
    # a quote cut short, or begun mid-sentence, would put words in the form's mouth
    words = _page_words(template, page)
    for text in _form_text_strings(name):
        at = words.find(text)
        assert at >= 0, f"{name}: {text!r} is not on {template} page {page}"
        before = words[:at].rstrip()
        after = words[at + len(text) :].lstrip()
        cut_start = f"{name}: {text[:40]!r}… begins mid-sentence, after {before[-40:]!r}"
        after_heading = any(
            before.endswith(heading) for h in HEADINGS for heading in _form_text_strings(h)
        )
        after_label = any(before.endswith(label) for label in LABELS_BEFORE)
        after_scoped = name in QUOTE_AFTER and before.endswith(QUOTE_AFTER[name])
        assert (
            WHOLE_BEFORE.search(before) or after_heading or after_label or after_scoped
        ), cut_start
        cut_end = f"{name}: …{text[-40:]!r} stops mid-sentence, before {after[:40]!r}"
        assert WHOLE_AFTER.match(after), cut_end


def test_line_7s_quote_is_the_line_7_box():
    # "Chapter 7" is on pages 1, 3, 6 and 7 of Form 101. Page 1's cover box would also be followed
    # by "Chapter 11", so the page and the words before it are what tell them apart (PL-2).
    words = _page_words("form_b101.pdf", 3)
    (text,) = _form_text_strings("FORM_101_LINE_7_CHAPTER_7")
    at = words.find(text)
    assert at >= 0
    # the template's check box glyph (U+F071) sits between the instruction and the box's words
    assert re.search(r"check the appropriate box\. [-]? ?$", words[:at])
    assert re.match(r" [-]? ?Chapter 11", words[at + len(text) :])


# Form 122A-1Supp's quotes (4d, E15): every formText.ts constant with this prefix is a quotation of
# the Supp and must be listed below. Its own pattern beside OWNED_PREFIXES, which stays Form 101's.
# FORM_122A1_SUPP_INSTRUCTION is not in this family (FORM_122A1_PREFIXES, below, lists it)
SUPP_PREFIXES = re.compile(r"^export const (FORM_122A1SUPP_\w*)\b", re.M)

SUPP_TEMPLATE = "form_b122a-1supp.pdf"

SUPP_QUOTES = [
    "FORM_122A1SUPP_AMENDED",
    "FORM_122A1SUPP_LINE_2",
    "FORM_122A1SUPP_LINE_2_FOLLOW_UP",
    "FORM_122A1SUPP_LINE_3",
    "FORM_122A1SUPP_LINE_3_FOLLOW_UP",
    "FORM_122A1SUPP_CATEGORIES_LEAD",
    "FORM_122A1SUPP_CATEGORIES",
]


def _squeezed(text: str) -> str:
    """Text with every whitespace character taken out: the Supp's text layer splits words ("A re",
    "Gu ard"), so its words are compared with no spaces at all."""
    return "".join(text.split())


def test_every_supp_quote_is_pinned():
    # A new quotation of the Supp can't reach a screen unread against its template
    source = (FRONTEND / "constants" / "formText.ts").read_text()
    assert sorted(SUPP_PREFIXES.findall(source)) == sorted(SUPP_QUOTES)


@pytest.mark.parametrize("name", SUPP_QUOTES)
def test_the_supp_words_are_the_forms_own(name):
    # D8: the military exclusion's second sentence is the form's own, word for word (owner-copy §6),
    # and so are Amounts Owed's questions and categories (4d), each found whole: a quote cut short,
    # or begun mid-sentence, would put words in the form's mouth. A record's values are each one
    # quotation (FORM_122A1SUPP_CATEGORIES, keyed '1'-'4').
    page = _squeezed(pypdf.PdfReader(PDFS / SUPP_TEMPLATE).pages[0].extract_text())
    for text in _form_text_strings(name):
        squeezed = _squeezed(text)
        at = page.find(squeezed)
        assert at >= 0, f"{name}: {text!r} is not on {SUPP_TEMPLATE} page 1"
        before, after = page[:at], page[at + len(squeezed) :]
        assert WHOLE_BEFORE.search(before), f"{name}: {text[:40]!r}… begins mid-sentence"
        assert WHOLE_AFTER.match(after), f"{name}: …{text[-40:]!r} stops mid-sentence"


# Form 122A-1's own quotes (4i-iii): FORM_122A1_SUPP_INSTRUCTION, the sentence that tells a filer to
# file the Supp with Form 122A-1, sits outside SUPP_PREFIXES' FORM_122A1SUPP_ family (no underscore
# before SUPP). Its own pattern, so a second FORM_122A1_ quote can't arrive unread
FORM_122A1_PREFIXES = re.compile(r"^export const (FORM_122A1_\w*)\b", re.M)


def test_form_122a1s_supp_instruction_is_its_page_1_words():
    # The guide shows the form's own sentence after its timing sentence, so it is found word for
    # word on page 1 of Form 122A-1 (12/19); squeezed, as the Supp's words are
    page = _squeezed(pypdf.PdfReader(PDFS / "b_122a-1.pdf").pages[0].extract_text())
    (text,) = _form_text_strings("FORM_122A1_SUPP_INSTRUCTION")
    assert _squeezed(text) in page


def test_the_form_122a1_quotes_are_listed():
    source = (FRONTEND / "constants" / "formText.ts").read_text()
    assert set(FORM_122A1_PREFIXES.findall(source)) == {"FORM_122A1_SUPP_INSTRUCTION"}
