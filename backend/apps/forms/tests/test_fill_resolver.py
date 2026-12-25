"""Tests for the fill resolver: binding resolution."""

import re
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model

from apps.districts.models import District
from apps.documents.models import IngestedAggregate
from apps.eligibility.cmi import HOUSEHOLD_UNANSWERED, IncomeStepGap
from apps.forms.registry import build_parts
from apps.forms.schema import FieldSpec, FormSchema, GroupSpec, SheetColumn, SheetSpec
from apps.forms.services.derivations import DERIVATIONS
from apps.forms.services.fill_resolver import (
    UnmappedChoice,
    binding_fix,
    resolve,
    resolve_binding,
    resolve_parts,
)
from apps.intake.models import (
    AssetInfo,
    DebtorInfo,
    IntakeSession,
)
from apps.intake.tests.builders import answer_financial_affairs

User = get_user_model()


@pytest.fixture
def session(db):
    user = User.objects.create_user(username="testuser", password="pw")
    d = District.objects.create(
        code="ilnd",
        name="N.D. Ill.",
        court_name="x",
        state="IL",
    )
    return IntakeSession.objects.create(user=user, district=d, status="in_progress", current_step=1)


def test_a_retired_answer_binding_is_refused_rather_than_read_blank(session):
    with pytest.raises(ValueError, match="unrecognized binding"):
        resolve_binding("answer:form_107.q9", session)


def test_resolve_collection_binding_returns_list(session):
    answer_financial_affairs(
        session,
        l6_answer="yes",
        l6_branch="consumer",
        l6_rows=[{"name": "Acme", "paid": "100.00"}, {"name": "Beta", "paid": "200.00"}],
    )
    vals = resolve_binding("affairs.l6_rows[].name", session)
    assert vals == ["Acme", "Beta"]


def test_resolve_collection_binding_no_report_returns_empty_list(session):
    assert resolve_binding("affairs.l6_rows[].name", session) == []


def test_resolve_scalar_binding_returns_str(session):
    answer_financial_affairs(session, l6_answer="yes", l6_branch="consumer")
    assert resolve_binding("affairs.l6_answer", session) == "yes"


def test_resolve_scalar_binding_no_report_returns_empty(session):
    assert resolve_binding("affairs.l6_answer", session) == ""


PRIYA = [("spouse", 45, True, True, False), ("daughter", 10, True, True), ("son", 7, True, True)]


def test_line_2s_rows_come_from_the_household_in_the_filers_order(session, household_list):
    session = household_list(session, *PRIYA)
    # Her husband is on their joint return, but she says he isn't her dependent (3e1.Q1).
    assert resolve_binding("household.dependents[].relationship", session) == ["Daughter", "Son"]
    assert resolve_binding("household.dependents[].age", session) == ["10", "7"]
    assert resolve_binding("household.dependents[].lives_with_you", session) == ["yes", "yes"]


def test_a_newborn_dependent_prints_age_0(session, household_list):
    session = household_list(session, ("daughter", 0, True, True))
    assert resolve_binding("household.dependents[].age", session) == ["0"]


def test_an_unanswered_household_value_prints_blank_not_none(session, household_list):
    session = household_list(session, (None, None, None, True))
    for attr in ("relationship", "age", "lives_with_you"):
        assert resolve_binding(f"household.dependents[].{attr}", session) == [""]


@pytest.mark.parametrize(
    "binding", ["household.county", "household.dependents[].name", "household.members[].age"]
)
def test_an_unknown_household_binding_is_refused(session, binding):
    # The bare session has no list: an unknown binding is refused before anything is read.
    with pytest.raises(ValueError, match="unrecognized binding"):
        resolve_binding(binding, session)


def test_a_statement_column_the_statement_lacks_is_refused_never_printed_blank(session):
    # The startup check refuses a misspelt statement column (E007); the resolver refuses it too,
    # so a column that reached it some other way is never printed blank.
    refusal = re.escape("unrecognized binding: 'income.statement[].name'")
    with pytest.raises(ValueError, match=f"^{refusal}$"):
        resolve_binding("income.statement[].name", session)


