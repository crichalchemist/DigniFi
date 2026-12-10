"""
Oracle tier 2: each binding targets the box the verified audit says it should (spec §6).

A case is keyed on its box and its binding key, `<source>:<producer>` (step 2
spec §7.2), so a binding re-ruled in place or moved onto a listed box is a new
case and never keeps an old verdict. Bindings join their audit rows through the
conversion report's old→new name map, on (box, key). A binding is asserted only
where the audit was checked against the page image: a verification.json row, or
an index basis of adjudicated or sampled_ok on the row's own box. With no row
for its box and key, a binding that a checked row with its key places on this
box was moved here, and passes; a constant never was. Everything else is
unverified and not asserted.

Step 2's own placements, which the audit never judged, are rows in
step2_verification.json (step 2 spec §7.4): verification.json's row shape plus
`producer`, spelled as the whole binding key (`derived:phone`, `constant:yes`).
Each counts as checked, joins on (box, key) before the audit does, and must
match a binding.
"""

import json
import re
import sys
from functools import cache

import pytest
from django.conf import settings

from apps.forms.field_index import load_index
from apps.forms.registry import get_all_form_types
from apps.forms.schema import FieldSpec, load_schema
from apps.forms.tests.oracle import case_param

TIER = "2"
CHECKED_BASES = {"adjudicated", "sampled_ok"}
LEAVE_BLANK = "leave blank"
ASSERTED_CASES = 2332  # 475 + 103B lines 1-3 (3f Task 2): six re-keyed, eleven new pairs; + 101 line 8 and 103B lines 4, 5, 7 and 9 (3f Task 4): eight new pairs; + 206 (3b Task 6): A/B's 20 bindings become 226, line by line on the places, vehicles, items and cash, all asserted through their addendum rows; + 137 (3b Task 7): 226 become 363, the lists, labelled lines and shared boxes, the four old re-keyed + 6 (3c4 Task 2); + 207 (3c5 Task 4): G's 78 (13 slots x 6 cells) and H's 129 (11 slots x 11 cells, and line 2's 8), 837 + 207 = 1044; + 159 (3c5 Task 5): D's Part 1 112 (slots 1-3 of 22 cells, slots 4 and 5 of 23, the two who-owes bindings) and Part 2's 48 (6 slots x 8), less the one case lost with undefined_24's derived:total_secured_claims binding (a moved-here case: the audit's row on undefined_27 names undefined_24), 1044 + 160 - 1 = 1203; + 165 (3c5 Task 6): E/F Part 2 102 (6 slots x 17; the divorce and pension ticks stay unbound) and Part 3 63 (7 x 9), 1203 + 165 = 1368. + 32 (3c6 Task 4): the List of Creditors' 30 entry slots, its name and its chapter, 1368 + 32 = 1400. + 110 (3d2 Task 2): E/F Part 1's 22 cells x 5 rows, 1400 + 110 = 1510. + 11 (3d2 Task 3: E/F check1 and 6a-6e; 106Sum 3a, 9a-9c and 9g), 1510 + 11 = 1521. + 95 (3g2 Task 2: Schedule C's 90 claim boxes, lines 1, 3 and 3-1, its name and district, all asserted through the addendum rows build_schedule_c.py writes) - 1 (the old asked:answer:schedule_c.statute_2.2), 1521 + 95 - 1 = 1615. The 3c5 cases join addendum rows that build_claims_schedules.py writes from the same tables as the bindings, so they count coverage, not placement (so do the 95 Schedule C cases, which build_schedule_c.py writes from its own table, with test_schedule_c_schema.py's label test holding each slot to the index): tier 1's test_every_claims_slot_binds_the_row_and_column_its_box_is_on holds each claims slot to the index. + 127 - 2 (3h3 Task 5): Form 122A-2's 127 means. fields, the 72 keyed lines, line 38's three copies, line 43's eight form rows and the 44 slot cells of lines 3, 9b, 13b, 13e, 33d and 34, all asserted through the addendum rows build_form_122a2.py writes from the same tables as the bindings (test_form_122a2_schema.py and test_form_122a2_rows.py hold each box to the index and the page), less lines 19 and 21's two Schedule J bindings (undefined_51 and undefined_53), gone with the asked lines: 1615 - 2 + 127 = 1740. The line 43 sheet's two statement columns are not cases: tier 2 counts fields (R16). - 68 (4b Task 4: every 06/24 form_101 case: the 11 addendum rows and the audit's checked rows, whose names the 11/26 index lacks) + 160 (4b Task 4): every Form 101 (11/26) binding, all asserted through the rows build_form_101.py writes from the same table as the bindings; test_form_101_schema.py holds each box to the index: 1740 - 68 + 160 = 1832. Form 101's four sheet groups' columns are not cases. + 13 (4b Task 10): Form 121's three (Debtor1a.ITINNum, Debtor1b.SSNum, Check Box3) and 103B line 20's ten (check_20 and the nine slot boxes of prior_cases_103b), each asserted through a hand addendum row, 1832 + 13 = 1845; prior_cases_103b's sheet columns are not cases either. + 7 (4b2 Task 3): Form 101A's seven bindings (the caption's name and court and the five landlord boxes), each asserted through a row build_form_101a.py writes, 1845 + 7 = 1852. - 6 + 18 (4c Task 3): Schedule I line 1's six old cases go with their bindings (Occupation Debtor 1, Employers Street1, City, State and Zip debtor 1 on the dead DebtorInfo rules, and Employers Name Debtor 1 on ingested:paystub.employer_name, each asserted through the audit's verification.json row), and line 1's 18 asked:schedule_i. bindings (each column's status, occupation, employer name, street, street 2, city, state, ZIP and tenure, T28 and T29) are each asserted through a hand addendum row; no addendum row was orphaned, 1852 - 6 + 18 = 1864. + 8 (4c Task 4): Schedule I's Assistance 8f@2:T49 (asked:schedule_i.line_11_text), Amount 11 (derived:schedule_i_line_11_amount), Check increase and Increase/Decrease 13, Schedule J's check24 and Other 24, and 103B's Check 8 (asked:schedule_i.line_11_answer) and Yes How much (derived:fee_waiver_line_8_amount), each asserted through a hand addendum row; Amount 12 and 106Sum 4 move from derived:schedule_i_income_total to derived:schedule_i_line_12 with their two addendum rows re-keyed, so neither case is lost or added, and J 23a keeps derived:schedule_j_total_income, now an alias of the line 12 rule, 1864 + 8 = 1872. + 5 (4c2 Task 3): Schedule J's 6a, 6b, 6c, 15a and 15b (`derived:schedule_j_*`), each asserted through a hand addendum row; the 6d, Other 6d, 15d and Other 15d rows keep their producers, so 1872 + 5 = 1877. + 2 (4d Task 3): 106Sum check7 and Form 107 check6 each become two tagged bindings (derived:debt_nature_consumer, derived:debt_nature_not_consumer) in place of asked:answer:form_101.primarily_consumer_debts, each pair through two hand addendum rows: (−1 + 2) × 2, 1877 + 2 = 1879. + 9 (4d Task 4): Form 122A-1Supp's line 1 pair (CheckBox2@1:T7, @1:T6), CheckBox3-CheckBox6, CheckBox7 (derived:supp_duty_category), Date1 and Date2, each asserted through one of the nine rows build_form_122a1_supp.py writes; its two header bindings stay counted by their verification.json rows, 1879 + 9 = 1888. +47 (4e): Form 108's header 2, Part 1 4 × 6 = 24, Part 2 7 × 3 = 21, each asserted through one of the 47 rows build_form_108.py writes, 1888 + 47 = 1935. - 74 + 218 (4f-ii Task 2): lines 1-12's 74 asked:answer:form_107 cases go with their bindings; 218 new bindings, each asserted through a row build_form_107.py writes (L1 1, L2 15, L3 2, L4 12, L5 22, L6 56, L7 25, L8 25, L9 21, L10 27, L11 11, L12 1); the check6 pair (2), lines 13-28 (96) and the header and page 12 (5) unchanged; line 12's statement column is not a case, 1935 - 74 + 218 = 2079. - 96 (4g-ii Task 2): lines 13-28's carried answer:form_107 cases go with their bindings; page 12's four rows move into PAGE_12_KEPT unchanged, 2079 - 96 = 1983. + 107 (4g-ii Task 3): lines 13-19's 107 bindings, each asserted through a row build_form_107.py writes (test_every_form_107_line_13_to_28_binding_is_asserted), 1983 + 107 = 2090. + 87 (4g-ii Task 4): lines 20-24's 87 bindings, each asserted through a row build_form_107.py writes (test_every_form_107_line_13_to_28_binding_is_asserted), 2090 + 87 = 2177. + 75 (4g-ii Task 5): lines 25-28's 75 bindings, line 26's derived No (derived:affairs_line_26_no) among them, each asserted through a row build_form_107.py writes (test_every_form_107_line_13_to_28_binding_is_asserted), 2177 + 75 = 2252. + 14 (4h Task 10): Form 103A's 14 bindings (the caption's name and court, Chapter 7, untagged, in both captions, payment 1's two tagged "when" boxes, the four amounts, the four dates and the total), each asserted through a row build_form_103a.py writes, 2252 + 14 = 2266. + 24 - 3 (4h Task 11): Form 103B lines 17-19's three asked:answer:form_103b cases go with their bindings; check_17, check_18 and check_19 come back as derived:fee_waiver_* cases with their three rows re-keyed, and the 21 boxes under the three Yeses (14 ticks, four Someone else names, three amounts) are each asserted through a hand addendum row, 2266 - 3 + 24 = 2287. + 1 (4i-i Task 3): Form 101 line 17's estimate radio (asked:exemptions.funds_available), asserted through a row build_form_101.py writes, 2287 + 1 = 2288. - 95 + 140 (4i-c Task 3): Schedule C's 95 04/25 cases go with its template; the 12/26 template's 140 bindings (13 slots x 10 cells, both names, the court's two boxes, lines 1, 3 and 3-1 and line 2.1's total; the radio one case), each asserted through a row build_schedule_c.py writes, 2288 - 95 + 140 = 2333. - 1 (4j Task 5): Form 121's Check Box1 (derived:no_ssn_check, a moved-here case) goes with its binding, 2333 - 1 = 2332.
# Form 107 lines 13-28 (P17): a placement with no addendum row, or a misspelt producer, would drop
# out of CASES and lower the count unseen, so these lines' share of ASSERTED_CASES is counted from
# the schema. Every line 13 to 28 is placed (4g-ii Tasks 3-5):
PART_2_LINES = frozenset(range(13, 29))
# Every case but lines 13-28's.
CASES_OUTSIDE_PART_2 = 2063
_PART_2_KEY = re.compile(r":affairs(?:\.l(1[3-9]|2[0-8])_|_line_(26)_no$)")


