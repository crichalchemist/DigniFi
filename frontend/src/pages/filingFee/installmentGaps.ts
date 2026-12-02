// Form 103A's payment schedule, checked against the form's own limits: the page's copy of
// backend/apps/intake/installments.py, held to the same filled sentences by
// installmentGapCases.json. The page runs it on every change and holds Continue while a gap
// stands (H3); the server runs its copy in the PUT and again at every prepare (H2). The server's
// two checks that only an API client can meet have no branch here: the page never sends a fifth
// row, and a petition choice past payment 1 reads as a date that isn't MM/DD/YYYY. Dates compare
// as ISO strings and money as whole cents, and the browser clock is never read: the server sends
// the day (fill_date) and the fee.

import {
  FEE_BUSINESS_DAY_HOLIDAY,
  FEE_BUSINESS_DAY_OBSERVED,
  FEE_BUSINESS_DAY_WEEKEND,
  FEE_NO_FEE,
  FEE_ROW_AMOUNT_MISSING,
  FEE_ROW_AMOUNT_SHAPE,
  FEE_ROW_AMOUNT_ZERO,
  FEE_ROW_DATE_LATE,
  FEE_ROW_DATE_MISSING,
  FEE_ROW_DATE_PAST,
  FEE_ROW_DATE_SHAPE,
  FEE_ROW_WHEN_MISSING,
  FEE_TOTAL_NOT_FEE,
} from '../../constants/copy';
import type { FeeInstallment } from '../../types/api';
import {
  blank,
  isMmDdYyyy,
  isPlainAmount,
} from '../../components/wizard/steps/affairs/affairsGaps';
import { fill } from '../../components/wizard/steps/assets/assetGaps';
import { formatFigure } from '../../components/wizard/steps/claims/linkedPayments';
import { addDays, whyNotBusinessDay } from './businessDays';

// One screen row. Payment 1's `on` is left out while neither "when" is chosen; `_key` is
// `loaded-<i>` for a loaded row and `new-<n>` from a counter in a ref for a new one
export type InstallmentRow = { _key: string; amount?: string; on?: string };

// `row` indexes the rows sent, from 0, or is null for the whole schedule
export type ScheduleGap = { row: number | null; message: string };

const WITH_PETITION = 'with_petition';

/**
 * The rows the page sends: a row with no amount and no date dropped, every browser-only key
 * dropped, and each amount and date trimmed. keys[i] is the `_key` of the screen row sent at i, so
 * a reason the server keys by row shows beside the right screen row.
 */
export function sentInstallments(rows: InstallmentRow[]): {
  sent: FeeInstallment[] | null;
  keys: string[];
} {
  const sent: FeeInstallment[] = [];
  const keys: string[] = [];
  for (const row of rows) {
    if (blank(row.amount) && blank(row.on)) continue;
    const amount = (row.amount ?? '').trim();
    // An `on` left out stays left out: on payment 1 it means no "when" is chosen yet (R-11)
    sent.push(row.on === undefined ? { amount } : { amount, on: row.on.trim() });
    keys.push(row._key);
  }
  return sent.length === 0 ? { sent: null, keys: [] } : { sent, keys };
}

/** A plain amount in whole cents, never a float: "84.5" is 8450 */
export function cents(amount: string): number {
  const [dollars, part = ''] = amount.split('.');
  return Number(dollars) * 100 + Number(part.padEnd(2, '0'));
}

/** Whole cents as the filer reads them in a sentence: 125300 is "$1,253.00" */
export function money(value: number): string {
  return `$${formatFigure(value / 100)}`;
}

/** MM/DD/YYYY, already checked, as YYYY-MM-DD */
function isoOf(typed: string): string {
  return `${typed.slice(6)}-${typed.slice(0, 2)}-${typed.slice(3, 5)}`;
}

function businessDayGap(typed: string, iso: string): string | null {
  const problem = whyNotBusinessDay(iso);
  if (problem === null) return null;
  if (problem.kind === 'weekend') {
    return fill(FEE_BUSINESS_DAY_WEEKEND, { date: typed, weekday: problem.name });
  }
  const shape = problem.kind === 'holiday' ? FEE_BUSINESS_DAY_HOLIDAY : FEE_BUSINESS_DAY_OBSERVED;
  const filled = fill(shape, { date: typed, holiday: problem.name });
  // A name that ends in a period ("…King, Jr.") takes the sentence's own (Ruling 4h-5)
  return filled.endsWith('..') ? filled.slice(0, -1) : filled;
}

/** The row's first gap in the form's order, as the server finds it, or null */
function firstGap(index: number, row: FeeInstallment, fillDate: string): string | null {
  const n = { n: String(index + 1) };
  const { amount, on } = row;
  if (!amount) return fill(FEE_ROW_AMOUNT_MISSING, n); // left out or ""
  if (!isPlainAmount(amount)) return fill(FEE_ROW_AMOUNT_SHAPE, n);
  if (cents(amount) === 0) return fill(FEE_ROW_AMOUNT_ZERO, n);
  if (on === WITH_PETITION && index === 0) return null;
  if (on === undefined && index === 0) return FEE_ROW_WHEN_MISSING;
  if (on === undefined || on === '') return fill(FEE_ROW_DATE_MISSING, n);
  // The shape first, so the business-day rule only ever reads a real date
  if (!isMmDdYyyy(on)) return fill(FEE_ROW_DATE_SHAPE, n);
  const iso = isoOf(on);
  if (iso < fillDate) return fill(FEE_ROW_DATE_PAST, n);
  if (iso > addDays(fillDate, 120)) return fill(FEE_ROW_DATE_LATE, n);
  return businessDayGap(on, iso);
}

/**
 * Every row's first gap, row by row; once none stands, no fee in force, or the total against the
 * entire fee. An empty schedule is no gap: it saves (H3).
 */
export function scheduleGaps(
  rows: FeeInstallment[],
  fillDate: string,
  fee: string | null
): ScheduleGap[] {
  if (rows.length === 0) return [];
  const gaps: ScheduleGap[] = [];
  rows.forEach((row, index) => {
    const message = firstGap(index, row, fillDate);
    if (message !== null) gaps.push({ row: index, message });
  });
  if (gaps.length > 0) return gaps;
  if (fee === null) return [{ row: null, message: FEE_NO_FEE }];
  const total = rows.reduce((sum, row) => sum + cents(row.amount), 0);
  if (total === cents(fee)) return [];
  return [
    {
      row: null,
      message: fill(FEE_TOTAL_NOT_FEE, { total: money(total), fee: money(cents(fee)) }),
    },
  ];
}
