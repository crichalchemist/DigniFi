"""
Schedule C's boxes print the filer's exemption answers in the rows and columns the form labels.

Business intent: Schedule C is signed under oath, so a claim's law, amount or description must
land on its own row and in its own column, and nothing prints that the filer didn't answer. The
old law answer, one `answer:` binding on row 2's law box, is gone: every claim box now reads
the exemptions page (3g2 spec §6). The 12/26 edition (4i-c) gives each claim ten boxes, its law
on four lines, and adds line 2.1's total of the dollar claims.
"""

import json
import re

from django.conf import settings

from apps.forms.schema import load_schema
from apps.forms.services.widgets import template_widgets

COLUMN_BY_WORDS = {
    "Brief description of the property": "description",
    "Line from Schedule A/B": "line",
    "Current value of the portion you own": "value",
    "Amount of the exemption you claim, $": "amount_kind_dollars",
    "Amount of the exemption you claim, 100% of fair market value": (
        "amount_kind_fair_market_value"
    ),
    "Amount of the exemption you claim, specific dollar amount": "amount",
    "Specific laws that allow exemption, line 1": "law_1",
    "Specific laws that allow exemption, line 2": "law_2",
    "Specific laws that allow exemption, line 3": "law_3",
    "Specific laws that allow exemption, line 4": "law_4",
}
LABEL = re.compile(r"^Row (?P<n>\d+): (?P<words>.+)$")
LINE_2_1 = (
    "Add the dollar value of all entries with a specific amount from Column C, including any "
    "entries for pages you have attached."
)
LINE_1_STATE_AND_FEDERAL = (
    "You are claiming state and federal nonbankruptcy exemptions 11 USC  522b3"
)
LINE_1_FEDERAL = "You are claiming federal exemptions 11 USC  522b2"
LINE_3_YES = (
    "Yes Did you acquire the property covered by the exemption within 1215 days before you "
    "filed this case"
)


def _index():
    path = settings.FORM_INDEX_DIRECTORY / "form-106c-final.index.json"
    return json.loads(path.read_text())


def _labelled_boxes():
    """(row, cell) of every index row the form labels with a claim row, read from its words."""
    boxes = {}
    for row in _index():
        match = LABEL.match(row["label"])
        if match:
            pair = (int(match["n"]), COLUMN_BY_WORDS[match["words"]])
            boxes.setdefault(row["full_name"], set()).add(pair)
    return boxes


def test_every_box_a_claim_prints_is_on_the_row_and_column_its_label_names():
    labelled = _labelled_boxes()
    bound = set()

    for f in load_schema("schedule_c").fields:
        if not f.binding or not f.binding.startswith("exemptions.claims[]."):
            continue
        assert labelled[f.pdf_field] == {(f.row, f.binding.rsplit(".", 1)[-1])}, f.pdf_field
        bound.add((f.row, f.binding.rsplit(".", 1)[-1]))

    all_labelled = {pair for pairs in labelled.values() for pair in pairs}
    assert len(bound) == 130
    assert all_labelled == bound


def test_every_exemptions_binding_is_the_filers_own_answer():
    # Nothing prints on Schedule C that the filer didn't give: every exemptions box is asked and
    # held for legal review.
    for f in load_schema("schedule_c").fields:
        if f.binding and f.binding.startswith("exemptions."):
            assert f.source == "asked", f.pdf_field
            assert f.legal_review is True, f.pdf_field


def test_the_rules_are_the_name_the_court_and_line_2_1s_total():
    # No rule prints a legal answer: the name, the court and the sum of the filer's own dollar
    # claims are the only boxes DigniFi fills itself.
    fields = load_schema("schedule_c").fields
    derived = [f for f in fields if f.source == "derived"]

    assert {f.rule for f in derived} == {
        "full_name",
        "court_district",
        "court_state",
        "schedule_c_column_c_total",
    }
    assert all(f.binding is None for f in derived)
    assert all(
        f.binding and f.binding.startswith("exemptions.") for f in fields if f not in derived
    )
    assert {f.pdf_field for f in derived if f.rule == "full_name"} == {"Debtor 1", "Debtor 1_2"}
    (total,) = [f for f in fields if f.pdf_field == "undefined_7"]
    assert (total.source, total.rule, total.legal_review) == (
        "derived",
        "schedule_c_column_c_total",
        False,
    )
    assert total.label == LINE_2_1


