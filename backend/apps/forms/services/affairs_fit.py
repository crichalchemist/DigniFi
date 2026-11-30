"""Which of step 10's texts check() refuses as too long where their rows print on Form 107
(forms step 4f-ii, R-26, COV-10, 4f-ii-R9, 4f-ii-R10).

Each labelled cell (a key of `affairs.CELL_LABELS`, from form_107.limits.json; `affairs` imports
this module only inside its function, so importing it here makes no cycle) of a row that prints is
measured alone, as the row prints it: a row within its group's slots in its own slot box by
`PDFFormFiller.check()`, a row past them in its column of the group's attached sheet by
`sheets.plan_sheet`, the other cells blank and the header naming a neutral "Debtor 1", so the
filer's own name can never mask or fake the refusal of the one cell measured. A state, a ZIP, a
date, an amount and a last 4 have no label, so none is ever measured.

Line 9's case title prints across two boxes in a slot row: the first takes the whole leading words
that fit it (`split_at_box`, as its printer splits it) and the second the rest, so only the rest
is measured, in the second box. On the sheet the whole title is measured in its column, which
wraps. Only a too-long refusal counts: a letter the font can't print keeps Generate's own
refusal, as `petition_fit` and `intention_fit` measure only fit.
"""

import re

from apps.forms.schema import FieldSpec, FormSchema, GroupSpec, load_schema
from apps.forms.services.answer_records import AFFAIRS_CELLS, is_counted_row
from apps.forms.services.explain_split import split_at_box
from apps.forms.services.fill_resolver import _key
from apps.forms.services.pdf_filler import PDFFormFiller, UnprintableLetter, ValueTooLong
from apps.forms.services.sheets import plan_sheet, sheet_spec
from apps.intake.affairs import debt_nature_of, measured_cells, rows_print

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

# (list, cell, row): the row its place in its list, counted from 1
Measured = tuple[str, str, int]


def _printed(list_name: str, cell: str, cells: dict):
    """The cell's text as its box and its sheet column print it: a `_PRINTED_AS` cell through its
    computed cell's printer (line 6's Other words trimmed), any other as stored."""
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
    """Whether the cell's slot box on its row refuses the text; line 9's case title across its
    two boxes (COV-10)."""
    if cell != "case_title":
        printed = _PRINTED_AS.get((list_name, cell), cell)
        return _refused({_key(slots[(list_name, printed, row)]): text})
    first = slots[(list_name, "case_title_1", row)]
    _, rest = split_at_box(text, schema.template_filename, first.pdf_field)
    return bool(rest) and _refused({_key(slots[(list_name, "case_title_2", row)]): rest})


def _sheet_refused(group: GroupSpec, list_name: str, cell: str, row: int, text: str) -> bool:
    """Whether the cell's column on the group's attached sheet refuses the text, alone in its
    row: the column that prints the cell itself, or the one whose words cover it."""
    binding = f"affairs.{list_name}[].{_PRINTED_AS.get((list_name, cell), cell)}"
    columns = group.sheet.columns
    index = next(
        i for i, c in enumerate(columns) if c.binding == binding or binding in (c.covers or ())
    )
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


def too_long(session) -> list[Measured]:
    """Each labelled cell of a printed row that its box, or its sheet column, refuses as too
    long, as (list, cell, row), in line, row and cell order. Rows under a No, and line 6's under
    the other question, print nowhere and are not measured; nor are line 6's other words behind
    an unticked Other (`affairs.measured_cells`)."""
    record = getattr(session, "financial_affairs", None)
    answers = record.get_answers() if record else {}
    schema = load_schema(FORM_TYPE)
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

    found = []
    for list_name in rows_print(answers, debt_nature_of(session)):
        rows = answers.get(list_name)
        counted = [r for r in rows if is_counted_row(r)] if isinstance(rows, list) else []
        for row, cells in enumerate(counted, start=1):
            for cell in measured_cells(list_name, cells):
                text = _printed(list_name, cell, cells)
                if not isinstance(text, str) or not text.strip():
                    continue
                if row <= capacity[list_name]:
                    refused = _slot_refused(schema, slots, list_name, cell, row, text)
                else:
                    refused = _sheet_refused(group_of[list_name], list_name, cell, row, text)
                if refused:
                    found.append((list_name, cell, row))
    return found
