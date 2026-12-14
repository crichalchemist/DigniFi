/**
 * UPL check on the upload page's sentences (step 5-0a, C-48)
 *
 * The owner approved these words on 2026-12-11 (spec §9.1). Each constant is pinned character for
 * character, so a reword is a failing test and a decision, never a drive-by edit. DigniFi gives
 * legal information, never advice: no UPLOAD_ sentence matches an advice pattern.
 */

import { describe, expect, it } from 'vitest';
import * as copy from '../constants/copy';
import copySource from '../constants/copy.ts?raw';

// Copied whole from upl-frame-copy.test.ts
const ADVICE: RegExp[] = [
  /\bshould\b/i,
  /\brecommend/i,
  /\bwe suggest\b/i,
  /\byou must\b/i,
  /\badvise/i,
  /\bwill be discharged\b/i,
  /\byou will keep\b/i,
  /\byou qualify\b/i,
  /\$\s?(?!0(?!\d|[.,]\d))\d/,
  /\byou will qualify\b/i,
  /\byou will probably\b/i,
  /\byou are eligible\b/i,
  /\bthis is the best option\b/i,
  /\byou need to file\b/i,
  /\bpaid first\b/i,
  /\bis (a )?priority\b/i,
  /\bpriority claim/i,
];

/** The 24 §9.1 sentences, by constant name. */
const APPROVED: Record<string, string> = {
  UPLOAD_DISCLOSURE_FIRST:
    'To read your documents, we send them to {company}, an outside AI service.',
  UPLOAD_DISCLOSURE_SECOND: "If {company} isn't working, we send them to {company2}.",
  UPLOAD_DISCLOSURE_PASSES_TO:
    "{company} then sends them on to {passes_to}, or to a firm that runs {passes_to}'s AI.",
  UPLOAD_DISCLOSURE_PASSES_TO_UNKNOWN: '{company} then sends them on to an AI company it picks.',
  UPLOAD_DISCLOSURE_LOCAL_FALLBACK:
    'If no AI service is working, a program on the computer that runs DigniFi tries to read them instead. That program does not send them anywhere.',
  UPLOAD_DISCLOSURE_LOCAL_ONLY:
    'To read your documents, we use a program on the computer that runs DigniFi. Your documents do not leave that computer.',
  UPLOAD_DISCLOSURE_TEXT_PDF_ONLY:
    'This program can read PDFs that already contain text, but not photos or scans.',
  UPLOAD_NO_READER:
    "We can't read uploaded documents here. You can skip this step and type your information in by hand.",
  UPLOAD_DISCLOSURE_OPT_OUT:
    "If you'd rather not have your documents read this way, you can skip this step and type your information in by hand.",
  UPLOAD_ROW_SERVICE_SAVED:
    "The reading service isn't working right now. Your file is saved. You can try again later, or type the details in yourself.",
  UPLOAD_TRY_AGAIN: 'Try again',
  UPLOAD_ROW_SERVICE_NOT_KEPT:
    "The reading service isn't working right now. You can upload this file again later, or type the details in yourself.",
  UPLOAD_ROW_GONE: "We can't read this file because we no longer have it. You can upload it again.",
  UPLOAD_ROW_READ_LOCALLY:
    'We read this file without AI. You can check what we found on the Amounts Owed step.',
  UPLOAD_ROW_READ_LOCALLY_PAYSTUB:
    "We read this file without AI, and only for the employer's name. It can show beside your employer box on the Income step.",
  UPLOAD_ROW_INCOMPLETE:
    'Some accounts may be missing. You can add any that are missing on the Amounts Owed step.',
  UPLOAD_ROW_NO_EMPLOYER:
    "We couldn't find the employer's name in this file. You can upload a different page, or type the name in yourself on the Income step.",
  UPLOAD_ROW_NO_READER:
    "We can't read this kind of file here. You can type the details in yourself.",
  UPLOAD_EARLIER_TITLE: 'Earlier uploads',
  UPLOAD_EARLIER_UNFINISHED: "We didn't finish reading this file.",
  UPLOAD_NEW_DEBTS_WAITING:
    'New debts from these files are waiting on the Amounts Owed step for you to check.',
  UPLOAD_ADD_DOCUMENTS: 'Add documents',
  UPLOAD_INCOME_HINT:
    "A pay stub you add can show its employer's name here, beside your employer box. {link}",
  UPLOAD_DEBTS_HINT:
    'Bills and credit reports you add can show up here as debts, marked "From scan," for you to check. {link}',
};

