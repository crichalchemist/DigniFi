/**
 * UPL check on Review's sentences (forms step 4i-i, T1)
 *
 * DigniFi gives legal information, never advice. Review asks Form 101 line 15, page 8's two
 * awareness questions and the paid preparer, and says what prints for everyone. Every sentence is
 * the owner's (OC, approved by I14): this file pins each one word for word, its counsel mark, and
 * the rule that no gap sentence offers another answer to a sworn question. It is a named list, not
 * a ^REVIEW_ prefix: 28 older REVIEW_* constants exist.
 */

import { describe, expect, it } from 'vitest';
import * as copy from '../constants/copy';
import copySource from '../constants/copy.ts?raw';
import * as formText from '../constants/formText';
import formTextSource from '../constants/formText.ts?raw';

// The ADVICE list of upl-exemptions-copy.test.ts, copied whole (a test file mustn't import one),
// plus the words the owner's copy was also run through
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
];

// OC section 3's closed list
const REVIEW_COPY_NAMES = [
  'FORM_101_SAYS',
  'REVIEW_COUNSELING_HEADING',
  'REVIEW_COUNSELING_180',
  'REVIEW_COUNSELING_LIST',
  'REVIEW_COUNSELING_LIST_LINK',
  'REVIEW_COUNSELING_NOT_YET',
  'REVIEW_COUNSELING_NOT_YET_NOTE',
  'REVIEW_NOT_REQUIRED_FRAMING',
  'REVIEW_EXIGENT_SHEET',
  'REVIEW_FRAUD_FRAMING',
  'REVIEW_PREPARER_PRINTS',
  'REVIEW_GATE_AWARE_CONSEQUENCES',
  'REVIEW_GATE_AWARE_FRAUD',
  'REVIEW_GATE_PAID_PREPARER',
  'REVIEW_GATE_UPL_ACKNOWLEDGED',
  'REVIEW_DETAIL_COUNSELING',
  'REVIEW_DETAIL_COUNSELING_NOT_YET',
  'REVIEW_DETAIL_NOT_REQUIRED',
  'REVIEW_DETAIL_PREPARER_NAME',
  'REVIEW_PRINTS_HEADING',
  'REVIEW_PRINTS_FORM_101_LINE',
  'REVIEW_PRINTS_FORM_107',
  'REVIEW_PRINTS_LINE_17_NOTE',
  'REVIEW_PRINTS_ATTACHED_PAGES',
  'REVIEW_PRINTS_BY_HAND',
] as const;

const GAP_NAMES = [
  'REVIEW_GATE_AWARE_CONSEQUENCES',
  'REVIEW_GATE_AWARE_FRAUD',
  'REVIEW_GATE_PAID_PREPARER',
  'REVIEW_GATE_UPL_ACKNOWLEDGED',
  'REVIEW_DETAIL_COUNSELING',
  'REVIEW_DETAIL_COUNSELING_NOT_YET',
  'REVIEW_DETAIL_NOT_REQUIRED',
  'REVIEW_DETAIL_PREPARER_NAME',
];

const PREPARER_NAMES = [
  'REVIEW_PREPARER_PRINTS',
  'REVIEW_GATE_PAID_PREPARER',
  'REVIEW_DETAIL_PREPARER_NAME',
  'REVIEW_PREPARER_NAME_FORMS',
];

const LINE_17_NAMES = ['EXEMPTIONS_LINE_17_LEAD', 'EXEMPTIONS_LINE_17_GAP'];

