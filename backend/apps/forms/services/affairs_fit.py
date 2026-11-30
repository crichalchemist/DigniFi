"""Which of step 10's and step 11's texts check() refuses as too long where their rows print on
Form 107 (forms step 4f-ii, R-26, COV-10, 4f-ii-R9, 4f-ii-R10; 4g-ii, R-11, R-13).

Each labelled cell (a key of `affairs.CELL_LABELS`, from form_107.limits.json; `affairs` imports
this module only inside its function, so importing it here makes no cycle) of a row that prints is
measured alone, as the row prints it: a row within its group's slots in its own slot box by
`PDFFormFiller.check()`, a row past them in its column of the group's attached sheet by
`sheets.plan_sheet`, the other cells blank and the header naming a neutral "Debtor 1", so the
filer's own name can never mask or fake the refusal of the one cell measured. A state, a ZIP, a
date, an amount, a last 4 and an EIN have no label, so none is ever measured. A sheet column can
refuse what the slot box takes: a word wider than the column (an email, or line 16's narrow
description) has no space to wrap at.

Line 9's and line 26's case titles and line 19's trust name print across two boxes in a slot row:
the first takes the whole leading words that fit it (`split_at_box`, as its printer splits it) and
the second the rest, so only the rest is measured, in the second box. On the sheet the whole text
is measured in its column, which wraps. Only a too-long refusal counts: a letter the font can't
print keeps Generate's own refusal, as `petition_fit` and `intention_fit` measure only fit.
"""

import re

from apps.forms.schema import FieldSpec, FormSchema, GroupSpec, load_schema
from apps.forms.services.answer_records import _SPLIT_BOX, AFFAIRS_CELLS, is_counted_row
from apps.forms.services.explain_split import split_at_box
from apps.forms.services.fill_resolver import _key
from apps.forms.services.pdf_filler import PDFFormFiller, UnprintableLetter, ValueTooLong
from apps.forms.services.sheets import plan_sheet, sheet_spec
from apps.intake.affairs import PART_1, AffairsPart, debt_nature_of, measured_cells, rows_print

FORM_TYPE = "form_107"
# The sheet's header names the filer; a neutral name here (intention_fit's)
_SHEET_NAME = "Debtor 1"
_AFFAIRS_BINDING = re.compile(r"affairs\.(\w+)\[\]\.(\w+)")
# A stored cell that prints through a computed cell of its own: line 6's and line 20's Other words
# print only beside a ticked Other, which `measured_cells` already requires (T4-OTHER), and
# trimmed (R-26).
_PRINTED_AS = {
    ("l6_rows", "other_text"): "other_words",
    ("l20_rows", "other_text"): "other_words",
}
# Each list's text that prints across two slot boxes, its halves `<cell>_1` and `<cell>_2` (R-11)
_SPLIT = {list_name: cell for list_name, (cell, _box) in _SPLIT_BOX.items()}

# (list, cell, row): the row its place in its list, counted from 1
Measured = tuple[str, str, int]


def _printed(list_name: str, cell: str, cells: dict):
    """The cell's text as its box and its sheet column print it: a `_PRINTED_AS` cell through its
    computed cell's printer (line 6's and line 20's Other words, gated on their tick), any other
    as stored.
    """
    printed = _PRINTED_AS.get((list_name, cell))
    return cells.get(cell) if printed is None else AFFAIRS_CELLS[list_name][printed](cells)


def _refused(values: dict) -> bool:
    """Whether check() refuses the values as too long. A letter the box can't print is refused
    first, before any measure, with its own sentence at Generate, so it is not too long here."""
    try:
        PDFFormFiller().check(FORM_TYPE, values)
    except ValueTooLong:
        return True
    except UnprintableLetter:
        return False
    return False


