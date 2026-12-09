/**
 * UPL check on the signing and filing guide's sentences (forms step 4i-iii, T6)
 *
 * DigniFi gives legal information, never advice. The guide says what the court, the forms and the
 * law say about signing and filing, and gives no instruction in DigniFi's own voice (R-IMP). Every
 * sentence is the owner's (W section 2, approved by I19, amended by I21 and I23): this file pins
 * each one word for word, its counsel mark, the closed list of names, and the imperative check
 * (R-21) over the new sentences and the shipped ones the guide renders.
 */

import { render, screen } from '@testing-library/react';
import { createElement } from 'react';
import { describe, expect, it } from 'vitest';
import * as copy from '../constants/copy';
import copySource from '../constants/copy.ts?raw';
import formTextSource from '../constants/formText.ts?raw';
import guideSource from '../components/guide/FilingGuide.tsx?raw';
import { mockGuide } from './mocks/handlers';

const strings = copy as Record<string, unknown>;

// The closed list: 100 names (99 new, I23, and GUIDE_FORM_101A_BOXES_BLANK from 4b2)
const GUIDE_NAMES = [
  'GUIDE_TITLE',
  'GUIDE_INTRO',
  'GUIDE_COUNT_BACK',
  'GUIDE_REVISIONS_LEAD',
  'GUIDE_REVISION_ITEM',
  'GUIDE_WHEN_IN_PACKET',
  'GUIDE_REVISION_LIST_OF_CREDITORS',
  'GUIDE_FORM_NAMES',
  'GUIDE_HEADING_SIGNING',
  'GUIDE_SIGNING_HAND',
  'GUIDE_SIGNING_BLANK',
  'GUIDE_SIGNING_FORMS_REVIEW',
  'GUIDE_SIGNING_FORMS_PACKET',
  'GUIDE_SIGN_PLACES',
  'GUIDE_PAGE_LABEL',
  'GUIDE_FROM_THE_FORM',
  'GUIDE_SIGNING_DATE',
  'GUIDE_SIGNING_LINE_15',
  'GUIDE_SIGNING_PAGE_8',
  'GUIDE_SIGNING_NONE',
  'GUIDE_SIGNING_SUPP',
  'GUIDE_SIGNING_SUPP_REVIEW',
  'GUIDE_SIGNING_BLANKS',
  'GUIDE_COPIES',
  'GUIDE_PHOTO_ID',
  'GUIDE_HEADING_COUNSELING',
  'GUIDE_COUNSELING_180',
  'GUIDE_COUNSELING_EXCEPTIONS',
  'GUIDE_COUNSELING_HOW',
  'GUIDE_COUNSELING_PACKET_LIST',
  'GUIDE_CERTIFICATE_CHECKLIST',
  'GUIDE_CERTIFICATE_FORM_LEAD',
  'GUIDE_CERTIFICATE_GUIDE',
  'GUIDE_CERTIFICATE_DIFFER',
  'GUIDE_CERTIFICATE_CLERK',
  'GUIDE_CERTIFICATE_CLERK_NO_DIVISION',
  'GUIDE_COUNSELING_NOT_YET',
  'GUIDE_HEADING_FILING',
  'GUIDE_LABELS',
  'GUIDE_AT_FILING_LEAD',
  'GUIDE_AT_FILING_ITEMS',
  'GUIDE_OR_FORM',
  'GUIDE_AT_FILING_PAGE_9',
  'GUIDE_SUPP_TIMING',
  'GUIDE_REST_LEAD',
  'GUIDE_REST_ITEMS',
  'GUIDE_REST_LATER',
  'GUIDE_PAY_ADVICES',
  'GUIDE_FORM_101A_LINE_11',
  'GUIDE_FORM_101A_BOXES_BLANK',
  'GUIDE_FORM_101A_DEPOSIT',
  'GUIDE_FORM_101A_FORM_101B_LINK',
  'GUIDE_FORM_108_LAW',
  'GUIDE_FORM_108_COPIES',
  'GUIDE_FORM_108_PACKET',
  'GUIDE_FORM_108_DIFFER',
  'GUIDE_WAYS_LEAD',
  'GUIDE_WAYS_ITEMS',
  'GUIDE_EDB_LIMITS',
  'GUIDE_EDB_PETITION',
  'GUIDE_ESR',
  'GUIDE_ESR_DOCS',
  'GUIDE_WHERE_OFFICE',
  'GUIDE_WHERE_BOTH',
  'GUIDE_DROP_BOX_LEAD',
  'GUIDE_FEE',
  'GUIDE_FEE_NONE',
  'GUIDE_FEE_LR_A',
  'GUIDE_FEE_LR_C',
  'GUIDE_PACKET_SAYS',
  'GUIDE_FEE_EDB_LEAD',
  'GUIDE_FEE_WAIVER',
  'GUIDE_FEE_WAIVER_TABLE',
  'GUIDE_HEADING_AFTER',
  'GUIDE_MEETING',
  'GUIDE_MEETING_ZOOM',
  'GUIDE_MEETING_OATH',
  'GUIDE_TRUSTEE_TAX',
  'GUIDE_TRUSTEE_LEAD',
  'GUIDE_TRUSTEE_ITEMS',
  'GUIDE_TRUSTEE_PREFERENCES',
  'GUIDE_COURSE',
  'GUIDE_COURSE_LIST',
  'GUIDE_GUIDE_SAYS',
  'GUIDE_COURSE_DISCHARGE',
  'GUIDE_COURSE_CERTIFICATE',
  'GUIDE_COURSE_NOTICE',
  'GUIDE_FORM_108_PERFORM',
  'GUIDE_FORM_108_STATUTES',
  'GUIDE_AMEND_FEE',
  'GUIDE_AMEND_FEE_NONE',
  'GUIDE_AMEND_SERVE',
  'GUIDE_SOURCES_HEADING',
  'GUIDE_SOURCES_NOTE',
  'GUIDE_SOURCE_READ',
  'GUIDE_DIVISION_NAMES',
  'GUIDE_ADDRESS_EASTERN',
  'GUIDE_ADDRESS_WESTERN',
  'GUIDE_PHONE_LABEL',
  'GUIDE_DROP_BOX_HOURS',
];

