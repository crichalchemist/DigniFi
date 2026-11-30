import {
  AFFAIRS_DETAIL_AMOUNT,
  AFFAIRS_DETAIL_DATE,
  AFFAIRS_DETAIL_L10_NONE,
  AFFAIRS_DETAIL_L10_ROW,
  AFFAIRS_DETAIL_L11_LAST_4,
  AFFAIRS_DETAIL_L11_NONE,
  AFFAIRS_DETAIL_L11_ROW,
  AFFAIRS_DETAIL_L12_NONE,
  AFFAIRS_DETAIL_L2_NONE,
  AFFAIRS_DETAIL_L2_ROW,
  AFFAIRS_DETAIL_L4_NONE,
  AFFAIRS_DETAIL_L5_NONE,
  AFFAIRS_DETAIL_L5_ROW,
  AFFAIRS_DETAIL_L6_NONE,
  AFFAIRS_DETAIL_L6_OTHER,
  AFFAIRS_DETAIL_L6_ROW,
  AFFAIRS_DETAIL_L7_NONE,
  AFFAIRS_DETAIL_L7_ROW,
  AFFAIRS_DETAIL_L8_NONE,
  AFFAIRS_DETAIL_L8_ROW,
  AFFAIRS_DETAIL_L9_NONE,
  AFFAIRS_DETAIL_L9_ROW,
  AFFAIRS_GATE_L10,
  AFFAIRS_GATE_L11,
  AFFAIRS_GATE_L12,
  AFFAIRS_GATE_L2,
  AFFAIRS_GATE_L4,
  AFFAIRS_GATE_L5,
  AFFAIRS_GATE_L6,
  AFFAIRS_GATE_L6_STALE,
  AFFAIRS_GATE_L7,
  AFFAIRS_GATE_L8,
  AFFAIRS_GATE_L9,
  PETITION_DETAIL_TOO_LONG_ROW,
} from '../../../../constants/copy';
import { AFFAIRS_CELL_LABELS, AFFAIRS_TEXT_LIMITS } from '../../../../constants/affairsLimits';
import type { AffairsRow, FinancialAffairs } from '../../../../types/api';
import { fill } from '../assets/assetGaps';
import { isBlankPetitionRow } from '../petition/petitionGaps';

/**
 * Step 10's copy of `affairs_step_gaps` (apps/intake/affairs.py, PD §4.1): the gates Continue
 * waits for and the details a Yes leaves open, in Complete's order and words. A typed text stops at
 * its box's cap (`maxLength`), but a pick on lines 6-8 writes text past it, so the server's length
 * rule is copied too (FR-PICK-CAP). The browser can't run check(), so a text within its cap that
 * its box still refuses is named on Review alone. test_affairs_frontend_copy.py pins the tables to
 * the server's, and both sides run affairsGapCases.json (its too-long cases are length cases only).
 * propertyGaps.ts copies these rules for step 11: a rule change goes in both copies (PF-84).
 */

/** Every FinancialAffairsAnswers key the step sends, in line order (the server stamps l4_year) */
export const AFFAIRS_KEYS = [
  'l2_answer',
  'l2_rows',
  'l4_answer',
  'l4_current_wages',
  'l4_current_business',
  'l4_last_wages',
  'l4_last_business',
  'l4_prior_wages',
  'l4_prior_business',
  'l5_answer',
  'l5_current_rows',
  'l5_last_rows',
  'l5_prior_rows',
  'l6_answer',
  'l6_branch',
  'l6_rows',
  'l7_answer',
  'l7_rows',
  'l8_answer',
  'l8_rows',
  'l9_answer',
  'l9_rows',
  'l10_answer',
  'l10_rows',
  'l11_answer',
  'l11_rows',
  'l12_answer',
  'l12_statement',
] as const;

export type AffairsList =
  | 'l2_rows'
  | 'l5_current_rows'
  | 'l5_last_rows'
  | 'l5_prior_rows'
  | 'l6_rows'
  | 'l7_rows'
  | 'l8_rows'
  | 'l9_rows'
  | 'l10_rows'
  | 'l11_rows';

