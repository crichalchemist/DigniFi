"""
Where Form 103A's bindings print, read off the committed schema and the template's widgets (forms
step 4h, R-21).

Business intent: Form 103A is the filer's sworn proposal, and its page 2 is the court's order on
it. DigniFi prints the filer's own schedule on page 1, the caption (name, court, Chapter 7) on both
pages, and nothing the judge decides or anyone signs in ink. The order repeats payment 1's two
"when" boxes under page 1's name and states, so a binding of that name that isn't tied to page 1's
widget would tick the court's choice too.
"""

from apps.forms.schema import load_schema
from apps.forms.services.widgets import template_widgets

WHEN = "Application.Fee.Amt.1st.When"
# R-21's unbound boxes: page 1's Debtor 2, case number, amended box, signatures and dates, and
# every box of page 2's court order that has a name of its own.
UNBOUND = [
    "Debtor 2",
    "Case number",
    "Check if this is an amended filing",
    "Debtor Sig.1",
    "Debtor date.1",
    "Debtor Sig.2",
    "Debtor date.2",
    "Debtor attorney Sig.1",
    "Debtor attorney date.1",
    "Application.Fee.Amt.Install.1.1",
    "Application.Fee.Amt.Install.2.1",
    "Application.Fee.Amt.Install.3.1",
    "Application.Fee.Amt.Install.4.1",
    "Application.Fee.Amt.1st.Date.1",
    "Application.Fee.Amt.2nd.Date.1",
    "Application.Fee.Amt.3rd.Date.1",
    "Application.Fee.Amt.4th.Date.1",
    "Application.Fee.Amt.Ttl.1",
    "Judge date.0",
    "Judge Sig.0",
]


def _filled():
    """(name, page, tag) of each drawn widget a binding prints in: its own widget for a tagged
    binding; for an untagged one every widget of the name, a box's only where an answer ticks it."""
    schema = load_schema("form_103a")
    widgets = template_widgets(schema.template_filename)
    return {
        (w.full_name, w.page, w.tag)
        for f in schema.fields
        for w in widgets
        if w.drawn
        and w.full_name == f.pdf_field
        and (f.tag is None or (w.page, w.tag) == (f.page, f.tag))
        and (f.choices is None or set(w.states) & set(f.choices.values()))
    }


def test_the_courts_order_and_every_signing_line_stay_unbound():
    bound = {f.pdf_field for f in load_schema("form_103a").fields}
    assert sorted(set(UNBOUND) & bound) == []
    # On page 2 only the caption prints, one binding each filling both pages: the name, the court
    # and Chapter 7 (T5, page 1's T6's name and state). The court's order, from its two "[ ]"
    # boxes (T9, T10) on, stays blank.
    page_2 = sorted(at for at in _filled() if at[1] == 2)
    assert page_2 == [
        ("Bankruptcy District Information", 2, "T3"),
        ("Debtor 1", 2, "T1"),
        ("Filing Chapter1", 2, "T5"),
    ]


def test_the_chapter_is_bound_once():
    chapter = [f for f in load_schema("form_103a").fields if f.pdf_field == "Filing Chapter1"]
    # R-22's spike: untagged, the one binding ticks Chapter 7 in both captions (page 1's T6, page
    # 2's T5, one state) and no neighbour, as the name and the court print on both pages.
    assert [(f.page, f.tag, f.source, f.value, f.choices) for f in chapter] == [
        (1, None, "constant", "7", {"7": "/7"})
    ]


def test_the_first_payment_choice_binds_each_page_1_box_by_its_tag():
    when = [f for f in load_schema("form_103a").fields if f.pdf_field == WHEN]
    assert sorted((f.page, f.tag, f.rule, f.choices) for f in when) == [
        (1, "T10", "installment_with_petition", {"true": "/WithPetition"}),
        (1, "T13", "installment_on_date", {"true": "/OtherDate"}),
    ]
    assert [f for f in when if f.tag is None] == []