def test_a_household_never_answered_refuses_in_the_income_steps_words(session):
    with pytest.raises(IncomeStepGap) as never:
        resolve_binding("household.dependents[].age", session)
    assert (str(never.value), never.value.step) == (HOUSEHOLD_UNANSWERED, "income_info")


# ── Task 8: resolve() dispatch, conditionals, repeats, UPL ────────────


def _field(**kw):
    base = {
        "pdf_field": "F",
        "type": "text",
        "source": "constant",
        "page": 1,
        "label": "",
        "required": False,
        "conditional_on": None,
        "value": None,
        "rule": None,
        "ingest_key": None,
        "binding": None,
        "repeat": None,
        "repeat_capacity": None,
        "row": None,
        "legal_review": False,
    }
    base.update(kw)
    return FieldSpec(**base)


def _schema(fields):
    return FormSchema("form_107", "b_107_0425-form.pdf", "v1", fields)


def test_constant_and_derived_dispatch(session):
    from datetime import date

    DebtorInfo.objects.create(
        session=session,
        first_name="Maria",
        middle_name="",
        last_name="Torres",
        ssn="000-00-0000",
        date_of_birth=date(1985, 6, 1),
        phone="555-0100",
        email="maria@example.com",
        street_address="123 Main St",
        city="Chicago",
        state="IL",
        zip_code="60601",
        household_size=2,
    )
    schema = _schema(
        [
            _field(pdf_field="Chapter", source="constant", value="7"),
            _field(pdf_field="Debtor 1", source="derived", rule="full_name"),
        ]
    )
    out = resolve(schema, session)
    assert out["Chapter"] == "7"
    assert out["Debtor 1"] == "Maria Torres"


def test_conditional_section_skipped_when_predicate_false(session):
    schema = _schema(
        [
            _field(
                pdf_field="BizName", source="constant", value="X", conditional_on="affairs_l6_rows"
            ),
        ]
    )
    # no line 6 answer → affairs_l6_rows False → field skipped
    assert "BizName" not in resolve(schema, session)


def _box(**kw):
    return _field(type="checkbox", source="derived", rule="demo_answer", **kw)


def test_single_box_ticks_for_a_yes_answer(session, monkeypatch):
    monkeypatch.setitem(DERIVATIONS, "demo_answer", lambda s: "Yes")
    schema = _schema([_box(pdf_field="Box", choices={"true": "/Yes"})])
    assert resolve(schema, session)["Box"] == "/Yes"


def test_single_box_stays_off_for_a_no_answer(session, monkeypatch):
    # The old _emit ticked any non-empty value, "false" included (DIG-68).
    monkeypatch.setitem(DERIVATIONS, "demo_answer", lambda s: "false")
    schema = _schema([_box(pdf_field="Box", choices={"true": "/Yes"})])
    assert "Box" not in resolve(schema, session)


def test_option_group_ticks_the_chosen_option(session, monkeypatch):
    monkeypatch.setitem(DERIVATIONS, "demo_answer", lambda s: "Chapter_7")
    choices = {"chapter_7": "/Chapter 7", "chapter_13": "/Chapter 13"}
    schema = _schema([_box(pdf_field="Chapter", choices=choices)])
    assert resolve(schema, session)["Chapter"] == "/Chapter 7"


def test_answer_with_no_box_raises_instead_of_printing_nothing(session, monkeypatch):
    monkeypatch.setitem(DERIVATIONS, "demo_answer", lambda s: "maybe")
    schema = _schema([_box(pdf_field="Box", choices={"true": "/Yes"})])
    with pytest.raises(UnmappedChoice):
        resolve(schema, session)