/** Step 11's lists, Form 107 lines 13-28, as PropertyAffairsAnswers stores them */
export type PropertyList =
  | 'l13_rows'
  | 'l14_rows'
  | 'l15_rows'
  | 'l16_rows'
  | 'l17_rows'
  | 'l18_rows'
  | 'l19_rows'
  | 'l20_rows'
  | 'l21_rows'
  | 'l22_rows'
  | 'l23_rows'
  | 'l24_rows'
  | 'l25_rows'
  | 'l26_rows'
  | 'l27_rows'
  | 'l28_rows';

/** Every Form 107 row list of both steps (the two records' list names are disjoint) */
export type Form107List = AffairsList | PropertyList;

/** Each list's cells, as FinancialAffairsAnswers.LIST_CELLS stores them */
export const AFFAIRS_LIST_CELLS: Record<AffairsList | 'l12_statement', readonly string[]> = {
  l2_rows: ['street', 'street_2', 'city', 'state', 'zip', 'from', 'to'],
  l5_current_rows: ['source', 'amount'],
  l5_last_rows: ['source', 'amount'],
  l5_prior_rows: ['source', 'amount'],
  l6_rows: [
    'debt_id',
    'name',
    'street',
    'street_2',
    'city',
    'state',
    'zip',
    'date_1',
    'date_2',
    'date_3',
    'paid',
    'owed',
    'mortgage',
    'car',
    'credit_card',
    'loan',
    'vendors',
    'other',
    'other_text',
  ],
  l7_rows: [
    'debt_id',
    'name',
    'street',
    'street_2',
    'city',
    'state',
    'zip',
    'date_1',
    'date_2',
    'date_3',
    'paid',
    'owed',
    'reason',
  ],
  l8_rows: [
    'debt_id',
    'name',
    'street',
    'street_2',
    'city',
    'state',
    'zip',
    'date_1',
    'date_2',
    'date_3',
    'paid',
    'owed',
    'reason',
  ],
  l9_rows: [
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
  l10_rows: [
    'name',
    'street',
    'street_2',
    'city',
    'state',
    'zip',
    'property',
    'date',
    'value',
    'repossessed',
    'foreclosed',
    'garnished',
    'attached',
  ],
  l11_rows: [
    'name',
    'street',
    'street_2',
    'city',
    'state',
    'zip',
    'action',
    'date',
    'amount',
    'last_4',
  ],
  l12_statement: ['text'],
};

/** Each list's rows named by line and number in a too-long note, never by a typed name (R-22) */
// DRAFT: counsel C-41
export const AFFAIRS_ROW_NOUNS: Record<Form107List, string> = {
  l2_rows: 'earlier address',
  l5_current_rows: 'income source',
  l5_last_rows: 'income source',
  l5_prior_rows: 'income source',
  l6_rows: 'creditor',
  l7_rows: 'insider payment',
  l8_rows: 'payment',
  l9_rows: 'case',
  l10_rows: 'property',
  l11_rows: 'action',
  l13_rows: 'gift',
  l14_rows: 'gift',
  l15_rows: 'loss',
  l16_rows: 'payment',
  l17_rows: 'payment',
  l18_rows: 'transfer',
  l19_rows: 'transfer',
  l20_rows: 'account',
  l21_rows: 'safe deposit box',
  l22_rows: 'storage unit',
  l23_rows: 'property',
  l24_rows: 'site',
  l25_rows: 'site',
  l26_rows: 'case',
  l27_rows: 'business',
  l28_rows: 'financial statement',
};

/** The boxes each row needs (R-23, G8); each inner list is "any one of", and no address is one */
export const AFFAIRS_REQUIRED_CELLS: Record<Form107List, readonly (readonly string[])[]> = {
  l2_rows: [['street'], ['city'], ['state'], ['zip'], ['from'], ['to']],
  l5_current_rows: [['source'], ['amount']],
  l5_last_rows: [['source'], ['amount']],
  l5_prior_rows: [['source'], ['amount']],
  l6_rows: [['name'], ['date_1', 'date_2', 'date_3'], ['paid']],
  l7_rows: [['name'], ['date_1', 'date_2', 'date_3'], ['paid']],
  l8_rows: [['name'], ['date_1', 'date_2', 'date_3'], ['paid']],
  l9_rows: [['case_title'], ['status']],
  l10_rows: [['property'], ['name'], ['date'], ['value']],
  l11_rows: [['name'], ['action'], ['date'], ['amount']],
  l13_rows: [['description'], ['name'], ['date_1', 'date_2'], ['value_1', 'value_2']],
  l14_rows: [['description'], ['name'], ['date_1', 'date_2'], ['value_1', 'value_2']],
  l15_rows: [['description'], ['date'], ['value']],
  l16_rows: [['name'], ['date_1', 'date_2'], ['amount_1', 'amount_2']],
  l17_rows: [['name'], ['date_1', 'date_2'], ['amount_1', 'amount_2']],
  l18_rows: [['name'], ['description'], ['date']],
  l19_rows: [['trust'], ['description'], ['date']],
  l20_rows: [['name'], ['date'], ['balance']],
  l21_rows: [['name'], ['contents']],
  l22_rows: [['name'], ['contents']],
  l23_rows: [['name'], ['description'], ['value']],
  l24_rows: [['site_name'], ['unit_name'], ['date']],
  l25_rows: [['site_name'], ['unit_name'], ['date']],
  l26_rows: [['case_title'], ['status']],
  l27_rows: [['name'], ['from']],
  l28_rows: [['name'], ['date']],
};

type AffairsGap = { message: string; kind: 'gate' | 'detail' };

const LINES = [2, 4, 5, 6, 7, 8, 9, 10, 11, 12] as const;
type Line = (typeof LINES)[number];

const GATE_OF_LINE: Record<Line, string> = {
  2: AFFAIRS_GATE_L2,
  4: AFFAIRS_GATE_L4,
  5: AFFAIRS_GATE_L5,
  6: AFFAIRS_GATE_L6,
  7: AFFAIRS_GATE_L7,
  8: AFFAIRS_GATE_L8,
  9: AFFAIRS_GATE_L9,
  10: AFFAIRS_GATE_L10,
  11: AFFAIRS_GATE_L11,
  12: AFFAIRS_GATE_L12,
};
const NONE_OF_LINE: Record<Line, string> = {
  2: AFFAIRS_DETAIL_L2_NONE,
  4: AFFAIRS_DETAIL_L4_NONE,
  5: AFFAIRS_DETAIL_L5_NONE,
  6: AFFAIRS_DETAIL_L6_NONE,
  7: AFFAIRS_DETAIL_L7_NONE,
  8: AFFAIRS_DETAIL_L8_NONE,
  9: AFFAIRS_DETAIL_L9_NONE,
  10: AFFAIRS_DETAIL_L10_NONE,
  11: AFFAIRS_DETAIL_L11_NONE,
  12: AFFAIRS_DETAIL_L12_NONE,
};
type RowLine = Exclude<Line, 4 | 12>;
const LISTS_OF_LINE: Record<RowLine, readonly AffairsList[]> = {
  2: ['l2_rows'],
  5: ['l5_current_rows', 'l5_last_rows', 'l5_prior_rows'],
  6: ['l6_rows'],
  7: ['l7_rows'],
  8: ['l8_rows'],
  9: ['l9_rows'],
  10: ['l10_rows'],
  11: ['l11_rows'],
};
const ROW_OF_LINE: Record<RowLine, string> = {
  2: AFFAIRS_DETAIL_L2_ROW,
  5: AFFAIRS_DETAIL_L5_ROW,
  6: AFFAIRS_DETAIL_L6_ROW,
  7: AFFAIRS_DETAIL_L7_ROW,
  8: AFFAIRS_DETAIL_L8_ROW,
  9: AFFAIRS_DETAIL_L9_ROW,
  10: AFFAIRS_DETAIL_L10_ROW,
  11: AFFAIRS_DETAIL_L11_ROW,
};
const L4_AMOUNT_KEYS = [
  'l4_current_wages',
  'l4_current_business',
  'l4_last_wages',
  'l4_last_business',
  'l4_prior_wages',
  'l4_prior_business',
] as const;
export const DATE_CELLS = new Set(['from', 'to', 'date_1', 'date_2', 'date_3', 'date']);
export const AMOUNT_CELLS = new Set([
  'paid',
  'owed',
  'amount',
  'value',
  'value_1',
  'value_2',
  'amount_1',
  'amount_2',
  'balance',
]);
const DAYS_IN_MONTH = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];

