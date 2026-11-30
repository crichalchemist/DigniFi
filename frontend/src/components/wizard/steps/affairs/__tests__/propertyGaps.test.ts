import { isEinShaped, openPropertyGaps, propertyGate } from '../propertyGaps';
import cases from '../propertyGapCases.json';
import { AFFAIRS_ROW_NOUNS } from '../affairsGaps';
import * as copy from '../../../../../constants/copy';
import {
  AFFAIRS_DETAIL_L13_NONE,
  AFFAIRS_GATE_L13,
  AFFAIRS_GATE_L28,
  PETITION_DETAIL_TOO_LONG_ROW,
} from '../../../../../constants/copy';
import { AFFAIRS_CELL_LABELS, AFFAIRS_TEXT_LIMITS } from '../../../../../constants/affairsLimits';
import type { PropertyAffairs } from '../../../../../types/api';
import { fill } from '../../assets/assetGaps';

// Step 11's Continue and its notes must say what Complete says: a line the step calls finished and
// Review calls open (or the other way) tells the filer two things. The server runs the same cases
// (test_affairs_frontend_copy.py).

const LINES = Array.from({ length: 16 }, (_, i) => 13 + i);

const allNo = Object.fromEntries(
  LINES.map((n) => [`l${n}_answer`, 'no'])
) as unknown as PropertyAffairs;

describe("the browser's gaps are the server's", () => {
  it.each(cases)('$name', ({ answers, gaps }) => {
    const held = answers as unknown as PropertyAffairs;
    expect(openPropertyGaps(held)).toEqual(gaps.map((gap) => gap.message));
    expect(propertyGate(held)).toBe(gaps.find((gap) => gap.kind === 'gate')?.message ?? null);
  });
});

describe('propertyGate', () => {
  it('names the first unanswered line, for Continue', () => {
    expect(propertyGate({})).toBe(AFFAIRS_GATE_L13);
    expect(propertyGate({ ...allNo, l28_answer: null })).toBe(AFFAIRS_GATE_L28);
  });

  it('names only gates, never a too-long sentence (FR-PICK-CAP)', () => {
    // A pick or a paste can write past a box's cap; Review names it, but it never holds Continue
    const name = 'D'.repeat(AFFAIRS_TEXT_LIMITS['l13_rows.name'] + 1);
    const answers: PropertyAffairs = {
      ...allNo,
      l13_answer: 'yes',
      l13_rows: [{ description: 'Demo gift', name, date_1: '01/02/2026', value_1: '700.00' }],
    };
    const tooLong = fill(PETITION_DETAIL_TOO_LONG_ROW, {
      label: AFFAIRS_CELL_LABELS['l13_rows.name'],
      noun: AFFAIRS_ROW_NOUNS.l13_rows,
      n: '1',
      forms: 'Form 107',
    });
    expect(openPropertyGaps(answers)).toEqual([tooLong]);
    expect(propertyGate(answers)).toBeNull();
    expect(propertyGate({ ...answers, l28_answer: null })).toBe(AFFAIRS_GATE_L28);
  });

  it('lets Continue through once every line is answered, whatever a Yes leaves open', () => {
    expect(propertyGate({ ...allNo, l13_answer: 'yes' })).toBeNull();
    expect(openPropertyGaps({ ...allNo, l13_answer: 'yes' })).toEqual([AFFAIRS_DETAIL_L13_NONE]);
  });
});

describe('openPropertyGaps', () => {
  it("never calls line 20's Other words too long while Other isn't ticked, since they never print (Ruling 4gii-9)", () => {
    // Review reads the server's measured_cells, which skips them too: the step and Review say one thing
    const row = {
      name: 'Demo Bank',
      other_text: 'Health savings account',
      date: '07/08/2026',
      balance: '12.50',
    };
    const tooLong = fill(PETITION_DETAIL_TOO_LONG_ROW, {
      label: AFFAIRS_CELL_LABELS['l20_rows.other_text'],
      noun: AFFAIRS_ROW_NOUNS.l20_rows,
      n: '1',
      forms: 'Form 107',
    });
    // Ticked, the same words are past the cap, so the unticked row below proves the tick decides
    expect(
      openPropertyGaps({ ...allNo, l20_answer: 'yes', l20_rows: [{ ...row, other: 'yes' }] })
    ).toEqual([tooLong]);
    expect(
      openPropertyGaps({ ...allNo, l20_answer: 'yes', l20_rows: [{ ...row, savings: 'yes' }] })
    ).toEqual([]);
  });
});

describe('isEinShaped', () => {
  it("checks an EIN's shape as the server does", () => {
    // The server's is_ein_shaped: nine ASCII digits, bare or as the step's NN-NNNNNNN (R-21)
    expect(isEinShaped('12-3456789')).toBe(true);
    expect(isEinShaped('123456789')).toBe(true);
    for (const value of [
      '12-345678',
      'ab123456789',
      '123-45-6789',
      '12 3456789',
      '١٢-٣٤٥٦٧٨٩',
      ' 12-3456789',
      null,
      123456789,
    ]) {
      expect(isEinShaped(value)).toBe(false);
    }
  });
});

describe('the row legends', () => {
  it("names each row's legend by its list's noun", () => {
    // A legend ("Gift 2") and a too-long note ("gift 2") name the same row in the same word
    const words = copy as unknown as Record<string, string>;
    for (const n of LINES) {
      expect(words[`AFFAIRS_L${n}_ROW`].toLowerCase()).toContain(
        AFFAIRS_ROW_NOUNS[`l${n}_rows` as keyof typeof AFFAIRS_ROW_NOUNS]
      );
    }
  });
});