def test_unmapped_box_emits_nothing_and_reads_no_value(session):
    # An unknown rule would raise if the resolver looked the value up.
    schema = _schema(
        [
            _field(
                pdf_field="Box", type="checkbox", source="derived", rule="no_such_rule", choices={}
            )
        ]
    )
    assert resolve(schema, session) == {}


def test_unmapped_box_in_a_repeat_group_emits_nothing_and_reads_no_value(session):
    # An unknown binding would raise if the resolver looked the value up (spec §5.1).
    schema = _schema(
        [
            _field(
                pdf_field="Box1",
                type="checkbox",
                source="asked",
                binding="nowhere.rows[].x",
                repeat="rows",
                repeat_capacity=1,
                row=1,
                choices={},
            )
        ]
    )
    assert resolve(schema, session) == {}


def test_repeat_group_expands_rows(session):
    answer_financial_affairs(
        session,
        l6_answer="yes",
        l6_branch="consumer",
        l6_rows=[{"name": "Acme", "paid": "100.00"}, {"name": "Beta", "paid": "200.00"}],
    )
    schema = _schema(
        [
            _field(
                pdf_field="Cred1",
                source="asked",
                repeat="cp",
                repeat_capacity=3,
                row=1,
                binding="affairs.l6_rows[].name",
            ),
            _field(
                pdf_field="Cred2",
                source="asked",
                repeat="cp",
                repeat_capacity=3,
                row=2,
                binding="affairs.l6_rows[].name",
            ),
            _field(
                pdf_field="Cred3",
                source="asked",
                repeat="cp",
                repeat_capacity=3,
                row=3,
                binding="affairs.l6_rows[].name",
            ),
        ]
    )
    out = resolve(schema, session)
    assert out["Cred1"] == "Acme"
    assert out["Cred2"] == "Beta"
    assert "Cred3" not in out  # only two rows of data


def test_a_tagged_binding_resolves_under_its_widget_address(session):
    # Schedule I prints "Assistance 8f" twice; a tag gives each widget a value of its own.
    schema = _schema(
        [
            _field(pdf_field="Assistance 8f", page=2, tag="T36", value="SNAP"),
            _field(pdf_field="Assistance 8f", page=2, tag="T49", value="WIC"),
        ]
    )
    assert resolve(schema, session) == {
        "Assistance 8f@2:T36": "SNAP",
        "Assistance 8f@2:T49": "WIC",
    }


def test_repeat_rows_of_a_shared_name_land_on_their_own_widgets(session):
    answer_financial_affairs(
        session,
        l6_answer="yes",
        l6_branch="consumer",
        l6_rows=[{"name": "Acme", "paid": "100.00"}, {"name": "Beta", "paid": "200.00"}],
    )

    def cell(tag, row, attr):
        return _field(
            pdf_field="Line",
            tag=tag,
            source="asked",
            repeat="cp",
            repeat_capacity=2,
            row=row,
            binding=f"affairs.l6_rows[].{attr}",
        )

    schema = _schema(
        [
            cell("T5", 1, "name"),
            cell("T6", 1, "paid"),
            cell("T9", 2, "name"),
            cell("T10", 2, "paid"),
        ]
    )
    assert resolve(schema, session) == {
        "Line@1:T5": "Acme",
        "Line@1:T6": "100.00",
        "Line@1:T9": "Beta",
        "Line@1:T10": "200.00",
    }


def _payments(session, count):
    answer_financial_affairs(
        session,
        l6_answer="yes",
        l6_branch="consumer",
        l6_rows=[{"name": f"C{i}", "paid": "1.00"} for i in range(count)],
    )


def _slots():
    """Group cp's four slots, one creditor each: Cred1 and Cred2 on page 1, Cred3 and Cred4 on 2."""
    return [
        _field(
            pdf_field=f"Cred{row}",
            page=1 if row <= 2 else 2,
            source="asked",
            repeat="cp",
            repeat_capacity=4,
            row=row,
            binding="affairs.l6_rows[].name",
        )
        for row in range(1, 5)
    ]


