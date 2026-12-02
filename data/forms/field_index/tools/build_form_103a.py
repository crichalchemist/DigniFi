"""
Writes Form 103A (Application for Individuals to Pay the Filing Fee in Installments)'s schema and
its 14 addendum rows in `step2_verification.json` (forms step 4h, R-21, R-23).

Run it from the repo root:

    python data/forms/field_index/tools/build_form_103a.py

It reads only the repo (the committed index and template), so it needs no Django. Never hand-edit
`form_103a.json` or its rows: change this tool and run it again. test_form_103a_generator.py fails
on any difference.

The boxes are found in the committed index (`form_b103a.index.json`) by full name. Page 2 is the
court's order under a caption that repeats page 1's: the filer's name, the court and Chapter 7
print in both captions through one untagged binding each (Chapter 7's box has the same name and
state on both pages, and R-22's spike read no neighbour ticked). The order repeats payment 1's two
"when" boxes under page 1's name and states, so those two bindings name page 1's widgets by their
tags, or the court's "[ ]" choices would print the filer's answer too. Page 1 prints payment 1's
"when", each payment's amount and date, and the total, through the `installment_*` rules (Task 9),
each blank until the filer gave it. Debtor 2, the case number, the amended-filing box, both
signatures and both dates, the attorney's signature and date, and every box of page 2's order stay
unbound: DigniFi ticks nothing the filer didn't choose, fills nothing the court decides and nothing
they sign in ink.

Like the other schema tools it copies `export_state()`, `field()` and `dumps()`
(`build_form_108.py`) rather than importing them: the tools folder isn't a package.
"""

import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
INDEX_DIR = ROOT / "data" / "forms" / "field_index"
SCHEMAS_DIR = ROOT / "data" / "forms" / "schemas"
PDFS = ROOT / "data" / "forms" / "pdfs"
ADDENDUM = INDEX_DIR / "audit" / "step2_verification.json"

FORM_TYPE = "form_103a"
TEMPLATE = "form_b103a.pdf"

WHEN = "Application.Fee.Amt.1st.When"
# Payment n's amount and date boxes, page 1's copies (page 2's, the court's order, end in .1).
AMOUNTS = [f"Application.Fee.Amt.Install.{n}.0" for n in range(1, 5)]
DATES = [f"Application.Fee.Amt.{nth}.Date.0" for nth in ("1st", "2nd", "3rd", "4th")]
TOTAL = "Application.Fee.Amt.Ttl.0"


def export_state(on_state):
    """The index's on-state as the PDF's export state: the name escapes decoded."""
    return "/" + re.sub(r"#([0-9A-Fa-f]{2})", lambda m: chr(int(m.group(1), 16)), on_state)


def field(pdf_field, kind, page, label, *, rule=None, value=None, choices=None, tag=None):
    out = {"pdf_field": pdf_field}
    if tag is not None:
        out["tag"] = tag
    source = "constant" if value is not None else "derived"
    out |= {"type": kind, "source": source}
    if choices is not None:
        out["choices"] = choices
    out |= {
        "page": page,
        "label": label,
        "required": False,
        "conditional_on": None,
        "value": value,
        "rule": rule,
        "ingest_key": None,
        "binding": None,
        "repeat": None,
        "repeat_capacity": None,
        "row": None,
        "legal_review": False,
    }
    return out


KIND = {"Text": "text", "CheckBox": "checkbox", "ComboBox": "choice"}


def _named(index, name, page=None, tag=None):
    """The index rows of a full name, or with a tag the one row of that widget."""
    found = [
        row
        for row in index
        if row["full_name"] == name and (tag is None or (row["page"], row["tag"]) == (page, tag))
    ]
    if not found:
        sys.exit(f"no index row named {name!r}" + (f" at p{page} {tag}" if tag else ""))
    return found


def _box(index, name, *, words=None, rule=None, value=None, state=None, tag=None):
    """(field, the index rows it fills) for one box. A tagged box names page 1's widget; `state`
    is the answer the box takes, mapped to the widget's own on-state. An untagged box ticks each
    widget of its name whose on-state is the answer (Chapter 7 on both pages)."""
    widgets = _named(index, name, page=1 if tag else None, tag=tag)
    kinds = {w["type"] for w in widgets}
    if len(kinds) != 1:
        sys.exit(f"{name!r} is {sorted(kinds)}")
    kind = KIND[kinds.pop()]
    choices = None
    if kind == "checkbox":
        if tag is None:
            widgets = [w for w in widgets if w["on_state"] == state]
        (on_state,) = {w["on_state"] for w in widgets}
        choices = {state: export_state(on_state)}
    label = words or widgets[0]["label"]
    spec = field(
        name, kind, widgets[0]["page"], label, rule=rule, value=value, choices=choices, tag=tag
    )
    return spec, widgets


