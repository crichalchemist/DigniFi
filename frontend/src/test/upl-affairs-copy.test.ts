/**
 * UPL check on step 10's sentences (forms step 4f-ii)
 *
 * DigniFi gives legal information, never advice. Form 107 is sworn, so no DigniFi sentence on
 * "The last few years, part 1" may tell the filer what to answer or what an answer will bring. The
 * form's, the instructions' and the statute's own words live in formText.ts and are not checked
 * here. The ADVICE list is copied whole from upl-plans-copy.test.ts, with no carve-out. The words
 * are the owner's, approved as written (.superpowers/plan-4f/owner-copy.md, F7).
 */

import { describe, expect, it } from 'vitest';
import * as copy from '../constants/copy';
import copySource from '../constants/copy.ts?raw';
import { WIZARD_STEPS } from '../constants/wizardSteps';
import { fill } from '../components/wizard/steps/assets/assetGaps';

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
];

const strings = copy as Record<string, unknown>;

// The two placeholder rows are listed filled with line 6 (COV-19: OC's AFFAIRS_DETAIL_L{N}_DATE and
// _AMOUNT are one constant each, with {line})
const APPROVED: Record<string, string> = {
  AFFAIRS_TITLE: 'The last few years, part 1',
  AFFAIRS_INTRO:
    "These questions are for Form 107, the Statement of Financial Affairs. The court asks them of everyone who files. They cover where you have lived, your income, and some payments, cases and property from the last few years. DigniFi doesn't answer them for you.",
  AFFAIRS_COUNT_BACK: 'Count back from the day you file, not from today.',
  AFFAIRS_LINE_1_FROM: 'Line 1 prints your answer about marriage from the Income step.',
  AFFAIRS_LINE_3_FROM:
    'Line 3 prints what you said on the Codebtors step about community property.',
  AFFAIRS_YEAR_SO_FAR: '{year} so far',
  AFFAIRS_YEAR_PROMPT:
    "These amounts were entered for {entered_year}. Today it is {this_year}. Check each year's amount.",
  AFFAIRS_LINE_6_DEBT_NATURE_FIRST:
    'Answer the question about your debts on the Amounts Owed step first.',
  AFFAIRS_LINE_6_FOLLOWS: 'The question below follows your answer on the Amounts Owed step.',
  AFFAIRS_PICK_LABEL: "Copy a creditor's name and address from your Amounts Owed step",
  AFFAIRS_PICK_PLACEHOLDER: 'Nothing copied',
  AFFAIRS_PICK_TYPE_OWN:
    "You can also type a name and address that aren't on your Amounts Owed step.",
  AFFAIRS_FORM_SAYS: 'Form 107 says:',
  AFFAIRS_PICK_L8_INFO: "Line 8 asks for the insider's name.",
  WHAT_DOES_GARNISHED_MEAN: 'What does “garnished” mean on this form?',
  AFFAIRS_GARNISHMENT_GLOSSARY_LEAD: "The court forms' instructions define garnishment as:",
  WHAT_DOES_CUSTODIAN_MEAN: 'What does “custodian” mean on this form?',
  AFFAIRS_L12_STATEMENT_LABEL: 'What property was held, and who held it',
  AFFAIRS_L12_SHEET_INFO:
    'Form 107 has no box for this. Your words print on a page attached to the form.',
  AFFAIRS_REVIEW_ANSWERED_ON: 'Your answers about the last few years were given on {date}.',
  AFFAIRS_PAYMENT_DATE: 'Payment date {n}',
  AFFAIRS_L2_ROW: 'Earlier address {n}',
  AFFAIRS_L2_ADD: 'Add an earlier address',
  AFFAIRS_L2_REMOVE: 'Remove earlier address {n}',
  AFFAIRS_L5_ROW: '{year} income source {n}',
  AFFAIRS_L5_ADD: 'Add a {year} income source',
  AFFAIRS_L5_REMOVE: 'Remove {year} income source {n}',
  AFFAIRS_L6_ROW: 'Creditor {n}',
  AFFAIRS_L6_ADD: 'Add a creditor',
  AFFAIRS_L6_REMOVE: 'Remove creditor {n}',
  AFFAIRS_L7_ROW: 'Insider payment {n}',
  AFFAIRS_L7_ADD: 'Add an insider payment',
  AFFAIRS_L7_REMOVE: 'Remove insider payment {n}',
  AFFAIRS_L8_ROW: 'Payment {n}',
  AFFAIRS_L8_ADD: 'Add a payment',
  AFFAIRS_L8_REMOVE: 'Remove payment {n}',
  AFFAIRS_L9_ROW: 'Case {n}',
  AFFAIRS_L9_ADD: 'Add a case',
  AFFAIRS_L9_REMOVE: 'Remove case {n}',
  AFFAIRS_L10_ROW: 'Property {n}',
  AFFAIRS_L10_ADD: 'Add property',
  AFFAIRS_L10_REMOVE: 'Remove property {n}',
  AFFAIRS_L11_ROW: 'Action {n}',
  AFFAIRS_L11_ADD: 'Add an action',
  AFFAIRS_L11_REMOVE: 'Remove action {n}',
  AFFAIRS_GATE_L2: 'Say whether you have lived anywhere else in the last 3 years.',
  AFFAIRS_GATE_L4:
    'Say whether you had income from a job or a business this year or in the two calendar years before.',
  AFFAIRS_GATE_L5:
    'Say whether you had any other income this year or in the two calendar years before.',
  AFFAIRS_GATE_L6:
    'Say whether you made any payments to creditors that line 6 asks about. Line 6 counts back 90 days from the day you file.',
  AFFAIRS_GATE_L7:
    'Say whether you made a payment on a debt you owed an insider. Line 7 says who is an insider and counts back 1 year from the day you file.',
  AFFAIRS_GATE_L8:
    'Say whether you made a payment or transferred property on a debt that benefited an insider. Line 8 says who is an insider and counts back 1 year from the day you file.',
  AFFAIRS_GATE_L9:
    'Say whether you were a party in any lawsuit, court action or administrative proceeding. Line 9 counts back 1 year from the day you file.',
  AFFAIRS_GATE_L10:
    'Say whether any of your property was repossessed, foreclosed, garnished, attached, seized or levied. Line 10 counts back 1 year from the day you file.',
  AFFAIRS_GATE_L11:
    'Say whether a bank or other creditor set off money from your accounts or refused to make a payment because you owed a debt. Line 11 counts back 90 days from the day you file.',
  AFFAIRS_GATE_L12:
    'Say whether any of your property was held by an official that line 12 names. Line 12 counts back 1 year from the day you file.',
  AFFAIRS_GATE_L6_STALE:
    'You changed your answer about your debts, so Form 107 line 6 asks a different question. Answer it again.',
  AFFAIRS_DETAIL_L2_NONE: 'Add the earlier address.',
  AFFAIRS_DETAIL_L4_NONE: 'Enter your income for at least one of the three years.',
  AFFAIRS_DETAIL_L5_NONE: 'Add a source of other income.',
  AFFAIRS_DETAIL_L6_NONE: 'Add the creditor you paid.',
  AFFAIRS_DETAIL_L7_NONE: 'Add the insider payment.',
  AFFAIRS_DETAIL_L8_NONE: 'Add the payment.',
  AFFAIRS_DETAIL_L9_NONE: 'Add the case.',
  AFFAIRS_DETAIL_L10_NONE: 'Add the property.',
  AFFAIRS_DETAIL_L11_NONE: 'Add what the creditor did.',
  AFFAIRS_DETAIL_L12_NONE: 'Say what property was held and who held it.',
  AFFAIRS_DETAIL_L2_ROW:
    'Each earlier address on line 2 needs its street, city, state and ZIP, and the dates you lived there.',
  AFFAIRS_DETAIL_L5_ROW: 'Each income source on line 5 needs a description and an amount.',
  AFFAIRS_DETAIL_L6_ROW:
    'Each creditor on line 6 needs its name, a date of payment and the total amount paid.',
  AFFAIRS_DETAIL_L7_ROW:
    "Each insider payment on line 7 needs the insider's name, a date of payment and the total amount paid.",
  AFFAIRS_DETAIL_L8_ROW:
    "Each payment on line 8 needs the insider's name, a date of payment and the total amount paid.",
  AFFAIRS_DETAIL_L9_ROW: 'Each case on line 9 needs a case title and a status.',
  AFFAIRS_DETAIL_L10_ROW:
    "Each property on line 10 needs a description, the creditor's name, a date and a value.",
  AFFAIRS_DETAIL_L11_ROW:
    "Each action on line 11 needs the creditor's name, what the creditor did, the date and the amount.",
  AFFAIRS_DETAIL_L6_OTHER: 'Say what each line 6 payment marked Other was for.',
  AFFAIRS_DETAIL_DATE: 'A date is written as MM/DD/YYYY. Check the dates on line 6.',
  AFFAIRS_DETAIL_AMOUNT: 'Check each amount you entered on line 6.',
  AFFAIRS_DETAIL_L11_LAST_4:
    'Line 11 asks for only the last 4 digits of the account number. Check what you typed.',
  AFFAIRS2_TITLE: 'The last few years, part 2',
  AFFAIRS2_INTRO:
    "These questions are for Form 107, the Statement of Financial Affairs. They continue the questions from the last step. The court asks them of everyone who files. DigniFi doesn't answer them for you.",
  AFFAIRS2_SHEET_INFO:
    'If you add more rows than the form has boxes, the extra rows print on a page attached to the form.',
  AFFAIRS2_L27_SOLE: 'On the Your Information step you said you are a sole proprietor.',
  AFFAIRS2_L15_FRAMING: 'The form asks everyone this question.',
  AFFAIRS_L13_ROW: 'Gift {n}',
  AFFAIRS_L13_ADD: 'Add a gift',
  AFFAIRS_L13_REMOVE: 'Remove gift {n}',
  AFFAIRS_L14_ROW: 'Gift {n}',
  AFFAIRS_L14_ADD: 'Add a gift or contribution',
  AFFAIRS_L14_REMOVE: 'Remove gift {n}',
  AFFAIRS_L15_ROW: 'Loss {n}',
  AFFAIRS_L15_ADD: 'Add a loss',
  AFFAIRS_L15_REMOVE: 'Remove loss {n}',
  AFFAIRS_L16_ROW: 'Payment {n}',
  AFFAIRS_L16_ADD: 'Add a payment',
  AFFAIRS_L16_REMOVE: 'Remove payment {n}',
  AFFAIRS_L17_ROW: 'Payment {n}',
  AFFAIRS_L17_ADD: 'Add a payment',
  AFFAIRS_L17_REMOVE: 'Remove payment {n}',
  AFFAIRS_L18_ROW: 'Transfer {n}',
  AFFAIRS_L18_ADD: 'Add a transfer',
  AFFAIRS_L18_REMOVE: 'Remove transfer {n}',
  AFFAIRS_L19_ROW: 'Transfer {n}',
  AFFAIRS_L19_ADD: 'Add a transfer',
  AFFAIRS_L19_REMOVE: 'Remove transfer {n}',
  AFFAIRS_L20_ROW: 'Account {n}',
  AFFAIRS_L20_ADD: 'Add an account',
  AFFAIRS_L20_REMOVE: 'Remove account {n}',
  AFFAIRS_L21_ROW: 'Safe deposit box {n}',
  AFFAIRS_L21_ADD: 'Add a safe deposit box',
  AFFAIRS_L21_REMOVE: 'Remove safe deposit box {n}',
  AFFAIRS_L22_ROW: 'Storage unit {n}',
  AFFAIRS_L22_ADD: 'Add a storage unit',
  AFFAIRS_L22_REMOVE: 'Remove storage unit {n}',
  AFFAIRS_L23_ROW: 'Property {n}',
  AFFAIRS_L23_ADD: 'Add property',
  AFFAIRS_L23_REMOVE: 'Remove property {n}',
  AFFAIRS_L24_ROW: 'Site {n}',
  AFFAIRS_L24_ADD: 'Add a site',
  AFFAIRS_L24_REMOVE: 'Remove site {n}',
  AFFAIRS_L25_ROW: 'Site {n}',
  AFFAIRS_L25_ADD: 'Add a site',
  AFFAIRS_L25_REMOVE: 'Remove site {n}',
  AFFAIRS_L26_ROW: 'Case {n}',
  AFFAIRS_L26_ADD: 'Add a case',
  AFFAIRS_L26_REMOVE: 'Remove case {n}',
  AFFAIRS_L27_ROW: 'Business {n}',
  AFFAIRS_L27_ADD: 'Add a business',
  AFFAIRS_L27_REMOVE: 'Remove business {n}',
  AFFAIRS_L28_ROW: 'Financial statement {n}',
  AFFAIRS_L28_ADD: 'Add a financial statement',
  AFFAIRS_L28_REMOVE: 'Remove financial statement {n}',
};