export const blank = (value: unknown) => typeof value !== 'string' || value.trim() === '';

/** A real calendar date written MM/DD/YYYY: the server's `is_mm_dd_yyyy` (strptime) */
export function isMmDdYyyy(value: string): boolean {
  const match = /^(\d{2})\/(\d{2})\/(\d{4})$/.exec(value);
  if (!match) return false;
  const [month, day, year] = [Number(match[1]), Number(match[2]), Number(match[3])];
  if (year < 1 || month < 1 || month > 12 || day < 1) return false;
  const leap = year % 4 === 0 && (year % 100 !== 0 || year % 400 === 0);
  return day <= (month === 2 && leap ? 29 : DAYS_IN_MONTH[month - 1]);
}

/** ASCII digits with at most two places, under $10,000,000,000: the server's `is_plain_amount` */
export function isPlainAmount(value: string): boolean {
  return /^[0-9]+(\.[0-9]{1,2})?$/.test(value) && Number(value) < 1e10;
}

/** Four ASCII digits: the server's `is_last_4` */
export function isLast4(value: string): boolean {
  return /^[0-9]{4}$/.test(value);
}

/** Form 107 line 6's question from Form 101 line 16: the server's `branch_of` */
function branchOf(debtNature: string | null): 'consumer' | 'other' | null {
  if (debtNature === 'consumer') return 'consumer';
  if (debtNature === 'business' || debtNature === 'neither') return 'other';
  return null;
}

