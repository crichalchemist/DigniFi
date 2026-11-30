import {
  AFFAIRS_DETAIL_AMOUNT,
  AFFAIRS_DETAIL_DATE,
  AFFAIRS_DETAIL_L13_NONE,
  AFFAIRS_DETAIL_L13_ROW,
  AFFAIRS_DETAIL_L14_NONE,
  AFFAIRS_DETAIL_L14_ROW,
  AFFAIRS_DETAIL_L15_NONE,
  AFFAIRS_DETAIL_L15_ROW,
  AFFAIRS_DETAIL_L16_NONE,
  AFFAIRS_DETAIL_L16_ROW,
  AFFAIRS_DETAIL_L17_NONE,
  AFFAIRS_DETAIL_L17_ROW,
  AFFAIRS_DETAIL_L18_NONE,
  AFFAIRS_DETAIL_L18_ROW,
  AFFAIRS_DETAIL_L19_NONE,
  AFFAIRS_DETAIL_L19_ROW,
  AFFAIRS_DETAIL_L20_LAST_4,
  AFFAIRS_DETAIL_L20_NONE,
  AFFAIRS_DETAIL_L20_OTHER,
  AFFAIRS_DETAIL_L20_ROW,
  AFFAIRS_DETAIL_L21_NONE,
  AFFAIRS_DETAIL_L21_ROW,
  AFFAIRS_DETAIL_L22_NONE,
  AFFAIRS_DETAIL_L22_ROW,
  AFFAIRS_DETAIL_L23_NONE,
  AFFAIRS_DETAIL_L23_ROW,
  AFFAIRS_DETAIL_L24_NONE,
  AFFAIRS_DETAIL_L24_ROW,
  AFFAIRS_DETAIL_L25_NONE,
  AFFAIRS_DETAIL_L25_ROW,
  AFFAIRS_DETAIL_L26_NONE,
  AFFAIRS_DETAIL_L26_ROW,
  AFFAIRS_DETAIL_L27_BOXES,
  AFFAIRS_DETAIL_L27_EIN,
  AFFAIRS_DETAIL_L27_NONE,
  AFFAIRS_DETAIL_L27_ROW,
  AFFAIRS_DETAIL_L28_NONE,
  AFFAIRS_DETAIL_L28_ROW,
  AFFAIRS_GATE_L13,
  AFFAIRS_GATE_L14,
  AFFAIRS_GATE_L15,
  AFFAIRS_GATE_L16,
  AFFAIRS_GATE_L17,
  AFFAIRS_GATE_L18,
  AFFAIRS_GATE_L19,
  AFFAIRS_GATE_L20,
  AFFAIRS_GATE_L21,
  AFFAIRS_GATE_L22,
  AFFAIRS_GATE_L23,
  AFFAIRS_GATE_L24,
  AFFAIRS_GATE_L25,
  AFFAIRS_GATE_L26,
  AFFAIRS_GATE_L27,
  AFFAIRS_GATE_L28,
  PETITION_DETAIL_TOO_LONG_ROW,
} from '../../../../constants/copy';
import { AFFAIRS_CELL_LABELS, AFFAIRS_TEXT_LIMITS } from '../../../../constants/affairsLimits';
import type { AffairsRow, PropertyAffairs } from '../../../../types/api';
import { fill } from '../assets/assetGaps';
import {
  AFFAIRS_REQUIRED_CELLS,
  AFFAIRS_ROW_NOUNS,
  AMOUNT_CELLS,
  DATE_CELLS,
  blank,
  counted,
  isLast4,
  isMmDdYyyy,
  isPlainAmount,
  misshapen,
  type PropertyList,
} from './affairsGaps';

/**
 * Step 11's copy of `property_affairs_step_gaps` (apps/intake/affairs.py, D§5.5): the gates
 * Continue waits for and the details a Yes leaves open on Form 107 lines 13-28, in Complete's
 * order and words. It copies step 10's gate, line-detail and too-long rules (affairsGaps.ts) for
 * its own lines on purpose (PF-84): a rule change goes in both copies, and propertyGapCases.json,
 * which both sides run, is the arbiter. Two things are named on Review alone: an EIN that is the
 * filer's own SSN or ITIN, which the browser never sees (`AFFAIRS_DETAIL_L27_EIN_SAME`, G14), and
 * a text within its cap that its box still refuses, since the browser can't run check()
 * (FR-PICK-CAP). test_affairs_frontend_copy.py pins the keys and cells to PropertyAffairsAnswers.
 */