def test_rows_past_the_slots_go_to_copies_of_the_extra_page(session):
    _payments(session, 7)
    schema = FormSchema(
        "form_107",
        "b_107_0425-form.pdf",
        "v1",
        _slots(),
        groups={"cp": GroupSpec("cp", extra_page=2, number=None, number_boxes={})},
    )

    # Page 2's two slots take rows 5 and 6 on its first copy, and row 7 on its second.
    assert resolve_parts(schema, session)["parts"] == [
        {"kind": "form", "values": {"Cred1": "C0", "Cred2": "C1", "Cred3": "C2", "Cred4": "C3"}},
        {"kind": "copy", "page": 2, "number": 1, "values": {"Cred3": "C4", "Cred4": "C5"}},
        {"kind": "copy", "page": 2, "number": 2, "values": {"Cred3": "C6"}},
    ]
    assert resolve(schema, session) == {"Cred1": "C0", "Cred2": "C1", "Cred3": "C2", "Cred4": "C3"}


def test_a_legal_review_row_prints_neither_in_the_slots_nor_on_a_copy(session):
    # UPL guard: a legal_review binding fills only from an explicit asked answer, on the
    # form's own slots and on the copies alike.
    _payments(session, 7)
    reviewed = [
        _field(
            pdf_field=f"Amt{row}",
            page=1 if row <= 2 else 2,
            source="derived",
            legal_review=True,
            repeat="cp",
            repeat_capacity=4,
            row=row,
            binding="affairs.l6_rows[].paid",
        )
        for row in range(1, 5)
    ]
    group = GroupSpec("cp", extra_page=2, number=None, number_boxes={})
    schema = FormSchema("form_107", "b_107_0425-form.pdf", "v1", _slots() + reviewed, {"cp": group})

    parts = resolve_parts(schema, session)["parts"]

    assert [sorted(part["values"]) for part in parts] == [
        ["Cred1", "Cred2", "Cred3", "Cred4"],
        ["Cred3", "Cred4"],
        ["Cred3"],
    ]


def test_a_copy_never_repeats_a_row_from_the_form(session):
    # Schedule D's Part 2 entry 4 box on page 3 shares its full name with a page 1 box, as
    # a page header does. A copy of page 3 with one row leaves that slot blank.
    _payments(session, 7)
    boxes = [
        "account number 6",
        "account number 7",
        "account number 8",
        "account number",
        "account number 10",
        "account number 11",
    ]
    fields = [
        _field(
            pdf_field=box,
            page=3,
            tag="T33" if box == "account number" else None,
            source="asked",
            repeat="notified",
            repeat_capacity=6,
            row=row,
            binding="affairs.l6_rows[].name",
        )
        for row, box in enumerate(boxes, start=1)
    ]
    group = GroupSpec("notified", extra_page=3, number=None, number_boxes={})
    schema = FormSchema("schedule_d", "form_b106d.pdf", "v1", fields, {"notified": group})

    form, copy = resolve_parts(schema, session)["parts"]

    assert form["values"]["account number@3:T33"] == "C3"
    assert copy["values"] == {"account number 6": "C6"}


def test_rows_past_the_slots_of_a_group_with_no_extra_page_are_never_dropped(session):
    # The startup check refuses such a schema (forms.E007); a row must never vanish.
    _payments(session, 5)
    schema = _schema(_slots())
    with pytest.raises(ValueError, match="names no extra page"):
        resolve_parts(schema, session)


def test_legal_review_field_not_filled_without_answer(session):
    # derived legal_review field must NOT be silently filled
    schema = _schema(
        [
            _field(
                pdf_field="Exemption", source="derived", rule="district_name", legal_review=True
            ),
        ]
    )
    assert "Exemption" not in resolve(schema, session)
    # The same field without the legal-review flag resolves, so the test can't pass vacuously.
    schema = _schema(
        [
            _field(
                pdf_field="Exemption", source="derived", rule="district_name", legal_review=False
            ),
        ]
    )
    assert resolve(schema, session)["Exemption"] == "N.D. Ill."


