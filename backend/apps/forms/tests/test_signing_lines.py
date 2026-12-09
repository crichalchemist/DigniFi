"""
Signature lines and signing dates print blank (step 2 spec §3 Q6, §6.3; DIG-73).

Business intent: the filer signs each form in ink and dates it on the day they sign.
A typed name on a signature line is not their signature, and a date printed when the
packet was built is not the day they swore to it under penalty of perjury. So both stay
blank.

Form 101 (12/26) holds its signature lines as `/Sig` fields, which no binding can fill
(`schema.py` has no `Signature` binding type), so they stay blank by construction; its
dated lines are the plain boxes below.

Form 103A needs answer_installments (Priya pays in full), as Form 101A needs the eviction pair;
each changes Form 101, so both are built after it. Form 103B needs the waiver, which takes Form
103A out of the packet (a real packet holds one of the two), so it is built after 103A, with
Priya's filing fee changed to WAIVER's answers.

The two guards at the end read each template's field index raw: one holds that every template with
a signature box is listed above, the other that every Debtor 1 signing box the index names is.
"""

import json
import re
from functools import cache

import pytest
from django.core.management import call_command

from apps.forms.field_index import index_path
from apps.forms.registry import build_field_values, get_all_form_types, packet
from apps.forms.schema import load_schema
from apps.forms.services.pdf_filler import PDFFormFiller
from apps.forms.services.widgets import template_widgets
from apps.forms.tests.pdf_readback import read_drawn
from apps.forms.tests.test_form_views import WAIVER
from apps.intake.models import IntakeSession
from apps.intake.tests.builders import answer_installments, answer_petition

# Each form's Debtor 1 signature line and signing date, left blank for wet ink. Form 101's
# six are its 12/26 Part 7 date and its notice page's signature line and date.
# Priya's packet holds every form below, 122A-2 and Form 108 (her car loan) included, Form
# 101A once the test answers the eviction pair, and Form 103A once it chooses installments.
SIGNING_LINES = {
    "form_101": ["MM", "DD", " YYYY", "MM  DD_2", " YYYY_4", "undefined_23"],
    "form_106dec": ["Debtor1.signature", "Executed on"],
    "form_121": ["Debtor1.signature", "Executed on"],
    "form_122a1": ["Debtor1.sig", "Debtor1.Date signed"],
    "form_122a2": ["Debtor1.sig", "Debtor1.Date signed"],
    # Form 101A's two signature lines and two dates: the certification a filer signs in ink.
    "form_101a": ["undefined_38", "undefined_39", "Date", "Date_2"],
    # Form 108's Part 3: both signature lines and both dates (4e).
    "form_108": [
        "Signature of Debtor 1",
        "Signature of Debtor 2",
        "Date signed Debtor 1",
        "Date signed Debtor 2",
    ],
    # Form 103A's Part 2: both debtors' and the attorney's signature lines and dates (4h).
    "form_103a": [
        "Debtor Sig.1",
        "Debtor date.1",
        "Debtor Sig.2",
        "Debtor date.2",
        "Debtor attorney Sig.1",
        "Debtor attorney date.1",
    ],
    # Form 107's page 12: Debtor 1's signature line and date (4i-i Task 5 adds them beside the
    # paid-help pair, which now prints from Review's answers).
    "form_107": ["Signature of Debtor 1", "Date signed Debtor 1"],
    # Form 103B's Part 5: both debtors' signature lines and dates (DIG-597).
    "form_103b": ["undefined_38", "undefined_39", "Date", "Date_2"],
}

# Boxes on the same form that must still print, so a blank signing line can't come from
# a form that printed nothing.
STILL_PRINTS = {
    "form_101": {"First name": "Priya", "Contact phone_2": "312-555-0303"},
    "form_106dec": {"Debtor 1": "Priya Sharma"},
    "form_121": {"Debtor1.First name": "Priya"},
    "form_122a1": {"Debtor1.Name": "Priya Sharma"},
    "form_122a2": {"Debtor1.Name": "Priya Sharma"},
    "form_101a": {"Debtor 1": "Priya Sharma", "Name of landlord": "Demo Property Holdings LLC"},
    "form_108": {"Debtor 1": "Priya Sharma", "Creditors Name 1a": "Kestrel Auto Finance"},
    "form_103a": {"Debtor 1": "Priya Sharma"},
    "form_107": {"Debtor 1": "Priya Sharma"},
    # Both name boxes: each is four widgets, one a page, pages 1-4.
    "form_103b": {"Debtor 1": "Priya Sharma", "Debtor.Name1": "Priya Sharma"},
}

LANDLORD = {
    "landlord_name": "Demo Property Holdings LLC",
    "landlord_street": "100 Demo St Apt 2",
    "landlord_city": "Chicago",
    "landlord_state": "IL",
    "landlord_zip": "60601",
}