/** Every PropertyAffairsAnswers key the step sends, in line order */
export const PROPERTY_AFFAIRS_KEYS = [
  'l13_answer',
  'l13_rows',
  'l14_answer',
  'l14_rows',
  'l15_answer',
  'l15_rows',
  'l16_answer',
  'l16_rows',
  'l17_answer',
  'l17_rows',
  'l18_answer',
  'l18_rows',
  'l19_answer',
  'l19_rows',
  'l20_answer',
  'l20_rows',
  'l21_answer',
  'l21_rows',
  'l22_answer',
  'l22_rows',
  'l23_answer',
  'l23_rows',
  'l24_answer',
  'l24_rows',
  'l25_answer',
  'l25_rows',
  'l26_answer',
  'l26_rows',
  'l27_answer',
  'l27_sole_proprietor',
  'l27_llc',
  'l27_partner',
  'l27_officer',
  'l27_owner',
  'l27_rows',
  'l28_answer',
  'l28_rows',
] as const;
// A key the type lacks (a misspelling, a dropped field) fails tsc here, not at a save
const KEYS_ARE_PROPERTY_AFFAIRS: readonly (keyof PropertyAffairs)[] = PROPERTY_AFFAIRS_KEYS;
void KEYS_ARE_PROPERTY_AFFAIRS;

/** Each list's cells, as PropertyAffairsAnswers.LIST_CELLS stores them */
export const PROPERTY_LIST_CELLS: Record<PropertyList, readonly string[]> = {
  l13_rows: [
    'description',
    'name',
    'street',
    'street_2',
    'city',
    'state',
    'zip',
    'relationship',
    'date_1',
    'value_1',
    'date_2',
    'value_2',
  ],
  l14_rows: [
    'description',
    'name',
    'street',
    'street_2',
    'city',
    'state',
    'zip',
    'date_1',
    'value_1',
    'date_2',
    'value_2',
  ],
  l15_rows: ['description', 'insurance', 'date', 'value'],
  l16_rows: [
    'name',
    'street',
    'street_2',
    'city',
    'state',
    'zip',
    'email',
    'description',
    'date_1',
    'amount_1',
    'date_2',
    'amount_2',
    'payer',
  ],
  l17_rows: [
    'name',
    'street',
    'street_2',
    'city',
    'state',
    'zip',
    'description',
    'date_1',
    'amount_1',
    'date_2',
    'amount_2',
  ],
  l18_rows: [
    'name',
    'street',
    'street_2',
    'city',
    'state',
    'zip',
    'relationship',
    'description',
    'exchange',
    'date',
  ],
  l19_rows: ['trust', 'description', 'date'],
  l20_rows: [
    'name',
    'street',
    'street_2',
    'city',
    'state',
    'zip',
    'last_4',
    'checking',
    'savings',
    'money_market',
    'brokerage',
    'other',
    'other_text',
    'date',
    'balance',
  ],
  l21_rows: [
    'name',
    'street',
    'street_2',
    'city',
    'state',
    'zip',
    'access_name',
    'access_street',
    'access_city',
    'access_state',
    'access_zip',
    'contents',
    'still_have',
  ],
  l22_rows: [
    'name',
    'street',
    'street_2',
    'city',
    'state',
    'zip',
    'access_name',
    'access_street',
    'access_city',
    'access_state',
    'access_zip',
    'contents',
    'still_have',
  ],
  l23_rows: [
    'name',
    'street',
    'street_2',
    'city',
    'state',
    'zip',
    'where_street',
    'where_street_2',
    'where_city',
    'where_state',
    'where_zip',
    'description',
    'value',
  ],
  l24_rows: [
    'site_name',
    'site_street',
    'site_street_2',
    'site_city',
    'site_state',
    'site_zip',
    'unit_name',
    'unit_street',
    'unit_city',
    'unit_state',
    'unit_zip',
    'law',
    'date',
  ],
  l25_rows: [
    'site_name',
    'site_street',
    'site_street_2',
    'site_city',
    'site_state',
    'site_zip',
    'unit_name',
    'unit_street',
    'unit_city',
    'unit_state',
    'unit_zip',
    'law',
    'date',
  ],
  l26_rows: [
    'case_title',
    'case_number',
    'nature',
    'court_name',
    'court_street',
    'court_city',
    'court_state',
    'court_zip',
    'status',
  ],
  l27_rows: [
    'name',
    'street',
    'street_2',
    'city',
    'state',
    'zip',
    'nature',
    'ein',
    'accountant',
    'from',
    'to',
  ],
  l28_rows: ['name', 'street', 'street_2', 'city', 'state', 'zip', 'date'],
};

