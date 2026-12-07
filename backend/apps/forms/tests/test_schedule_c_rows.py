"""
Schedule C draws each claim in its own row and column, the filer's answers on lines 1, 3 and
3-1, line 2.1's total of the dollar claims, and the claims past its 13 rows on copies of page 2
(3g2 §6; the court's 12/26 edition, 4i-c).

Business intent: Schedule C is signed under oath, so a claim's law, amount and tick must land
in the boxes the form labels for that claim, never beside another claim's, and a line the
filer didn't answer ticks nothing. _TABLE is written out here, not imported from the tool that
writes the schema, so a tool that swaps two boxes fails these tests.
"""

from datetime import date
from decimal import Decimal

import pymupdf
import pytest
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management import call_command

from apps.districts.models import District
from apps.forms.registry import build_parts
from apps.forms.schema import load_schema
from apps.forms.services.exemption_items import fits_law
from apps.forms.services.fill_resolver import UnmappedChoice, fix_for, resolve_parts
from apps.forms.services.pdf_filler import PDFFormFiller, ValueTooLong
from apps.forms.services.text_fit import _width, font_for, reverse_cmap_for
from apps.forms.services.widgets import template_widgets
from apps.forms.tests.pdf_readback import read_drawn
from apps.forms.tests.test_form_106c_template import DAGGER
from apps.intake.models import (
    AssetInfo,
    DebtorInfo,
    ExemptionClaim,
    IncomeInfo,
    IntakeSession,
)
from apps.intake.tests.builders import answer_asset_lines, answer_exemptions, answer_household

User = get_user_model()

# Each claim row's ten boxes, read from the template's rows by geometry (the plan's Reference)
# and written out here rather than imported from build_schedule_c.py. Rows 1-2 are on page 1,
# rows 3-13 on page 2.
_COLUMNS = (
    "description",
    "line",
    "value",
    "amount_kind_dollars",
    "amount_kind_fair_market_value",
    "amount",
    "law_1",
    "law_2",
    "law_3",
    "law_4",
)
_FMV = "100 of fair market value up to"
_LIMIT = "any applicable statutory limit"
# fmt: off
_TABLE = [
    (1, "description", "Schedule AB", "undefined", "undefined_3", _FMV, "undefined_2",
     "1", "2", "3", _LIMIT),
    (2, "description_2", "Schedule AB_2", "undefined_4", "undefined_6", f"{_FMV}_2",
     "undefined_5", "1_2", "2_2", "3_2", f"{_LIMIT}_2"),
    (3, "description_3", "Line from", "undefined_9", "undefined_11", f"{_FMV}_3",
     "undefined_10", "1_3", "2_3", "3_3", f"{_LIMIT} 1"),
    (4, "description_4", "Schedule AB_3", "undefined_12", "undefined_13", f"{_FMV}_4",
     "undefined_14", f"{_LIMIT} 2", "undefined_15", f"{_LIMIT} 3", f"{_LIMIT}_3"),
    (5, "description_5", "Schedule AB_4", "undefined_16", "undefined_18", f"{_FMV}_5",
     "undefined_17", "1_4", "2_4", "3_4", f"{_LIMIT}_4"),
    (6, "description_6", "Line from_2", "undefined_19", "undefined_21", f"{_FMV}_6",
     "undefined_20", "1_5", "2_5", "3_5", f"{_LIMIT} 1_2"),
    (7, "description_7", "Schedule AB_5", "undefined_22", "undefined_23", f"{_FMV}_7",
     "undefined_24", f"{_LIMIT} 2_2", "undefined_25", f"{_LIMIT} 3_2", f"{_LIMIT}_5"),
    (8, "description_8", "Schedule AB_6", "undefined_26", "undefined_28", f"{_FMV}_8",
     "undefined_27", "1_6", "2_6", "3_6", f"{_LIMIT}_6"),
    (9, "description_9", "Line from_3", "undefined_29", "undefined_31", f"{_FMV}_9",
     "undefined_30", "1_7", "2_7", "3_7", f"{_LIMIT} 1_3"),
    (10, "description_10", "Schedule AB_7", "undefined_32", "undefined_34", f"{_FMV}_10",
     "undefined_33", f"{_LIMIT} 2_3", "1_8", "2_8", f"{_LIMIT}_7"),
    (11, "description_11", "Schedule AB_8", "undefined_35", "undefined_37", f"{_FMV}_11",
     "undefined_36", "1_9", "2_9", "3_8", f"{_LIMIT}_8"),
    (12, "description_12", "Line from_4", "undefined_38", "undefined_40", f"{_FMV}_12",
     "undefined_39", "1_10", "2_10", "3_9", f"{_LIMIT} 1_4"),
    (13, "description_13", "Schedule AB_9", "undefined_41", "undefined_42", f"{_FMV}_13",
     "undefined_43", f"{_LIMIT} 2_4", "undefined_44", f"{_LIMIT} 3_3", f"{_LIMIT}_9"),
]
# fmt: on
_TICKS = ("amount_kind_dollars", "amount_kind_fair_market_value")
_TEXT_CELLS = tuple(c for c in _COLUMNS if c not in _TICKS)