// The 19 shipped names the guide renders, each keeping its own mark (Reference D)
const REUSED_IN_GUIDE = [
  'REVIEW_COUNSELING_LIST',
  'REVIEW_COUNSELING_LIST_LINK',
  'UST_COUNSELING_AGENCIES_URL',
  'VENUE_DIVISION_EASTERN',
  'VENUE_DIVISION_WESTERN',
  'CLERK_PHONE_EASTERN',
  'CLERK_PHONE_WESTERN',
  'FORM_101A_SAYS',
  'FORM_101A_DEPOSIT',
  'FORM_101A_DEPOSIT_WITH_CLERK',
  'FORM_101B_NOT_PREPARED',
  'COURT_FORM_101B_URL',
  'PLANS_EFFECTS_HELP',
  'PLANS_DEADLINE_LABEL',
  'FORM_103A_SAYS',
  'FEE_TERMS_RULE',
  'FEE_TERMS_JUDGE',
  'FEE_TERMS_FEES_PAGE',
  'FEE_TERMS_NOT_CHECKED',
];

const C_46 = [
  'GUIDE_FORM_101A_LINE_11',
  'GUIDE_FORM_101A_BOXES_BLANK',
  'GUIDE_FORM_101A_DEPOSIT',
  'GUIDE_FORM_101A_FORM_101B_LINK',
];

