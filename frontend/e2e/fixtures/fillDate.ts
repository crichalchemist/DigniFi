/**
 * The fill date, as the server counts it: today in America/Chicago (R-33). A journey types its
 * Form 107 dates and its months so far from this day, never from the UTC day `Date.now()` gives,
 * which is already tomorrow on a Chicago evening (CODE-11).
 */

import { firstBusinessDayFrom } from '../../src/pages/filingFee/businessDays';

/** Today in America/Chicago, read from the time zone's own calendar parts (month 1 is January) */
export function chicagoToday(now: Date = new Date()): { year: number; month: number; day: number } {
  const parts = new Intl.DateTimeFormat('en-US', {
    timeZone: 'America/Chicago',
    year: 'numeric',
    month: 'numeric',
    day: 'numeric',
  }).formatToParts(now);
  const part = (type: 'year' | 'month' | 'day') =>
    Number(parts.find((candidate) => candidate.type === type)?.value);
  return { year: part('year'), month: part('month'), day: part('day') };
}

/**
 * The first business day on or after Chicago's day plus `days`, as MM/DD/YYYY: the date a journey
 * types for a Form 103A payment (R-9). It uses the Filing fee step's own rule, and throws past +120 days.
 */
export function businessDayAfter(days: number, now: Date = new Date()): string {
  const { year, month, day } = chicagoToday(now);
  const today = `${year}-${String(month).padStart(2, '0')}-${String(day).padStart(2, '0')}`;
  const [y, m, d] = firstBusinessDayFrom(today, days).split('-');
  return `${m}/${d}/${y}`;
}

/** The Chicago day `days` days before today, as MM/DD/YYYY: worked in UTC from Chicago's parts */
export function daysBefore(days: number, now: Date = new Date()): string {
  const { year, month, day } = chicagoToday(now);
  const date = new Date(Date.UTC(year, month - 1, day - days));
  const mm = String(date.getUTCMonth() + 1).padStart(2, '0');
  const dd = String(date.getUTCDate()).padStart(2, '0');
  return `${mm}/${dd}/${date.getUTCFullYear()}`;
}