def _audit_dir():
    return settings.FORM_INDEX_DIRECTORY / "audit"


@cache
def _verification():
    rows = json.loads((_audit_dir() / "verification.json").read_text())
    return {(r["schema"], r["pdf_field"]): r for r in rows}


@cache
def _audit(form_type):
    """Box → every audit row on it, so a box keeps a row under each key it was judged with."""
    rows = {}
    for r in json.loads((_audit_dir() / f"{form_type}.audit.json").read_text()):
        rows.setdefault(r["pdf_field"], []).append(r)
    return rows


@cache
def _addendum():
    """(schema, box, binding key) → step 2's own placement of that binding (step 2 spec §7.4)."""
    rows = json.loads((_audit_dir() / "step2_verification.json").read_text())
    return {(r["schema"], r["pdf_field"], r["producer"]): r for r in rows}


@cache
def _renamed(form_type):
    report = json.loads((_audit_dir() / "conversion_report.json").read_text())
    return report["forms"][form_type]["renamed"]


def _binding_key(binding):
    """`<source>:<producer>`, the producer empty for signature and presume (step 2 spec §7.2)."""
    if binding.source in ("signature", "presume"):
        return f"{binding.source}:"
    producer = binding.rule or binding.binding or binding.value or binding.ingest_key or ""
    return f"{binding.source}:{producer}"