# Lines 1, 3 and 3-1: five boxes, the last a radio of two (the index's full names).
LINE_1_STATE_AND_FEDERAL = (
    "You are claiming state and federal nonbankruptcy exemptions 11 USC  522b3"
)
LINE_1_FEDERAL = "You are claiming federal exemptions 11 USC  522b2"
LINE_3_NO = "No"
LINE_3_YES = (
    "Yes Did you acquire the property covered by the exemption within 1215 days before you "
    "filed this case"
)
LINE_3_1 = "undefined_8"
LINE_BOXES = (LINE_1_STATE_AND_FEDERAL, LINE_1_FEDERAL, LINE_3_NO, LINE_3_YES, LINE_3_1)
LINE_2_1 = (
    "Add the dollar value of all entries with a specific amount from Column C, including any "
    "entries for pages you have attached."
)

THIRTY_TWO_WORDS = " ".join(["word"] * 32)  # 159 characters: four law lines of eight words
EIGHT_WORDS = " ".join(["word"] * 8)
# A catalog law and its citation, from apps/districts/migrations/0007_exemption_catalog_2026.py.
CATALOG_LAW, CATALOG_CITATION = "il_735_5_12_1001_b", "735 ILCS 5/12-1001(b)"

# Two synthetic names a letter apart, either side of page 2's name box (210.2 pt of room at
# 5.7 pt), both inside page 1's (252.92 pt).
SHORTER_NAME = ("Demo", "Maximiliana Wilhelmina Bartholomew", "Montgomery-Hollingsworth-Westmore")
LONGER_NAME = ("Demo", "Maximiliana Wilhelmina Bartholomew", "Montgomery-Hollingsworth-Westmores")


@pytest.fixture
def session(db):
    call_command("loaddata", "ilnd_2025_data", verbosity=0)
    user = User.objects.create_user(username="schedulecrows", password="pw")
    district = District.objects.get(code="ilnd")
    session = IntakeSession.objects.create(user=user, district=district, status="completed")
    DebtorInfo.objects.create(
        session=session,
        first_name="Jane",
        last_name="Doe",
        ssn="900-12-3456",  # IRS-reserved range: synthetic
        date_of_birth=date(1990, 1, 15),
        street_address="123 Main St",
        city="Chicago",
        state="IL",
        zip_code="60601",
    )
    IncomeInfo.objects.create(
        session=session, marital_status="not_married", monthly_gross_wages=Decimal("2000.00")
    )
    answer_household(session, payroll_tax=Decimal("250.00"), exemptions=None)
    return session


def _fresh(session):
    return IntakeSession.objects.get(pk=session.pk)