@cache
def _printed():
    """
    (form_type, full name) → the texts Priya's drawn forms print in each drawn widget of
    that name; "" for a widget that prints nothing, so a name that prints on only some of
    its widgets shows it. Every
    box of the template has an entry, so a box name that is no box can't pass as blank.
    """
    call_command("loaddata", "ilnd_2025_data", verbosity=0)
    call_command("seed_demo_data", persona="priya", verbosity=0)
    session = IntakeSession.objects.get(user__username="demo_priya")
    printed = {}
    # Form 101A needs the eviction pair, which changes other forms (Form 101's line 11 eviction
    # box), so every other form is built first and 101A last. Form 103A needs installments, which
    # changes Form 101's line 8, so it comes after Form 101 too (PF-47).
    # Form 103B needs the waiver, which takes 103A out; the two are never in one real packet.
    for form_type in sorted(
        SIGNING_LINES, key=lambda form_type: (form_type == "form_101a", form_type == "form_103b")
    ):
        if form_type == "form_103a":
            answer_installments(session)
            assert "form_103a" in packet(session) and "form_103b" not in packet(session)
        if form_type == "form_103b":
            fee = session.filing_fee
            for key, value in WAIVER.items():
                setattr(fee, key, value)
            fee.save()
            assert "form_103b" in packet(session) and "form_103a" not in packet(session)
        if form_type == "form_101a":
            answer_petition(session, rents_residence="yes", eviction_judgment="yes", **LANDLORD)
        values = build_field_values(form_type, session)
        template = load_schema(form_type).template_filename
        drawn = {(w.page, w.tag) for w in template_widgets(template) if w.drawn}
        for widget in read_drawn(form_type, PDFFormFiller().fill(form_type, values)):
            if (widget.page, widget.tag) in drawn:
                printed.setdefault((form_type, widget.full_name), set()).add(widget.value)
    return printed


@pytest.mark.slow
@pytest.mark.django_db
@pytest.mark.parametrize(
    "form_type,box",
    [(form_type, box) for form_type, boxes in SIGNING_LINES.items() for box in boxes],
)
def test_signature_lines_and_signing_dates_stay_blank_for_wet_ink(form_type, box):
    printed = _printed()
    assert (form_type, box) in printed, f"no box named {box!r} on {form_type}"
    assert printed[(form_type, box)] == {""}
    # Every widget of each neighbour prints it: a page header blank on one page fails.
    for neighbour, value in STILL_PRINTS[form_type].items():
        assert printed[(form_type, neighbour)] == {value}


def _index_rows(form_type):
    """The raw rows of the form's template index: a top-level list of dicts."""
    return json.loads(index_path(load_schema(form_type).template_filename).read_text())


def _is_debtor_1_signing_box(row: dict, page_rows: list[dict]) -> bool:
    """
    Whether the index row is a Debtor 1 signature line or signing date (DIG-574).

    A signature leg: a `signature` row that isn't of type `Signature`, whose label names none of
    Debtor 2, attorney, judge or court. Form 101's Part 7 lines are `/Sig` fields, which no
    binding can fill (`schema.py`'s `_WIDGET_TYPES` has no `Signature`), so they stay blank by
    construction and are left out here: don't "fix" this by listing them.
    A date leg: a box on a page holding a `signature` row that names Debtor 1 (of any type, so
    Form 101's `/Sig` lines still find page 7's dates), which isn't itself a signature, and whose
    label names Debtor 1 and a date or "executed".
    """
    label = row["label"].lower()
    if row["kind"] == "signature":
        return row["type"] != "Signature" and not re.search(r"debtor 2|attorney|judge|court", label)
    names_debtor_1 = any(
        r["kind"] == "signature" and "debtor 1" in r["label"].lower() for r in page_rows
    )
    return names_debtor_1 and "debtor 1" in label and bool(re.search(r"date|executed", label))


# The predicate's exact result over the 21 templates; a form absent here has none.
DEBTOR_1_SIGNING_BOXES = {
    "form_101": {"undefined_23", "MM", "DD", " YYYY", "MM  DD_2", " YYYY_4"},
    "form_101a": {"undefined_38", "Date"},
    "form_103a": {"Debtor Sig.1", "Debtor date.1"},
    "form_103b": {"undefined_38", "Date"},
    "form_106dec": {"Debtor1.signature", "Executed on"},
    "form_121": {"Debtor1.signature", "Executed on"},
    "form_107": {"Signature of Debtor 1", "Date signed Debtor 1"},
    "form_108": {"Signature of Debtor 1", "Date signed Debtor 1"},
    "form_122a1": {"Debtor1.sig", "Debtor1.Date signed"},
    "form_122a2": {"Debtor1.sig", "Debtor1.Date signed"},
}


def test_every_form_whose_template_has_a_signature_box_is_held_blank():
    signed = {
        form_type
        for form_type in get_all_form_types()
        if any(row["kind"] == "signature" for row in _index_rows(form_type))
    }
    assert signed == set(SIGNING_LINES)


def test_every_debtor_1_signing_box_the_index_names_is_listed():
    found = {}
    for form_type in get_all_form_types():
        rows = _index_rows(form_type)
        found[form_type] = {
            row["full_name"]
            for row in rows
            if _is_debtor_1_signing_box(row, [r for r in rows if r["page"] == row["page"]])
        }
    assert {t: sorted(b) for t, b in found.items() if b} == {
        t: sorted(b) for t, b in DEBTOR_1_SIGNING_BOXES.items()
    }
    unlisted = {t: sorted(b - set(SIGNING_LINES.get(t, []))) for t, b in found.items()}
    assert {t: m for t, m in unlisted.items() if m} == {}