const LINES = [13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28] as const;
type Line = (typeof LINES)[number];

const GATE_OF_LINE: Record<Line, string> = {
  13: AFFAIRS_GATE_L13,
  14: AFFAIRS_GATE_L14,
  15: AFFAIRS_GATE_L15,
  16: AFFAIRS_GATE_L16,
  17: AFFAIRS_GATE_L17,
  18: AFFAIRS_GATE_L18,
  19: AFFAIRS_GATE_L19,
  20: AFFAIRS_GATE_L20,
  21: AFFAIRS_GATE_L21,
  22: AFFAIRS_GATE_L22,
  23: AFFAIRS_GATE_L23,
  24: AFFAIRS_GATE_L24,
  25: AFFAIRS_GATE_L25,
  26: AFFAIRS_GATE_L26,
  27: AFFAIRS_GATE_L27,
  28: AFFAIRS_GATE_L28,
};
const NONE_OF_LINE: Record<Line, string> = {
  13: AFFAIRS_DETAIL_L13_NONE,
  14: AFFAIRS_DETAIL_L14_NONE,
  15: AFFAIRS_DETAIL_L15_NONE,
  16: AFFAIRS_DETAIL_L16_NONE,
  17: AFFAIRS_DETAIL_L17_NONE,
  18: AFFAIRS_DETAIL_L18_NONE,
  19: AFFAIRS_DETAIL_L19_NONE,
  20: AFFAIRS_DETAIL_L20_NONE,
  21: AFFAIRS_DETAIL_L21_NONE,
  22: AFFAIRS_DETAIL_L22_NONE,
  23: AFFAIRS_DETAIL_L23_NONE,
  24: AFFAIRS_DETAIL_L24_NONE,
  25: AFFAIRS_DETAIL_L25_NONE,
  26: AFFAIRS_DETAIL_L26_NONE,
  27: AFFAIRS_DETAIL_L27_NONE,
  28: AFFAIRS_DETAIL_L28_NONE,
};
const ROW_OF_LINE: Record<Line, string> = {
  13: AFFAIRS_DETAIL_L13_ROW,
  14: AFFAIRS_DETAIL_L14_ROW,
  15: AFFAIRS_DETAIL_L15_ROW,
  16: AFFAIRS_DETAIL_L16_ROW,
  17: AFFAIRS_DETAIL_L17_ROW,
  18: AFFAIRS_DETAIL_L18_ROW,
  19: AFFAIRS_DETAIL_L19_ROW,
  20: AFFAIRS_DETAIL_L20_ROW,
  21: AFFAIRS_DETAIL_L21_ROW,
  22: AFFAIRS_DETAIL_L22_ROW,
  23: AFFAIRS_DETAIL_L23_ROW,
  24: AFFAIRS_DETAIL_L24_ROW,
  25: AFFAIRS_DETAIL_L25_ROW,
  26: AFFAIRS_DETAIL_L26_ROW,
  27: AFFAIRS_DETAIL_L27_ROW,
  28: AFFAIRS_DETAIL_L28_ROW,
};
/** The line whose rows tick Other beside words of their own; the one whose rows give a last 4 */
const OTHER_OF_LINE: Partial<Record<Line, string>> = { 20: AFFAIRS_DETAIL_L20_OTHER };
const LAST_4_OF_LINE: Partial<Record<Line, string>> = { 20: AFFAIRS_DETAIL_L20_LAST_4 };
/** Line 27's form-wide connection boxes, each ticked or absent (R-19) */
const L27_TICK_KEYS = [
  'l27_sole_proprietor',
  'l27_llc',
  'l27_partner',
  'l27_officer',
  'l27_owner',
] as const;
/** The one cell whose cap counts its words trimmed, as its box prints them (Ruling 4gii-9) */
const TRIMMED = 'l20_rows.other_text';

/** Line 27's EIN: nine ASCII digits, bare or as the step's NN-NNNNNNN (`is_ein_shaped`, R-21) */
export function isEinShaped(value: unknown): boolean {
  return typeof value === 'string' && /^[0-9]{2}-?[0-9]{7}$/.test(value);
}

/** A row gives a cell: more than spaces. No line here judges a state or a ZIP (FR-STATE, PF-2) */
function given(row: AffairsRow, cell: string): boolean {
  return !blank(row[cell]);
}

function gates(answers: PropertyAffairs): string[] {
  return LINES.filter((line) => answers[`l${line}_answer`] == null).map(
    (line) => GATE_OF_LINE[line]
  );
}