def test_every_box_schedule_c_draws_is_bound():
    # A box left unbound prints blank on a sworn form. Only Debtor 2's name, the case number
    # (both pages) and the amended-filing box stay out.
    schema = load_schema("schedule_c")
    names = {f.pdf_field for f in schema.fields if f.tag is None}
    tagged = {(f.pdf_field, f.tag) for f in schema.fields if f.tag is not None}

    unbound = set()
    for w in template_widgets(schema.template_filename):
        if not w.drawn:
            continue
        if w.full_name in names or (w.full_name, w.tag) in tagged:
            continue
        unbound.add((w.page, w.tag))

    assert unbound == {(1, "T2"), (1, "T5"), (1, "T6"), (2, "T2")}


def test_line_1_3_and_3_1_tick_the_box_the_filers_answer_names():
    by_name = {f.pdf_field: f for f in load_schema("schedule_c").fields}

    expected = {
        LINE_1_STATE_AND_FEDERAL: ("exemptions.line_1_state_and_federal", {"true": "/On"}),
        LINE_1_FEDERAL: ("exemptions.line_1_federal", {"true": "/On"}),
        "No": ("exemptions.line_3_no", {"true": "/On"}),
        LINE_3_YES: ("exemptions.line_3_yes", {"true": "/On"}),
        "undefined_8": ("exemptions.line_3_1", {"no": "/No_2", "yes": "/Yes"}),
    }
    for name, (binding, choices) in expected.items():
        assert (by_name[name].binding, by_name[name].choices) == (binding, choices), name


def test_c_part_2_continues_on_copies_of_page_2_with_no_page_numbers():
    # The court's page prints as published: no number box, no page numbers (4i-c P9, owner O2).
    schema = load_schema("schedule_c")
    group = schema.groups["c_part_2"]
    slots = [f for f in schema.fields if f.repeat == "c_part_2"]

    assert group.extra_page == 2
    assert (group.number, group.number_boxes, group.totals, group.sheet) == (None, {}, None, None)
    assert schema.page_numbers == ()
    assert len(slots) == 130
    assert {f.repeat_capacity for f in slots} == {13}
    assert sorted({f.row for f in slots}) == list(range(1, 14))


def test_a_refusal_quotes_the_forms_own_words_for_the_box():
    # R13: a filer told a value is too long to fit must be told which box, in the form's words.
    fields = load_schema("schedule_c").fields
    words = {
        "description": "Brief description",
        "line": "Line from Schedule A/B",
        "value": "Current value of the portion you own",
        "amount_kind_dollars": "Amount of the exemption you claim",
        "amount_kind_fair_market_value": "Amount of the exemption you claim",
        "amount": "Amount of the exemption you claim",
        "law_1": "Specific laws that allow exemption",
        "law_2": "Specific laws that allow exemption",
        "law_3": "Specific laws that allow exemption",
        "law_4": "Specific laws that allow exemption",
    }
    slots = [f for f in fields if f.repeat == "c_part_2"]

    assert len(slots) == 130
    for f in slots:
        assert f.label == "Exemption claim: " + words[f.binding.rsplit(".", 1)[-1]], f.pdf_field
    by_name = {f.pdf_field: f for f in fields}
    line_1 = "Which set of exemptions are you claiming?"
    line_3 = "Are you claiming a homestead exemption of more than $214,000?"
    line_3_1 = (
        "Did you acquire the property covered by the exemption within 1,215 days before you "
        "filed this case?"
    )
    assert by_name[LINE_1_STATE_AND_FEDERAL].label == line_1
    assert by_name[LINE_1_FEDERAL].label == line_1
    assert by_name["No"].label == line_3
    assert by_name[LINE_3_YES].label == line_3
    assert by_name["undefined_8"].label == line_3_1