def _box(row, cell):
    """The box of claim row `row` that prints `cell`, read from the schema (PL-5)."""
    (name,) = [
        f.pdf_field
        for f in load_schema("schedule_c").fields
        if f.row == row and f.binding == f"exemptions.claims[].{cell}"
    ]
    return name


def _dollars(amount, **fields):
    return {"other_law": "Demo Law", "amount_kind": "dollars", "amount": Decimal(amount), **fields}


def _fmv(**fields):
    return {"other_law": "Demo Law", "amount_kind": "fair_market_value", "amount": None, **fields}


def _items_claimed(session, claims, **answers):
    """One line 6 item a claim, in order: item n is "Demo item n", worth n * 10 dollars, and
    claim n is stored directly with the fields given, past the PUT's checks."""
    for n, fields in enumerate(claims, start=1):
        item = AssetInfo(
            session=session,
            ab_line="6",
            description=f"Demo item {n}",
            current_value=Decimal(n * 10),
        )
        item.set_details({})
        item.save()
        ExemptionClaim.objects.create(session=session, asset=item, **fields)
    answer_asset_lines(session, ["6"])
    answer_exemptions(session, **answers)  # after the claims, so its no_claims default is False
    return _fresh(session)


def _claim_items(session, count, kind_of=lambda n: "dollars", **answers):
    """count line 6 items, each with one claim of its own: item n is worth n * 10 dollars, its
    law is "Demo Law n" and, under dollars, its amount is n dollars."""
    claims = [
        {
            "other_law": f"Demo Law {n}",
            "amount_kind": kind_of(n),
            "amount": Decimal(n) if kind_of(n) == "dollars" else None,
        }
        for n in range(1, count + 1)
    ]
    return _items_claimed(session, claims, **answers)


def _parts_drawn(session, form_type):
    """(the parts, what the drawn form and its copies print), the copies read as their pages."""
    document = build_parts(form_type, session)
    pdf = PDFFormFiller().fill(form_type, document)
    return document["parts"], read_drawn(form_type, pdf, document["parts"])


def _at(drawn, name, copy=None, page=None):
    """What one box prints, on the form's own page (copy None) or on a copy."""
    values = [
        w.value
        for w in drawn
        if w.full_name == name and w.copy == copy and (page is None or w.page == page)
    ]
    assert len(values) == 1, (name, copy, values)
    return values[0]


def _tick(drawn, name, copy=None):
    """The state of the one box of this name that is ticked, else "/Off"."""
    states = {w.state for w in drawn if w.full_name == name and w.copy == copy} - {"/Off"}
    assert len(states) <= 1, (name, states)
    return states.pop() if states else "/Off"


def _line_ticks(drawn):
    return tuple(_tick(drawn, name) for name in LINE_BOXES)


@pytest.mark.parametrize("odd_kind", ["dollars", "fair_market_value"])
def test_each_claim_prints_in_its_own_row_and_column(session, odd_kind):
    # 13 claims, one per item; odd rows odd_kind, even rows the other, so across both cases
    # every row ticks both boxes, each alone.
    even_kind = {"dollars": "fair_market_value", "fair_market_value": "dollars"}[odd_kind]

    def kind_of(n):
        return odd_kind if n % 2 else even_kind

    fresh = _claim_items(session, 13, kind_of=kind_of, no_claims=False)
    parts, drawn = _parts_drawn(fresh, "schedule_c")

    assert [p["kind"] for p in parts] == ["form"]
    for n, *names in _TABLE:
        boxes = dict(zip(_COLUMNS, names, strict=True))
        dollars = kind_of(n) == "dollars"
        assert _at(drawn, boxes["description"]) == f"Demo item {n}"
        assert _at(drawn, boxes["line"]) == ("6" if n == 1 else f"6.{n}")
        assert _at(drawn, boxes["value"]) == f"{n * 10}.00"
        assert _at(drawn, boxes["amount"]) == (f"{n}.00" if dollars else "")
        assert (
            _tick(drawn, boxes["amount_kind_dollars"]),
            _tick(drawn, boxes["amount_kind_fair_market_value"]),
        ) == (("/On", "/Off") if dollars else ("/Off", "/On"))
        assert [_at(drawn, boxes[f"law_{k}"]) for k in range(1, 5)] == [
            f"Demo Law {n}",
            "",
            "",
            "",
        ]


