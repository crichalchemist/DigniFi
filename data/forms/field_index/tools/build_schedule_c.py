"""
Writes Schedule C's schema whole, and the step 2 addendum rows for Schedule C (3g2 R9). Run it
from anywhere:

    python data/forms/field_index/tools/build_schedule_c.py

Never hand-edit `schedule_c.json` or Schedule C's addendum rows: change this tool and run it
again. `test_schedule_c_is_what_the_generator_writes` fails on any difference. It owns every
Schedule C row of `step2_verification.json`, the header rules' included.

It binds the court's 12/26 edition, `form-106c-final.pdf` (4i-c), through the index that
`build_form_106c_index.py` writes, `form-106c-final.index.json`: 13 claim rows of ten boxes each,
the law on four lines, and line 2.1's total of the dollar claims.

Like `build_claims_schedules.py`, it reads only the repo (the field index and the template) and
copies `field()`, `Index`, `export_state` and `dumps()` rather than importing them: the tools
folder isn't a package. `field()` takes a `legal_review` keyword (True on every `exemptions.`
field, which prints a legal answer the filer gave).
"""

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
INDEX_DIR = ROOT / "data" / "forms" / "field_index"
SCHEMAS_DIR = ROOT / "data" / "forms" / "schemas"
PDFS = ROOT / "data" / "forms" / "pdfs"
ADDENDUM = INDEX_DIR / "audit" / "step2_verification.json"

FORM_TYPE = "schedule_c"
TEMPLATE = "form-106c-final.pdf"
GROUP = "c_part_2"

