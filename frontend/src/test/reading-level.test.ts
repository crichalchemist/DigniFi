/**
 * Reading Level Validation Tests
 *
 * Validates that all user-facing copy meets the 6th-8th grade
 * Flesch-Kincaid reading level target. Uses a 2-grade buffer
 * because legal terms (bankruptcy, eligibility) inflate scores.
 */

import * as copy from '../constants/copy';
import * as upl from '../constants/upl';
import { AFFAIRS_CELL_LABELS } from '../constants/affairsLimits';
import { AFFAIRS_ROW_NOUNS } from '../components/wizard/steps/affairs/affairsGaps';
import rawCases from './readingLevelCases.json?raw';

// ============================================================================
// Flesch-Kincaid Grade Level implementation (mirrors backend)
// ============================================================================

function countSyllables(word: string): number {
  const w = word.toLowerCase().trim();
  if (!w) return 0;
  if (w.length <= 3) return 1;

  let processed = w;
  // Remove trailing silent 'e' (but not 'le' endings like "candle")
  if (processed.endsWith('e') && !processed.endsWith('le')) {
    processed = processed.slice(0, -1);
  }

  const vowelGroups = processed.match(/[aeiouy]+/g);
  return Math.max(vowelGroups?.length ?? 0, 1);
}

function splitSentences(text: string): string[] {
  return text.split(/[.!?]+/).filter((s) => s.trim().length > 0);
}

function extractWords(text: string): string[] {
  return text.match(/[a-zA-Z]+/g) ?? [];
}

function fleschKincaidGrade(text: string): number {
  const sentences = splitSentences(text);
  const words = extractWords(text);

  if (words.length === 0 || sentences.length === 0) return 0;

  const totalSyllables = words.reduce((sum, w) => sum + countSyllables(w), 0);

  return 0.39 * (words.length / sentences.length) + 11.8 * (totalSyllables / words.length) - 15.59;
}

// ============================================================================
// Test configuration
// ============================================================================

const TARGET_GRADE = 7;
const BUFFER = 2; // Legal terms inflate scores
const MAX_GRADE = TARGET_GRADE + BUFFER; // Grade 9

// ============================================================================
// Collect all user-facing strings
// ============================================================================

type TextEntry = { label: string; text: string };

// A value that is one whole link: the page shows its link text, which is scored, never the address
// itself, whose words are the court's and only split into syllables (4b, PF2-T9-3)
const WHOLE_URL = /^https:\/\/\S+$/;
const UNSCORED_URLS = Object.entries(copy)
  .filter(([, value]) => typeof value === 'string' && WHOLE_URL.test(value))
  .map(([key]) => key);

// The two U.S. Trustee sentences: the scorer ends a sentence at each period, so "U.S." would hide
// 8.0 and 7.6 behind 4.7 and 4.6. They are scored as a reader meets them, with "US" (OC §3).
const US_FILLED = ['REVIEW_COUNSELING_LIST', 'REVIEW_COUNSELING_LIST_LINK', 'GUIDE_COURSE_LIST'];

function collectCopyStrings(): TextEntry[] {
  const entries: TextEntry[] = [];

  for (const [key, value] of Object.entries(copy)) {
    if (typeof value === 'string') {
      if (UNSCORED_URLS.includes(key)) continue;
      const text = US_FILLED.includes(key) ? value.replace(/U\.S\./g, 'US') : value;
      entries.push({ label: `copy.${key}`, text });
    } else if (typeof value === 'object' && value !== null) {
      // Handle STEP_LABELS-style objects
      for (const [subKey, subValue] of Object.entries(value)) {
        if (typeof subValue === 'string') {
          entries.push({ label: `copy.${key}.${subKey}`, text: subValue });
        }
      }
    }
  }

  return entries;
}

function collectUPLStrings(): TextEntry[] {
  const entries: TextEntry[] = [];

  for (const [key, value] of Object.entries(upl)) {
    if (typeof value === 'string' && key.startsWith('UPL_') && !key.includes('ARIA')) {
      entries.push({ label: `upl.${key}`, text: value });
    }
  }

  return entries;
}

// ============================================================================
// Tests
// ============================================================================