// One row per name, each value pasted from W section 2's cell (I19, I21, I23)
const EXACT_WORDS: [string, string | readonly string[] | Record<string, string>][] = [
  ['GUIDE_TITLE', 'Signing and filing your packet'],
  [
    'GUIDE_INTRO',
    'Here is some of what the court, the forms and the law say about signing and filing. Most facts give the number of their source, listed at the end.',
  ],
  [
    'GUIDE_COUNT_BACK',
    "The forms' questions about “before you filed” count back from the day you file, not from today.",
  ],
  ['GUIDE_REVISIONS_LEAD', 'DigniFi fills in these editions of the official forms:'],
  ['GUIDE_REVISION_ITEM', '{form} ({edition})'],
  ['GUIDE_WHEN_IN_PACKET', '{form}, when it is in your packet'],
  [
    'GUIDE_REVISION_LIST_OF_CREDITORS',
    "The list of creditors the rule requires, on the court's own form, which prints no edition",
  ],
  [
    'GUIDE_FORM_NAMES',
    {
      form_101: 'Form 101',
      form_101a: 'Form 101A',
      form_103a: 'Form 103A',
      form_103b: 'Form 103B',
      form_106dec: 'Form 106Dec',
      form_106sum: 'Form 106Sum',
      form_107: 'Form 107',
      form_108: 'Form 108',
      form_121: 'Form 121',
      list_of_creditors: 'List of Creditors',
      form_122a1: 'Form 122A-1',
      form_122a1_supp: 'Form 122A-1Supp',
      form_122a2: 'Form 122A-2',
      schedule_a_b: 'Schedule A/B (Form 106A/B)',
      schedule_c: 'Schedule C (Form 106C)',
      schedule_d: 'Schedule D (Form 106D)',
      schedule_e_f: 'Schedule E/F (Form 106E/F)',
      schedule_g: 'Schedule G (Form 106G)',
      schedule_h: 'Schedule H (Form 106H)',
      schedule_i: 'Schedule I (Form 106I)',
      schedule_j: 'Schedule J (Form 106J)',
    },
  ],
  ['GUIDE_HEADING_SIGNING', 'Signing'],
  [
    'GUIDE_SIGNING_HAND',
    "The court's instructions say each signature must be written by hand. They say a signature added on a computer, in any form, is not acceptable.",
  ],
  [
    'GUIDE_SIGNING_BLANK',
    'DigniFi leaves each signature line and each date line blank for this reason.',
  ],
  ['GUIDE_SIGNING_FORMS_REVIEW', 'These forms have a place to sign, with a date line beside it:'],
  [
    'GUIDE_SIGNING_FORMS_PACKET',
    'These forms in your packet have a place to sign, with a date line beside it:',
  ],
  [
    'GUIDE_SIGN_PLACES',
    {
      form_101: 'Form 101',
      form_101a: 'Form 101A',
      form_103a: 'Form 103A, Part 2',
      form_103b: 'Form 103B, Part 5',
      form_106dec: 'Form 106Dec',
      form_107: 'Form 107, Part 12',
      form_108: 'Form 108, Part 3',
      form_121: 'Form 121, Part 3',
      form_122a1: 'Form 122A-1, Part 3',
      form_122a2: 'Form 122A-2, Part 5',
    },
  ],
  ['GUIDE_PAGE_LABEL', 'Page {n}, headed:'],
  ['GUIDE_FROM_THE_FORM', 'From the form itself'],
  ['GUIDE_SIGNING_DATE', 'Beside each signature line, the form asks for the date you sign it.'],
  [
    'GUIDE_SIGNING_LINE_15',
    'Form 101 is the petition. Your answer to its line 15 is part of what you sign in its Part 7.',
  ],
  [
    'GUIDE_SIGNING_PAGE_8',
    'On page 8, DigniFi prints the phone number and email address you gave. It leaves the cell phone boxes blank.',
  ],
  [
    'GUIDE_SIGNING_NONE',
    'The schedules, Form 106Sum and the List of Creditors have no place to sign. Form 106Dec is the declaration you sign for the schedules.',
  ],
  ['GUIDE_SIGNING_SUPP', 'Form 122A-1Supp has no place to sign.'],
  [
    'GUIDE_SIGNING_SUPP_REVIEW',
    'Form 122A-1Supp, when it is in your packet, has no place to sign.',
  ],
  [
    'GUIDE_SIGNING_BLANKS',
    'When DigniFi can check your answers, this page lists any you have not given yet. Some boxes, such as the case number, are blank on every packet.',
  ],
  [
    'GUIDE_COPIES',
    "The court's instructions say to make at least two copies of everything you will file with the clerk. They say the clerk's office charges 50 cents a page.",
  ],
  [
    'GUIDE_PHOTO_ID',
    "The court's checklist says a copy of the front and back of your photo ID is required to open a case.",
  ],
  ['GUIDE_HEADING_COUNSELING', 'Credit counseling'],
  [
    'GUIDE_COUNSELING_180',
    'By law, a briefing from an approved agency is needed in the 180 days before you file.',
  ],
  [
    'GUIDE_COUNSELING_EXCEPTIONS',
    "The law has a few exceptions. Form 101 line 15's third and fourth choices come from them, and the court decides whether one applies.",
  ],
  [
    'GUIDE_COUNSELING_HOW',
    "The court's checklist says the briefing can be one-on-one or in a group, by phone or by internet.",
  ],
  ['GUIDE_COUNSELING_PACKET_LIST', "The court's instructions also print a list of agencies."],
  [
    'GUIDE_CERTIFICATE_CHECKLIST',
    "The court's checklist of papers required when you file lists the certificate.",
  ],
  ['GUIDE_CERTIFICATE_FORM_LEAD', "Under line 15's second choice, Form 101 says:"],
  [
    'GUIDE_CERTIFICATE_GUIDE',
    "The court's guide says the certificate is filed with the petition or within 14 days.",
  ],
  [
    'GUIDE_CERTIFICATE_DIFFER',
    "The checklist and the court's guide give different times for filing it.",
  ],
  [
    'GUIDE_CERTIFICATE_CLERK',
    "The clerk's office can tell you when the court expects the certificate:",
  ],
  [
    'GUIDE_CERTIFICATE_CLERK_NO_DIVISION',
    "The clerk's office can tell you when the court expects the certificate.",
  ],
  [
    'GUIDE_COUNSELING_NOT_YET',
    'Your line 15 answer says you have not received a briefing yet, so Form 101 prints that line blank. The question is above, on this step.',
  ],
  ['GUIDE_HEADING_FILING', 'Filing'],
  [
    'GUIDE_LABELS',
    {
      at_filing: 'At the time of filing',
      rest: 'The rest of the packet',
      ways: 'Ways to file',
      office: "The clerk's office",
      fee: 'The filing fee',
      meeting: 'The meeting of creditors',
      trustee: 'Papers for the trustee',
      course: 'The second course',
      amend: 'Adding a creditor',
    },
  ],
  ['GUIDE_AT_FILING_LEAD', "The court's checklist lists these as required at the time of filing:"],
  [
    'GUIDE_AT_FILING_ITEMS',
    [
      'Form 101',
      'Form 121',
      'The names and addresses of all your creditors (the List of Creditors)',
      'The filing fee',
      'Form 122A-1',
      'Your credit counseling certificate',
      'A copy of the front and back of your photo ID',
    ],
  ],
  ['GUIDE_OR_FORM', 'Or {form}'],
  [
    'GUIDE_AT_FILING_PAGE_9',
    'The checklist asks for your email and phone number on page 9 of Form 101. On the edition DigniFi fills in, they are on page 8.',
  ],
  ['GUIDE_SUPP_TIMING', 'Form 122A-1Supp is the supplement to Form 122A-1. Form 122A-1 says:'],
  [
    'GUIDE_REST_LEAD',
    "Bankruptcy Rule 1007 and the court's guide say these can be filed with the petition or within 14 days after it:",
  ],
  [
    'GUIDE_REST_ITEMS',
    ['Schedules A/B, C, D, E/F, G, H, I and J', 'Form 106Sum', 'Form 106Dec', 'Form 107'],
  ],
  [
    'GUIDE_REST_LATER',
    'The guide says that if you file them later, you send copies to the trustee and every creditor. It says you also file a certificate of service, a paper saying what was sent, to whom, when and how.',
  ],
  [
    'GUIDE_PAY_ADVICES',
    'Rule 1007 also asks for copies of pay stubs or other proof of pay from any employer, for the 60 days before you file. The rule says you black out all but the last 4 digits of your Social Security number on each copy.',
  ],
  [
    'GUIDE_FORM_101A_LINE_11',
    "The court's checklist does not name Form 101A. Beside its eviction question, Form 101 line 11 says:",
  ],
  [
    'GUIDE_FORM_101A_BOXES_BLANK',
    'On Form 101A, DigniFi leaves both boxes of the sworn statement blank.',
  ],
  [
    'GUIDE_FORM_101A_DEPOSIT',
    "The second box of the sworn statement is about a rent deposit given to the court's clerk. The court's rules and pages that DigniFi read don't say how that deposit is made.",
  ],
  ['GUIDE_FORM_101A_FORM_101B_LINK', "Form 101B on the federal courts' website"],
  ['GUIDE_FORM_108_LAW', 'The Bankruptcy Code sets the time to file Form 108:'],
  [
    'GUIDE_FORM_108_COPIES',
    'Rule 1007 says you send a copy to the trustee and to each creditor it names. It says you do this before or when you file Form 108.',
  ],
  [
    'GUIDE_FORM_108_PACKET',
    "The court's instructions name a time for sending a copy to secured creditors. It is no later than 14 days after filing the case.",
  ],
  [
    'GUIDE_FORM_108_DIFFER',
    'The rule and the instructions give different times to send the copies.',
  ],
  ['GUIDE_WAYS_LEAD', "The court's guide lists these ways to file:"],
  [
    'GUIDE_WAYS_ITEMS',
    [
      "In person at the clerk's office",
      "By mail to the clerk's office",
      "In the clerk's office drop box",
      "Through eSR, the court's online system",
      "Through the Electronic Drop Box (eDB), on the court's website",
    ],
  ],
  [
    'GUIDE_EDB_LIMITS',
    'The eDB page says it takes scans of pages signed by hand, up to 3 submissions a day of up to 5 documents each.',
  ],
  [
    'GUIDE_EDB_PETITION',
    'The eDB page says a person without a lawyer may send in a bankruptcy petition through it, as a PDF.',
  ],
  [
    'GUIDE_ESR',
    "eSR is the court's own online system. It asks its own questions and fills in the forms itself. A filer who uses it gives their answers there instead of filing these forms.",
  ],
  [
    'GUIDE_ESR_DOCS',
    'The eSR page also lists papers of its own, such as Form G-20, for filings made through eSR.',
  ],
  [
    'GUIDE_WHERE_OFFICE',
    "The court's guide gives this address for the clerk's office in your division:",
  ],
  [
    'GUIDE_WHERE_BOTH',
    "The court has two divisions. Its guide gives an address for the clerk's office in each:",
  ],
  ['GUIDE_DROP_BOX_LEAD', "The court's Drop Box page gives the drop box's place and hours:"],
  ['GUIDE_FEE', "The Chapter 7 filing fee on the court's fee schedule is {fee}."],
  [
    'GUIDE_FEE_NONE',
    "DigniFi doesn't have the filing fee for today's date. The court's fee schedule lists it.",
  ],
  [
    'GUIDE_FEE_LR_A',
    "The court's Local Rule 1006-1(A) says the clerk must not accept a petition unless the fee is paid. It allows one when Bankruptcy Rule 1006 is met in another way. Rule 1006 covers paying in installments and asking the court to waive the fee.",
  ],
  [
    'GUIDE_FEE_LR_C',
    'Part (C) is about people with no lawyer and others not signed up to file online. It says the clerk must not take their credit cards or personal checks that are not certified.',
  ],
  ['GUIDE_PACKET_SAYS', "The court's instructions say:"],
  ['GUIDE_FEE_EDB_LEAD', "For a filing made through eDB, the court's instructions say:"],
  [
    'GUIDE_FEE_WAIVER',
    "The court's guide says the judge decides a fee waiver application and may hold a hearing on it.",
  ],
  [
    'GUIDE_FEE_WAIVER_TABLE',
    "The court's instructions have a page of income figures for fee waivers.",
  ],
  ['GUIDE_HEADING_AFTER', 'After filing'],
  [
    'GUIDE_MEETING',
    "The court's guide says the meeting of creditors is usually held 21 to 40 days after the case is filed.",
  ],
  ['GUIDE_MEETING_ZOOM', 'It says these meetings are held by Zoom.'],
  [
    'GUIDE_MEETING_OATH',
    'The Bankruptcy Code says you appear at the meeting and answer questions under oath.',
  ],
  [
    'GUIDE_TRUSTEE_TAX',
    'The Bankruptcy Code says you give the trustee your latest federal tax return, or a transcript of it. It says this is done at least 7 days before the first date set for the meeting.',
  ],
  [
    'GUIDE_TRUSTEE_LEAD',
    "The court's guide lists these papers for the trustee at least 14 days before the meeting, or when the trustee asks:",
  ],
  [
    'GUIDE_TRUSTEE_ITEMS',
    [
      'A photo ID issued by the government',
      'Proof of your Social Security number',
      'Proof of your current income, such as your most recent pay stub',
      'Statements for your bank and investment accounts',
    ],
  ],
  [
    'GUIDE_TRUSTEE_PREFERENCES',
    "The court's website has a page of what Chapter 7 trustees prefer.",
  ],
  [
    'GUIDE_COURSE',
    "The court's guide says every filer must finish a second course after the case is filed. It is a course on managing money.",
  ],
  ['GUIDE_COURSE_LIST', 'The U.S. Trustee Program lists the approved providers of this course.'],
  ['GUIDE_GUIDE_SAYS', "The court's guide says:"],
  [
    'GUIDE_COURSE_DISCHARGE',
    'Bankruptcy Rule 4004 is about the discharge. It says the court does not grant one while a needed course certificate is missing.',
  ],
  [
    'GUIDE_COURSE_CERTIFICATE',
    "Bankruptcy Rule 1007 says the course provider may tell the court you finished. If it has not, the rule says you file the provider's certificate. It also says this does not apply to someone the law does not require to take the course.",
  ],
  [
    'GUIDE_COURSE_NOTICE',
    'Bankruptcy Rule 5009 says that if the certificate is not filed in a set time, the clerk sends a notice. The notice says the case can be closed without a discharge.',
  ],
  [
    'GUIDE_FORM_108_PERFORM',
    'For doing what Form 108 says you plan to do, the Bankruptcy Code gives this time:',
  ],
  ['GUIDE_FORM_108_STATUTES', 'Two more parts of the Bankruptcy Code follow:'],
  ['GUIDE_AMEND_FEE', "The court's fee schedule lists {fee} for adding creditors after you file."],
  [
    'GUIDE_AMEND_FEE_NONE',
    "The court's fee schedule lists a fee for adding creditors after you file.",
  ],
  [
    'GUIDE_AMEND_SERVE',
    "Part (C) of the court's Local Rule 1009-1 is about adding a creditor once the meeting notice is sent. It applies until the meeting is held. It says you mail that creditor a copy of the notice and file proof that you did.",
  ],
  ['GUIDE_SOURCES_HEADING', 'Sources'],
  [
    'GUIDE_SOURCES_NOTE',
    'Each number in the guide points to a source below. DigniFi last read each source on the date beside it.',
  ],
  ['GUIDE_SOURCE_READ', 'read {read_date}'],
  ['GUIDE_DIVISION_NAMES', { eastern: 'Eastern Division', western: 'Western Division' }],
  [
    'GUIDE_ADDRESS_EASTERN',
    ['Dirksen Federal Building', '219 South Dearborn Street', 'Chicago, IL 60604'],
  ],
  ['GUIDE_ADDRESS_WESTERN', ['327 South Church Street', 'Rockford, IL 61101']],
  ['GUIDE_PHONE_LABEL', 'Phone:'],
  ['GUIDE_DROP_BOX_HOURS', { eastern: '7:00 AM to 6:00 PM', western: '7:30 AM to 5:15 PM' }],
];

