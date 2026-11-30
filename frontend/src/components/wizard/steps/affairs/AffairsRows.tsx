/**
 * Step 10's and step 11's row lists and the boxes inside a row (forms steps 4f-ii and 4g-ii). Each
 * row is a fieldset named by its row template ("Creditor 1"), with its Remove under it and the
 * list's Add after the rows.
 * Every cell is saved as typed (B47, R-12): typing stops at a text box's measured cap (a pick on
 * lines 6-8 can write past it, and the step's notes name that text as too long), a date and a last
 * 4 are masked, and an amount the form won't print says why beside its box and is still saved.
 * A row cell's control name is `<list>_<i>_<cell>`, which E2E selects by.
 */
import type { ReactNode } from 'react';
import { Button, FormField, FormTextarea } from '../../../common';
import {
  AFFAIRS_L12_SHEET_INFO,
  AFFAIRS_L12_STATEMENT_LABEL,
  AMOUNT_DECIMALS,
  AMOUNT_NEGATIVE,
  AMOUNT_NOT_A_NUMBER,
  AMOUNT_TOO_LARGE,
} from '../../../../constants/copy';
import { AFFAIRS_TEXT_LIMITS } from '../../../../constants/affairsLimits';
import type { AffairsRow } from '../../../../types/api';
import { fill } from '../assets/assetGaps';
import { mmDdYyyy } from '../petition/masks';
import { isPlainAmount, type Form107List } from './affairsGaps';

// The records' hard ceilings, which FinancialAffairsAnswers and PropertyAffairsAnswers share: more
// is a 400 for the whole save, so no box takes more. A text box takes its measured cap
// (AFFAIRS_TEXT_LIMITS) or the ceiling, whichever is smaller: a few of step 11's caps are larger.
const ROW_CEILING = 100;
const TEXT_CEILING = 500;
const SHAPED_CEILING = 32;
const STATEMENT_CEILING = 2000;

// The last new row's key: unique while the page is open, so a row added after the step shows
// again never takes the key of one the wizard still holds (as DebtsStep's and PetitionQuestions')
let lastKey = 0;

function newRow(): AffairsRow {
  return { _key: `new-${++lastKey}` };
}

function cellName(list: string, index: number, cell: string): string {
  return `${list}_${index}_${cell}`;
}

/** A text cell's longest value: its measured cap, never past the records' ceiling */
function textCap(list: Form107List, cell: string): number {
  const cap = AFFAIRS_TEXT_LIMITS[`${list}.${cell}`];
  return cap === undefined ? TEXT_CEILING : Math.min(cap, TEXT_CEILING);
}

/**
 * Why an amount won't print, in the words beside its box, or undefined when it prints or is blank.
 * The form prints only ASCII digits with at most two places under $10,000,000,000 (`isPlainAmount`,
 * the gaps' pinned copy of the server's `is_plain_amount`); one problem at a time: not a number,
 * negative, decimals, too large.
 */
function amountError(value: string | null | undefined): string | undefined {
  const text = value ?? '';
  if (text.trim() === '') return undefined;
  if (isPlainAmount(text)) return undefined;
  const number = Number(text);
  if (Number.isNaN(number) || !/^\s*-?[0-9]*\.?[0-9]*\s*$/.test(text)) return AMOUNT_NOT_A_NUMBER;
  if (number < 0) return AMOUNT_NEGATIVE;
  if (text.includes('.') && !/\.[0-9]{1,2}\s*$/.test(text)) return AMOUNT_DECIMALS;
  if (number >= 1e10) return AMOUNT_TOO_LARGE;
  return AMOUNT_NOT_A_NUMBER;
}

/** An amount, kept as typed: the reason it won't print shows beside it */
export function AffairsAmount({
  name,
  label,
  ariaLabel,
  value,
  onChange,
}: {
  name: string;
  label: string;
  /** The accessible name, where it adds the box's number to its visible label */
  ariaLabel?: string;
  value: string | null | undefined;
  onChange: (value: string) => void;
}) {
  return (
    <FormField
      label={label}
      name={name}
      type="text"
      inputMode="decimal"
      autoComplete="off"
      maxLength={SHAPED_CEILING}
      aria-label={ariaLabel}
      value={value ?? ''}
      onChange={(e) => onChange(e.target.value)}
      error={amountError(value)}
    />
  );
}

interface CellProps {
  list: Form107List;
  index: number;
  cell: string;
  label: string;
  row: AffairsRow;
  change: (changes: Partial<AffairsRow>) => void;
  helpText?: string;
  /** The accessible name of one of a pair of boxes the form heads once: the head, then the box's
   *  number (step 11's lines 13, 14, 16 and 17), so the visible label starts the name */
  ariaLabel?: string;
}

/** A text cell: typing stops at its measured cap, though a pick can write past it */
export function AffairsText({ list, index, cell, label, row, change, helpText }: CellProps) {
  return (
    <FormField
      label={label}
      name={cellName(list, index, cell)}
      type="text"
      maxLength={textCap(list, cell)}
      helpText={helpText}
      value={row[cell] ?? ''}
      onChange={(e) => change({ [cell]: e.target.value })}
    />
  );
}

