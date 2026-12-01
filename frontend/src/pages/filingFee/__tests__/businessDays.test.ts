import { describe, it, expect } from 'vitest';
import raw from '../businessDayCases.json?raw';
import source from '../businessDays.ts?raw';
import {
  addDays,
  firstBusinessDayFrom,
  holidays,
  nextBusinessDay,
  whyNotBusinessDay,
} from '../businessDays';

interface Cases {
  why: { day: string; kind: string | null; name: string | null }[];
  next: { from: string; to: string }[];
  years: Record<string, Record<string, string>>;
}
const cases: Cases = JSON.parse(raw);

describe('the business-day rule', () => {
  it('every case in the shared file reads the same in the browser', () => {
    for (const c of cases.why) {
      const expected = c.kind === null ? null : { kind: c.kind, name: c.name };
      expect(whyNotBusinessDay(c.day), c.day).toEqual(expected);
    }
    for (const c of cases.next) {
      expect(nextBusinessDay(c.from), c.from).toBe(c.to);
    }
  });

  it("every year's holidays in the shared file are the browser's", () => {
    for (let y = 2026; y <= 2035; y += 1) {
      expect(holidays(y), String(y)).toEqual(cases.years[String(y)]);
    }
  });

  it('imports nothing, so E2E can import it', () => {
    expect(/^import /m.test(source)).toBe(false);
  });

  it('adds days by the calendar across a clock change', () => {
    expect(addDays('2026-03-07', 2)).toBe('2026-03-09');
    expect(addDays('2026-10-31', 2)).toBe('2026-11-02');
  });

  it('finds the first business day on or after a day, and refuses one past 120 days', () => {
    expect(firstBusinessDayFrom('2026-11-19', 7)).toBe('2026-11-27');
    expect(firstBusinessDayFrom('2026-12-18', 7)).toBe('2026-12-28');
    expect(firstBusinessDayFrom('2027-06-11', 7)).toBe('2027-06-21');
    expect(firstBusinessDayFrom('2026-12-06', 7)).toBe('2026-12-14');
    expect(firstBusinessDayFrom('2026-10-16', 7)).toBe('2026-10-23');
    expect(firstBusinessDayFrom('2026-10-14', 120)).toBe('2027-02-11');
    expect(() => firstBusinessDayFrom('2026-10-16', 121)).toThrow(Error);
    expect(() => firstBusinessDayFrom('2026-10-16', 120)).toThrow(Error);
  });
});