/** A Yes line's details, each at most once: no row, unfinished rows, Other, date, amount, last 4 */
function lineDetails(line: Line, answers: PropertyAffairs): string[] {
  const list: PropertyList = `l${line}_rows`;
  const rows = counted(answers[list]);
  if (rows.length === 0) return [NONE_OF_LINE[line]];
  const cells = PROPERTY_LIST_CELLS[list];
  const details: string[] = [];
  const unfinished = rows.some((row) =>
    AFFAIRS_REQUIRED_CELLS[list].some((group) => !group.some((cell) => given(row, cell)))
  );
  if (unfinished) details.push(ROW_OF_LINE[line]);
  const other = OTHER_OF_LINE[line];
  if (other && rows.some((row) => row.other === 'yes' && blank(row.other_text))) {
    details.push(other);
  }
  if (
    misshapen(
      rows,
      cells.filter((cell) => DATE_CELLS.has(cell)),
      isMmDdYyyy
    )
  ) {
    details.push(fill(AFFAIRS_DETAIL_DATE, { line: String(line) }));
  }
  if (
    misshapen(
      rows,
      cells.filter((cell) => AMOUNT_CELLS.has(cell)),
      isPlainAmount
    )
  ) {
    details.push(fill(AFFAIRS_DETAIL_AMOUNT, { line: String(line) }));
  }
  const last4 = LAST_4_OF_LINE[line];
  if (last4 && misshapen(rows, ['last_4'], isLast4)) details.push(last4);
  return details;
}

/**
 * Line 27's details, each at most once (Ruling 4gii-10): its connection boxes when none is ticked
 * (G7), then its rows' own, then an EIN the form can't print (R-21). The server alone adds an EIN
 * that is the filer's own SSN or ITIN (G14).
 */
function lineTwentySevenDetails(answers: PropertyAffairs): string[] {
  const ticked = L27_TICK_KEYS.some((key) => answers[key] === 'yes');
  const details = ticked ? [] : [AFFAIRS_DETAIL_L27_BOXES];
  details.push(...lineDetails(27, answers));
  if (misshapen(counted(answers.l27_rows), ['ein'], isEinShaped)) {
    details.push(AFFAIRS_DETAIL_L27_EIN);
  }
  return details;
}

/**
 * Each text past its box's cap in a row that prints, in the server's words and order: by line,
 * then row, then cell, each row numbered by its place among the counted rows (DIG-560; a legend
 * on screen numbers every row held, G16 (a)). Only a labelled cell is counted, and line 20's Other
 * words only beside a ticked Other, trimmed (Ruling 4gii-9); every other cell is counted as stored
 * (DIG-564). The server's `len(value) > cap` counts characters, as `Array.from` does.
 */
function tooLongDetails(answers: PropertyAffairs): string[] {
  const details: string[] = [];
  for (const line of LINES) {
    if (answers[`l${line}_answer`] !== 'yes') continue;
    const list: PropertyList = `l${line}_rows`;
    counted(answers[list]).forEach((row, index) => {
      for (const cell of PROPERTY_LIST_CELLS[list]) {
        const key = `${list}.${cell}`;
        const value = row[cell];
        if (!(key in AFFAIRS_CELL_LABELS) || typeof value !== 'string') continue;
        if (cell === 'other_text' && row.other !== 'yes') continue;
        const text = key === TRIMMED ? value.trim() : value;
        if (Array.from(text).length <= AFFAIRS_TEXT_LIMITS[key]) continue;
        details.push(
          fill(PETITION_DETAIL_TOO_LONG_ROW, {
            label: AFFAIRS_CELL_LABELS[key],
            noun: AFFAIRS_ROW_NOUNS[list],
            n: String(index + 1),
            forms: 'Form 107',
          })
        );
      }
    });
  }
  return details;
}

/** The first line Continue waits for, in Complete's words, or null (a detail never holds it) */
export function propertyGate(answers: PropertyAffairs): string | null {
  return gates(answers)[0] ?? null;
}

/** Every gate, then each Yes line's details, then each text past its cap, in Complete's order */
export function openPropertyGaps(answers: PropertyAffairs): string[] {
  const open = gates(answers);
  for (const line of LINES) {
    if (answers[`l${line}_answer`] !== 'yes') continue;
    open.push(...(line === 27 ? lineTwentySevenDetails(answers) : lineDetails(line, answers)));
  }
  open.push(...tooLongDetails(answers));
  return open;
}