// The ADVICE list of upl-review-copy.test.ts, copied whole (a test file mustn't import one), plus
// the words R-20 (c) adds. Run over the guide's own names, never the reused ones.
const ADVICE: RegExp[] = [
  /\bshould\b/i,
  /\brecommend/i,
  /\bwe suggest\b/i,
  /\byou must\b/i,
  /\badvise/i,
  /\bwill be discharged\b/i,
  /\byou will keep\b/i,
  /\byou qualify\b/i,
  /\$\s?(?!0(?!\d|[.,]\d))\d/, // "$0" is the form's floor, never a value to enter
  /\byou will qualify\b/i,
  /\byou will probably\b/i,
  /\byou are eligible\b/i,
  /\bthis is the best option\b/i,
  /\byou need to file\b/i,
  /\bpaid first\b/i,
  /\bis (a )?priority\b/i,
  /\bpriority claim/i,
  /\bprotect/i,
  /\bcovered\b/i,
  /\byou keep\b/i,
  /\bbest set\b/i,
  /\bqualif/i,
  /\beligible\b/i,
  /overcome/i,
  /rebut/i,
  /most people/i,
  /normal/i,
  /will probably/i,
  /eligib/i,
  /change it later/i,
  /it is better/i,
  /\bbest\b/i,
  /make sure/i,
  /don't forget/i,
  /\(\d{3}\) \d{3}-\d{4}/,
  /https?:\/\//,
  /U\.S\.C\./,
  /a\.m\./i,
];