def _audit_key(row):
    """An audit row's producer spelled as a binding key (step 2 spec §7.2)."""
    producer = re.sub(r"^(rule:|rule |binding:|ingest_key:)", "", row["producer"])
    producer = re.sub(r" \(.*\)$", "", producer)
    return f"{row['source']}:{'' if producer == row['source'] else producer}"


def _checked(form_type, old, row):
    """(target, verdicts) of audit row `row` on box `old`, or None if nobody checked it."""
    verified = _verification().get((form_type, old))
    if verified:
        target, verdicts = verified["correct_target"], verified["final_verdicts"]
    else:
        box = _renamed(form_type).get(old, old)
        widgets = load_index(load_schema(form_type).template_filename).get(box, ())
        if not {w.basis for w in widgets} & CHECKED_BASES:
            return None
        target, verdicts = row["correct_target"], row["verdicts"]
    # "Executed on (needs filler change: ...)" → "Executed on"
    return re.sub(r"\s*\(.*\)$", "", target or ""), verdicts


def _wanted(pdf_field, target, verdicts):
    """The box a checked row wants the binding on pdf_field in, or None for "not this box"."""
    if not target:
        # Right box when the row found no box fault; a wrong box with no recorded target.
        return None if "wrong_box" in verdicts else pdf_field
    return target