def _slot_refused(
    schema: FormSchema,
    slots: dict[Measured, FieldSpec],
    list_name: str,
    cell: str,
    row: int,
    text: str,
) -> bool:
    """Whether the cell's slot box on its row refuses the text; a split text (`_SPLIT`) across
    its two boxes (COV-10, R-11). A cell with no slot on its row is refused by no box (R-13)."""
    if _SPLIT.get(list_name) != cell:
        slot = slots.get((list_name, _PRINTED_AS.get((list_name, cell), cell), row))
        return slot is not None and _refused({_key(slot): text})
    first = slots.get((list_name, f"{cell}_1", row))
    second = slots.get((list_name, f"{cell}_2", row))
    if first is None or second is None:
        return False
    _, rest = split_at_box(text, schema.template_filename, first.pdf_field)
    return bool(rest) and _refused({_key(second): rest})


def _sheet_refused(group: GroupSpec, list_name: str, cell: str, row: int, text: str) -> bool:
    """Whether the cell's column on the group's attached sheet refuses the text, alone in its
    row: the column that prints the cell itself, or the one whose words cover it. A cell no
    column prints is refused by none (R-13)."""
    binding = f"affairs.{list_name}[].{_PRINTED_AS.get((list_name, cell), cell)}"
    columns = group.sheet.columns
    index = next(
        (i for i, c in enumerate(columns) if c.binding == binding or binding in (c.covers or ())),
        None,
    )
    if index is None:
        return False
    cells = [""] * len(columns)
    cells[index] = text
    part = {
        "kind": "sheet",
        "group": group.name,
        "title": group.sheet.title,
        "columns": [{"label": c.label, "width": c.width} for c in columns],
        "name": _SHEET_NAME,
        "rows": [{"line": group.number.format(n=row), "cells": cells}],
        "line_width": group.sheet.line_width,
    }
    try:
        plan_sheet(FORM_TYPE, sheet_spec(part), part)
    except ValueTooLong as refusal:
        return refusal.label == columns[index].label
    except UnprintableLetter:
        return False
    return False


def _slot_index(
    schema: FormSchema,
) -> tuple[dict[Measured, FieldSpec], dict[str, int], dict[str, GroupSpec]]:
    """Each list's slot boxes by (list, cell, row), its capacity on the form and its group."""
    slots: dict[Measured, FieldSpec] = {}
    capacity: dict[str, int] = {}
    group_of: dict[str, GroupSpec] = {}
    for field in schema.fields:
        match = _AFFAIRS_BINDING.fullmatch(field.binding or "") if field.repeat else None
        if match is None:
            continue
        slots[(match[1], match[2], field.row)] = field
        capacity[match[1]] = field.repeat_capacity
        group_of[match[1]] = schema.groups[field.repeat]
    return slots, capacity, group_of


def too_long(session, part: AffairsPart = PART_1) -> list[Measured]:
    """Each labelled cell of a part's printed row that its box, or its sheet column, refuses as
    too long, as (list, cell, row), in line, row and cell order. Rows under a No, and line 6's
    under the other question, print nowhere and are not measured; nor are line 6's or line 20's
    other words behind an unticked Other (`affairs.measured_cells`)."""
    record = getattr(session, part.record_attr, None)
    answers = record.get_answers() if record else {}
    schema = load_schema(FORM_TYPE)
    slots, capacity, group_of = _slot_index(schema)

    found = []
    for list_name in rows_print(answers, debt_nature_of(session), part):
        rows = answers.get(list_name)
        counted = [r for r in rows if is_counted_row(r)] if isinstance(rows, list) else []
        for row, cells in enumerate(counted, start=1):
            for cell in measured_cells(list_name, cells):
                text = _printed(list_name, cell, cells)
                if not isinstance(text, str) or not text.strip():
                    continue
                if row <= capacity.get(list_name, 0):
                    refused = _slot_refused(schema, slots, list_name, cell, row, text)
                else:
                    group = group_of.get(list_name)
                    refused = group is not None and _sheet_refused(
                        group, list_name, cell, row, text
                    )
                if refused:
                    found.append((list_name, cell, row))
    return found
