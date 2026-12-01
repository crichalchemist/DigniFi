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
});

describe("The fee page's sentences are information, never advice", () => {
  it.each(Object.keys(APPROVED))('%s matches no advice pattern', (name) => {
    for (const pattern of ADVICE) {
      expect(strings[name] as string, `${name} matched ${pattern}`).not.toMatch(pattern);
    }
  });
});