@pytest.mark.parametrize("line_3_1,radio", [("yes", "/Yes"), ("no", "/No_2")])
def test_line_1_3_and_3_1_print_the_filers_answers(session, line_3_1, radio):
    # federal, line 3 yes and "not claiming": the answers no persona gives
    fresh = _claim_items(
        session, 0, line_1="federal", line_3="yes", line_3_1=line_3_1, no_claims=True
    )
    parts, drawn = _parts_drawn(fresh, "schedule_c")

    assert [p["kind"] for p in parts] == ["form"]
    assert _line_ticks(drawn) == ("/Off", "/On", "/Off", "/On", radio)
    # no claim: every row box prints blank, and no row ticks an amount box
    rows = range(1, 14)
    assert {_at(drawn, _box(r, c)) for r in rows for c in _TEXT_CELLS} == {""}
    assert {_tick(drawn, _box(r, c)) for r in rows for c in _TICKS} == {"/Off"}


def test_line_3_1_stays_blank_under_line_3_no(session):
    # a 3-1 "yes" left stored under line 3 "no" prints nothing
    fresh = _claim_items(
        session, 0, line_1="state_and_federal", line_3="no", line_3_1="yes", no_claims=True
    )
    _, drawn = _parts_drawn(fresh, "schedule_c")

    assert _line_ticks(drawn) == ("/On", "/Off", "/On", "/Off", "/Off")

    # with lines 1 and 3 unanswered too, no line box prints (ungated: Schedule C's gate refuses
    # an unanswered line 1)
    answer_exemptions(session, line_1=None, line_3=None, line_3_1="yes", no_claims=True)
    values = resolve_parts(load_schema("schedule_c"), _fresh(session))["parts"][0]["values"]

    assert set(LINE_BOXES).isdisjoint(values)


def test_the_fourteenth_claim_continues_on_a_copy_of_page_2_with_the_filers_name(session):
    fresh = _claim_items(session, 14, no_claims=False)
    parts = build_parts("schedule_c", fresh)["parts"]

    assert [(p["kind"], p.get("page"), p.get("number")) for p in parts] == [
        ("form", None, None),
        ("copy", 2, 1),
    ]
    copy = parts[1]["values"]
    assert copy["description_3"] == "Demo item 14"
    assert copy["Debtor 1_2"] == "Jane Doe"
    assert not any(key.startswith("page") for key in copy)
    assert parts[0]["values"]["undefined_7"] == "105.00"  # 1 + 2 + … + 14