describe('Reading Level Validation', () => {
  const allTexts = [...collectCopyStrings(), ...collectUPLStrings()];

  // Filter to only strings long enough to score meaningfully (>= 5 words)
  const scorableTexts = allTexts.filter(({ text }) => extractWords(text).length >= 5);

  it('has strings to validate', () => {
    expect(scorableTexts.length).toBeGreaterThan(0);
  });

  it('leaves unscored only the court pages linked by name', () => {
    // A new address is a deliberate edit here, so no sentence can slip past the score as a link
    expect(UNSCORED_URLS.sort()).toEqual([
      'COURT_ADMIN_ORDERS_URL',
      'COURT_FEES_URL',
      'COURT_FORM_101A_URL',
      'COURT_FORM_101B_URL',
      'COURT_INSTALLMENT_INFO_URL',
      'UST_COUNSELING_AGENCIES_URL',
    ]);
  });

  it('scores the US Trustee sentences as a reader meets them', () => {
    // Each holds "U.S." (so the fill can't silently miss), and its filled grade is at most 9
    for (const key of US_FILLED) {
      const value = (copy as Record<string, unknown>)[key] as string;
      expect(value).toContain('U.S.');
      expect(fleschKincaidGrade(value.replace(/U\.S\./g, 'US'))).toBeLessThanOrEqual(MAX_GRADE);
    }
  });

  describe.each(scorableTexts)('$label', ({ text }) => {
    it(`is at or below grade ${MAX_GRADE}`, () => {
      const grade = fleschKincaidGrade(text);
      expect(grade).toBeLessThanOrEqual(MAX_GRADE);
    });
  });

  it('summary: all user-facing text meets reading level target', () => {
    const failures: string[] = [];

    for (const { label, text } of scorableTexts) {
      const grade = fleschKincaidGrade(text);
      if (grade > MAX_GRADE) {
        failures.push(`${label}: grade ${grade.toFixed(1)}`);
      }
    }

    if (failures.length > 0) {
      throw new Error(
        `${failures.length} text(s) exceed grade ${MAX_GRADE}:\n` +
          failures.map((f) => `  - ${f}`).join('\n')
      );
    }
  });
});

describe("the guide's sentences as the filer reads them, a figure or a form filled in", () => {
  // The raw strings are scored above with their placeholders; these are the shapes a filer meets
  const guide = copy as Record<string, string | undefined>;
  const filled: [string, string | undefined][] = [
    ['GUIDE_FEE', guide.GUIDE_FEE?.replace('{fee}', '$338.00')],
    ['GUIDE_AMEND_FEE', guide.GUIDE_AMEND_FEE?.replace('{fee}', '$38.00')],
    [
      'GUIDE_WHEN_IN_PACKET',
      guide.GUIDE_WHEN_IN_PACKET?.replace('{form}', 'Form 122A-1Supp (12/15)'),
    ],
    [
      'GUIDE_OR_FORM',
      guide.GUIDE_OR_FORM?.replace('{form}', 'Form 103A, when it is in your packet'),
    ],
  ];

  it.each(filled)(`scores_the_guides_filled_sentences_at_grade_9_or_below: %s`, (name, text) => {
    expect(text, name).toBeDefined();
    expect(fleschKincaidGrade(text as string)).toBeLessThanOrEqual(MAX_GRADE);
  });
});

describe('Exemptions page gap sentences', () => {
  // 3g1 spec 5.5: a gap sentence scores grade 8.4 or below, under the page's general 9
  const GAP_MAX_GRADE = 8.4;
  const gaps = Object.entries(copy).filter(
    (entry): entry is [string, string] =>
      entry[0].startsWith('EXEMPTION_GAP_') && typeof entry[1] === 'string'
  );

  it('finds every gap sentence', () => {
    expect(gaps).toHaveLength(12);
  });

  it.each(gaps)(`%s is at or below grade ${GAP_MAX_GRADE}`, (_name, text) => {
    expect(fleschKincaidGrade(text)).toBeLessThanOrEqual(GAP_MAX_GRADE);
  });
});

describe('Your Plans sentences as the filer reads them, a name filled in', () => {
  // Scored above with the literal {name}, so here with the personas' own Demo creditors and
  // lessor, among them Copperline: E9 split INTENTION_GAP_NONE and LEASE_GAP_NONE into two
  // sentences each after that name took E7's one-sentence wording over grade 9
  const names = [
    'Crestway Auto Credit',
    'Kestrel Auto Finance',
    'Harrowgate Home Loans',
    'Northlight Auto Leasing',
    'Copperline Auto Finance',
  ];
  const gaps = Object.entries(copy).filter(
    (entry): entry is [string, string] =>
      /^(INTENTION|LEASE)_GAP_/.test(entry[0]) && typeof entry[1] === 'string'
  );

  it('finds every gap sentence', () => {
    expect(gaps).toHaveLength(5);
  });

  describe.each(gaps)('%s', (_gap, sentence) => {
    it.each(names)(`with %s is at or below grade ${MAX_GRADE}`, (name) => {
      expect(fleschKincaidGrade(sentence.replace('{name}', name))).toBeLessThanOrEqual(MAX_GRADE);
    });
  });

  // The too-long sentence (E4, E8) with each label and two forms named, its longest shape
  it.each(Object.entries(copy.CLAIM_TEXT_LABELS))(
    `the too-long sentence for %s is at or below grade ${MAX_GRADE}`,
    (_key, label) => {
      const sentence = copy.SCHEDULE_I_DETAIL_TOO_LONG.replace('{label}', label).replace(
        '{form}',
        'Form 108 and Schedule D'
      );
      expect(fleschKincaidGrade(sentence)).toBeLessThanOrEqual(MAX_GRADE);
    }
  );
});