def _expected_target(form_type, binding):
    """The full name the audit wants, LEAVE_BLANK, None for "not this box", or "" if unasserted."""
    pdf_field, key = binding.pdf_field, _binding_key(binding)
    added = _addendum().get((form_type, pdf_field, key))
    if added is not None:
        # Step 2's own placement, checked against the box's index label.
        return _wanted(pdf_field, added["correct_target"], added["final_verdicts"])
    old = {new: old for old, new in _renamed(form_type).items()}.get(pdf_field, pdf_field)
    row = next((r for r in _audit(form_type).get(old, []) if _audit_key(r) == key), None)
    if row is not None:
        checked = _checked(form_type, old, row)
        if checked is None:
            return ""
        return _wanted(pdf_field, *checked)
    # Moved here. A constant is excluded: a /Yes the audit placed for one question
    # proves nothing about another.
    if binding.source != "constant":
        for other, other_rows in _audit(form_type).items():
            for other_row in other_rows:
                if _audit_key(other_row) != key:
                    continue
                checked = _checked(form_type, other, other_row)
                if checked and checked[0] == pdf_field:
                    return pdf_field
    return ""


def _cases():
    for form_type in get_all_form_types():
        for f in load_schema(form_type).fields:
            target = _expected_target(form_type, f)
            if target != "":
                yield case_param(form_type, f.pdf_field, TIER, _binding_key(f), target)


CASES = list(_cases())


@pytest.mark.parametrize("form_type,pdf_field,case,target", CASES)
def test_binding_targets_the_box_the_audit_verified(form_type, pdf_field, case, target):
    assert target != LEAVE_BLANK, "wrong_box: the audit says this box stays blank"
    assert target is not None, "wrong_box: the audit says this is the wrong box"
    assert pdf_field == target, f"wrong_box: the audit says it belongs in {target!r}"


def test_tier2_coverage_changes_only_on_purpose():
    # A review tripwire, not a correctness test (step 2 spec §7.4): a commit that
    # changes how many cases tier 2 asserts updates ASSERTED_CASES and says why.
    assert len(CASES) == ASSERTED_CASES, "tier 2 coverage changed: update ASSERTED_CASES on purpose"


def _part_2_fields():
    """(line, field) for each Form 107 binding of lines 13-28, line 26's derived No included."""
    for f in load_schema("form_107").fields:
        match = _PART_2_KEY.search(_binding_key(f))
        if match:
            yield int(match[1] or match[2]), f


def test_every_form_107_line_13_to_28_binding_is_asserted():
    # Each line 13-28 box was placed from a crop the builder read (R-24); a binding whose addendum
    # row is missing or misspelt would be asserted by nothing.
    fields = list(_part_2_fields())
    assert {line for line, _ in fields} == PART_2_LINES
    unasserted = [
        (f.pdf_field, f.tag, _binding_key(f))
        for _, f in fields
        if _expected_target("form_107", f) == ""
    ]
    assert unasserted == []


def test_part_2_coverage_is_counted_from_the_schema():
    assert ASSERTED_CASES == CASES_OUTSIDE_PART_2 + len(list(_part_2_fields()))


