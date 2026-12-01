/**
 * UPL check on the fee page's sentences (forms step 4h)
 *
 * DigniFi gives legal information, never advice. No DigniFi sentence on "How you will pay the
 * filing fee" may tell the filer what to choose, how much to pay or what the court will do. The
 * form's and the court's own words live in formText.ts and are not checked here. The ADVICE list
 * is copied whole from upl-affairs-copy.test.ts, with the means test's two words added. The words
 * are the owner's, approved as written (.superpowers/plan-4h/owner-copy.md, H9). Later 4h steps
 * add their sentences to APPROVED.
 */

import { describe, expect, it } from 'vitest';
import * as copy from '../constants/copy';
import copySource from '../constants/copy.ts?raw';

const ADVICE: RegExp[] = [
  /\bshould\b/i,
  /\brecommend/i,
  /\bwe suggest\b/i,
  /\byou must\b/i,
  /\badvise/i,
  /\bwill be discharged\b/i,
  /\byou will keep\b/i,
  /\byou qualify\b/i,
  /\$\s?(?!0(?!\d|[.,]\d))\d/, // "$0" is the form's floor, never a value to enter (R13)
  // PROHIBITED_PHRASES that the words above don't already catch
  /\byou will qualify\b/i,
  /\byou will probably\b/i,
  /\byou are eligible\b/i,
  /\bthis is the best option\b/i,
  /\byou need to file\b/i,
  // The spec's anti-goal wording (3d spec 1, 7): never call a debt priority or say it is paid first
  /\bpaid first\b/i,
  /\bis (a )?priority\b/i,
  /\bpriority claim/i,
  // The means test's two refused words (upl-means-test-copy.test.ts): no sentence says either
  /\bovercome\b/i,
  /\brebut/i,
];

const strings = copy as Record<string, unknown>;

const APPROVED: Record<string, string> = {
  FEE_AMOUNT_SHAPE: 'Check this amount. Use only numbers, with a period before the cents.',
  FEE_NO_FEE:
    "DigniFi doesn't have the filing fee for today's date yet, so it can't check your payments or prepare Form 103A.",
  // Form 103A's schedule (OC §2.3)
  FEE_ROW_AMOUNT_MISSING: 'Type an amount for payment {n}.',
  FEE_ROW_AMOUNT_SHAPE:
    'Check the amount for payment {n}. Use only numbers, with a period before the cents.',
  FEE_ROW_AMOUNT_ZERO: 'Type an amount above $0 for payment {n}.',
  FEE_ROW_WHEN_MISSING:
    'For payment 1, choose With the filing of the petition or On or before this date.',
  FEE_ROW_DATE_MISSING: 'Type the date for payment {n}.',
  FEE_ROW_DATE_SHAPE: 'A date is written as MM/DD/YYYY. Check the date for payment {n}.',
  FEE_ROW_DATE_PAST: 'The date for payment {n} is before today.',
  FEE_ROW_DATE_LATE:
    "The date for payment {n} is more than 120 days after today. DigniFi counts from today because it doesn't know the day you will file.",
  FEE_BUSINESS_DAY_WEEKEND: 'Form 103A asks for business days. {date} is a {weekday}.',
  FEE_BUSINESS_DAY_HOLIDAY:
    'Form 103A asks for business days. {date} is a federal holiday. It is {holiday}.',
  FEE_BUSINESS_DAY_OBSERVED:
    'Form 103A asks for business days. {date} is a federal holiday. It is the day off for {holiday}.',
  FEE_TOTAL_NOT_FEE:
    'Your payments add up to {total}. Form 103A asks for a total equal to the entire fee, {fee}.',
};

// The values each sentence is filled with, and no other: a renamed or stray placeholder would
// reach the filer as "{n}" or leave a value out
const PLACEHOLDERS: Record<string, string[]> = {
  FEE_AMOUNT_SHAPE: [],
  FEE_NO_FEE: [],
  FEE_ROW_AMOUNT_MISSING: ['n'],
  FEE_ROW_AMOUNT_SHAPE: ['n'],
  FEE_ROW_AMOUNT_ZERO: ['n'],
  FEE_ROW_WHEN_MISSING: [],
  FEE_ROW_DATE_MISSING: ['n'],
  FEE_ROW_DATE_SHAPE: ['n'],
  FEE_ROW_DATE_PAST: ['n'],
  FEE_ROW_DATE_LATE: ['n'],
  FEE_BUSINESS_DAY_WEEKEND: ['date', 'weekday'],
  FEE_BUSINESS_DAY_HOLIDAY: ['date', 'holiday'],
  FEE_BUSINESS_DAY_OBSERVED: ['date', 'holiday'],
  FEE_TOTAL_NOT_FEE: ['fee', 'total'],
};

describe("The fee page's sentences are the owner's approved words", () => {
  it.each(Object.entries(APPROVED))('%s is the owner words', (name, words) => {
    expect(strings[name]).toBe(words);
  });

  it('carries counsel mark C-38 on the line directly above each', () => {
    for (const name of Object.keys(APPROVED)) {
      expect(copySource).toMatch(new RegExp(`// DRAFT: counsel C-38\\nexport const ${name}\\b`));
    }
  });

  it('fills each sentence with only its own values', () => {
    expect(Object.keys(PLACEHOLDERS).sort()).toEqual(Object.keys(APPROVED).sort());
    for (const [name, expected] of Object.entries(PLACEHOLDERS)) {
      const found = [...(strings[name] as string).matchAll(/\{(\w+)\}/g)].map((m) => m[1]);
      expect(found.sort(), name).toEqual(expected);
    }
  });
});

describe("The fee page's sentences are information, never advice", () => {
  it.each(Object.keys(APPROVED))('%s matches no advice pattern', (name) => {
    for (const pattern of ADVICE) {
      expect(strings[name] as string, `${name} matched ${pattern}`).not.toMatch(pattern);
    }
  });
});