/** Line 6 was answered for the question line 16 now asks (R-5) */
function line6Matches(answers: FinancialAffairs, debtNature: string | null): boolean {
  const branch = branchOf(debtNature);
  return branch !== null && answers.l6_branch === branch;
}

function lineIsYes(line: Line, answers: FinancialAffairs, debtNature: string | null): boolean {
  if (answers[`l${line}_answer`] !== 'yes') return false;
  return line !== 6 || line6Matches(answers, debtNature);
}

/** The rows that hold more than spaces in a cell the filer typed (not the browser's own keys) */
export function counted(rows: AffairsRow[] | null | undefined): AffairsRow[] {
  return (rows ?? []).filter((row) => !isBlankPetitionRow(row));
}

/** A row gives a cell: more than spaces, and on line 2 a state of two letters (Ruling PF-2) */
function given(list: AffairsList, row: AffairsRow, cell: string): boolean {
  if (list === 'l2_rows' && cell === 'state') return /^\p{L}{2}$/u.test((row.state ?? '').trim());
  return !blank(row[cell]);
}

export function misshapen(
  rows: AffairsRow[],
  cells: Iterable<string>,
  shaped: (value: string) => boolean
): boolean {
  const names = [...cells];
  return rows.some((row) =>
    names.some((cell) => !blank(row[cell]) && !shaped(row[cell] as string))
  );
}

function gates(answers: FinancialAffairs, debtNature: string | null): string[] {
  const open: string[] = [];
  for (const line of LINES) {
    if (line === 6) {
      // P2: no line 16 answer, no line 6 question; B51: an answer for the other question
      if (branchOf(debtNature) === null) continue;
      if (answers.l6_answer == null) open.push(AFFAIRS_GATE_L6);
      else if (!line6Matches(answers, debtNature)) open.push(AFFAIRS_GATE_L6_STALE);
    } else if (answers[`l${line}_answer`] == null) {
      open.push(GATE_OF_LINE[line]);
    }
  }
  return open;
}