@pytest.mark.parametrize("count", [24, 25])
def test_twenty_five_claims_print_two_copies_and_twenty_four_print_one(session, count):
    # A copy of page 2 holds 11 rows: claims 14-24, then claim 25 on a second copy. Claim 14's
    # law takes all four lines, and claim 24's a catalog law, so every cell of a copy row is read.
    claims = []
    for n in range(1, count + 1):
        if n == 14:
            claims.append(_fmv(other_law=THIRTY_TWO_WORDS))
        elif n == 24:
            claims.append(_dollars("24.00", law=CATALOG_LAW, other_law=""))
        else:
            claims.append(_dollars("1.00"))
    parts = build_parts("schedule_c", _items_claimed(session, claims, no_claims=False))["parts"]

    assert [p["kind"] for p in parts] == ["form", "copy"] + (["copy"] if count == 25 else [])
    first = parts[1]["values"]
    assert [first.get(f"description_{r}", "") for r in range(3, 14)] == [
        f"Demo item {n}" for n in range(14, 25)
    ]
    if count == 25:
        second = parts[2]["values"]
        assert second["description_3"] == "Demo item 25"
        assert second.get(_box(4, "description"), "") == ""
    assert {c: first.get(_box(3, c), "") for c in _COLUMNS} == {
        "description": "Demo item 14",
        "line": "6.14",
        "value": "140.00",
        "amount_kind_dollars": "",
        "amount_kind_fair_market_value": "/On",
        "amount": "",
        "law_1": EIGHT_WORDS,
        "law_2": EIGHT_WORDS,
        "law_3": EIGHT_WORDS,
        "law_4": EIGHT_WORDS,
    }
    assert {c: first.get(_box(13, c), "") for c in _COLUMNS} == {
        "description": "Demo item 24",
        "line": "6.24",
        "value": "240.00",
        "amount_kind_dollars": "/On",
        "amount_kind_fair_market_value": "",
        "amount": "24.00",
        "law_1": CATALOG_CITATION,
        "law_2": "",
        "law_3": "",
        "law_4": "",
    }
    page_1_rows = {_box(r, c) for r in (1, 2) for c in _COLUMNS}
    for copy in parts[1:]:
        assert page_1_rows.isdisjoint(copy["values"])


def test_a_claim_with_no_answers_prints_no_law_no_tick_and_no_amount(session):
    # Ungated: the guard never acts on an asked field; the cells' "" do (§6.1).
    item = AssetInfo(
        session=session, ab_line="6", description="Demo item 1", current_value=Decimal("10")
    )
    item.set_details({})
    item.save()
    ExemptionClaim.objects.create(
        session=session, asset=item, law=None, other_law="  ", amount_kind=None, amount=None
    )
    answer_asset_lines(session, ["6"])
    # 3-1 stored as Yes beside an unanswered line 3 prints nothing: it prints only under line 3 Yes
    answer_exemptions(session, line_1=None, line_3=None, line_3_1="yes", no_claims=False)

    values = resolve_parts(load_schema("schedule_c"), _fresh(session))["parts"][0]["values"]

    blank = {_box(1, c) for c in (*_TICKS, "amount", "law_1", "law_2", "law_3", "law_4")}
    assert blank.isdisjoint(values)
    assert set(LINE_BOXES).isdisjoint(values)
    assert values["description"] == "Demo item 1"


def test_an_amount_kind_no_answer_can_have_is_refused_not_printed_blank(session):
    # Stored directly, past the PUT's validation: a sworn form never guesses what was meant.
    item = AssetInfo(
        session=session, ab_line="6", description="Demo item 1", current_value=Decimal("10")
    )
    item.set_details({})
    item.save()
    ExemptionClaim.objects.create(
        session=session, asset=item, other_law="Demo Law", amount_kind="demo", amount=None
    )
    answer_asset_lines(session, ["6"])
    answer_exemptions(session, no_claims=False)

    with pytest.raises(UnmappedChoice):
        resolve_parts(load_schema("schedule_c"), _fresh(session))


@pytest.mark.parametrize(
    "key,answer",
    [
        ("amount_kind", "on"),
        ("amount_kind", "off"),
        ("amount_kind", "true"),
        ("line_1", "on"),
        ("line_3", "off"),
    ],
)
def test_an_answer_no_box_names_is_refused_whatever_its_spelling(session, key, answer):
    # PL-2: a box's own words, such as "on" or "true", are never an answer to a two-box line. A
    # stored "on" would otherwise tick both boxes and "off" neither: the form never guesses.
    claim = _dollars("1.00")
    if key == "amount_kind":
        claim["amount_kind"] = answer
    _items_claimed(session, [claim], no_claims=False)
    if key != "amount_kind":
        answer_exemptions(session, no_claims=False, **{key: answer})

    with pytest.raises(UnmappedChoice):
        resolve_parts(load_schema("schedule_c"), _fresh(session))