// The constants this task adds to formText.ts (OC section 1)
const FORM_TEXT_ADDED = [
  'FORM_101_LINE_15',
  'FORM_101_LINE_15_LEAD',
  'FORM_101_LINE_15_CERTIFICATE',
  'FORM_101_LINE_15_CERTIFICATE_NOTE',
  'FORM_101_LINE_15_NO_CERTIFICATE',
  'FORM_101_LINE_15_NO_CERTIFICATE_NOTE',
  'FORM_101_LINE_15_EXIGENT',
  'FORM_101_LINE_15_EXIGENT_SHEET',
  'FORM_101_LINE_15_EXIGENT_NOTE',
  'FORM_101_LINE_15_NOT_REQUIRED',
  'FORM_101_LINE_15_INCAPACITY',
  'FORM_101_LINE_15_DISABILITY',
  'FORM_101_LINE_15_ACTIVE_DUTY',
  'FORM_101_LINE_15_MOTION',
  'FORM_101_LINE_17',
  'FORM_101_LINE_17_CHAPTER_7',
  'FORM_101_PAGE_8_HEADING',
  'FORM_101_PAGE_8_AWARE_CONSEQUENCES',
  'FORM_101_PAGE_8_AWARE_FRAUD',
  'FORM_101_PAGE_8_PAID_PREPARER',
  'FORM_101_PAGE_8_PREPARER_NAME',
  'FORM_101_PAGE_8_FORM_119',
  'FORM_101_LINE_7_CHAPTER_7',
  'FORM_101_LINE_13_NO',
  'FORM_107_ATTACHED_PAGES',
];

const held = copy as Record<string, unknown>;
const heldForms = formText as Record<string, unknown>;

function stringsOf(value: unknown): string[] {
  if (typeof value === 'string') return [value];
  if (Array.isArray(value)) return value.filter((v): v is string => typeof v === 'string');
  return [];
}

function adviceIn(sentence: string) {
  return ADVICE.filter((pattern) => pattern.test(sentence)).map(String);
}

describe('step 12 gives information, never advice', () => {
  it.each(REVIEW_COPY_NAMES)('%s matches no advice pattern', (name) => {
    expect(typeof held[name]).toBe('string');
    expect(adviceIn(held[name] as string)).toEqual([]);
  });

  // So a list that stopped matching can't pass by saying nothing
  it.each(['You should choose this.', 'This will probably work.', 'Most people pick this.'])(
    'the list catches "%s"',
    (sentence) => {
      expect(adviceIn(sentence)).not.toEqual([]);
    }
  );
});

describe('every step 12 sentence carries its counsel mark', () => {
  const C49_NAMES = ['REVIEW_GATE_UPL_ACKNOWLEDGED'];
  const C40 = [...REVIEW_COPY_NAMES, 'UST_COUNSELING_AGENCIES_URL'].filter(
    (name) => !PREPARER_NAMES.includes(name) && !C49_NAMES.includes(name)
  );

  it.each(C49_NAMES)('%s carries C-49', (name) => {
    expect(copySource).toMatch(new RegExp(`// DRAFT: counsel C-49\\nexport const ${name}\\b`));
  });

  it.each(C40)('%s carries C-40', (name) => {
    expect(copySource).toMatch(new RegExp(`// DRAFT: counsel C-40\\nexport const ${name}\\b`));
  });

  it.each(PREPARER_NAMES)('%s carries C-43 (DIG-590)', (name) => {
    expect(copySource).toMatch(
      new RegExp(`// DRAFT: counsel C-43 \\(DIG-590\\)\\nexport const ${name}\\b`)
    );
  });

  it.each(LINE_17_NAMES)('%s carries C-45', (name) => {
    expect(copySource).toMatch(new RegExp(`// DRAFT: counsel C-45\\nexport const ${name}\\b`));
  });

  it.each([
    'FORM_101_PAGE_8_PAID_PREPARER',
    'FORM_101_PAGE_8_PREPARER_NAME',
    'FORM_101_PAGE_8_FORM_119',
  ])('%s carries C-43 (DIG-590) in formText.ts', (name) => {
    expect(formTextSource).toMatch(
      new RegExp(`// DRAFT: counsel C-43 \\(DIG-590\\)\\nexport const ${name}\\b`)
    );
  });
});