function lineDetails(line: Line, answers: FinancialAffairs): string[] {
  if (line === 4) {
    const amounts = L4_AMOUNT_KEYS.map((key) => answers[key]);
    if (amounts.every(blank)) return [AFFAIRS_DETAIL_L4_NONE];
    if (amounts.some((a) => !blank(a) && !isPlainAmount(a as string))) {
      return [fill(AFFAIRS_DETAIL_AMOUNT, { line: '4' })];
    }
    return [];
  }
  if (line === 12) return counted(answers.l12_statement).length ? [] : [AFFAIRS_DETAIL_L12_NONE];

  const lists = LISTS_OF_LINE[line].map((list) => ({ list, rows: counted(answers[list]) }));
  const rows = lists.flatMap(({ rows }) => rows);
  if (rows.length === 0) return [NONE_OF_LINE[line]];
  const cells = new Set(lists.flatMap(({ list }) => AFFAIRS_LIST_CELLS[list]));
  const details: string[] = [];
  const unfinished = lists.some(({ list, rows }) =>
    rows.some((row) =>
      AFFAIRS_REQUIRED_CELLS[list].some((group) => !group.some((cell) => given(list, row, cell)))
    )
  );
  if (unfinished) details.push(ROW_OF_LINE[line]);
  if (line === 6 && rows.some((row) => row.other === 'yes' && blank(row.other_text))) {
    details.push(AFFAIRS_DETAIL_L6_OTHER);
  }
  if (
    misshapen(
      rows,
      [...cells].filter((cell) => DATE_CELLS.has(cell)),
      isMmDdYyyy
    )
  ) {
    details.push(fill(AFFAIRS_DETAIL_DATE, { line: String(line) }));
  }
  if (
    misshapen(
      rows,
      [...cells].filter((cell) => AMOUNT_CELLS.has(cell)),
      isPlainAmount
    )
  ) {
    details.push(fill(AFFAIRS_DETAIL_AMOUNT, { line: String(line) }));
  }
  if (line === 11 && misshapen(rows, ['last_4'], isLast4)) details.push(AFFAIRS_DETAIL_L11_LAST_4);
  return details;
}

/**
 * Each text past its box's cap in a row that prints, in the server's words and order: by list in
 * line order, then row, then cell, each row numbered by its place among the counted rows, as the server numbers it (DIG-560). Only a labelled cell
 * is counted, and line 6's Other words only beside a ticked Other (`affairs.measured_cells`). The
 * server's `len(value) > cap` counts characters, as `Array.from` does, untrimmed.
 */
function tooLongDetails(answers: FinancialAffairs, debtNature: string | null): string[] {
  const details: string[] = [];
  for (const line of LINES) {
    if (line === 4 || line === 12 || !lineIsYes(line, answers, debtNature)) continue;
    for (const list of LISTS_OF_LINE[line]) {
      counted(answers[list]).forEach((row, index) => {
        for (const cell of AFFAIRS_LIST_CELLS[list]) {
          const key = `${list}.${cell}`;
          const value = row[cell];
          if (!(key in AFFAIRS_CELL_LABELS) || typeof value !== 'string') continue;
          if (cell === 'other_text' && row.other !== 'yes') continue;
          if (Array.from(value).length <= AFFAIRS_TEXT_LIMITS[key]) continue;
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
  }
  return details;
}

/** The first line Continue waits for, in Complete's words, or null (a detail never holds it) */
export function affairsGate(answers: FinancialAffairs, debtNature: string | null): string | null {
  return gates(answers, debtNature)[0] ?? null;
}

/** Every gate, then each Yes line's details, then each text past its cap, in Complete's order */
export function openAffairsGaps(
  answers: FinancialAffairs,
  debtNature: string | null
): AffairsGap[] {
  const open: AffairsGap[] = gates(answers, debtNature).map((message) => ({
    message,
    kind: 'gate',
  }));
  for (const line of LINES) {
    if (!lineIsYes(line, answers, debtNature)) continue;
    for (const message of lineDetails(line, answers)) open.push({ message, kind: 'detail' });
  }
  for (const message of tooLongDetails(answers, debtNature)) open.push({ message, kind: 'detail' });
  return open;
}