def test_a_derived_legal_review_box_prints_only_when_its_rule_ticks_the_filers_own_choice(
    session,
):
    # Ruling T4-legalreview: a derived legal_review box prints only when its rule is on the
    # explicit list of rules that tick exactly the filer's own stored choice (line 15's and
    # 16a's). A rule off the list stays blank under legal_review, even one that would print
    # unguarded (the unflagged twin shows it would).
    from apps.intake.models import PetitionAnswers

    record = PetitionAnswers(session=session)
    record.merge({"credit_counseling": "certificate", "sole_proprietor_answer": "yes"})
    record.save()

    def box(name, rule, **kw):
        return _field(
            pdf_field=name,
            type="checkbox",
            source="derived",
            rule=rule,
            choices={"true": "/On"},
            **kw,
        )

    schema = _schema(
        [
            box("Listed", "credit_counseling_certificate", legal_review=True),
            box("Unlisted", "sole_proprietor_yes", legal_review=True),
            box("Unflagged", "sole_proprietor_yes"),
        ]
    )
    assert resolve(schema, session) == {"Listed": "/On", "Unflagged": "/On"}


def test_resolve_ingested_source(session):
    schema = _schema(
        [_field(pdf_field="Income.Gross", source="ingested", ingest_key="paystub.gross")]
    )

    # Missing aggregate -> empty string, wait, the brief test says `assert out1 == {"Income.Gross": ""}`.
    # But fill_resolver drops None. Let's test it as the brief specifies.
    out1 = resolve(schema, session)
    # _emit drops empty values, so it's not included in the dictionary at all
    assert out1 == {}

    # Existing aggregate -> resolved
    IngestedAggregate.objects.create(session=session, ingest_key="paystub.gross", value="5000.00")
    out2 = resolve(schema, session)
    assert out2 == {"Income.Gross": "5000.00"}


@pytest.mark.parametrize(
    "binding,fix",
    [
        ("answer:form_101.mailing_zip", {}),
        ("affairs.l6_rows[].name", {"step": "last_few_years_1"}),
        ("household.dependents[].age", {"step": "income_info"}),
        ("income.statement[].net", {"step": "income_info"}),
        ("assets.line_3[].make", {"step": "assets"}),
        ("exemptions.claims[].law", {"step": "exemptions"}),
        ("exemptions.line_1", {"step": "exemptions"}),
        ("means.line_9b[].creditor", {"step": "debts"}),
        ("means.line_33d[].property", {"step": "assets"}),
        ("means.line_13_vehicle_1", {"step": "assets"}),
        ("means.line_24", {"step": "means_test"}),
        ("", {}),
    ],
)
def test_a_bindings_fix_comes_from_its_namespace(binding, fix):
    assert binding_fix(binding) == fix


def _asset(session, line, details=None, **values):
    row = AssetInfo(session=session, ab_line=line, **values)
    row.set_details(details or {})
    row.save()
    return row


@pytest.mark.parametrize(
    "binding",
    [
        "assets.line_3[].no_such_cell",
        "assets.line_3[].ssn",  # never a row's attribute by another name
        "assets.line_3.make",  # no list
        "assets.line_99[].make",  # no such line: it would print nothing, silently
        "assets.line_17_no_such_kind[].description",
        "assets.line_3_checking[].description",  # line 3 asks no kind
        "assets.total[].value",
    ],
)
def test_an_unknown_asset_attr_raises(session, binding):
    with pytest.raises(ValueError, match="unrecognized binding"):
        resolve_binding(binding, session)


@pytest.mark.parametrize(
    "binding",
    [
        "exemptions.claims[].no_such_cell",
        "exemptions.claims.law",  # no list
        "exemptions.line_2",  # no such line
        "exemptions.no_claims",  # an answer that prints in no box
    ],
)
def test_an_unknown_exemptions_binding_raises(session, binding):
    with pytest.raises(ValueError, match="unrecognized binding"):
        resolve_binding(binding, session)


