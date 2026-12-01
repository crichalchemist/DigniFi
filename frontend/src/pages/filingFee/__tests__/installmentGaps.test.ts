/**
 * Form 103A's schedule, checked on the page (forms step 4h)
 *
 * The page holds Continue with the same reason, beside the same row, that the server's PUT and
 * Form 103A's card give (H2, H3). One case file, run here and by the server
 * (backend/apps/intake/tests/test_installments.py), holds the two checks to the same sentences.
 */

import { describe, it, expect } from 'vitest';
import raw from '../installmentGapCases.json?raw';
import { firstBusinessDayFrom } from '../businessDays';
import { scheduleGaps, sentInstallments, type InstallmentRow } from '../installmentGaps';
import type { FeeInstallment } from '../../../types/api';

interface Case {
  name: string;
  fill_date: string;
  fee: string | null;
  rows: FeeInstallment[];
  gaps: { row: number | null; message: string }[];
  server_only?: true;
}
interface Cases {
  cases: Case[];
  blank_rows: { row: Partial<FeeInstallment>; blank: boolean }[];
}
const { cases, blank_rows: blankRows }: Cases = JSON.parse(raw);

/** An ISO day as the filer types it */
function typed(iso: string): string {
  const [year, month, day] = iso.split('-');
  return `${month}/${day}/${year}`;
}

describe("Form 103A's schedule check", () => {
  it('every schedule case gives the same gaps in the browser', () => {
    const run = cases.filter((c) => !c.server_only);
    expect(run.length).toBeGreaterThan(0);
    for (const c of run) {
      expect(scheduleGaps(c.rows, c.fill_date, c.fee), c.name).toEqual(c.gaps);
    }
  });

  it("skips only the two cases the page can't send", () => {
    // The page stops at four rows and offers "With the filing of the petition" on payment 1 only
    expect(cases.filter((c) => c.server_only).map((c) => c.name)).toEqual([
      'server only: five payments',
      'server only: with the petition on payment 2',
    ]);
  });

  it("drops exactly the shared file's blank rows", () => {
    expect(blankRows.length).toBeGreaterThan(0);
    for (const entry of blankRows) {
      const { sent } = sentInstallments([{ _key: 'k', ...entry.row }]);
      expect(sent === null, JSON.stringify(entry.row)).toBe(entry.blank);
    }
  });

  it('drops a blank row and every browser-only key, trims what it sends, and gives null when no row is left', () => {
    const rows: InstallmentRow[] = [
      { _key: 'loaded-0', amount: ' 84.50', on: 'with_petition' },
      { _key: 'new-1', amount: '', on: '' },
      { _key: 'new-2', amount: '84.50 ', on: ' 10/23/2026' },
    ];
    expect(sentInstallments(rows)).toEqual({
      sent: [
        { amount: '84.50', on: 'with_petition' },
        { amount: '84.50', on: '10/23/2026' },
      ],
      keys: ['loaded-0', 'new-2'],
    });
    // Payment 1 with no "when" chosen keeps its "on" left out, so the check can tell it apart
    // from "On or before this date" with no date (R-11)
    expect(sentInstallments([{ _key: 'new-0', amount: '338.00' }]).sent).toEqual([
      { amount: '338.00' },
    ]);
    expect(sentInstallments([{ _key: 'new-0', amount: '338.00', on: '' }]).sent).toEqual([
      { amount: '338.00', on: '' },
    ]);
    expect(
      sentInstallments([
        { _key: 'new-0', amount: ' ' },
        { _key: 'new-1', amount: '', on: '' },
      ])
    ).toEqual({ sent: null, keys: [] });
  });

  it("the journeys' schedules pass the check on any fill date", () => {
    // R1-16: the E2E journeys type these from the day they run (owner H5)
    for (const today of ['2026-11-19', '2026-12-06', '2026-12-18', '2027-01-11', '2027-06-11']) {
      const andres: FeeInstallment[] = [
        { amount: '84.50', on: 'with_petition' },
        ...[7, 14, 21].map((days) => ({
          amount: '84.50',
          on: typed(firstBusinessDayFrom(today, days)),
        })),
      ];
      const deshawn: FeeInstallment[] = [14, 28, 42, 56].map((days) => ({
        amount: '84.50',
        on: typed(firstBusinessDayFrom(today, days)),
      }));
      expect(scheduleGaps(andres, today, '338.00'), `Andrés on ${today}`).toEqual([]);
      expect(scheduleGaps(deshawn, today, '338.00'), `DeShawn on ${today}`).toEqual([]);
    }
  });
});