describe('Step 10 sentences as the filer reads them, values filled in', () => {
  // The longest shapes the step shows: a long creditor name, a long date, years and row numbers
  const fill = (text: string): string =>
    text
      .replace(/\{name\}/g, 'Bartholomew Okonkwo-Fitzgerald Regional Medical Center')
      .replace(/\{date\}/g, 'September 30, 2026')
      .replace(/\{entered_year\}/g, '2026')
      .replace(/\{this_year\}/g, '2027')
      .replace(/\{year\}/g, '2026')
      .replace(/\{n\}/g, '12')
      .replace(/\{line\}/g, '10');
  const sentences = Object.entries(copy).filter(
    (entry): entry is [string, string] =>
      /^AFFAIRS_/.test(entry[0]) &&
      typeof entry[1] === 'string' &&
      extractWords(fill(entry[1])).length >= 5
  );

  it('finds the step 10 sentences', () => {
    expect(sentences.length).toBeGreaterThan(40);
  });

  it.each(sentences)(`%s is at or below grade ${MAX_GRADE}`, (_name, text) => {
    expect(fleschKincaidGrade(fill(text))).toBeLessThanOrEqual(MAX_GRADE);
  });

  // Task 2's cell_labels values, OC section 5's list: line 12's is not shipped (R-21 out)
  const LABELS = [
    "line 2's street",
    "line 2's second street line",
    "line 2's city",
    "line 5's source for this year",
    "line 5's source for last calendar year",
    "line 5's source for the calendar year before that",
    "line 6's creditor's name",
    "line 6's street",
    "line 6's second street line",
    "line 6's city",
    "line 6's other reason for the payment",
    "line 7's insider's name",
    "line 7's street",
    "line 7's second street line",
    "line 7's city",
    "line 7's reason for the payment",
    "line 8's insider's name",
    "line 8's street",
    "line 8's second street line",
    "line 8's city",
    "line 8's reason for the payment",
    "line 9's case title",
    "line 9's case number",
    "line 9's nature of the case",
    "line 9's court name",
    "line 9's court street",
    "line 9's court city",
    "line 10's creditor's name",
    "line 10's street",
    "line 10's second street line",
    "line 10's city",
    "line 10's description of the property",
    "line 11's creditor's name",
    "line 11's street",
    "line 11's second street line",
    "line 11's city",
    "line 11's description of the action",
  ];

  it('lists the 37 labels', () => {
    expect(LABELS).toHaveLength(37);
  });

  it.each(LABELS)(`the too-long sentence for %s is at or below grade ${MAX_GRADE}`, (label) => {
    const sentence = copy.PETITION_DETAIL_TOO_LONG_ROW.replace('{label}', label)
      .replace(/\{forms\}/g, 'Form 107')
      .replace('{noun}', 'insider payment')
      .replace('{n}', '12');
    expect(fleschKincaidGrade(sentence)).toBeLessThanOrEqual(MAX_GRADE);
  });
});

describe('Step 11 sentences as the filer reads them, the step name filled in', () => {
  const fillStep = (text: string): string => text.replace(/\{step\}/g, 'Your Information');
  const sentences = Object.entries(copy).filter(
    (entry): entry is [string, string] =>
      /^AFFAIRS2_/.test(entry[0]) &&
      typeof entry[1] === 'string' &&
      extractWords(fillStep(entry[1])).length >= 5
  );

  it('finds the five step 11 sentences', () => {
    expect(sentences.length).toBe(5);
  });

  it.each(sentences)(`%s is at or below grade ${MAX_GRADE}`, (_name, text) => {
    expect(fleschKincaidGrade(fillStep(text))).toBeLessThanOrEqual(MAX_GRADE);
  });

  // Ruling 4gii-17: each line 13-28 label as the too-long sentence names it, with its row's noun,
  // a three-digit row number and the form
  const nouns = AFFAIRS_ROW_NOUNS as Record<string, string | undefined>;
  const labels = Object.entries(AFFAIRS_CELL_LABELS).flatMap(([key, label]) => {
    const list = key.split('.')[0];
    const noun = nouns[list];
    return /^l(1[3-9]|2[0-8])_rows$/.test(list) && noun ? [[key, label, noun]] : [];
  });

  it('finds the 95 step 11 labels', () => {
    expect(labels).toHaveLength(95);
  });

  it.each(labels)(
    `the too-long sentence for %s is at or below grade ${MAX_GRADE}`,
    (_key, label, noun) => {
      const sentence = copy.PETITION_DETAIL_TOO_LONG_ROW.replace('{label}', label)
        .replace('{noun}', noun)
        .replace('{n}', '100')
        .replace(/\{forms\}/g, 'Form 107');
      expect(fleschKincaidGrade(sentence)).toBeLessThanOrEqual(MAX_GRADE);
    }
  );
});

describe('Shared cases with the backend scorer', () => {
  // test_exemption_catalog.py scores the same file with the backend's formula (P9).
  const cases = JSON.parse(rawCases) as { text: string; grade: number }[];

  it.each(cases)('scores "$text" as the backend does', ({ text, grade }) => {
    expect(Number(fleschKincaidGrade(text).toFixed(1))).toBe(grade);
  });
});