describe('no gap sentence offers another answer', () => {
  it('the gap names are exactly the eight, a closed set', () => {
    const found = Object.keys(copy).filter((key) => /^REVIEW_(GATE|DETAIL)_/.test(key));
    expect(found.sort()).toEqual([...GAP_NAMES].sort());
  });

  // OC section 2's one rule: a gap states what is missing, never a way out of a sworn question.
  // The test can't ban "choose": REVIEW_DETAIL_NOT_REQUIRED approves "Choose which of ...".
  it.each(GAP_NAMES)('%s offers no other answer', (name) => {
    const sentence = held[name] as string;
    expect(sentence).not.toContain(' or change your answer');
    expect(sentence).not.toContain(' or choose another answer');
    expect(sentence).not.toMatch(/\b(Yes|No)\b/);
  });
});

describe('no constant the owner ruled out ships', () => {
  const all = [
    ...REVIEW_COPY_NAMES.map((name) => held[name]),
    held.UST_COUNSELING_AGENCIES_URL,
    held.REVIEW_PREPARER_NAME_FORMS,
    ...LINE_17_NAMES.map((name) => held[name]),
    ...FORM_TEXT_ADDED.flatMap((name) => stringsOf(heldForms[name])),
  ].flatMap(stringsOf);

  it('holds no "doesn\'t charge" or "doesn\'t prepare Form 119" (I4, I14(4))', () => {
    for (const text of all) {
      expect(text).not.toMatch(/doesn't charge/i);
      expect(text).not.toMatch(/doesn't prepare Form 119/i);
    }
  });

  it('holds no "change it later" in copy.ts (I14(6))', () => {
    for (const text of Object.values(copy).flatMap(stringsOf)) {
      expect(text).not.toMatch(/change it later/i);
    }
  });

  it('exports no REVIEW_PAGE_8_HEADING (I14(11))', () => {
    expect(held.REVIEW_PAGE_8_HEADING).toBeUndefined();
    expect(heldForms.REVIEW_PAGE_8_HEADING).toBeUndefined();
    expect(copySource).not.toMatch(/export const REVIEW_PAGE_8_HEADING\b/);
    expect(formTextSource).not.toMatch(/export const REVIEW_PAGE_8_HEADING\b/);
  });
});

// Each sentence as OC gives it (approved by I14), so a change to a filer's words fails here and
// goes back to counsel; the tests above import the constants, so they can't see a change that
// keeps within the patterns
const EXACT_WORDS: [string, string][] = [
  ['FORM_101_SAYS', 'Form 101 says:'],
  [
    'REVIEW_GATE_UPL_ACKNOWLEDGED',
    'Read the statement on the Review & Results step and check its box.',
  ],
  ['REVIEW_COUNSELING_HEADING', 'Credit counseling'],
  [
    'REVIEW_COUNSELING_180',
    'Form 101 asks about a briefing from an approved agency in the 180 days before you file.',
  ],
  [
    'REVIEW_COUNSELING_LIST',
    'The U.S. Trustee Program lists the approved agencies on its website.',
  ],
  ['REVIEW_COUNSELING_LIST_LINK', "The U.S. Trustee Program's list of approved agencies"],
  [
    'UST_COUNSELING_AGENCIES_URL',
    'https://www.justice.gov/ust/list-credit-counseling-agencies-approved-pursuant-11-usc-111',
  ],
  ['REVIEW_COUNSELING_NOT_YET', 'I have not received a briefing about credit counseling yet.'],
  [
    'REVIEW_COUNSELING_NOT_YET_NOTE',
    'This answer is not on the form. It is not an answer about whether you can file. While it is chosen, Form 101 prints line 15 blank.',
  ],
  [
    'REVIEW_NOT_REQUIRED_FRAMING',
    "Line 15 asks only which reason applies. It doesn't ask you to describe your condition.",
  ],
  [
    'REVIEW_FRAUD_FRAMING',
    "Form 101 asks this of everyone who files without an attorney. It is part of the form's notice.",
  ],
  [
    'REVIEW_EXIGENT_SHEET',
    "With this answer, Form 101 prints its box ticked. DigniFi doesn't make the separate sheet the form asks for.",
  ],
  [
    'REVIEW_PREPARER_PRINTS',
    'Your answer, and any name you type, print on Forms 101, 106Dec and 107.',
  ],
  [
    'REVIEW_GATE_AWARE_CONSEQUENCES',
    'Say whether you are aware of what Form 101 says about the consequences of filing.',
  ],
  [
    'REVIEW_GATE_AWARE_FRAUD',
    'Say whether you are aware of what Form 101 says about bankruptcy fraud.',
  ],
  [
    'REVIEW_GATE_PAID_PREPARER',
    'Say whether you paid or agreed to pay someone who is not an attorney to help you fill out your forms.',
  ],
  [
    'REVIEW_DETAIL_COUNSELING',
    'Answer Form 101 line 15, about credit counseling. Until you do, it prints blank.',
  ],
  [
    'REVIEW_DETAIL_COUNSELING_NOT_YET',
    "Form 101 line 15 prints blank while your answer is not one of the form's four choices.",
  ],
  ['REVIEW_DETAIL_NOT_REQUIRED', "Choose which of Form 101 line 15's reasons applies."],
  ['REVIEW_DETAIL_PREPARER_NAME', 'Type the name of the person you paid or agreed to pay.'],
  // The browser's twin of the server's three-form fill of SCHEDULE_I_DETAIL_TOO_LONG's {form}: OC
  // approves that fill's words, not this name (test_the_preparer_label_and_forms_are_the_servers)
  ['REVIEW_PREPARER_NAME_FORMS', 'Forms 101, 106Dec and 107'],
  ['REVIEW_PRINTS_HEADING', 'These print for everyone who files under Chapter 7'],
  ['REVIEW_PRINTS_FORM_101_LINE', 'Form 101 line {n}'],
  ['REVIEW_PRINTS_FORM_107', 'Form 107'],
  [
    'REVIEW_PRINTS_LINE_17_NOTE',
    'Line 17 then asks for your own estimate. It is the last question on the Exempt property step.',
  ],
  [
    'REVIEW_PRINTS_ATTACHED_PAGES',
    'DigniFi answers this box from the pages it attaches. It prints Yes when DigniFi attaches a page, and No when it attaches none.',
  ],
  ['REVIEW_PRINTS_BY_HAND', 'If you attach pages yourself, change this box by hand.'],
  [
    'EXEMPTIONS_LINE_17_LEAD',
    'This question is Form 101 line 17. It asks for your own estimate, and your answer prints on Form 101.',
  ],
  [
    'EXEMPTIONS_LINE_17_GAP',
    'Answer Form 101 line 17, the last question on the Exempt property step.',
  ],
  // Step 1's intro, rewritten in 4i-i (R-32): OC section 3's "Proposed" cell
  [
    'COUNSELING_REQUIREMENT_INTRO',
    'Form 101 says the law requires a credit counseling briefing before you file. The form asks about a briefing from an approved agency in the 180 days before you file. The last step asks about it. That step also says where the approved agencies are listed.',
  ],
];

describe('step 12 and line 17 keep the owner-approved words', () => {
  it.each(EXACT_WORDS)('%s keeps its words', (name, words) => {
    expect(held[name]).toBe(words);
  });

  it('every approved name is pinned', () => {
    expect(EXACT_WORDS.map(([name]) => name).sort()).toEqual(
      [
        ...REVIEW_COPY_NAMES,
        'EXEMPTIONS_LINE_17_LEAD',
        'EXEMPTIONS_LINE_17_GAP',
        'REVIEW_PREPARER_NAME_FORMS',
        'UST_COUNSELING_AGENCIES_URL',
        'COUNSELING_REQUIREMENT_INTRO',
      ].sort()
    );
  });
});