// Reference D (R-21, R-IMP): the guide gives no instruction in DigniFi's own voice
const OPENERS = [
  'ask',
  'attend',
  'bring',
  'call',
  'check',
  'choose',
  'click',
  'complete',
  'contact',
  'date',
  'do',
  "don't",
  'enter',
  'file',
  'fill',
  'find',
  'follow',
  'get',
  'give',
  'go',
  'include',
  'keep',
  'look',
  'mail',
  'make',
  'note',
  'pay',
  'print',
  'remember',
  'see',
  'select',
  'send',
  'serve',
  'sign',
  'submit',
  'take',
  'tell',
  'try',
  'type',
  'use',
  'visit',
  'wait',
  'write',
  'read',
  'review',
  'show',
  'put',
  'leave',
  'let',
  'answer',
  'add',
  'pick',
  'mark',
  'provide',
  'upload',
  'save',
  'start',
  'open',
  'stop',
  'confirm',
  'ensure',
  'consider',
  'plan',
  'be',
  'never',
  'please',
];
const OPENER = new RegExp(`^(?:(?:then|or)\\s+)?(?:${OPENERS.join('|')})\\b`, 'i');
const AND_OPENER = new RegExp(`\\band\\s+(?:${OPENERS.join('|')})\\b`, 'i');
const ATTRIBUTING = /\b(?:says|say|asks|ask|lists|list|names|name|gives|give|requires|require)\b/i;

