"""
Rows past a repeat group's last slot continue on copies of the page its schema names (3a2
spec §5.2): each copy is drawn alone and goes in right after that page, numbered as the
form asks. 3a2 proves it on a synthetic Schedule D group (§5.4; conftest's
schedule_d_with_copies): Part 1's rows 2.1 and 2.2 on page 1, then three rows on page 2.
"""

import dataclasses

import pymupdf
import pytest

from apps.forms.registry import build_parts, get_all_form_types
from apps.forms.schema import load_schema
from apps.forms.services.fill_resolver import _headers, _key
from apps.forms.services.pdf_filler import PDFFormFiller, UnknownField, UnprintableLetter
from apps.forms.tests.pdf_readback import read_drawn
from apps.intake.tests.builders import answer_financial_affairs

NAMES = [
    "Creditors Name",
    "Creditors Name_2",
    "Creditors Name_3",
    "Creditors Name_4",
    "Creditors Name_5",
]
AMOUNTS = ["undefined", "undefined_5", "undefined_10", "undefined_14", "undefined_20"]
ENTRY_NUMBERS = ("undefined_12", "undefined_19")  # page 2's three "2.__" boxes
PAGE_NUMBERS = {
    "fill_27.0": "of",  # page 1 prints "page 1 of ___"
    "fill_27.1.0": "this",
    "fill_27.1.1": "of",
    "fill_28.1.1": "this",
    "fill_28.1.2": "of",
}

# Measured on abfca9f's _headers (4i-c Task 1), and Schedule C's on its 12/26 schema (4i-c Task
# 3). A key a copy gains or loses here is a change to what every copy of that page prints.
COPY_HEADERS = {
    ("list_of_creditors", 2): frozenset({"Debtor1.Name"}),
    ("schedule_c", 2): frozenset({"Debtor 1_2"}),
    ("schedule_d", 2): frozenset({"Debtor 1"}),
    ("schedule_d", 3): frozenset({"Debtor 1"}),
    ("schedule_e_f", 2): frozenset({"Debtor 1"}),
    ("schedule_e_f", 4): frozenset({"Debtor 1"}),
    ("schedule_e_f", 5): frozenset({"Debtor 1"}),
    ("schedule_g", 2): frozenset({"Debtor 1"}),
    ("schedule_h", 2): frozenset({"Debtor 1"}),
}


@pytest.fixture
def session(generated_form_factory, schedule_d_with_copies):
    """Maria Torres's completed intake in the Northern District of Illinois."""
    return generated_form_factory().session


def _drawn(session):
    """Schedule D's parts for the session, its drawn PDF, and what each widget prints."""
    document = build_parts("schedule_d", session)
    pdf = PDFFormFiller().fill("schedule_d", document)
    return document["parts"], pdf, read_drawn("schedule_d", pdf, document["parts"])


def _printed(drawn, names):
    """(full name, copy) → what it prints, for boxes with one widget on their page."""
    return {(w.full_name, w.copy): w.value for w in drawn if w.full_name in names}


def _entries(drawn):
    """The entry-number boxes, in the order they print."""
    return [w.value for w in drawn if w.full_name in ENTRY_NUMBERS]


def _page_numbers(drawn):
    """Each printed page's page-number boxes, {"this": …, "of": …}, in the order they print."""
    pages = {}
    for w in drawn:
        if w.full_name in PAGE_NUMBERS:
            pages.setdefault((w.page, w.copy), {})[PAGE_NUMBERS[w.full_name]] = w.value
    return list(pages.values())