const filled = (name: string): string => (strings[name] as string).replace('{line}', '6');

describe("Step 10's sentences are the owner's approved words", () => {
  it.each(Object.entries(APPROVED))('%s is the owner words', (name, words) => {
    expect(filled(name)).toBe(words);
  });

  it('fills the two line placeholders as OC words them for line 6', () => {
    expect(filled('AFFAIRS_DETAIL_DATE')).toBe(
      'A date is written as MM/DD/YYYY. Check the dates on line 6.'
    );
    expect(filled('AFFAIRS_DETAIL_AMOUNT')).toBe('Check each amount you entered on line 6.');
  });

  it('lists every AFFAIRS_ export of copy.ts (COV-5)', () => {
    const exported = Object.keys(copy).filter((k) =>
      /^AFFAIRS2?_|^WHAT_DOES_(GARNISHED|CUSTODIAN)_MEAN$/.test(k)
    );
    expect(exported.sort()).toEqual(Object.keys(APPROVED).sort());
  });

  it("builds the sole proprietor note from the step's own label (G5)", () => {
    const step = WIZARD_STEPS.find((s) => s.key === 'debtor_info')!.label;
    expect(fill(copy.AFFAIRS2_L27_SOLE, { step })).toBe(
      'On the Your Information step you said you are a sole proprietor.'
    );
  });

  it('carries counsel mark C-41 on the line above each', () => {
    for (const name of Object.keys(APPROVED)) {
      expect(copySource).toMatch(new RegExp(`// DRAFT: counsel C-41\\nexport const ${name}\\b`));
    }
  });
});

describe("Step 10's sentences are information, never advice", () => {
  it.each(Object.keys(APPROVED))('%s matches no advice pattern', (name) => {
    for (const pattern of ADVICE) {
      expect(strings[name] as string, `${name} matched ${pattern}`).not.toMatch(pattern);
    }
  });

  it('carries no dollar figure in any AFFAIRS_ string', () => {
    for (const name of Object.keys(APPROVED)) {
      expect(strings[name] as string, name).not.toMatch(/\$[1-9]/);
    }
  });
});