# The 4i-i bindings (box, binding key).
# 4i-i Task 5: 106Dec check1 and its name box and Form 107 check30 and its name box move from
# asked:answer:form_101.* to asked:petition.*, their four rows re-keyed, so no case is lost or
# added.
FOUR_I_I_BINDINGS = [
    (
        "form_101",
        "administrative expenses are paid that funds will be available to distribute to "
        "unsecured creditors",
        "asked:exemptions.funds_available",
    ),
    ("form_106dec", "check1", "asked:petition.paid_preparer"),
    ("form_106dec", "Name of person payed to help file", "asked:petition.preparer_name"),
    ("form_107", "check30", "asked:petition.paid_preparer"),
    ("form_107", "Name of person agreed to pay", "asked:petition.preparer_name"),
]


@pytest.mark.parametrize("form_type,box,key", FOUR_I_I_BINDINGS)
def test_each_4i_i_binding_is_asserted(form_type, box, key):
    fields = [
        f for f in load_schema(form_type).fields if f.pdf_field == box and _binding_key(f) == key
    ]
    assert len(fields) == 1
    assert _expected_target(form_type, fields[0]) == fields[0].pdf_field


def test_every_schedule_c_binding_is_asserted_through_its_own_row():
    # A Schedule C (12/26) binding whose addendum row went missing would drop out of CASES unseen
    # or, on a box name 04/25 also used (description, undefined_2, ...), could join an old audit
    # row; so each must join a row build_schedule_c.py writes (4i-c R-6).
    fields = load_schema("schedule_c").fields
    assert len(fields) == 140
    assert [f.pdf_field for f in fields if _expected_target("schedule_c", f) == ""] == []
    assert [
        (f.pdf_field, _binding_key(f))
        for f in fields
        if ("schedule_c", f.pdf_field, _binding_key(f)) not in _addendum()
    ] == []


def _tags_without_one_row(rows):
    """Each tagged Form 107 line 13-28 binding that hasn't exactly one addendum row of its box and
    key whose evidence names its own widget ("index p<page> <tag> '"), as (box, tag, key)."""
    missing = []
    for _, f in _part_2_fields():
        if f.tag is None:
            continue
        key, own = _binding_key(f), f"index p{f.page} {f.tag} '"
        found = [
            r
            for r in rows
            if (r["schema"], r["pdf_field"], r["producer"]) == ("form_107", f.pdf_field, key)
            and own in r["evidence"]
        ]
        if len(found) != 1:
            missing.append((f.pdf_field, f.tag, key))
    return missing


def test_every_tagged_part_2_twin_has_its_own_addendum_row():
    # Tier 2 reads the addendum by (form, box, key), so twins of one name and key, such as line
    # 20's two "ZIP Code 20a" rows or line 27's two "Date to 27b" rows, are one entry there: a
    # twin's missing row would leave it asserted by its sibling's (Ruling T4-TIER2).
    rows = json.loads((_audit_dir() / "step2_verification.json").read_text())
    assert _tags_without_one_row(rows) == []
    # The guard sees either pair's twin row go: drop it from a copy.
    for box, page, tag, key in (
        ("ZIP Code 20a", 9, "T40", "asked:affairs.l20_rows[].zip"),
        ("Date to 27b", 12, "T13", "asked:affairs.l27_rows[].to"),
    ):
        kept = [
            r
            for r in rows
            if not (
                (r["pdf_field"], r["producer"]) == (box, key)
                and f"index p{page} {tag} '" in r["evidence"]
            )
        ]
        assert len(kept) == len(rows) - 1, box
        assert _tags_without_one_row(kept) == [(box, tag, key)]