@pytest.mark.slow
def test_extra_rows_print_on_copies_of_the_extra_page(session, affairs_rows):
    rows = affairs_rows(session, 6)

    parts, pdf, drawn = _drawn(session)

    assert [(part["kind"], part.get("page"), part.get("number")) for part in parts] == [
        ("form", None, None),
        ("copy", 2, 1),
    ]
    # Read from the pages themselves: the sixth row is on the third of four pages, right
    # after page 2, and Part 2's page comes last.
    pages = pymupdf.open("pdf", pdf)
    assert len(pages) == 4
    assert rows[5]["name"] in pages[2].get_text()
    assert "Part 2:" in pages[3].get_text()
    assert "Part 2:" not in pages[2].get_text()
    # Rows 1-5 fill the form's own slots, page 2's included; row 6 fills the copy's first.
    names = [row["name"] for row in rows]
    assert _printed(drawn, NAMES) == {
        **{(box, None): names[n] for n, box in enumerate(NAMES)},
        ("Creditors Name_3", 1): names[5],
        ("Creditors Name_4", 1): "",
        ("Creditors Name_5", 1): "",
    }
    assert _printed(drawn, AMOUNTS) == {
        **{(box, None): f"{n}00.00" for n, box in enumerate(AMOUNTS, start=1)},
        ("undefined_10", 1): "600.00",
        ("undefined_14", 1): "",
        ("undefined_20", 1): "",
    }
    # The filer's name heads every page; page 2's total prints once (R24).
    assert {(w.page, w.copy, w.value) for w in drawn if w.full_name == "Debtor 1"} == {
        (1, None, "Maria Torres"),
        (2, None, "Maria Torres"),
        (2, 1, "Maria Torres"),
        (3, None, "Maria Torres"),
    }
    # Schedule D's group binds undefined_24 as a total box, not a rule (3c5 R8), and this
    # fixture declares no totals, so the box prints blank here. That the last-page total prints "0.00"
    # with no row is proved by test_a_filer_with_no_debts_gets_zero_totals_and_no_on_both_questions.
    assert _printed(drawn, ["undefined_24"]) == {
        ("undefined_24", None): "",
        ("undefined_24", 1): "",
    }
    # Read without its parts, the copy would pass for page 3, and page 3 would go unread.
    with pytest.raises(ValueError, match="4 pages, but its parts print 3"):
        read_drawn("schedule_d", pdf)


@pytest.mark.slow
@pytest.mark.parametrize(
    "count, kinds, copies, pages, entries, page_numbers",
    [
        (
            3,
            ["form"],
            [],
            3,
            ["2.3", "", ""],  # only a slot that holds a row is numbered
            [{"of": ""}, {"this": "", "of": ""}, {"this": "", "of": ""}],
        ),
        (
            5,
            ["form"],
            [],
            3,
            ["2.3", "2.4", "2.5"],
            [{"of": ""}, {"this": "", "of": ""}, {"this": "", "of": ""}],
        ),
        (
            6,
            ["form", "copy"],
            [1],
            4,
            ["2.3", "2.4", "2.5", "2.6", "", ""],
            [
                {"of": "4"},
                {"this": "2", "of": "4"},
                {"this": "3", "of": "4"},
                {"this": "4", "of": "4"},
            ],
        ),
        (
            9,
            ["form", "copy", "copy"],
            [1, 2],
            5,
            ["2.3", "2.4", "2.5", "2.6", "2.7", "2.8", "2.9", "", ""],
            [
                {"of": "5"},
                {"this": "2", "of": "5"},
                {"this": "3", "of": "5"},
                {"this": "4", "of": "5"},
                {"this": "5", "of": "5"},
            ],
        ),
    ],
    ids=["a row on page 2", "every slot", "one copy", "two copies"],
)
def test_entry_and_page_numbers_continue_on_each_copy(
    session, affairs_rows, count, kinds, copies, pages, entries, page_numbers
):
    # Rows that fit the slots print no copy and no page number.
    affairs_rows(session, count)

    parts, pdf, drawn = _drawn(session)

    assert [part["kind"] for part in parts] == kinds
    assert [part["number"] for part in parts if part["kind"] == "copy"] == copies
    assert len(pymupdf.open("pdf", pdf)) == pages
    assert _entries(drawn) == entries
    assert _page_numbers(drawn) == page_numbers


@pytest.mark.slow
def test_a_copy_of_the_last_page_goes_after_it(
    schedule_d_part_2_with_copies, generated_form_factory, affairs_rows
):
    # C, G and H continue on their last page; here D's Part 2 page, page 3 of 3.
    session = generated_form_factory().session
    rows = affairs_rows(session, 7)

    parts, pdf, drawn = _drawn(session)

    assert [(part["kind"], part.get("page"), part.get("number")) for part in parts] == [
        ("form", None, None),
        ("copy", 3, 1),
    ]
    pages = pymupdf.open("pdf", pdf)
    assert len(pages) == 4
    assert ["Part 2:" in page.get_text() for page in pages] == [False, False, True, True]
    assert rows[6]["name"] in pages[3].get_text()
    assert _printed(drawn, ["Name"]) == {
        ("Name", None): rows[0]["name"],
        ("Name", 1): rows[6]["name"],
    }
    # Pages 1 and 2 come before the copied page, so they keep their numbers.
    assert _page_numbers(drawn) == [
        {"of": "4"},
        {"this": "2", "of": "4"},
        {"this": "3", "of": "4"},
        {"this": "4", "of": "4"},
    ]