function imperativeClauses(text: string): string[] {
  const failing: string[] = [];
  for (const sentence of text.split(/(?<=[.;:!?])\s+/)) {
    const clauses = sentence
      .split(/(?<=,)\s+/)
      .flatMap((clause) => clause.split(/\s+(?=(?:then|or)\s)/));
    for (const clause of clauses) {
      if (OPENER.test(clause.trim())) failing.push(clause);
    }
    const joined = AND_OPENER.exec(sentence);
    if (joined && !ATTRIBUTING.test(sentence.slice(0, joined.index))) failing.push(sentence);
  }
  return failing;
}

const WHOLE_URL = /^https:\/\/\S+$/;
const SKIPPED_BY_KEY = (name: string): boolean =>
  name.startsWith('CLERK_PHONE_') || name === 'GUIDE_SOURCE_READ';

// Every string of a value: the string, each array item, each record value
function stringsOf(value: unknown): string[] {
  if (typeof value === 'string') return [value];
  if (Array.isArray(value)) return value.flatMap(stringsOf);
  if (typeof value === 'object' && value !== null) return Object.values(value).flatMap(stringsOf);
  return [];
}

// The sweep's clauses for one name: nothing for a skipped key or a whole URL
function clausesOfName(name: string): string[] {
  if (SKIPPED_BY_KEY(name)) return [];
  return stringsOf(strings[name])
    .filter((text) => !WHOLE_URL.test(text))
    .flatMap(imperativeClauses);
}