def test_a_known_answer_stored_in_another_case_still_ticks_only_its_own_box(session):
    # A stored " Dollars " is dollars: its box ticks, its amount prints and line 2.1 counts it.
    fresh = _items_claimed(session, [_dollars("100", amount_kind=" Dollars ")], no_claims=False)

    values = resolve_parts(load_schema("schedule_c"), fresh)["parts"][0]["values"]

    assert values[_box(1, "amount_kind_dollars")] == "/On"
    assert _box(1, "amount_kind_fair_market_value") not in values
    assert values[_box(1, "amount")] == "100.00"
    assert values["undefined_7"] == "100.00"


def test_a_long_typed_law_flows_across_the_claims_four_law_lines(session):
    # R4: a law of the filer's own flows across the row's four lines by whole words, in order.
    # Each word is different, so a line printed in another line's box can't pass for it.
    from apps.forms.services.exemption_items import law_lines

    law = " ".join(f"w{i:02d}" for i in range(1, 33))  # lines of 10, 10, 10 and 2 words
    fresh = _items_claimed(session, [_dollars("1.00", other_law=law)], no_claims=False)
    _, drawn = _parts_drawn(fresh, "schedule_c")

    printed = [_at(drawn, _box(1, f"law_{k}")) for k in range(1, 5)]
    in_order = "a filer's law prints in order across its four lines"
    assert printed == list(law_lines(law)), in_order
    assert all(printed), in_order
    assert " ".join(printed) == law, in_order


def test_a_law_prints_whole_or_is_refused_on_every_row_as_the_exemptions_page_says():
    # PL-16: the exemptions page saves a law exactly when every row prints it. A law with words
    # left over goes whole on line 1, which is never a short (5.6 pt) line, so check() refuses
    # it on every row, even where a short line further down would have held the rest.
    from apps.forms.services.exemption_items import law_lines

    template = load_schema("schedule_c").template_filename
    widgets = {w.full_name: w for w in template_widgets(template)}
    first = widgets["1"]

    def shape(w):
        return (round(w.width, 2), round(w.height, 2), w.margin, w.font, w.size)

    for row in range(1, 14):
        box = widgets[_box(row, "law_1")]
        assert (box.page, box.full_name) not in DAGGER, row
        assert shape(box) == shape(first), row

    font, cmap = font_for(template, first.font), reverse_cmap_for(template, first.font)
    room = first.width - 4 * first.margin
    n = next(n for n in range(1, 200) if _width(font, cmap, "x" * n, 5.7) > room)
    token = "x" * n  # only a short line holds it
    assert _width(font, cmap, token, 5.6) <= room
    assert n == 43

    texts = [THIRTY_TWO_WORDS] + [" ".join(["word"] * k + [token]) for k in (8, 16, 24)]
    assert [fits_law(text) for text in texts] == [True, False, False, False]
    for text in texts:
        for row in range(1, 14):
            boxes = (_box(row, f"law_{k}") for k in range(1, 5))
            values = dict(zip(boxes, law_lines(text), strict=True))
            if fits_law(text):
                PDFFormFiller().check("schedule_c", values)
            else:
                with pytest.raises(ValueTooLong):
                    PDFFormFiller().check("schedule_c", values)


def _spans(page):
    return [
        span
        for block in page.get_text("dict")["blocks"]
        for line in block.get("lines", [])
        for span in line["spans"]
        if span["text"].strip()
    ]


def _place(span):
    return (span["text"], tuple(round(v, 1) for v in span["bbox"]))