def test_a_letter_refused_on_a_copy_names_where_to_fix_it(session, affairs_rows):
    # Row 6 prints only on the copy of page 2; its creditor's name comes from line 6's rows.
    rows = affairs_rows(session, 6)
    rows[5]["name"] = "Wąsowicz Credit"
    answer_financial_affairs(session, l6_rows=rows)
    document = build_parts("schedule_d", session)
    assert "Wąsowicz Credit" not in document["parts"][0]["values"].values()

    with pytest.raises(UnprintableLetter) as refused:
        PDFFormFiller().check("schedule_d", document)

    assert str(refused.value) == (
        "The court form can't print the letter “ą” in “Creditor's name”. "
        "Change it to a letter without the mark."
    )
    assert (refused.value.step, refused.value.page) == ("last_few_years_1", None)


def test_a_copy_fills_only_the_widgets_on_its_page(schedule_d_with_copies):
    # "Debtor 1" heads pages 1 to 3; on a copy of page 2 it fills page 2's widget alone.
    (_, copy) = PDFFormFiller().check(
        "schedule_d",
        {
            "version": 2,
            "parts": [
                {"kind": "form", "values": {}},
                {"kind": "copy", "page": 2, "number": 1, "values": {"Debtor 1": "Maria Torres"}},
            ],
        },
    )
    assert [(p.widget.page, p.widget.tag) for p in copy.widgets] == [(2, "T1")]

    # Page 1's first creditor box isn't on page 2.
    with pytest.raises(UnknownField):
        PDFFormFiller().check(
            "schedule_d",
            {
                "version": 2,
                "parts": [{"kind": "copy", "page": 2, "number": 1, "values": {NAMES[0]: "x"}}],
            },
        )


def test_a_part_of_a_kind_check_does_not_know_is_refused(schedule_d_with_copies):
    with pytest.raises(ValueError, match="poster"):
        PDFFormFiller().check(
            "schedule_d",
            {"version": 2, "parts": [{"kind": "poster", "values": {"Debtor 1": "Maria Torres"}}]},
        )


def test_every_group_continued_on_copies_has_its_headers_written_down():
    continued = {
        (form_type, group.extra_page)
        for form_type in get_all_form_types()
        for group in load_schema(form_type).groups.values()
        if group.extra_page
    }
    assert continued == set(COPY_HEADERS)


@pytest.mark.parametrize("form_type,page", sorted(COPY_HEADERS))
def test_a_copy_repeats_its_pages_headers_and_nothing_else(form_type, page):
    schema = load_schema(form_type)
    form = {_key(f): "x" for f in schema.fields}
    assert set(_headers(schema, form, page)) == COPY_HEADERS[(form_type, page)]


def test_a_copy_takes_a_one_page_box_only_when_it_shares_a_producer_with_a_box_on_another_page():
    # Schedule C (12/26) names its page 2 header "Debtor 1_2": the same full_name producer as
    # page 1's "Debtor 1", a box of its own. undefined_23 and undefined_24 print on page 2 alone.
    real = load_schema("schedule_d")
    name = next(f for f in real.fields if f.pdf_field == "Debtor 1")
    shared = dataclasses.replace(name, pdf_field="undefined_23", page=2)
    unshared = dataclasses.replace(name, pdf_field="undefined_24", page=2, rule="not_the_name")
    # A signature producer is "signature:": two of them are not "the same producer".
    signed_here = dataclasses.replace(
        name, pdf_field="fill_27.1.0", page=2, source="signature", rule=None
    )
    signed_elsewhere = dataclasses.replace(
        name, pdf_field="check1", page=1, source="signature", rule=None
    )
    schema = dataclasses.replace(
        real, fields=[*real.fields, shared, unshared, signed_here, signed_elsewhere]
    )
    load_schema.cache_clear()
    try:
        headers = _headers(schema, {_key(f): "x" for f in schema.fields}, 2)
    finally:
        load_schema.cache_clear()
    assert "undefined_23" in headers
    assert "undefined_24" not in headers
    assert "fill_27.1.0" not in headers