describe("the signing and filing guide's sentences are information, never advice", () => {
  it('the_guide_names_are_a_closed_list', () => {
    const found = Object.keys(copy)
      .filter((key) => key.startsWith('GUIDE_'))
      .sort();
    expect(found).toEqual([...GUIDE_NAMES].sort());
    expect(GUIDE_NAMES).toHaveLength(100);
    expect(new Set(GUIDE_NAMES).size).toBe(100);
  });

  it('every_guide_name_is_pinned', () => {
    expect(EXACT_WORDS.map(([name]) => name).sort()).toEqual([...GUIDE_NAMES].sort());
  });

  it.each(EXACT_WORDS)('%s keeps its words', (name, words) => {
    if (typeof words === 'string') expect(strings[name]).toBe(words);
    else expect(strings[name]).toEqual(words);
  });

  it.each(GUIDE_NAMES)('%s matches no advice pattern', (name) => {
    const value = strings[name];
    expect(value, name).toBeDefined();
    for (const text of stringsOf(value)) {
      for (const pattern of ADVICE) {
        expect(text, `${name} matched ${pattern}`).not.toMatch(pattern);
      }
    }
  });

  describe('the_imperative_check_reads_these_cases', () => {
    it.each([
      'Ask the clerk.',
      'Please call the office.',
      'Read the rule.',
      'Be sure to sign.',
      'You sign, then bring the forms.',
      'Gather your papers and file them.',
      'Or call the clerk.',
      'Never sign it twice.',
      copy.FORM_101B_LINK,
    ])('fails "%s"', (sentence) => {
      expect(imperativeClauses(sentence).length).toBeGreaterThan(0);
    });

    it.each([
      'the rule says you black out all but the last 4 digits',
      "If it has not, the rule says you file the provider's certificate.",
      'When DigniFi can check your answers, this page lists any you have not given yet.',
      "Through eSR, the court's online system",
    ])('passes "%s"', (sentence) => {
      expect(imperativeClauses(sentence)).toEqual([]);
    });

    // These three read a value copy.ts holds, so they stay red until the words are in
    it.each(['GUIDE_MEETING_OATH', 'GUIDE_AMEND_SERVE'])('passes %s', (name) => {
      expect(typeof strings[name]).toBe('string');
      expect(imperativeClauses(strings[name] as string)).toEqual([]);
    });

    it('passes GUIDE_SOURCE_READ under its key, though "read" opens it', () => {
      expect(typeof strings.GUIDE_SOURCE_READ).toBe('string');
      expect(imperativeClauses(strings.GUIDE_SOURCE_READ as string).length).toBeGreaterThan(0);
      expect(clausesOfName('GUIDE_SOURCE_READ')).toEqual([]);
    });
  });

  it('no_guide_or_reused_sentence_gives_an_instruction', () => {
    for (const name of [...GUIDE_NAMES, ...REUSED_IN_GUIDE]) {
      expect(strings[name], name).toBeDefined();
      expect(clausesOfName(name), name).toEqual([]);
    }
  });

  it('no_guide_string_holds_a_date', () => {
    const date =
      /\b(January|February|March|April|May|June|July|August|September|October|November|December) \d{1,2}\b|\d{4}-\d{2}-\d{2}|\b\d{1,2}\/\d{1,2}\/\d{2,4}\b/;
    for (const name of GUIDE_NAMES) {
      for (const text of stringsOf(strings[name])) {
        expect(text, name).not.toMatch(date);
      }
    }
  });

  it.each(GUIDE_NAMES)('%s carries its counsel mark on the line above', (name) => {
    const mark = C_46.includes(name) ? 'C-46' : 'C-36';
    expect(copySource).toMatch(new RegExp(`// DRAFT: counsel ${mark}\\nexport const ${name}\\b`));
  });

  it('marks_96_constants_C_36_in_copy_and_none_in_form_text', () => {
    expect(copySource.match(/^\/\/ DRAFT: counsel C-36$/gm)).toHaveLength(96);
    expect(formTextSource.match(/DRAFT: counsel C-36/g)).toBeNull();
  });
});