# Row → column → full name. Rows 1-2 sit on page 1, rows 3-13 on page 2 (page 2's rows 1-11),
# read from the template by geometry (the 4i-c plan's Reference, D§3.2): each row's four law
# lines run top to bottom, whatever their names.
COLUMNS = (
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
_ROWS = [
    ("description", "Schedule AB", "undefined", "undefined_3", _FMV, "undefined_2",
     "1", "2", "3", _LIMIT),
    ("description_2", "Schedule AB_2", "undefined_4", "undefined_6", f"{_FMV}_2", "undefined_5",
     "1_2", "2_2", "3_2", f"{_LIMIT}_2"),
    ("description_3", "Line from", "undefined_9", "undefined_11", f"{_FMV}_3", "undefined_10",
     "1_3", "2_3", "3_3", f"{_LIMIT} 1"),
    ("description_4", "Schedule AB_3", "undefined_12", "undefined_13", f"{_FMV}_4",
     "undefined_14", f"{_LIMIT} 2", "undefined_15", f"{_LIMIT} 3", f"{_LIMIT}_3"),
    ("description_5", "Schedule AB_4", "undefined_16", "undefined_18", f"{_FMV}_5",
     "undefined_17", "1_4", "2_4", "3_4", f"{_LIMIT}_4"),
    ("description_6", "Line from_2", "undefined_19", "undefined_21", f"{_FMV}_6", "undefined_20",
     "1_5", "2_5", "3_5", f"{_LIMIT} 1_2"),
    ("description_7", "Schedule AB_5", "undefined_22", "undefined_23", f"{_FMV}_7",
     "undefined_24", f"{_LIMIT} 2_2", "undefined_25", f"{_LIMIT} 3_2", f"{_LIMIT}_5"),
    ("description_8", "Schedule AB_6", "undefined_26", "undefined_28", f"{_FMV}_8",
     "undefined_27", "1_6", "2_6", "3_6", f"{_LIMIT}_6"),
    ("description_9", "Line from_3", "undefined_29", "undefined_31", f"{_FMV}_9", "undefined_30",
     "1_7", "2_7", "3_7", f"{_LIMIT} 1_3"),
    ("description_10", "Schedule AB_7", "undefined_32", "undefined_34", f"{_FMV}_10",
     "undefined_33", f"{_LIMIT} 2_3", "1_8", "2_8", f"{_LIMIT}_7"),
    ("description_11", "Schedule AB_8", "undefined_35", "undefined_37", f"{_FMV}_11",
     "undefined_36", "1_9", "2_9", "3_8", f"{_LIMIT}_8"),
    ("description_12", "Line from_4", "undefined_38", "undefined_40", f"{_FMV}_12",
     "undefined_39", "1_10", "2_10", "3_9", f"{_LIMIT} 1_4"),
    ("description_13", "Schedule AB_9", "undefined_41", "undefined_42", f"{_FMV}_13",
     "undefined_43", f"{_LIMIT} 2_4", "undefined_44", f"{_LIMIT} 3_3", f"{_LIMIT}_9"),
]
# fmt: on
SLOTS = {n: dict(zip(COLUMNS, names, strict=True)) for n, names in enumerate(_ROWS, start=1)}
TICKS = ("amount_kind_dollars", "amount_kind_fair_market_value")

CELL_WORDS = {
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

# Lines 1, 3 and 3-1 (P8a): each of lines 1 and 3 is two single boxes, ticked by the filer's
# answer; line 3-1 is one radio. The answer → the box's export state.
TICK = {"true": "/On"}
LINE_1 = "Which set of exemptions are you claiming?"
LINE_3 = "Are you claiming a homestead exemption of more than $214,000?"
LINES = [
    (
        "You are claiming state and federal nonbankruptcy exemptions 11 USC  522b3",
        "exemptions.line_1_state_and_federal",
        LINE_1,
        TICK,
    ),
    (
        "You are claiming federal exemptions 11 USC  522b2",
        "exemptions.line_1_federal",
        LINE_1,
        TICK,
    ),
    ("No", "exemptions.line_3_no", LINE_3, TICK),
    (
        "Yes Did you acquire the property covered by the exemption within 1215 days before you "
        "filed this case",
        "exemptions.line_3_yes",
        LINE_3,
        TICK,
    ),
    (
        "undefined_8",
        "exemptions.line_3_1",
        "Did you acquire the property covered by the exemption within 1,215 days before you "
        "filed this case?",
        {"no": "/No_2", "yes": "/Yes"},
    ),
]
# Line 2.1, in the form's own words (R-9).
LINE_2_1 = (
    "Add the dollar value of all entries with a specific amount from Column C, including any "
    "entries for pages you have attached."
)

KIND = {"Text": "text", "CheckBox": "checkbox", "RadioButton": "radio"}


def export_state(on_state):
    """The index's on-state as the PDF's export state: the name escapes decoded."""
    return "/" + re.sub(r"#([0-9A-Fa-f]{2})", lambda m: chr(int(m.group(1), 16)), on_state)


def field(
    pdf_field,
    kind,
    page,
    label,
    *,
    rule=None,
    binding=None,
    choices=None,
    group=None,
    tag=None,
    legal_review=False,
):
    out = {"pdf_field": pdf_field}
    if tag is not None:
        out["tag"] = tag
    out |= {"type": kind, "source": "derived" if rule else "asked"}
    if choices is not None:
        out["choices"] = choices
    out |= {
        "page": page,
        "label": label,
        "required": False,
        "conditional_on": None,
        "value": None,
        "rule": rule,
        "ingest_key": None,
        "binding": binding,
        "repeat": group[0] if group else None,
        "repeat_capacity": group[1] if group else None,
        "row": group[2] if group else None,
        "legal_review": legal_review,
    }
    return out


class Index:
    """One template's field index, by full name."""

    def __init__(self, template):
        self.rows = json.loads((INDEX_DIR / f"{Path(template).stem}.index.json").read_text())
        self.by_name = {}
        for row in self.rows:
            self.by_name.setdefault(row["full_name"], []).append(row)

    def widgets(self, name, tag=None):
        found = self.by_name.get(name)
        if not found:
            raise KeyError(f"no index row named {name!r}")
        if tag is not None:
            found = [w for w in found if w["tag"] == tag]
            if len(found) != 1:
                raise KeyError(f"{name!r} has no one widget tagged {tag!r}")
        return found


def _kind_and_page(name, widgets):
    kinds = {w["type"] for w in widgets}
    assert len(kinds) == 1, (name, kinds)
    pages = {w["page"] for w in widgets}
    assert len(pages) == 1, (name, pages)
    return KIND[kinds.pop()], pages.pop()


def _states(widgets):
    return {export_state(w["on_state"]) for w in widgets}


def slot(index, row, column, name):
    widgets = index.widgets(name)
    kind, page = _kind_and_page(name, widgets)
    choices = None
    if column in TICKS:
        choices = TICK
        assert _states(widgets) == {"/On"}, (name, _states(widgets))
    spec = field(
        name,
        kind,
        page,
        f"Exemption claim: {CELL_WORDS[column]}",
        binding=f"exemptions.claims[].{column}",
        choices=choices,
        group=(GROUP, len(SLOTS), row),
        legal_review=True,
    )
    return spec, widgets


def line_field(index, name, binding, words, choices):
    widgets = index.widgets(name)
    kind, page = _kind_and_page(name, widgets)
    assert set(choices.values()) == _states(widgets), (name, _states(widgets))
    spec = field(name, kind, page, words, binding=binding, choices=choices, legal_review=True)
    return spec, widgets


def rule_field(index, name, kind, page, words, rule):
    widgets = index.widgets(name)
    return field(name, kind, page, words, rule=rule), widgets


def _line_words(widget):
    return f" line {widget['line']}" if widget["line"] else ""


def evidence(spec, widgets):
    """The box's index label and basis, what prints there, and the tests that read it."""
    words = "; ".join(
        f"p{w['page']} {w['tag']}{_line_words(w)}, "
        f"{w['option_text'] or w['label']!r} ({w['basis']})"
        for w in widgets
    )
    cite = f"Field index: {spec['pdf_field']} {words}."
    readers = "test_schedule_c_rows.py and tier 1"
    if spec["rule"] == "full_name":
        basis = "full_name prints the filer's name as on every schedule (3g2 plan R9)."
        # Page 2's name box is the one each copy of page 2 repeats (4i-c R-3, R-11).
        where = "page 2 and each copy" if spec["page"] == 2 else "page 1"
        readers = f"test_schedule_c_rows.py ({where}) and tier 1"
    elif spec["rule"] in ("court_district", "court_state"):
        basis = f"{spec['rule']} prints the court as on Form 101 (4i-c P10)."
        readers = "tier 1"
    elif spec["rule"] == "schedule_c_column_c_total":
        basis = (
            "schedule_c_column_c_total: line 2.1 adds the dollar claims Schedule C prints, "
            "0.00 with none (owner R5)."
        )
    elif spec["repeat"]:
        basis = (
            f"Row {spec['row']} of group {spec['repeat']} prints {spec['binding']} here "
            "(3g spec §6.2)."
        )
    else:
        basis = f"{spec['binding']} prints the filer's answer (3g spec §6.2)."
    return f"{cite} {basis} Read by {readers}."


def addendum_row(spec, widgets):
    producer = f"derived:{spec['rule']}" if spec["rule"] else f"asked:{spec['binding']}"
    return {
        "schema": FORM_TYPE,
        "pdf_field": spec["pdf_field"],
        "producer": producer,
        "original_verdicts": [],
        "final_verdicts": ["correct"],
        "status": "confirmed",
        "correct_target": spec["pdf_field"],
        "evidence": evidence(spec, widgets),
    }


def owned(row):
    return row["schema"] == FORM_TYPE


def build():
    """(the schema, the addendum rows it owns), reading only the repo."""
    index = Index(TEMPLATE)
    court = "United States Bankruptcy Court for the"
    placed = [
        rule_field(index, "Debtor 1", "text", 1, "Debtor 1", "full_name"),
        rule_field(index, "Debtor 1_2", "text", 2, "Debtor 1", "full_name"),
        rule_field(index, court, "text", 1, court, "court_district"),
        rule_field(index, "District of", "text", 1, "District of", "court_state"),
    ]
    placed += [line_field(index, *line) for line in LINES]
    placed.append(
        rule_field(index, "undefined_7", "text", 1, LINE_2_1, "schedule_c_column_c_total")
    )
    for row, cells in SLOTS.items():
        for column in COLUMNS:
            placed.append(slot(index, row, column, cells[column]))
    version = hashlib.sha256((PDFS / TEMPLATE).read_bytes()).hexdigest()
    schema = {
        "form_type": FORM_TYPE,
        "template_filename": TEMPLATE,
        "template_version": version,
        "groups": {GROUP: {"extra_page": 2}},
        "fields": [spec for spec, _ in placed],
    }
    return schema, [addendum_row(spec, widgets) for spec, widgets in placed]


_SCALAR_ARRAY = re.compile(
    r'^( *(?:"[^"\n]*": )?)\[\n((?: *(?:"(?:[^"\\\n]|\\.)*"|-?\d+(?:\.\d+)?),?\n)+) *\](,?)$', re.M
)


def _on_one_line(match):
    items = [item.strip().rstrip(",") for item in match[2].splitlines()]
    line = f"{match[1]}[{', '.join(items)}]{match[3]}"
    return line if len(line) <= 80 else match[0]


def dumps(data):
    """json.dumps as prettier writes it: a short list of scalars on one line."""
    return _SCALAR_ARRAY.sub(_on_one_line, json.dumps(data, indent=2, ensure_ascii=False)) + "\n"


def merged(existing, ours):
    """existing with our rows put at the first Schedule C row's place; with none, just before
    the first List of Creditors row (its tool rewrites its rows at the end), else at the end."""
    at = next((i for i, r in enumerate(existing) if owned(r)), None)
    if at is None:
        at = next(
            (i for i, r in enumerate(existing) if r["schema"] == "list_of_creditors"),
            len(existing),
        )
    before = [r for r in existing[:at] if not owned(r)]
    after = [r for r in existing[at:] if not owned(r)]
    return [*before, *ours, *after]


def merged_text(existing_text, rows):
    """The addendum file's text once our rows are merged into it."""
    return dumps(merged(json.loads(existing_text), rows))


def main():
    schema, rows = build()
    (SCHEMAS_DIR / f"{FORM_TYPE}.json").write_text(dumps(schema))
    ADDENDUM.write_text(merged_text(ADDENDUM.read_text(), rows))
    print(f"addendum rows for {FORM_TYPE}: {len(rows)}")


if __name__ == "__main__":
    main()
