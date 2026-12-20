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
  FEE_PAST_DATE_FILED:
    "If you already gave Form 103A to the court, mark it as filed on the Your Court Forms page. Its past dates won't stop you after that.",
  FEE_ROW_DATE_LATE:
    "The date for payment {n} is more than 120 days after today. DigniFi counts from today because it doesn't know the day you will file.",
  FEE_BUSINESS_DAY_WEEKEND: 'Form 103A asks for business days. {date} is a {weekday}.',
  FEE_BUSINESS_DAY_HOLIDAY:
    'Form 103A asks for business days. {date} is a federal holiday. It is {holiday}.',
  FEE_BUSINESS_DAY_OBSERVED:
    'Form 103A asks for business days. {date} is a federal holiday. It is the day off for {holiday}.',
  FEE_TOTAL_NOT_FEE:
    'Your payments add up to {total}. Form 103A asks for a total equal to the entire fee, {fee}.',
  // The schedule block and the information beside it (OC §2.1, §2.2)
  FEE_INSTALLMENT_INTRO:
    "Form 103A asks for the payments you propose. DigniFi doesn't fill them in for you.",
  FEE_INSTALLMENT_LATER:
    'You can leave the payments for later and go on to the next step. Fill them in before you press Complete.',
  FEE_INSTALLMENT_ROW: 'Payment {n}',
  FEE_INSTALLMENT_ADD: 'Add a payment',
  FEE_INSTALLMENT_REMOVE: 'Remove payment {n}',
  FORM_103A_SAYS: 'Form 103A says:',
  FEE_AMOUNT:
    "The Chapter 7 filing fee is {fee}. This is the amount on the court's fee schedule, which DigniFi read on November 30, 2026.",
  FEE_120_DAYS:
    "Form 103A allows 120 days after you file. DigniFi doesn't know the day you will file, so it counts from today. If you file later, the form's 120 days end later too.",
  FEE_COURT_CLOSES:
    "The court also closes on days it announces in its orders, and DigniFi doesn't check for those.",
  FEE_TERMS_RULE:
    "Under the court's Local Rule 1006-1(D), the clerk may enter an installment order for the judge. That order must require half the fee within 60 days after you file. It must also require the whole fee in four payments or fewer, with the last within 120 days after you file.",
  FEE_TERMS_JUDGE:
    "The court's Installment Information page lists the rule's terms. It says a judge reviews the application if the terms are not met.",
  FEE_TERMS_FEES_PAGE:
    "The court's Fees page also says the fee is to be paid in four equal payments, with the first within 30 days.",
  FEE_TERMS_READ:
    'DigniFi read the rule and these two pages on November 30, 2026. It read the rules dated September 1, 2024.',
  FEE_TERMS_NOT_CHECKED:
    'DigniFi checks your payments against Form 103A only, not against these terms.',
  FEE_NAME_BOX_ROOM: 'Form 103B has room for {room} characters here.',
  // Form 103B's Part 3 note (OC §3); its mark moved from C-42 to C-38
  FEE_OTHER_LINES_NOTE:
    'DigniFi leaves Part 3 of Form 103B blank. Part 3 says to attach copies of Schedule A/B if you have already filled it out. Schedule A/B is in your packet.',
};

// The three court pages the sentences link by phrase, no mark (an address, not a sentence)
const APPROVED_URLS: Record<string, string> = {
  COURT_ADMIN_ORDERS_URL:
    'https://www.ilnb.uscourts.gov/court-info/local-rules-and-orders/administrative-orders',
  COURT_FEES_URL: 'https://www.ilnb.uscourts.gov/fees',
  COURT_INSTALLMENT_INFO_URL: 'https://www.ilnb.uscourts.gov/installment-information',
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
  FEE_PAST_DATE_FILED: [],
  FEE_ROW_DATE_LATE: ['n'],
  FEE_BUSINESS_DAY_WEEKEND: ['date', 'weekday'],
  FEE_BUSINESS_DAY_HOLIDAY: ['date', 'holiday'],
  FEE_BUSINESS_DAY_OBSERVED: ['date', 'holiday'],
  FEE_TOTAL_NOT_FEE: ['fee', 'total'],
  FEE_INSTALLMENT_INTRO: [],
  FEE_INSTALLMENT_LATER: [],
  FEE_INSTALLMENT_ROW: ['n'],
  FEE_INSTALLMENT_ADD: [],
  FEE_INSTALLMENT_REMOVE: ['n'],
  FORM_103A_SAYS: [],
  FEE_AMOUNT: ['fee'],
  FEE_120_DAYS: [],
  FEE_COURT_CLOSES: [],
  FEE_TERMS_RULE: [],
  FEE_TERMS_JUDGE: [],
  FEE_TERMS_FEES_PAGE: [],
  FEE_TERMS_READ: [],
  FEE_TERMS_NOT_CHECKED: [],
  FEE_NAME_BOX_ROOM: ['room'],
  FEE_OTHER_LINES_NOTE: [],
};

describe("The fee page's sentences are the owner's approved words", () => {
  it('checks the 29 word constants of OC section 2 and the Part 3 note', () => {
    // 14 from Tasks 3-4, 15 from Task 4h, one from DIG-623, so a table that lost a name can't pass quietly
    expect(Object.keys(APPROVED)).toHaveLength(31);
  });

  it.each(Object.entries(APPROVED))('%s is the owner words', (name, words) => {
    expect(strings[name]).toBe(words);
  });

  it.each(Object.entries(APPROVED_URLS))('%s is the court page named', (name, url) => {
    expect(strings[name]).toBe(url);
  });

  it('read the court pages on one date, in the fee sentence and the terms sentence alike', () => {
    const date = /November 30, 2026/;
    expect(copy.FEE_AMOUNT).toMatch(date);
    expect(copy.FEE_TERMS_READ).toMatch(date);
    const dates = (text: string) => text.match(/[A-Z][a-z]+ \d{1,2}, \d{4}/g)?.[0];
    expect(dates(copy.FEE_AMOUNT)).toBe(dates(copy.FEE_TERMS_READ));
  });

  it('ships nothing H9 held back', () => {
    expect(strings).not.toHaveProperty('FEE_PUBLIC_NAMES');
    expect(strings).not.toHaveProperty('FEE_NO_PAYMENTS_RULE');
    for (const [name, value] of Object.entries(strings)) {
      if (!name.startsWith('FEE_') || typeof value !== 'string') continue;
      expect(value, name).not.toMatch(/1006\(b\)\(3\)/);
      expect(value, name).not.toMatch(/including these names/);
    }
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