const NAMES = Object.keys(APPROVED);

describe('the upload page words are the ones the owner approved', () => {
  it.each(NAMES)('%s reads exactly as approved', (name) => {
    expect((copy as Record<string, unknown>)[name]).toBe(APPROVED[name]);
  });

  it('every approved sentence carries counsel mark C-48 on the line above, and there are 24', () => {
    for (const name of NAMES) {
      expect(copySource, name).toMatch(
        new RegExp(`// DRAFT: counsel C-48\\nexport const ${name}\\b`)
      );
    }
    expect(copySource.match(/\/\/ DRAFT: counsel C-48/g)).toHaveLength(24);
    expect(NAMES).toHaveLength(24);
  });

  it('the page keeps its existing sentences in copy, unmarked', () => {
    for (const name of ['UPLOAD_INTRO', 'UPLOAD_HELP_BILL', 'UPLOAD_HELP_CREDIT_REPORT']) {
      expect(typeof (copy as Record<string, unknown>)[name], name).toBe('string');
    }
  });
});

/** DIG-631 (owner, 2026-12-13): a failed read names the step to type it on, never "a later step",
 * which was false for a filer who came through "Add documents" from a later step. */
describe('a failed read names the step, as the owner approved', () => {
  it('names Amounts Owed for bills and credit reports and Income for pay stubs', () => {
    expect(copy.UPLOAD_NOTHING_FOUND).toEqual({
      creditor_bill:
        "We couldn't find the name of the company you owe in this file. You can upload a different page, or add this bill yourself on the Amounts Owed step.",
      pay_stub:
        "We couldn't find the pay amount and pay dates in this file. You can upload a different page, or type your income in yourself on the Income step.",
      credit_report:
        "We couldn't find any accounts in this file. You can upload a different file, or add your bills yourself on the Amounts Owed step.",
    });
    expect(copy.UPLOAD_COULD_NOT_READ).toEqual({
      creditor_bill:
        "We couldn't read this file. You can try again, or type the details in yourself on the Amounts Owed step.",
      pay_stub:
        "We couldn't read this file. You can try again, or type the details in yourself on the Income step.",
      credit_report:
        "We couldn't read this file. You can try again, or type the details in yourself on the Amounts Owed step.",
    });
    expect(copy.UPLOAD_COULD_NOT_READ_OTHER).toBe(
      "We couldn't read this file. You can try again, or type the details in yourself."
    );
  });

  it('no upload sentence says "a later step"', () => {
    const texts = Object.entries(copy).flatMap(([name, value]) => {
      if (!name.startsWith('UPLOAD_')) return [];
      return typeof value === 'string' ? [value] : Object.values(value as Record<string, string>);
    });
    for (const text of texts) expect(text).not.toMatch(/later step/);
  });
});

describe('the upload sentences are information, never advice', () => {
  const uploadStrings = Object.entries(copy).flatMap(([name, value]) => {
    if (!name.startsWith('UPLOAD_')) return [];
    return typeof value === 'string'
      ? [[name, value]]
      : Object.entries(value as Record<string, string>).map(([k, v]) => [`${name}.${k}`, v]);
  });

  it('finds the UPLOAD_ strings', () => {
    expect(uploadStrings.length).toBeGreaterThanOrEqual(24);
  });

  it.each(uploadStrings)('%s matches no advice pattern', (name, text) => {
    for (const pattern of ADVICE) {
      expect(text, `${name} matched ${pattern}`).not.toMatch(pattern);
    }
  });

  it('"Add documents" is a link whose name never matches the wizard buttons', () => {
    expect(copy.UPLOAD_ADD_DOCUMENTS).not.toMatch(/continue/i);
    expect(copy.UPLOAD_ADD_DOCUMENTS).not.toMatch(/complete/i);
  });
});
