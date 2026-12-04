// The business-day rule Form 103A's dates are checked against. The browser's copy
// of backend/apps/intake/business_days.py: businessDayCases.json holds both to the
// same answers. It imports nothing, so E2E can import it. Dates are ISO
// YYYY-MM-DD and every calculation is UTC, so a clock change moves nothing.

export type BusinessDayProblem = {
  kind: 'weekend' | 'holiday' | 'observed';
  name: string;
};

const DAY_MS = 86400000;

function pad(n: number): string {
  return String(n).padStart(2, '0');
}

function toTime(iso: string): number {
  const [y, m, d] = iso.split('-').map(Number);
  return Date.UTC(y, m - 1, d);
}

function toIso(time: number): string {
  const date = new Date(time);
  return `${date.getUTCFullYear()}-${pad(date.getUTCMonth() + 1)}-${pad(date.getUTCDate())}`;
}

export function addDays(iso: string, days: number): string {
  return toIso(toTime(iso) + days * DAY_MS);
}

function nthWeekday(year: number, month: number, weekday: number, n: number): string {
  const first = Date.UTC(year, month - 1, 1);
  const offset = (weekday - new Date(first).getUTCDay() + 7) % 7;
  return toIso(first + (offset + 7 * (n - 1)) * DAY_MS);
}

function lastMonday(year: number, month: number): string {
  const last = Date.UTC(year, month, 0);
  const back = (new Date(last).getUTCDay() - 1 + 7) % 7;
  return toIso(last - back * DAY_MS);
}

export function holidays(year: number): Record<string, string> {
  const y = String(year);
  return {
    [`${y}-01-01`]: "New Year's Day",
    [nthWeekday(year, 1, 1, 3)]: 'the Birthday of Martin Luther King, Jr.',
    [nthWeekday(year, 2, 1, 3)]: "Washington's Birthday",
    [lastMonday(year, 5)]: 'Memorial Day',
    [`${y}-06-19`]: 'Juneteenth National Independence Day',
    [`${y}-07-04`]: 'Independence Day',
    [nthWeekday(year, 9, 1, 1)]: 'Labor Day',
    [nthWeekday(year, 10, 1, 2)]: 'Columbus Day',
    [`${y}-11-11`]: 'Veterans Day',
    [nthWeekday(year, 11, 4, 4)]: 'Thanksgiving Day',
    [`${y}-12-25`]: 'Christmas Day',
  };
}

export function whyNotBusinessDay(iso: string): BusinessDayProblem | null {
  const weekday = new Date(toTime(iso)).getUTCDay();
  if (weekday === 6) return { kind: 'weekend', name: 'Saturday' };
  if (weekday === 0) return { kind: 'weekend', name: 'Sunday' };
  const year = Number(iso.slice(0, 4));
  const own = holidays(year);
  if (iso in own) return { kind: 'holiday', name: own[iso] };
  // Read a year ahead: January 1 on a Saturday is observed on December 31.
  for (const y of [year, year + 1]) {
    for (const [holiday, name] of Object.entries(holidays(y))) {
      const day = new Date(toTime(holiday)).getUTCDay();
      if (day === 6 && iso === addDays(holiday, -1)) return { kind: 'observed', name };
      if (day === 0 && iso === addDays(holiday, 1)) return { kind: 'observed', name };
    }
  }
  return null;
}

export function nextBusinessDay(iso: string): string {
  let day = iso;
  while (whyNotBusinessDay(day) !== null) day = addDays(day, 1);
  return day;
}

export function firstBusinessDayFrom(todayIso: string, days: number): string {
  const result = nextBusinessDay(addDays(todayIso, days));
  if (result > addDays(todayIso, 120)) {
    throw new Error('The first business day is more than 120 days away.');
  }
  return result;
}