// R-20 (g): the guide imports every word it renders from copy.ts, and no other. The plan counts 121
// (102 + 19); I23 cut two names, so the sets are 100 + 19 = 119.
describe("the guide's imports from copy.ts", () => {
  it('the_guide_imports_every_word_it_renders_from_copy_and_no_other', () => {
    const block = guideSource.match(/import \{([^}]*)\} from '\.\.\/\.\.\/constants\/copy';/);
    expect(block, 'one import from constants/copy').not.toBeNull();
    const imported = block![1]
      .split(',')
      .map((name) => name.trim())
      .filter(Boolean);
    expect(new Set(imported).size).toBe(imported.length);
    const expected = [...GUIDE_NAMES, ...REUSED_IN_GUIDE];
    expect(expected).toHaveLength(119);
    expect([...imported].sort()).toEqual([...expected].sort());
    expect(guideSource.match(/from '\.\.\/\.\.\/constants\/copy'/g)).toHaveLength(1);
  });
});

// R-20 (h): the guide writes Form 101's two headings inside straight quotation marks, as Review's
// print note does. PF-4: createElement, since this file is .ts, and the component is loaded inside
// the test.
describe("the guide's quotes of Form 101's headings", () => {
  it('form_101s_headings_render_inside_straight_quotation_marks', async () => {
    // A literal path is resolved when the file is transformed, which would turn (a)-(f) red too
    // while the module is missing; a variable is resolved when this test runs
    const modulePath = '../components/guide/FilingGuide';
    const { FilingGuide } = await import(/* @vite-ignore */ modulePath);
    render(
      createElement(FilingGuide, {
        view: 'review',
        facts: mockGuide,
        division: 'Eastern',
        counselingNotYet: false,
      })
    );
    const rows = screen
      .getAllByText(/^Page [78], headed:/)
      .map((label) => label.parentElement?.textContent ?? '');
    expect(rows).toHaveLength(2);
    expect(rows[0]).toContain('"Part 7: Sign Below"');
    expect(rows[1]).toContain('"For you if you are filing this bankruptcy without an attorney"');
  });
});