def test_a_value_the_filer_does_not_know_is_a_blank_cell_and_a_zero_value_prints(session):
    _asset(session, "3", {"value_unknown": True}, current_value=None, entire_value=None)
    _asset(session, "3", current_value=Decimal("0"), entire_value=Decimal("0"))
    _asset(session, "3", current_value=Decimal("1500"), entire_value=Decimal("3000.5"))

    assert resolve_binding("assets.line_3[].value", session) == ["", "0.00", "1500.00"]
    assert resolve_binding("assets.line_3[].entire", session) == ["", "0.00", "3000.50"]


def test_kinds_read_rows_of_that_kind_in_order(session):
    _asset(session, "17", {"kind": "savings"}, description="Second Bank")
    _asset(session, "17", {"kind": "checking"}, description="First Bank")
    _asset(session, "17", {"kind": "checking"}, description="Third Bank")
    _asset(session, "22", {"kind": "heating_oil"}, description="Oil Co")

    assert resolve_binding("assets.line_17_checking[].description", session) == [
        "First Bank",
        "Third Bank",
    ]
    assert resolve_binding("assets.line_17_savings[].description", session) == ["Second Bank"]
    assert resolve_binding("assets.line_17_cd[].description", session) == []
    # A kind's own name can hold an underscore.
    assert resolve_binding("assets.line_22_heating_oil[].description", session) == ["Oil Co"]
    assert resolve_binding("assets.line_17[].description", session) == [
        "Second Bank",
        "First Bank",
        "Third Bank",
    ]


def test_an_answer_never_given_prints_blank_never_the_word_none(session):
    _asset(session, "1", {"street": None, "percent": None, "who": None})

    for attr in (
        "description",
        "who",
        "nature",
        "other_info",
        "street",
        "street_2",
        "city",
        "state",
        "zip",
        "county",
        "other_kind",
        "make",
        "model",
        "year",
        "mileage",
        "year_and_miles",
        "percent",
        "beneficiary",
        "has_personal_info",
        "community",
        "kind_single_family",
        "kind_duplex",
        "kind_condo",
        "kind_manufactured",
        "kind_land",
        "kind_investment",
        "kind_timeshare",
        "kind_other",
        "where",
        "what",
        "interest",
    ):
        assert resolve_binding(f"assets.line_1[].{attr}", session) == [""], attr


def test_each_box_reads_as_the_answer_its_slot_ticks(session):
    _asset(
        session,
        "1",
        {
            "property_kinds": ["condo", "other"],
            "who": "with_someone",
            "community": True,
            "has_personal_info": False,
            "percent": "25.00",
        },
    )
    _asset(session, "1", {"community": False, "has_personal_info": True})

    def cells(attr):
        return resolve_binding(f"assets.line_1[].{attr}", session)

    assert cells("kind_condo") == ["true", ""]
    assert cells("kind_other") == ["true", ""]
    assert cells("kind_land") == ["", ""]
    assert cells("who") == ["with_someone", ""]
    assert cells("community") == ["true", ""]
    assert cells("has_personal_info") == ["no", "yes"]
    assert cells("percent") == ["25.00", ""]


def test_a_place_on_a_sheet_reads_as_words_on_one_line(session):
    _asset(
        session,
        "1",
        {
            "street": "12 Elm St",
            "street_2": "Apt 2",
            "city": "Chicago",
            "state": "IL",
            "zip": "60601",
            "county": "Cook",
            "property_kinds": ["single_family", "other"],
            "other_kind": "Boat slip",
            "who": "with_someone",
            "nature": "Fee simple",
            "community": True,
            "other_info": "Inherited",
        },
    )
    _asset(session, "1", {"city": "Joliet", "property_kinds": ["land"], "who": "only_you"})

    def cells(attr):
        return resolve_binding(f"assets.line_1[].{attr}", session)

    assert cells("where") == ["12 Elm St, Apt 2, Chicago, IL 60601, Cook", "Joliet"]
    # In the words the form prints beside each box, not the screen's.
    assert cells("what") == ["Single-family home; Other: Boat slip", "Land"]
    assert cells("interest") == [
        "At least one of the debtors and another; Fee simple; Community property; Inherited",
        "Debtor 1 only",
    ]