def test_every_box_of_a_full_page_prints_at_its_own_boxs_size(session):
    # R3: a box too short for 6 pt prints at its own size and never smaller: 5.7 pt in the
    # 8.64 pt boxes, 5.6 pt in the 13 8.52 pt law lines, read off the baked page.
    claims = [_dollars(f"{n}.00", other_law=THIRTY_TWO_WORDS) for n in range(1, 14)]
    document = build_parts("schedule_c", _items_claimed(session, claims, no_claims=False))
    PDFFormFiller().check("schedule_c", document)
    pdf = PDFFormFiller().fill("schedule_c", document)
    schema = load_schema("schedule_c")
    text_boxes = {(f.page, f.pdf_field) for f in schema.fields if f.type == "text"}
    assert len(text_boxes) == 109  # 13 rows of 8 text cells, both names, the court, line 2.1

    template = settings.PDF_FORMS_DIRECTORY / schema.template_filename
    sizes = {box: [] for box in text_boxes}
    with pymupdf.open(template) as blank, pymupdf.open("pdf", pdf) as filled:
        assert len(filled) == 2
        rects = {
            (number, w.field_name): w.rect
            for number, page in enumerate(blank, start=1)
            for w in page.widgets()
            if (number, w.field_name) in text_boxes
        }
        assert set(rects) == text_boxes
        for number, (blank_page, page) in enumerate(zip(blank, filled, strict=True), start=1):
            printed = {_place(span) for span in _spans(blank_page)}
            for span in _spans(page):
                if _place(span) in printed:
                    continue
                x0, y0, x1, y1 = span["bbox"]
                centre = pymupdf.Point((x0 + x1) / 2, (y0 + y1) / 2)
                for box, rect in rects.items():
                    if box[0] == number and rect.contains(centre):
                        sizes[box].append(round(span["size"], 1))

    for box, drawn in sizes.items():
        assert drawn == [5.6 if box in DAGGER else 5.7], box


@pytest.mark.parametrize(
    "claims,gone,total,amount_boxes",
    [
        ([_dollars("100.00"), _dollars("250.50"), _fmv()], (), "350.50", {}),
        ([_fmv()], (), "0.00", {}),
        ([], (), "0.00", {}),
        ([_dollars("10.00"), _dollars("40.00")], (2,), "10.00", {}),
        ([_dollars("1.00") for _ in range(14)], (), "14.00", {}),
        ([_dollars("10.00"), _fmv(amount=Decimal("500.00"))], (), "10.00", {2: ""}),
        ([_dollars("0.00")], (), "0.00", {1: "0.00"}),
        ([_dollars("5.00"), _dollars("0.00")], (), "5.00", {}),
    ],
    ids=[
        "two_dollar_claims_and_a_100_percent_claim",
        "only_a_100_percent_claim",
        "not_claiming",
        "a_40_dollar_claim_whose_property_is_gone_beside_10_dollars",
        "fourteen_claims_of_1_dollar_row_14_on_the_copy",
        "a_100_percent_claim_with_a_stored_amount_beside_10_dollars",
        "a_0_dollar_claim",
        "a_0_dollar_claim_beside_5_dollars",
    ],
)
def test_line_2_1_adds_the_dollar_claims_schedule_c_prints(
    session, claims, gone, total, amount_boxes
):
    # Owner R5: line 2.1 adds the dollar amounts Schedule C prints, copies included, and prints
    # 0.00 with none. Resolved ungated: Schedule C's gate refuses a claim whose property is gone.
    _items_claimed(session, claims, no_claims=not claims)
    for row in AssetInfo.objects.filter(session=session):
        if row.description in {f"Demo item {n}" for n in gone}:
            row.delete()

    values = resolve_parts(load_schema("schedule_c"), _fresh(session))["parts"][0]["values"]

    assert values.get("undefined_7", "") == total
    for row, amount in amount_boxes.items():
        assert values.get(_box(row, "amount"), "") == amount


def test_a_line_2_1_total_too_wide_for_its_box_is_refused_with_the_exemptions_page_link():
    PDFFormFiller().check("schedule_c", {"undefined_7": "9" * 14 + ".99"})

    with pytest.raises(ValueTooLong) as refused:
        PDFFormFiller().check("schedule_c", {"undefined_7": "9" * 15 + ".99"})

    assert (refused.value.page, refused.value.step) == ("/exemptions", None)
    assert str(refused.value) == (
        f"“{LINE_2_1}” is too long to fit on the court form, even in small print. Shorten it."
    )