/** A text cell that keeps line breaks (a reason a pick writes lines into) */
export function AffairsTextarea({ list, index, cell, label, row, change, helpText }: CellProps) {
  return (
    <FormTextarea
      label={label}
      name={cellName(list, index, cell)}
      rows={3}
      maxLength={textCap(list, cell)}
      helpText={helpText}
      value={row[cell] ?? ''}
      onChange={(e) => change({ [cell]: e.target.value })}
    />
  );
}

/** A row's amount cell */
export function AffairsAmountCell({ list, index, cell, label, row, change, ariaLabel }: CellProps) {
  return (
    <AffairsAmount
      name={cellName(list, index, cell)}
      label={label}
      ariaLabel={ariaLabel}
      value={row[cell]}
      onChange={(value) => change({ [cell]: value })}
    />
  );
}

/** A row's date cell, masked to MM/DD/YYYY as it is typed */
export function AffairsDateCell({
  list,
  index,
  cell,
  label,
  row,
  change,
  helpText,
  ariaLabel,
}: CellProps) {
  return (
    <FormField
      label={label}
      name={cellName(list, index, cell)}
      type="text"
      inputMode="numeric"
      autoComplete="off"
      helpText={helpText}
      aria-label={ariaLabel}
      value={row[cell] ?? ''}
      onChange={(e) => change({ [cell]: mmDdYyyy(e.target.value) })}
    />
  );
}

/** A set of ticks, each "yes" or absent: an untick removes the cell, as the server stores it */
export function AffairsTicks({
  list,
  index,
  legend,
  ticks,
  row,
  change,
  children,
}: {
  list: Form107List;
  index: number;
  legend: string;
  /** [cell, label], in the form's order */
  ticks: readonly (readonly [string, string])[];
  row: AffairsRow;
  change: (changes: Partial<AffairsRow>) => void;
  children?: ReactNode;
}) {
  return (
    <fieldset className="form-field">
      <legend className="form-label">{legend}</legend>
      {ticks.map(([cell, label]) => (
        <label key={cell} className="ab-choice">
          <input
            type="checkbox"
            name={cellName(list, index, cell)}
            checked={row[cell] === 'yes'}
            onChange={(e) => change({ [cell]: e.target.checked ? 'yes' : undefined })}
          />
          {label}
        </label>
      ))}
      {children}
    </fieldset>
  );
}

/** Line 12's one box, saved as the first row of `l12_statement`; its words print on a sheet */
export function StatementBox({
  rows,
  onRowsChange,
}: {
  rows: AffairsRow[];
  onRowsChange: (rows: AffairsRow[]) => void;
}) {
  return (
    <FormTextarea
      label={AFFAIRS_L12_STATEMENT_LABEL}
      name={cellName('l12_statement', 0, 'text')}
      rows={4}
      maxLength={STATEMENT_CEILING}
      helpText={AFFAIRS_L12_SHEET_INFO}
      value={rows[0]?.text ?? ''}
      onChange={(e) => {
        const text = e.target.value;
        onRowsChange(
          rows.length === 0
            ? [{ ...newRow(), text }]
            : rows.map((row, i) => (i === 0 ? { ...row, text } : row))
        );
      }}
    />
  );
}

interface AffairsRowsProps {
  list: Form107List;
  rows: AffairsRow[];
  onRowsChange: (rows: AffairsRow[]) => void;
  /** The row templates: "{noun} {n}", "Add a {noun}", "Remove {noun} {n}" (line 5's take {year}) */
  legend: string;
  add: string;
  remove: string;
  year?: number;
  /** The id of the line's question, which each row's name reads before its legend, where two
   *  lines share row words (step 11's "Gift 1" on lines 13 and 14, OC §2.6) */
  questionId?: string;
  /** One row's boxes; `name(cell)` is a cell's control name, and `name('legend')` the legend's id */
  children: (
    row: AffairsRow,
    index: number,
    change: (changes: Partial<AffairsRow>) => void,
    name: (cell: string) => string
  ) => ReactNode;
}

/** One list's rows, each a fieldset named by its template, then the list's Add */
export function AffairsRows({
  list,
  rows,
  onRowsChange,
  legend,
  add,
  remove,
  year,
  questionId,
  children,
}: AffairsRowsProps) {
  const words = (template: string, n: number) =>
    fill(template, { n: String(n), year: String(year ?? '') });
  return (
    <div className="petition-rows">
      {rows.map((row, index) => (
        <fieldset
          key={row._key ?? `row-${index}`}
          className="border rounded p-4 mb-4"
          aria-labelledby={
            questionId === undefined
              ? undefined
              : `${questionId} ${cellName(list, index, 'legend')}`
          }
        >
          <legend id={cellName(list, index, 'legend')} className="form-label">
            {words(legend, index + 1)}
          </legend>
          {children(
            row,
            index,
            (changes) => onRowsChange(rows.map((r, i) => (i === index ? { ...r, ...changes } : r))),
            (cell) => cellName(list, index, cell)
          )}
          <Button
            variant="outline"
            size="sm"
            type="button"
            onClick={() => onRowsChange(rows.filter((_, i) => i !== index))}
          >
            {words(remove, index + 1)}
          </Button>
        </fieldset>
      ))}
      {rows.length < ROW_CEILING && (
        <Button
          variant="outline"
          size="sm"
          type="button"
          onClick={() => onRowsChange([...rows, newRow()])}
        >
          {words(add, rows.length + 1)}
        </Button>
      )}
    </div>
  );
}