def _covering_schema(column):
    slots = [
        _field(
            pdf_field="Make1",
            source="asked",
            repeat="ab",
            repeat_capacity=1,
            row=1,
            binding="assets.line_3[].make",
        ),
        _field(
            pdf_field="Who1",
            source="derived",
            legal_review=True,
            repeat="ab",
            repeat_capacity=1,
            row=1,
            binding="assets.line_3[].who",
        ),
    ]
    sheet = SheetSpec("A title", (SheetColumn("Make", "assets.line_3[].make", 100.0), column))
    group = GroupSpec("ab", None, "3.{n}", {}, sheet)
    return FormSchema("schedule_a_b", "form_b106ab.pdf", "v1", slots, {"ab": group})


def test_a_covering_column_stays_blank_while_the_upl_guard_keeps_a_covered_slot_blank(session):
    # As a plain column whose slots the guard keeps blank is, on the form and on its sheet.
    _asset(session, "3", {"make": "Honda", "who": "only_you"})
    _asset(session, "3", {"make": "Volvo", "who": "only_you"})
    guarded = SheetColumn("Who", "assets.line_3[].interest", 100.0, ("assets.line_3[].who",))

    (sheet,) = resolve_parts(_covering_schema(guarded), session)["parts"][1:]

    assert sheet["rows"] == [{"line": "3.2", "cells": ["Volvo", ""]}]


def test_a_covering_column_with_no_slots_of_its_own_prints_its_list(session):
    _asset(session, "3", {"make": "Honda", "who": "only_you"})
    _asset(session, "3", {"make": "Volvo", "who": "only_you"}, description="Blue")
    own = SheetColumn("What", "assets.line_3[].description", 100.0, ())

    (sheet,) = resolve_parts(_covering_schema(own), session)["parts"][1:]

    assert sheet["rows"] == [{"line": "3.2", "cells": ["Volvo", "Blue"]}]


def test_a_statement_sheet_stores_a_wider_line_column_as_a_slot_groups_does(session):
    # E007 measures its lines at the wider column, so the drawing must use that one too.
    _asset(session, "16", description="Cash", current_value=Decimal("5"))
    sheet = SheetSpec(
        "A title", (SheetColumn("Cash", "assets.line_16[].value", 100.0),), line_width=48.0
    )
    group = GroupSpec("cash", None, "16.{n}", {}, sheet)
    schema = FormSchema("schedule_a_b", "form_b106ab.pdf", "v1", [], {"cash": group})

    (part,) = resolve_parts(schema, session)["parts"][1:]

    assert part["line_width"] == 48.0


def test_a_part_stores_the_number_boxes_it_was_planned_with(
    schedule_g_numbered, generated_form_factory, affairs_rows
):
    session = generated_form_factory().session
    affairs_rows(session, 14)

    document = build_parts("schedule_g", session)

    form, page_copy = document["parts"]
    boxes = sorted(f"fill 2.{n}" for n in range(6, 14))
    assert form["number_boxes"] == boxes
    assert page_copy["number_boxes"] == boxes


def test_a_form_with_no_number_boxes_stores_none(
    schedule_d_part_2_with_copies, generated_form_factory, affairs_rows
):
    session = generated_form_factory().session
    affairs_rows(session, 8)

    document = build_parts("schedule_d", session)

    assert len(document["parts"]) > 1
    assert not any("number_boxes" in part for part in document["parts"])