def _placed(index):
    """(field, its index rows) for every binding, in the order page 1 prints them."""
    placed = [
        _box(index, "Debtor 1", words="Debtor 1", rule="full_name"),
        _box(
            index,
            "Bankruptcy District Information",
            words="District Information",
            rule="district_name",
        ),
    ]
    placed += [
        _box(index, "Filing Chapter1", value="7", state="7"),
        _box(index, WHEN, rule="installment_with_petition", state="true", tag="T10"),
        _box(index, AMOUNTS[0], rule="installment_amount_1"),
        _box(index, DATES[0], rule="installment_date_1"),
        _box(index, WHEN, rule="installment_on_date", state="true", tag="T13"),
    ]
    for n in range(2, 5):
        placed += [
            _box(index, AMOUNTS[n - 1], rule=f"installment_amount_{n}"),
            _box(index, DATES[n - 1], rule=f"installment_date_{n}"),
        ]
    placed.append(_box(index, TOTAL, rule="installment_total"))
    return placed


def schema(index, template_sha256):
    """Form 103A's schema: the caption, then Part 1's chapter and payment schedule."""
    return {
        "form_type": FORM_TYPE,
        "template_filename": TEMPLATE,
        "template_version": template_sha256,
        "groups": {},
        "fields": [spec for spec, _ in _placed(index)],
    }


def _evidence(spec, widgets):
    words = "; ".join(
        f"p{w['page']} {w['tag']}, {w['label']!r}"
        + (f" ({w['option_text']!r})" if w["option_text"] else "")
        + f" ({w['basis']})"
        for w in widgets
    )
    cite = f"Field index: {spec['pdf_field']} {words}."
    if spec["rule"] == "full_name":
        basis = "Printed from the filer's name in their debtor information, on both pages."
    elif spec["rule"] == "district_name":
        basis = "Printed from the session's district, not the filer's answer."
    elif spec["source"] == "constant":
        basis = "DigniFi prepares Chapter 7 only, so the box is a constant."
    else:
        basis = (
            f"Printed by {spec['rule']} from the schedule the filer typed on the filing-fee page "
            "(R-13): blank until the filer gave it."
        )
    return (
        f"{cite} {basis} Debtor 2, the case number, the amended-filing box, the signatures and "
        "the dates, and every box of page 2's court order stay unbound. Read by "
        "test_form_103a_schema.py, test_form_103a_prints.py and tier 1."
    )


def _producer(spec):
    if spec["source"] == "constant":
        return f"constant:{spec['value']}"
    return f"derived:{spec['rule']}"


def addendum_rows(index):
    """One confirmed addendum row a binding, keyed by (box, the whole binding key)."""
    return [
        {
            "schema": FORM_TYPE,
            "pdf_field": spec["pdf_field"],
            "producer": _producer(spec),
            "original_verdicts": [],
            "final_verdicts": ["correct"],
            "status": "confirmed",
            "correct_target": spec["pdf_field"],
            "evidence": _evidence(spec, widgets),
        }
        for spec, widgets in _placed(index)
    ]


def _index():
    return json.loads((INDEX_DIR / f"{Path(TEMPLATE).stem}.index.json").read_text())


def build():
    """(the schema, the addendum rows it owns), reading only the repo."""
    index = _index()
    sha256 = hashlib.sha256((PDFS / TEMPLATE).read_bytes()).hexdigest()
    return schema(index, sha256), addendum_rows(index)


def owned(row):
    return row["schema"] == FORM_TYPE


def merged(existing, ours):
    """existing with our rows put at the first Form 103A row's place; with none, just before the
    first Form 101A row (R-23), else at the end."""
    at = next((i for i, r in enumerate(existing) if owned(r)), None)
    if at is None:
        at = next(
            (i for i, r in enumerate(existing) if r["schema"] == "form_101a"),
            len(existing),
        )
    before = [r for r in existing[:at] if not owned(r)]
    after = [r for r in existing[at:] if not owned(r)]
    return [*before, *ours, *after]


def merged_text(existing_text, rows):
    """The addendum file's text once our rows are merged into it."""
    return dumps(merged(json.loads(existing_text), rows))


_SCALAR_ARRAY = re.compile(
    r'^( *(?:"[^"\n]*": )?)\[\n((?: *(?:"(?:[^"\\\n]|\\.)*"|-?\d+(?:\.\d+)?),?\n)+) *\](,?)$', re.M
)


def _on_one_line(match):
    items = [item.strip().rstrip(",") for item in match[2].splitlines()]
    line = f"{match[1]}[{', '.join(items)}]{match[3]}"
    # The repo's prettier joins a list that fits its printWidth, 100 (.prettierrc.json).
    return line if len(line) <= 100 else match[0]


def dumps(data):
    """json.dumps as prettier writes it: a list of scalars that fits a line on one line."""
    return _SCALAR_ARRAY.sub(_on_one_line, json.dumps(data, indent=2, ensure_ascii=False)) + "\n"


def main():
    built, rows = build()
    (SCHEMAS_DIR / f"{FORM_TYPE}.json").write_text(dumps(built))
    ADDENDUM.write_text(merged_text(ADDENDUM.read_text(), rows))
    print(f"bindings for {FORM_TYPE}: {len(built['fields'])}; addendum rows: {len(rows)}")


if __name__ == "__main__":
    main()