@pytest.mark.parametrize("count", [14, 25])
def test_a_long_schedule_c_bakes_its_copies_right_after_page_2_each_with_the_filers_name(
    session, count
):
    claims = [_dollars("1.00") for _ in range(count)]
    document = build_parts("schedule_c", _items_claimed(session, claims, no_claims=False))
    pdf = PDFFormFiller().fill("schedule_c", document)
    drawn = read_drawn("schedule_c", pdf, document["parts"])

    with pymupdf.open("pdf", pdf) as baked:
        assert len(baked) == (3 if count == 14 else 4)
    assert _at(drawn, "description_3") == "Demo item 3"
    assert _at(drawn, "Debtor 1_2") == "Jane Doe"
    assert _at(drawn, "description_3", copy=1) == "Demo item 14"
    assert _at(drawn, _box(3, "amount"), copy=1) == "1.00"
    assert _at(drawn, "Debtor 1_2", copy=1) == "Jane Doe"
    if count == 14:
        assert _at(drawn, _box(4, "description"), copy=1) == ""
    else:
        assert _at(drawn, "description_13", copy=1) == "Demo item 24"
        assert _at(drawn, "description_3", copy=2) == "Demo item 25"
        assert _at(drawn, "Debtor 1_2", copy=2) == "Jane Doe"
        assert _at(drawn, _box(4, "description"), copy=2) == ""
    assert _at(drawn, "undefined_7") == f"{count}.00"


def test_a_full_name_one_letter_too_long_for_page_2s_name_box_is_refused_with_the_your_information_link(
    session,
):
    # Page 2's name box is narrower than page 1's on 12/26: a name it can't hold is refused at
    # Generate, with a link to where the name is typed, never printed smaller or cut.
    template = load_schema("schedule_c").template_filename
    (box,) = [w for w in template_widgets(template) if w.full_name == "Debtor 1_2"]
    room = box.width - 4 * box.margin
    shorter, longer = " ".join(SHORTER_NAME), " ".join(LONGER_NAME)
    assert round(room, 1) == 210.2
    assert longer == shorter + "s"
    width = {
        name: pymupdf.get_text_length(name, fontname="helv", fontsize=5.7)
        for name in (shorter, longer)
    }
    assert width[shorter] <= room < width[longer]

    _claim_items(session, 14, no_claims=False)
    debtor = DebtorInfo.objects.get(session=session)
    debtor.first_name, debtor.middle_name, debtor.last_name = SHORTER_NAME
    debtor.save()
    document = build_parts("schedule_c", _fresh(session))
    PDFFormFiller().check("schedule_c", document)
    form, copy = (part["values"] for part in document["parts"])

    assert (form["Debtor 1"], form["Debtor 1_2"], copy["Debtor 1_2"]) == (shorter,) * 3

    debtor.last_name = LONGER_NAME[2]
    debtor.save()
    document = build_parts("schedule_c", _fresh(session))
    with pytest.raises(ValueTooLong) as refused:
        PDFFormFiller().check("schedule_c", document)

    assert (refused.value.step, refused.value.page) == ("debtor_info", None)
    assert str(refused.value) == (
        "“Debtor 1” is too long to fit on the court form, even in small print. Shorten it."
    )
    PDFFormFiller().check("schedule_c", {"Debtor 1": longer})  # page 1's wider box takes it


def test_a_schedule_ab_number_of_four_digits_after_its_line_is_refused_on_the_line_from_box():
    (part,) = PDFFormFiller().check("schedule_c", {"Schedule AB": "17a.100"})
    (planned,) = part.widgets

    assert planned.size == 5.7
    with pytest.raises(ValueTooLong):
        PDFFormFiller().check("schedule_c", {"Schedule AB": "17a.1000"})
    (field,) = [f for f in load_schema("schedule_c").fields if f.pdf_field == "Schedule AB"]
    assert fix_for(field) == {"page": "/exemptions"}
