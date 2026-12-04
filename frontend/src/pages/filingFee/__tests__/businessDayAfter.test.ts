import { describe, expect, it } from 'vitest';
import { businessDayAfter } from '../../../../e2e/fixtures/fillDate';

// The journeys type each payment's date from Chicago's day, never the UTC day (R-9, R-37).
// vitest excludes e2e/**, so this runner lives under src, as R-9's fallback's would.
describe('businessDayAfter', () => {
  it("takes Chicago's day, not the UTC day, on a late evening", () => {
    // Chicago is 10/16/2026 22:30 here; the UTC day, 10/17, would give 10/26
    expect(businessDayAfter(7, new Date('2026-10-17T03:30:00Z'))).toBe('10/23/2026');
  });

  it('crosses the new year and pads the month', () => {
    expect(businessDayAfter(7, new Date('2026-12-28T18:00:00Z'))).toBe('01/04/2027');
  });

  it('pads a one-digit month and day', () => {
    expect(businessDayAfter(1, new Date('2027-01-04T18:00:00Z'))).toBe('01/05/2027');
  });

  it('skips Thanksgiving', () => {
    expect(businessDayAfter(7, new Date('2026-11-19T18:00:00Z'))).toBe('11/27/2026');
  });

  it('refuses a day past 120', () => {
    const now = new Date('2026-10-16T17:00:00Z');
    expect(() => businessDayAfter(120, now)).toThrow();
    expect(() => businessDayAfter(121, now)).toThrow();
  });
});