def _field(**kw):
    # Built from literals that match the audit row, not read from the schema, so
    # these tests outlive 2b moving or deleting the bindings they describe. Every
    # producer starts empty: _binding_key takes the first one that isn't.
    base = {
        "pdf_field": "F",
        "type": "text",
        "source": "derived",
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


def test_a_binding_re_ruled_in_place_does_not_inherit_the_old_verdict():
    # The audit judged rent on Schedule J box 10 (Personal care); a rule no audit or addendum
    # row places there is unjudged.
    re_ruled = _field(pdf_field="10", rule="schedule_j_unplaced_rule")
    assert _expected_target("schedule_j", re_ruled) == ""


def test_a_binding_moved_to_the_box_the_audit_named_is_asserted_and_passes():
    # The audit's checked row says rent belongs on line 4, which has no audit row of its own.
    moved = _field(pdf_field="4", rule="schedule_j_rent_or_mortgage")
    assert _expected_target("schedule_j", moved) == "4"


def test_a_binding_moved_to_a_box_the_audit_did_not_name_stays_unasserted():
    # That checked row names line 4, not line 7, which has no audit row of its own either.
    moved = _field(pdf_field="7", rule="schedule_j_rent_or_mortgage")
    assert _expected_target("schedule_j", moved) == ""


def test_a_constant_the_audit_placed_elsewhere_proves_nothing_here():
    # The audit moved Form 101's /Yes from Check Box16 to Check Box18 for one question only.
    constant = _field(pdf_field="Check Box18", type="checkbox", source="constant", value="/Yes")
    assert _expected_target("form_101", constant) == ""


@pytest.mark.parametrize(
    "source,producer,producer_field",
    [
        ("derived", "rule district_name", {"rule": "district_name"}),  # Form 107
        (
            "derived",
            "rule:full_name (conditional_on has_joint_filer)",
            {"rule": "full_name"},
        ),  # Schedules G-J
        (
            "asked",
            "binding:answer:schedule_c.statute_2.2",
            {"binding": "answer:schedule_c.statute_2.2"},
        ),  # Schedule C before 3g2
        (
            "ingested",
            "ingest_key:paystub.employer_name",
            {"ingest_key": "paystub.employer_name"},
        ),  # Schedule I before 4c
        ("signature", "signature", {}),  # Form 101: a signature line has no producer
        ("presume", "presume", {}),  # Form 106Dec
    ],
)
def test_an_audit_row_spelled_loosely_joins_the_binding_it_names(source, producer, producer_field):
    row = {"source": source, "producer": producer}
    assert _audit_key(row) == _binding_key(_field(source=source, **producer_field))


def test_an_unchecked_audit_row_on_the_box_is_never_overruled_by_a_moved_here_row(monkeypatch):
    # Nobody checked box X's own row against the page image, so X stays unasserted,
    # although a checked row on Y names X as the right box for the same producer.
    # X and Y have no widgets in the index, so only verification.json can check them.
    def row(box, verdicts, target):
        return {
            "pdf_field": box,
            "source": "derived",
            "producer": "rule:r",
            "verdicts": verdicts,
            "correct_target": target,
        }

    audit = {"X": [row("X", ["correct"], "X")], "Y": [row("Y", ["wrong_box"], "X")]}
    verified = {("schedule_j", "Y"): {"correct_target": "X", "final_verdicts": ["wrong_box"]}}
    monkeypatch.setattr(sys.modules[__name__], "_audit", lambda form_type: audit)
    monkeypatch.setattr(sys.modules[__name__], "_verification", lambda: verified)
    assert _expected_target("schedule_j", _field(pdf_field="X", rule="r")) == ""


def test_a_step2_placement_is_asserted_beside_the_audit_row_under_the_old_key(monkeypatch):
    # 2b puts the Schedule I income total on 106Sum line 4. The audit's checked row
    # there judged the old total_debts binding, which belongs on 3c.
    added = {
        "schema": "form_106sum",
        "pdf_field": "4",
        "producer": "derived:schedule_i_income_total",
        "original_verdicts": [],
        "final_verdicts": ["correct"],
        "status": "confirmed",
        "correct_target": "4",
        "evidence": "",
    }
    monkeypatch.setattr(
        sys.modules[__name__],
        "_addendum",
        lambda: {(added["schema"], added["pdf_field"], added["producer"]): added},
    )
    new = _field(pdf_field="4", rule="schedule_i_income_total")
    old = _field(pdf_field="4", rule="total_debts")
    assert _expected_target("form_106sum", new) == "4"
    assert _expected_target("form_106sum", old) == "3c"


def test_every_step2_placement_matches_a_binding():
    # A row lands with its binding (step 2 spec §7.4). A row no binding matches asserts
    # nothing: its binding was moved, re-ruled or never written.
    bound = {
        (form_type, f.pdf_field, _binding_key(f))
        for form_type in get_all_form_types()
        for f in load_schema(form_type).fields
    }
    orphans = sorted(set(_addendum()) - bound)
    assert orphans == [], f"step2_verification.json rows no binding matches: {orphans}"
