"""
Where Form 103A's bindings print, read off the committed schema and the template's widgets (forms
step 4h, R-21).

Business intent: Form 103A is the filer's sworn proposal, and its page 2 is the court's order on
it. DigniFi prints the filer's own schedule on page 1 and nothing the judge decides or anyone signs
in ink. Page 2 repeats page 1's chapter boxes and payment 1's two "when" boxes under the same names
and states, so a binding of one of those names that isn't tied to page 1's widget would tick the
court's box too.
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
    """(name, page, tag) of each drawn widget a binding fills: its own widget for a tagged
    binding, every widget of the name for an untagged one."""
    schema = load_schema("form_103a")
    widgets = template_widgets(schema.template_filename)
    return {
        (w.full_name, w.page, w.tag)
        for f in schema.fields
        for w in widgets
        if w.drawn
        and w.full_name == f.pdf_field
        and (f.tag is None or (w.page, w.tag) == (f.page, f.tag))
    }


def test_the_courts_order_and_every_signing_line_stay_unbound():
    bound = {f.pdf_field for f in load_schema("form_103a").fields}
    assert sorted(set(UNBOUND) & bound) == []
    # On page 2 only the caption's name and court print (one binding each fills both pages): the
    # court's chapter boxes (T5-T8) and its two "[ ]" boxes (T9, T10) stay blank.
    page_2 = sorted(at for at in _filled() if at[1] == 2)
    assert page_2 == [
        ("Bankruptcy District Information", 2, "T3"),
        ("Debtor 1", 2, "T1"),
    ]


def test_the_chapter_is_bound_once():
    chapter = [f for f in load_schema("form_103a").fields if f.pdf_field == "Filing Chapter1"]
    # Task 10's spike: an untagged binding also ticked page 2's Chapter 7 (T5, the same state),
    # so the one binding names page 1's box.
    assert [(f.page, f.tag, f.source, f.value, f.choices) for f in chapter] == [
        (1, "T6", "constant", "7", {"7": "/7"})
    ]


def test_the_first_payment_choice_binds_each_page_1_box_by_its_tag():
    when = [f for f in load_schema("form_103a").fields if f.pdf_field == WHEN]
    assert sorted((f.page, f.tag, f.rule, f.choices) for f in when) == [
        (1, "T10", "installment_with_petition", {"true": "/WithPetition"}),
        (1, "T13", "installment_on_date", {"true": "/OtherDate"}),
    ]
    assert [f for f in when if f.tag is None] == []
