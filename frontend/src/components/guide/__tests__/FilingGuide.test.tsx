import { render, screen, within } from '@testing-library/react';
import { createElement } from 'react';
import { describe, expect, it } from 'vitest';
import {
  CLERK_PHONE_EASTERN,
  CLERK_PHONE_WESTERN,
  COURT_FORM_101B_URL,
  FEE_TERMS_FEES_PAGE,
  FEE_TERMS_JUDGE,
  FEE_TERMS_NOT_CHECKED,
  FEE_TERMS_RULE,
  FORM_101A_DEPOSIT,
  FORM_101A_DEPOSIT_WITH_CLERK,
  FORM_101A_SAYS,
  FORM_101B_NOT_PREPARED,
  FORM_103A_SAYS,
  GUIDE_ADDRESS_EASTERN,
  GUIDE_ADDRESS_WESTERN,
  GUIDE_AT_FILING_ITEMS,
  GUIDE_AT_FILING_LEAD,
  GUIDE_AT_FILING_PAGE_9,
  GUIDE_CERTIFICATE_CLERK,
  GUIDE_CERTIFICATE_CLERK_NO_DIVISION,
  GUIDE_CERTIFICATE_FORM_LEAD,
  GUIDE_COUNSELING_NOT_YET,
  GUIDE_COUNT_BACK,
  GUIDE_DIVISION_NAMES,
  GUIDE_DROP_BOX_HOURS,
  GUIDE_DROP_BOX_LEAD,
  GUIDE_EDB_LIMITS,
  GUIDE_EDB_PETITION,
  GUIDE_ESR,
  GUIDE_ESR_DOCS,
  GUIDE_FEE_EDB_LEAD,
  GUIDE_FEE_LR_A,
  GUIDE_FEE_LR_C,
  GUIDE_FEE_NONE,
  GUIDE_FEE_WAIVER,
  GUIDE_FEE_WAIVER_TABLE,
  GUIDE_FORM_101A_BOXES_BLANK,
  GUIDE_FORM_101A_DEPOSIT,
  GUIDE_FORM_101A_FORM_101B_LINK,
  GUIDE_FORM_101A_LINE_11,
  GUIDE_FORM_108_COPIES,
  GUIDE_FORM_108_DIFFER,
  GUIDE_FORM_108_LAW,
  GUIDE_FORM_108_PACKET,
  GUIDE_FROM_THE_FORM,
  GUIDE_HEADING_COUNSELING,
  GUIDE_HEADING_FILING,
  GUIDE_HEADING_SIGNING,
  GUIDE_INTRO,
  GUIDE_LABELS,
  GUIDE_PACKET_SAYS,
  GUIDE_PAY_ADVICES,
  GUIDE_REST_ITEMS,
  GUIDE_REST_LATER,
  GUIDE_REST_LEAD,
  GUIDE_REVISION_LIST_OF_CREDITORS,
  GUIDE_REVISIONS_LEAD,
  GUIDE_SIGNING_BLANKS,
  GUIDE_SIGNING_PAGE_8,
  GUIDE_SIGNING_SUPP,
  GUIDE_SIGNING_SUPP_REVIEW,
  GUIDE_SOURCES_HEADING,
  GUIDE_SOURCES_NOTE,
  GUIDE_SUPP_TIMING,
  GUIDE_TITLE,
  GUIDE_WAYS_LEAD,
  GUIDE_WHERE_BOTH,
  GUIDE_WHERE_OFFICE,
  PLANS_DEADLINE_LABEL,
  PLANS_EFFECTS_HELP,
  VENUE_DIVISION_EASTERN,
  VENUE_DIVISION_WESTERN,
} from '../../../constants/copy';
import * as copy from '../../../constants/copy';
import {
  FORM_101_LINE_11_NOTICE,
  FORM_101_LINE_15_NO_CERTIFICATE_NOTE,
  FORM_101A_GATE_SENTENCE,
  FORM_101A_SERVICE_CONDITIONS,
  FORM_101A_SERVICE_SENTENCE,
  FORM_101A_STAY_HEADING_B,
  FORM_101B_STAY_SENTENCE,
  FORM_103A_LINE_2_DEADLINE,
  FORM_108_DEADLINE,
  FORM_122A1_SUPP_INSTRUCTION,
  ILND_DROP_BOX_DAYS,
  ILND_DROP_BOX_LOCATION_EASTERN,
  ILND_DROP_BOX_LOCATION_WESTERN,
  ILND_GUIDE_DISCHARGE,
  ILND_PACKET_COUNTER_PAYMENTS,
  ILND_PACKET_FEE_ROUTES,
  ILND_PACKET_MAIL_CHICAGO,
  ILND_PACKET_MAIL_PAYMENT_LEAD,
  ILND_PACKET_MAIL_ROCKFORD,
  STATUTE_362_H,
  STATUTE_362_H_CITATION,
  STATUTE_521_A_2_A,
  STATUTE_521_A_2_A_CITATION,
  STATUTE_521_A_2_B,
  STATUTE_521_A_2_B_CITATION,
  STATUTE_521_A_6,
  STATUTE_521_A_6_CITATION,
} from '../../../constants/formText';
import type { FormType } from '../../../types/api';
import { formatIsoDate } from '../../../utils/formatIsoDate';
import { mockGuide } from '../../../test/mocks/handlers';
import { FilingGuide, type FilingGuideProps } from '../FilingGuide';
import { GUIDE_CITES, GUIDE_SOURCES } from '../guideSources';
import { GUIDE_SOURCES_READ_ON } from '../guideSourcesReadOn';

const strings = copy as Record<string, unknown>;

// A local copy of handlers.ts's mockPacket: a below-median filer who pays in full, the 15 forms
// every packet holds and none of the six conditional ones
const BASE_PACKET: FormType[] = [
  'form_101',
  'form_106dec',
  'form_106sum',
  'form_107',
  'form_121',
  'list_of_creditors',
  'form_122a1',
  'schedule_a_b',
  'schedule_c',
  'schedule_d',
  'schedule_e_f',
  'schedule_g',
  'schedule_h',
  'schedule_i',
  'schedule_j',
];
const CONDITIONAL: FormType[] = [
  'form_101a',
  'form_103a',
  'form_103b',
  'form_108',
  'form_122a1_supp',
  'form_122a2',
];

const RENDERS: Record<1 | 2 | 3 | 4, FilingGuideProps> = {
  1: { view: 'review', facts: mockGuide, division: 'Eastern', counselingNotYet: true },
  2: {
    view: 'review',
    facts: { fee: null, amendment_fee: null, division: null },
    division: null,
    counselingNotYet: false,
  },
  3: {
    view: 'dashboard',
    packet: [...BASE_PACKET, ...CONDITIONAL],
    facts: {
      ...mockGuide,
      division: 'Western',
      amendment_fee: {
        amount: '38.00',
        source_url: 'https://www.ilnb.uscourts.gov/fee-schedule',
        effective_date: '2026-12-01',
      },
    },
  },
  4: { view: 'dashboard', packet: BASE_PACKET, facts: null },
};

/** The element's text with its source tags taken out, whitespace collapsed and trimmed */
function sentenceText(el: Element): string {
  const clone = el.cloneNode(true) as Element;
  clone.querySelectorAll('a[aria-label^="[S"]').forEach((a) => a.remove());
  return (clone.textContent ?? '').replace(/\s+/g, ' ').trim();
}

function draw(props: FilingGuideProps) {
  render(createElement(FilingGuide, props));
  return props.view === 'review'
    ? screen.getByRole('group', { name: GUIDE_TITLE })
    : screen.getByRole('region', { name: GUIDE_TITLE });
}

/** The innermost elements whose sentence holds the text */
function holders(group: HTMLElement, text: string): Element[] {
  const hits = Array.from(group.querySelectorAll('*')).filter((el) =>
    sentenceText(el).includes(text)
  );
  return hits.filter((el) => !hits.some((other) => other !== el && el.contains(other)));
}

/** The innermost elements whose whole sentence is the text */
function exactHolders(group: HTMLElement, text: string): Element[] {
  const hits = Array.from(group.querySelectorAll('*')).filter((el) => sentenceText(el) === text);
  return hits.filter((el) => !hits.some((other) => other !== el && el.contains(other)));
}

/** A GUIDE_LABELS label: a <strong> of its own, never a heading */
function labelEl(group: HTMLElement, text: string): Element {
  const hit = Array.from(group.querySelectorAll('strong')).find((el) => el.textContent === text);
  expect(hit, `label ${text}`).toBeDefined();
  return hit!;
}

/** Each entry follows the one before it in the document (a string by its first holder) */
function expectInOrder(group: HTMLElement, sequence: Array<string | Element>) {
  const found = sequence.map((entry) =>
    typeof entry === 'string' ? holders(group, entry)[0] : entry
  );
  found.forEach((el, i) => {
    expect(el, `entry ${i}: ${String(sequence[i]).slice(0, 40)}`).toBeDefined();
    if (i === 0) return;
    const follows = found[i - 1].compareDocumentPosition(el) & Node.DOCUMENT_POSITION_FOLLOWING;
    expect(follows, `"${sequence[i - 1]}" then "${sequence[i]}"`).toBeTruthy();
  });
}

function items(list: Element | null): string[] {
  return Array.from(list?.children ?? []).map((li) => (li.textContent ?? '').trim());
}

/** A top-level item's own label: its first text node, never its nested sub-rows */
function labelOf(li: Element): string {
  return (li.firstChild?.textContent ?? '').trim();
}

function sectionOf(group: HTMLElement, heading: string): HTMLElement {
  return within(group).getByRole('heading', { name: heading, hidden: true }).parentElement!;
}

function listAfter(group: HTMLElement, lead: string): Element {
  const next = within(group).getByText(lead).nextElementSibling;
  expect(next?.tagName).toBe('UL');
  return next!;
}

const EDITIONS = [
  'Form 101 (12/26)',
  'Form 106Dec (12/15)',
  'Form 106Sum (12/15)',
  'Form 107 (04/25)',
  'Form 121 (12/15)',
  GUIDE_REVISION_LIST_OF_CREDITORS,
  'Form 122A-1 (12/19)',
  'Schedule A/B (Form 106A/B) (12/15)',
  'Schedule C (Form 106C) (12/26)',
  'Schedule D (Form 106D) (12/15)',
  'Schedule E/F (Form 106E/F) (12/15)',
  'Schedule G (Form 106G) (12/15)',
  'Schedule H (Form 106H) (12/15)',
  'Schedule I (Form 106I) (12/15)',
  'Schedule J (Form 106J) (12/15)',
];

const PLACES = [
  'Form 101',
  'Form 101A, when it is in your packet',
  'Form 103A, Part 2, when it is in your packet',
  'Form 103B, Part 5, when it is in your packet',
  'Form 106Dec',
  'Form 107, Part 12',
  'Form 108, Part 3, when it is in your packet',
  'Form 121, Part 3',
  'Form 122A-1, Part 3',
  'Form 122A-2, Part 5, when it is in your packet',
];

describe('FilingGuide opening, Signing, Credit counseling and Sources', () => {
  it('the_dashboard_opens_with_the_count_back_and_its_packets_editions', () => {
    const group = draw({ view: 'dashboard', facts: mockGuide, packet: BASE_PACKET });
    expect(within(group).getByText(GUIDE_INTRO)).toBeInTheDocument();
    expect(within(group).getByText(GUIDE_COUNT_BACK)).toBeInTheDocument();
    expect(items(listAfter(group, GUIDE_REVISIONS_LEAD))).toEqual(EDITIONS);
  });

  it('review_lists_all_21_editions_and_names_the_six_conditional_ones_by_rule', () => {
    const group = draw(RENDERS[1]);
    const list = items(listAfter(group, GUIDE_REVISIONS_LEAD));
    expect(list).toHaveLength(21);
    for (const text of [
      'Form 101A (12/15), when it is in your packet',
      'Form 103A (12/15), when it is in your packet',
      'Form 103B (12/15), when it is in your packet',
      'Form 108 (12/15), when it is in your packet',
      'Form 122A-1Supp (12/15), when it is in your packet',
      'Form 122A-2 (04/25), when it is in your packet',
    ]) {
      expect(list).toContain(text);
    }
  });

  it('review_lists_all_ten_places_to_sign_by_rule', () => {
    const group = draw(RENDERS[1]);
    const lead = within(group).getByText(copy.GUIDE_SIGNING_FORMS_REVIEW);
    const list = lead.nextElementSibling!;
    const rows = Array.from(list.children);
    expect(rows.map(labelOf)).toEqual(PLACES);
    expect(rows[0].querySelectorAll(':scope > ul > li')).toHaveLength(2);
    expect(rows[9].textContent?.trim().endsWith(GUIDE_FROM_THE_FORM)).toBe(true);
    expect(rows.filter((li) => li.textContent?.includes(GUIDE_FROM_THE_FORM))).toHaveLength(1);
  });

  it('the_dashboard_lists_the_places_to_sign_of_the_forms_in_its_packet', () => {
    const group = draw({
      view: 'dashboard',
      facts: mockGuide,
      packet: [...BASE_PACKET, 'form_108', 'form_122a2'],
    });
    const list = within(group).getByText(copy.GUIDE_SIGNING_FORMS_PACKET).nextElementSibling!;
    expect(Array.from(list.children).map(labelOf)).toEqual([
      'Form 101',
      'Form 106Dec',
      'Form 107, Part 12',
      'Form 108, Part 3',
      'Form 121, Part 3',
      'Form 122A-1, Part 3',
      'Form 122A-2, Part 5',
    ]);
  });

  it('form_101s_two_places_are_named_by_the_forms_own_headings_in_quotation_marks', () => {
    const group = draw(RENDERS[1]);
    const list = within(group).getByText(copy.GUIDE_SIGNING_FORMS_REVIEW).nextElementSibling!;
    const [page7, page8] = Array.from(list.children[0].querySelectorAll(':scope > ul > li'));
    const head = (li: Element) =>
      Array.from(li.querySelectorAll(':scope > span'))
        .slice(0, 2)
        .map((s) => s.textContent)
        .join(' ');
    expect(head(page7)).toBe('Page 7, headed: "Part 7: Sign Below"');
    expect(head(page8)).toBe(
      'Page 8, headed: "For you if you are filing this bankruptcy without an attorney"'
    );
    expect(page8.textContent).toContain(GUIDE_SIGNING_PAGE_8);
    expect(page7.textContent).not.toContain(GUIDE_SIGNING_PAGE_8);
  });

  it('the_signing_supp_sentence_follows_the_view', () => {
    const withSupp = draw({
      view: 'dashboard',
      facts: mockGuide,
      packet: [...BASE_PACKET, 'form_122a1_supp'],
    });
    const [supp] = holders(withSupp, GUIDE_SIGNING_SUPP);
    expect(supp.textContent).toContain(GUIDE_FROM_THE_FORM);
    expect(holders(withSupp, GUIDE_SIGNING_SUPP_REVIEW)).toHaveLength(0);
    document.body.innerHTML = '';

    const review = draw(RENDERS[1]);
    const [byRule] = holders(review, GUIDE_SIGNING_SUPP_REVIEW);
    expect(byRule.textContent).toContain(GUIDE_FROM_THE_FORM);
    expect(holders(review, GUIDE_SIGNING_SUPP)).toHaveLength(0);
    // the 122A-2 sign-place row and the Supp sentence, and nowhere else (R-OP-a)
    expect(within(review).getAllByText(GUIDE_FROM_THE_FORM)).toHaveLength(2);
    document.body.innerHTML = '';

    const plain = draw({ view: 'dashboard', facts: mockGuide, packet: BASE_PACKET });
    expect(holders(plain, GUIDE_SIGNING_SUPP)).toHaveLength(0);
    expect(holders(plain, GUIDE_SIGNING_SUPP_REVIEW)).toHaveLength(0);
  });

  it('the_blank_answers_pointer_shows_in_the_signing_section', () => {
    for (const n of [1, 3] as const) {
      const group = draw(RENDERS[n]);
      expect(
        within(sectionOf(group, GUIDE_HEADING_SIGNING)).getByText(GUIDE_SIGNING_BLANKS)
      ).toBeInTheDocument();
      document.body.innerHTML = '';
    }
  });

  it.each([
    ['review', 'Eastern', `${GUIDE_CERTIFICATE_CLERK} ${CLERK_PHONE_EASTERN}.`],
    ['review', 'Western', `${GUIDE_CERTIFICATE_CLERK} ${CLERK_PHONE_WESTERN}.`],
    ['review', null, GUIDE_CERTIFICATE_CLERK_NO_DIVISION],
    ['dashboard', 'Eastern', `${GUIDE_CERTIFICATE_CLERK} ${CLERK_PHONE_EASTERN}.`],
    ['dashboard', 'Western', `${GUIDE_CERTIFICATE_CLERK} ${CLERK_PHONE_WESTERN}.`],
    ['dashboard', null, GUIDE_CERTIFICATE_CLERK_NO_DIVISION],
  ] as const)('the_certificate_pointer_follows_the_division (%s, %s)', (view, division, text) => {
    const group = draw(
      view === 'review'
        ? // the facts name the other division: Review reads its own prop (R-7)
          {
            view,
            facts: { ...mockGuide, division: division === 'Eastern' ? 'Western' : 'Eastern' },
            division,
            counselingNotYet: false,
          }
        : { view, facts: { ...mockGuide, division }, packet: BASE_PACKET }
    );
    expect(holders(group, text)).toHaveLength(1);
    expect(sentenceText(holders(group, text)[0])).toBe(text);
  });

  it('the_not_yet_pointer_shows_on_review_only_while_line_15_is_not_yet', () => {
    expect(within(draw(RENDERS[1])).getByText(GUIDE_COUNSELING_NOT_YET)).toBeInTheDocument();
    document.body.innerHTML = '';
    expect(within(draw(RENDERS[2])).queryByText(GUIDE_COUNSELING_NOT_YET)).toBeNull();
    document.body.innerHTML = '';
    expect(within(draw(RENDERS[3])).queryByText(GUIDE_COUNSELING_NOT_YET)).toBeNull();
    document.body.innerHTML = '';
    expect(within(draw(RENDERS[4])).queryByText(GUIDE_COUNSELING_NOT_YET)).toBeNull();
  });

  it('the_sources_footer_lists_27_sources_each_read_on_the_one_date', () => {
    for (const n of [1, 4] as const) {
      const group = draw(RENDERS[n]);
      const list = sectionOf(group, GUIDE_SOURCES_HEADING).querySelector('ol')!;
      const rows = Array.from(list.children);
      expect(rows).toHaveLength(27);
      rows.forEach((li, i) => {
        expect(li.textContent).toContain(`[${GUIDE_SOURCES[i].id}]`);
        expect(li.textContent).toContain(`read ${formatIsoDate(GUIDE_SOURCES_READ_ON)}`);
      });
      const s14 = rows.find((li) => li.textContent?.startsWith('[S14]'))!;
      expect(s14.querySelectorAll('a')).toHaveLength(2);
      document.body.innerHTML = '';
    }
  });

  it('a_dashboard_with_no_packet_renders_reviews_words', () => {
    const dashboard = draw({ view: 'dashboard', facts: mockGuide, packet: null });
    expect(dashboard.tagName).toBe('SECTION');
    const dashboardText = (dashboard.textContent ?? '').replace(/\s+/g, ' ').trim();
    document.body.innerHTML = '';
    const review = draw({
      view: 'review',
      facts: mockGuide,
      division: 'Eastern',
      counselingNotYet: false,
    });
    expect(review.tagName).toBe('DETAILS');
    expect((review.textContent ?? '').replace(/\s+/g, ' ').trim()).toBe(dashboardText);
  });
});

// R-15: each cited sentence renders exactly its tags, in an element of its own
type Row = [name: string, render: 1 | 2 | 3 | 4, text: string, count?: number];

const word = (name: string): string => strings[name] as string;
const keyed = (name: string, render: 1 | 2 | 3 | 4 = 1): Row => [name, render, word(name)];

const CITED_HERE = [
  'GUIDE_SIGNING_HAND',
  'GUIDE_COPIES',
  'GUIDE_PHOTO_ID',
  'GUIDE_COUNSELING_180',
  'GUIDE_COUNSELING_EXCEPTIONS',
  'GUIDE_COUNSELING_HOW',
  'REVIEW_COUNSELING_LIST',
  'GUIDE_COUNSELING_PACKET_LIST',
  'GUIDE_CERTIFICATE_CHECKLIST',
  'GUIDE_CERTIFICATE_GUIDE',
  'GUIDE_CERTIFICATE_DIFFER',
];

// Filing's GUIDE_CITES keys, 27 of the 29 here; GUIDE_FEE (a filled sentence) and GUIDE_WHERE_BOTH
// (no division) have rows of their own below
const CITED_FILING = [
  'GUIDE_AT_FILING_LEAD',
  'GUIDE_AT_FILING_PAGE_9',
  'GUIDE_SUPP_TIMING',
  'GUIDE_REST_LEAD',
  'GUIDE_REST_LATER',
  'GUIDE_PAY_ADVICES',
  'GUIDE_FORM_101A_LINE_11',
  'GUIDE_FORM_101A_DEPOSIT',
  'GUIDE_FORM_108_LAW',
  'GUIDE_FORM_108_COPIES',
  'GUIDE_FORM_108_PACKET',
  'GUIDE_WAYS_LEAD',
  'GUIDE_EDB_LIMITS',
  'GUIDE_EDB_PETITION',
  'GUIDE_ESR',
  'GUIDE_ESR_DOCS',
  'GUIDE_WHERE_OFFICE',
  'GUIDE_DROP_BOX_LEAD',
  'GUIDE_FEE_LR_A',
  'GUIDE_FEE_LR_C',
  'GUIDE_PACKET_SAYS',
  'GUIDE_FEE_EDB_LEAD',
  'FEE_TERMS_RULE',
  'FEE_TERMS_JUDGE',
  'FEE_TERMS_FEES_PAGE',
  'GUIDE_FEE_WAIVER',
  'GUIDE_FEE_WAIVER_TABLE',
];
const FEE_FILLED = "The Chapter 7 filing fee on the court's fee schedule is $338.00.";

// After filing's GUIDE_CITES keys, 15 of the 17 here (GUIDE_AMEND_FEE and GUIDE_AMEND_FEE_NONE have
// rows of their own below), and Help's one
const CITED_AFTER = [
  'GUIDE_MEETING',
  'GUIDE_MEETING_ZOOM',
  'GUIDE_MEETING_OATH',
  'GUIDE_TRUSTEE_TAX',
  'GUIDE_TRUSTEE_LEAD',
  'GUIDE_TRUSTEE_PREFERENCES',
  'GUIDE_COURSE',
  'GUIDE_COURSE_LIST',
  'GUIDE_GUIDE_SAYS',
  'GUIDE_COURSE_DISCHARGE',
  'GUIDE_COURSE_CERTIFICATE',
  'GUIDE_COURSE_NOTICE',
  'GUIDE_FORM_108_PERFORM',
  'GUIDE_FORM_108_STATUTES',
  'GUIDE_AMEND_SERVE',
  'PLANS_EFFECTS_HELP',
];
const AMEND_FILLED = "The court's fee schedule lists $38.00 for adding creditors after you file.";

const SWEEP: Row[] = [
  ...CITED_HERE.map((name) => keyed(name)),
  ...CITED_FILING.map((name) => keyed(name)),
  ...CITED_AFTER.map((name) => keyed(name)),
  ['GUIDE_FEE', 1, FEE_FILLED],
  ['GUIDE_AMEND_FEE', 3, AMEND_FILLED],
  keyed('GUIDE_AMEND_FEE_NONE', 2),
  keyed('GUIDE_WHERE_BOTH', 2),
  keyed('GUIDE_FORM_101A_FORM_101B_LINK'),
  // Filing's untagged sentences of five words or more
  keyed('GUIDE_FORM_101A_BOXES_BLANK'),
  keyed('GUIDE_FORM_108_DIFFER'),
  keyed('GUIDE_FEE_NONE', 2),
  keyed('VENUE_DIVISION_EASTERN'),
  keyed('VENUE_DIVISION_WESTERN', 3),
  keyed('FORM_101A_DEPOSIT', 2),
  [
    'FORM_101A_DEPOSIT_WITH_CLERK (Eastern)',
    1,
    `${FORM_101A_DEPOSIT_WITH_CLERK} ${CLERK_PHONE_EASTERN}.`,
  ],
  keyed('FORM_101B_NOT_PREPARED'),
  keyed('FEE_TERMS_NOT_CHECKED'),
  ['FORM_101A_SAYS', 1, FORM_101A_SAYS, 2],
  keyed('GUIDE_SIGNING_FORMS_REVIEW'),
  keyed('GUIDE_SIGNING_FORMS_PACKET', 3),
  // untagged on purpose, five words or more
  keyed('GUIDE_INTRO'),
  keyed('GUIDE_COUNT_BACK'),
  keyed('GUIDE_REVISIONS_LEAD'),
  keyed('GUIDE_SIGNING_BLANK'),
  keyed('GUIDE_SIGNING_PAGE_8'),
  keyed('GUIDE_SIGNING_BLANKS'),
  keyed('GUIDE_COUNSELING_NOT_YET'),
  keyed('GUIDE_SOURCES_NOTE'),
  keyed('GUIDE_SIGNING_DATE'),
  keyed('GUIDE_SIGNING_LINE_15'),
  keyed('GUIDE_SIGNING_NONE'),
  keyed('GUIDE_REVISION_LIST_OF_CREDITORS'),
  keyed('GUIDE_SIGNING_SUPP', 3),
  keyed('GUIDE_SIGNING_SUPP_REVIEW'),
  keyed('REVIEW_COUNSELING_LIST_LINK'),
  keyed('GUIDE_CERTIFICATE_FORM_LEAD'),
  ['GUIDE_CERTIFICATE_CLERK (Eastern)', 1, `${GUIDE_CERTIFICATE_CLERK} ${CLERK_PHONE_EASTERN}.`],
  ['GUIDE_CERTIFICATE_CLERK (Western)', 3, `${GUIDE_CERTIFICATE_CLERK} ${CLERK_PHONE_WESTERN}.`],
  keyed('GUIDE_CERTIFICATE_CLERK_NO_DIVISION', 2),
];

const NO_FORM_LABEL = ['GUIDE_SIGNING_DATE', 'GUIDE_SIGNING_LINE_15', 'GUIDE_SIGNING_NONE'];

describe('the render sweep', () => {
  it('names every GUIDE_CITES key', () => {
    const named = new Set(SWEEP.map(([name]) => name));
    const cited = [
      ...CITED_HERE,
      ...CITED_FILING,
      ...CITED_AFTER,
      'GUIDE_FEE',
      'GUIDE_WHERE_BOTH',
      'GUIDE_AMEND_FEE',
      'GUIDE_AMEND_FEE_NONE',
    ];
    for (const name of cited) expect(named.has(name), name).toBe(true);
    for (const name of cited) expect(GUIDE_CITES[name], name).toBeDefined();
    expect(CITED_FILING).toHaveLength(27);
    expect(CITED_AFTER).toHaveLength(16);
  });

  it.each(SWEEP)(
    'each_cited_sentence_renders_exactly_its_tags: %s',
    (name, render, text, count) => {
      const group = draw(RENDERS[render]);
      const found = holders(group, text);
      expect(found, `${name} not found`).toHaveLength(count ?? 1);
      const base = name.replace(/ \(.*\)$/, '');
      const ids = GUIDE_CITES[base] ?? [];
      for (const el of found) {
        const links = Array.from(el.querySelectorAll('a[aria-label^="[S"]'));
        expect(links.map((a) => a.textContent)).toEqual(ids.map((id) => `[${id}]`));
        links.forEach((a, i) => {
          const source = GUIDE_SOURCES.find((s) => s.id === ids[i])!;
          expect(a.getAttribute('href')).toBe(source.url);
          expect(a.getAttribute('target')).toBe('_blank');
          expect(a.getAttribute('rel')).toBe('noopener noreferrer');
          expect(a.getAttribute('aria-label')).toBe(`[${ids[i]}] ${source.title}`);
          expect(a.getAttribute('aria-label')!.startsWith(a.textContent!)).toBe(true);
        });
        if (NO_FORM_LABEL.includes(name)) {
          expect(el.textContent).not.toContain(GUIDE_FROM_THE_FORM);
        }
        // a cited lead reads as one with its tags taken out
        if (name === 'GUIDE_PACKET_SAYS') expect(sentenceText(el).endsWith('say:')).toBe(true);
      }
    }
  );

  it('the_first_row_links_are_named_for_their_sources', () => {
    const group = draw(RENDERS[1]);
    const [el] = holders(group, copy.GUIDE_SIGNING_HAND);
    expect(Array.from(el.querySelectorAll('a')).map((a) => a.getAttribute('aria-label'))).toEqual([
      '[S1] Instructions Packet for Filing Bankruptcy (Effective February 2026)',
      '[S2] Electronic Drop Box (eDB)',
    ]);
  });
});

// Document order, from Reference F's items 1-4 and 8 (not from the component): each holder follows
// the one before it
describe('the guide keeps Reference F order', () => {
  const VIEWS: Array<[string, 1 | 3 | 4, string]> = [
    ['review (not yet)', 1, `${GUIDE_CERTIFICATE_CLERK} ${CLERK_PHONE_EASTERN}.`],
    ['dashboard with the Supp', 3, `${GUIDE_CERTIFICATE_CLERK} ${CLERK_PHONE_WESTERN}.`],
    ['dashboard without a division', 4, GUIDE_CERTIFICATE_CLERK_NO_DIVISION],
  ];

  it.each(VIEWS)('signing_keeps_its_order (%s)', (_label, n) => {
    const props = RENDERS[n];
    const group = draw(props);
    const byRule = props.view === 'review' || props.packet === null;
    const lead = word(byRule ? 'GUIDE_SIGNING_FORMS_REVIEW' : 'GUIDE_SIGNING_FORMS_PACKET');
    const places = within(group).getByText(lead).nextElementSibling!;
    const supp =
      props.view === 'review'
        ? [word('GUIDE_SIGNING_SUPP_REVIEW')]
        : props.packet?.includes('form_122a1_supp')
          ? [word('GUIDE_SIGNING_SUPP')]
          : [];
    expectInOrder(group, [
      within(group).getByRole('heading', { name: GUIDE_HEADING_SIGNING, hidden: true }),
      word('GUIDE_SIGNING_HAND'),
      word('GUIDE_SIGNING_BLANK'),
      lead,
      places,
      word('GUIDE_SIGNING_DATE'),
      word('GUIDE_SIGNING_LINE_15'),
      word('GUIDE_SIGNING_NONE'),
      ...supp,
      GUIDE_SIGNING_BLANKS,
      word('GUIDE_COPIES'),
      word('GUIDE_PHOTO_ID'),
    ]);
  });

  it.each(VIEWS)('filing_keeps_its_order (%s)', (_label, n) => {
    const props = RENDERS[n];
    const group = draw(props);
    const packet = props.view === 'dashboard' ? props.packet : null;
    const has = (form: FormType) => packet === null || packet.includes(form);
    const division = props.view === 'review' ? props.division : (props.facts?.division ?? null);
    const office = division === 'Western' ? OFFICES.Western : OFFICES.Eastern;
    const heading = (name: string) => within(group).getByRole('heading', { name, hidden: true });
    expectInOrder(group, [
      heading(GUIDE_HEADING_COUNSELING),
      heading(GUIDE_HEADING_FILING),
      labelEl(group, GUIDE_LABELS.at_filing),
      GUIDE_AT_FILING_LEAD,
      listAfter(group, GUIDE_AT_FILING_LEAD),
      GUIDE_AT_FILING_PAGE_9,
      ...(has('form_122a1_supp') ? [GUIDE_SUPP_TIMING, FORM_122A1_SUPP_INSTRUCTION] : []),
      labelEl(group, GUIDE_LABELS.rest),
      GUIDE_REST_LEAD,
      listAfter(group, GUIDE_REST_LEAD),
      GUIDE_REST_LATER,
      GUIDE_PAY_ADVICES,
      ...(has('form_101a')
        ? [
            GUIDE_FORM_101A_LINE_11,
            FORM_101_LINE_11_NOTICE,
            holders(group, FORM_101A_SAYS)[0],
            FORM_101A_SERVICE_SENTENCE,
            ...FORM_101A_SERVICE_CONDITIONS,
            FORM_101A_GATE_SENTENCE,
            GUIDE_FORM_101A_BOXES_BLANK,
            GUIDE_FORM_101A_DEPOSIT,
            division === null
              ? FORM_101A_DEPOSIT
              : `${FORM_101A_DEPOSIT_WITH_CLERK} ${office.phone}.`,
            holders(group, FORM_101A_SAYS)[1],
            FORM_101A_STAY_HEADING_B,
            FORM_101B_STAY_SENTENCE,
            FORM_101B_NOT_PREPARED,
            within(group).getByRole('link', { name: GUIDE_FORM_101A_FORM_101B_LINK }),
          ]
        : []),
      ...(has('form_108')
        ? [
            PLANS_DEADLINE_LABEL,
            FORM_108_DEADLINE,
            GUIDE_FORM_108_LAW,
            blockquoteOf(STATUTE_521_A_2_A)(group),
            STATUTE_521_A_2_A_CITATION,
            GUIDE_FORM_108_COPIES,
            GUIDE_FORM_108_PACKET,
            GUIDE_FORM_108_DIFFER,
          ]
        : []),
      labelEl(group, GUIDE_LABELS.ways),
      GUIDE_WAYS_LEAD,
      listAfter(group, GUIDE_WAYS_LEAD),
      GUIDE_EDB_LIMITS,
      GUIDE_EDB_PETITION,
      GUIDE_ESR,
      GUIDE_ESR_DOCS,
      labelEl(group, GUIDE_LABELS.office),
      ...(division === null ? [GUIDE_WHERE_BOTH] : [office.venue, GUIDE_WHERE_OFFICE]),
      exactHolders(group, office.name)[0],
      exactHolders(group, `${copy.GUIDE_PHONE_LABEL} ${office.phone}`)[0],
      GUIDE_DROP_BOX_LEAD,
      exactHolders(group, office.location)[0],
      exactHolders(group, office.hours)[0],
      ILND_DROP_BOX_DAYS,
      labelEl(group, GUIDE_LABELS.fee),
      ...(props.facts?.fee ? [FEE_FILLED] : []),
      GUIDE_FEE_LR_A,
      GUIDE_FEE_LR_C,
      GUIDE_PACKET_SAYS,
      ILND_PACKET_COUNTER_PAYMENTS,
      GUIDE_FEE_EDB_LEAD,
      ILND_PACKET_FEE_ROUTES,
      ILND_PACKET_MAIL_PAYMENT_LEAD,
      office.mail[0],
      ...(has('form_103a')
        ? [
            FORM_103A_SAYS,
            FORM_103A_LINE_2_DEADLINE,
            FEE_TERMS_RULE,
            FEE_TERMS_JUDGE,
            FEE_TERMS_FEES_PAGE,
            FEE_TERMS_NOT_CHECKED,
          ]
        : []),
      ...(has('form_103b') ? [GUIDE_FEE_WAIVER, GUIDE_FEE_WAIVER_TABLE] : []),
      heading(GUIDE_SOURCES_HEADING),
    ]);
  });
  it.each(VIEWS)('credit_counseling_keeps_its_order (%s)', (_label, n, clerk) => {
    const group = draw(RENDERS[n]);
    expectInOrder(group, [
      within(group).getByRole('heading', { name: word('GUIDE_HEADING_COUNSELING'), hidden: true }),
      word('GUIDE_COUNSELING_180'),
      word('GUIDE_COUNSELING_EXCEPTIONS'),
      word('GUIDE_COUNSELING_HOW'),
      word('REVIEW_COUNSELING_LIST'),
      word('REVIEW_COUNSELING_LIST_LINK'),
      word('GUIDE_COUNSELING_PACKET_LIST'),
      word('GUIDE_CERTIFICATE_CHECKLIST'),
      word('GUIDE_CERTIFICATE_FORM_LEAD'),
      FORM_101_LINE_15_NO_CERTIFICATE_NOTE,
      word('GUIDE_CERTIFICATE_GUIDE'),
      word('GUIDE_CERTIFICATE_DIFFER'),
      clerk,
      ...(n === 1 ? [GUIDE_COUNSELING_NOT_YET] : []),
    ]);
    if (n !== 1) expect(holders(group, GUIDE_COUNSELING_NOT_YET)).toHaveLength(0);
  });

  it.each(VIEWS)('after_filing_keeps_its_order (%s)', (_label, n) => {
    const props = RENDERS[n];
    const group = draw(props);
    const packet = props.view === 'dashboard' ? props.packet : null;
    const has108 = packet === null || packet.includes('form_108');
    const heading = (name: string) => within(group).getByRole('heading', { name, hidden: true });
    const panel = (citation: string) =>
      Array.from(group.querySelectorAll('details')).find(
        (d) => d.querySelector(':scope > summary')?.textContent === citation
      )!;
    const amendFee = props.facts?.amendment_fee;
    const amend =
      props.facts === null
        ? []
        : amendFee
          ? [word('GUIDE_AMEND_FEE').replace('{fee}', `$${amendFee.amount}`)]
          : [word('GUIDE_AMEND_FEE_NONE')];
    expectInOrder(group, [
      heading(GUIDE_HEADING_FILING),
      heading(word('GUIDE_HEADING_AFTER')),
      labelEl(group, GUIDE_LABELS.meeting),
      word('GUIDE_MEETING'),
      word('GUIDE_MEETING_ZOOM'),
      word('GUIDE_MEETING_OATH'),
      labelEl(group, GUIDE_LABELS.trustee),
      word('GUIDE_TRUSTEE_TAX'),
      word('GUIDE_TRUSTEE_LEAD'),
      listAfter(group, word('GUIDE_TRUSTEE_LEAD')),
      word('GUIDE_TRUSTEE_PREFERENCES'),
      labelEl(group, GUIDE_LABELS.course),
      word('GUIDE_COURSE'),
      word('GUIDE_COURSE_LIST'),
      word('GUIDE_GUIDE_SAYS'),
      ILND_GUIDE_DISCHARGE,
      word('GUIDE_COURSE_DISCHARGE'),
      word('GUIDE_COURSE_CERTIFICATE'),
      word('GUIDE_COURSE_NOTICE'),
      ...(has108
        ? [
            word('GUIDE_FORM_108_PERFORM'),
            holders(group, STATUTE_521_A_2_B_CITATION)[0].previousElementSibling!,
            STATUTE_521_A_2_B_CITATION,
            word('GUIDE_FORM_108_STATUTES'),
            panel(STATUTE_362_H_CITATION),
            panel(STATUTE_521_A_6_CITATION),
          ]
        : []),
      labelEl(group, GUIDE_LABELS.amend),
      ...amend,
      word('GUIDE_AMEND_SERVE'),
      heading(GUIDE_SOURCES_HEADING),
    ]);
    if (!has108) expect(holders(group, word('GUIDE_FORM_108_PERFORM'))).toHaveLength(0);
  });

  it.each(VIEWS)('help_keeps_its_order (%s)', (_label, n) => {
    const group = draw(RENDERS[n]);
    expect(holders(group, PLANS_EFFECTS_HELP)).toHaveLength(1);
    // Help has no heading of its own: it follows the intro and comes before Signing (I24)
    expectInOrder(group, [
      GUIDE_INTRO,
      PLANS_EFFECTS_HELP,
      within(group).getByRole('heading', { name: GUIDE_HEADING_SIGNING, hidden: true }),
    ]);
  });

  it.each(VIEWS)('the_opening_signing_counseling_and_sources_come_in_order (%s)', (_label, n) => {
    const group = draw(RENDERS[n]);
    const heading = (name: string) => within(group).getByRole('heading', { name, hidden: true });
    expectInOrder(group, [
      GUIDE_INTRO,
      PLANS_EFFECTS_HELP,
      GUIDE_COUNT_BACK,
      GUIDE_REVISIONS_LEAD,
      listAfter(group, GUIDE_REVISIONS_LEAD),
      heading(GUIDE_HEADING_SIGNING),
      heading(word('GUIDE_HEADING_COUNSELING')),
      heading(GUIDE_HEADING_FILING),
      heading(word('GUIDE_HEADING_AFTER')),
      heading(GUIDE_SOURCES_HEADING),
      GUIDE_SOURCES_NOTE,
    ]);
  });
});

// ---- Filing (Reference F item 5, as I23 amends Ways to file) ----
const OFFICES = {
  Eastern: {
    name: GUIDE_DIVISION_NAMES.eastern,
    venue: VENUE_DIVISION_EASTERN,
    address: GUIDE_ADDRESS_EASTERN,
    phone: '(312) 408-5000',
    location: ILND_DROP_BOX_LOCATION_EASTERN,
    hours: GUIDE_DROP_BOX_HOURS.eastern,
    mail: ILND_PACKET_MAIL_CHICAGO,
  },
  Western: {
    name: GUIDE_DIVISION_NAMES.western,
    venue: VENUE_DIVISION_WESTERN,
    address: GUIDE_ADDRESS_WESTERN,
    phone: '(815) 987-4350',
    location: ILND_DROP_BOX_LOCATION_WESTERN,
    hours: GUIDE_DROP_BOX_HOURS.western,
    mail: ILND_PACKET_MAIL_ROCKFORD,
  },
} as const;

const dashboardOf = (extra: FormType[]): FilingGuideProps => ({
  view: 'dashboard',
  facts: mockGuide,
  packet: [...BASE_PACKET, ...extra],
});

/** The own label of each item of the list that follows a lead */
function labelsAfter(group: HTMLElement, lead: string): string[] {
  return Array.from(listAfter(group, lead).children).map(labelOf);
}

/** The texts of a block's child elements */
function childTexts(el: Element): string[] {
  return Array.from(el.children).map((child) => sentenceText(child));
}

/** An office block: its name, address, phone and the drop box's lead, then the court's drop box
 *  words as one quote of its own (FR-I1) */
function expectOfficeBlock(
  block: Element,
  office: {
    name: string;
    address: readonly string[];
    phone: string;
    location: string;
    hours: string;
  }
) {
  const quote = block.querySelector(':scope > blockquote')!;
  expect(quote).not.toBeNull();
  expect(block.lastElementChild).toBe(quote);
  expect(childTexts(block).slice(0, -1)).toEqual([
    office.name,
    ...office.address,
    `${copy.GUIDE_PHONE_LABEL} ${office.phone}`,
    GUIDE_DROP_BOX_LEAD,
  ]);
  expect(childTexts(quote)).toEqual([office.location, office.hours, ILND_DROP_BOX_DAYS]);
}

describe('FilingGuide Filing', () => {
  it('the_at_filing_list_names_the_fee_forms_by_rule_or_packet', () => {
    const feeItem = (group: HTMLElement) =>
      listAfter(group, GUIDE_AT_FILING_LEAD).children[
        GUIDE_AT_FILING_ITEMS.indexOf(GUIDE_LABELS.fee)
      ];
    const subItems = (group: HTMLElement) =>
      Array.from(feeItem(group).querySelectorAll(':scope > ul > li')).map((li) => li.textContent);

    const review = draw(RENDERS[1]);
    expect(labelsAfter(review, GUIDE_AT_FILING_LEAD)).toEqual(GUIDE_AT_FILING_ITEMS);
    expect(subItems(review)).toEqual([
      'Or Form 103A, when it is in your packet',
      'Or Form 103B, when it is in your packet',
    ]);
    document.body.innerHTML = '';

    expect(subItems(draw(dashboardOf(['form_103b'])))).toEqual(['Or Form 103B']);
    document.body.innerHTML = '';
    const withA = draw(dashboardOf(['form_103a']));
    expect(labelsAfter(withA, GUIDE_AT_FILING_LEAD)).toEqual(GUIDE_AT_FILING_ITEMS);
    expect(subItems(withA)).toEqual(['Or Form 103A']);
    document.body.innerHTML = '';

    // pay in full: neither
    const plain = draw(dashboardOf([]));
    expect(labelsAfter(plain, GUIDE_AT_FILING_LEAD)).toEqual(GUIDE_AT_FILING_ITEMS);
    expect(feeItem(plain).querySelectorAll('ul')).toHaveLength(0);
  });

  it('a_base_packet_never_shows_the_supp_bullet', () => {
    const withSupp = draw(dashboardOf(['form_122a1_supp']));
    expect(holders(withSupp, GUIDE_SUPP_TIMING)).toHaveLength(1);
    expect(holders(withSupp, FORM_122A1_SUPP_INSTRUCTION)).toHaveLength(1);
    document.body.innerHTML = '';
    const plain = draw(dashboardOf([]));
    expect(holders(plain, GUIDE_SUPP_TIMING)).toHaveLength(0);
    expect(holders(plain, FORM_122A1_SUPP_INSTRUCTION)).toHaveLength(0);
  });

  it('the_dashboard_keeps_form_122a2_out_of_the_fourteen_day_list', () => {
    const group = draw(dashboardOf(['form_122a2']));
    const places = within(group).getByText(copy.GUIDE_SIGNING_FORMS_PACKET).nextElementSibling!;
    const row = Array.from(places.children).find((li) => labelOf(li) === 'Form 122A-2, Part 5')!;
    expect(row).toBeDefined();
    expect(row.textContent?.trim().endsWith(GUIDE_FROM_THE_FORM)).toBe(true);
    expect(items(listAfter(group, GUIDE_REST_LEAD))).toEqual(GUIDE_REST_ITEMS);
  });

  it('a_supp_packet_shows_the_supp_has_no_place_to_sign_and_quotes_form_122a1', () => {
    const group = draw(dashboardOf(['form_122a1_supp']));
    expect(holders(group, GUIDE_SIGNING_SUPP)).toHaveLength(1);
    expect(holders(group, FORM_122A1_SUPP_INSTRUCTION)).toHaveLength(1);
    expect(within(group).queryByText(/Form 122A-2/)).toBeNull();
  });

  it('the_pay_advices_sentence_shows_under_the_rest_of_the_packet', () => {
    for (const n of [1, 4] as const) {
      const group = draw(RENDERS[n]);
      expect(holders(group, GUIDE_PAY_ADVICES)).toHaveLength(1);
      expectInOrder(group, [GUIDE_REST_LEAD, GUIDE_REST_LATER, GUIDE_PAY_ADVICES]);
      document.body.innerHTML = '';
    }
  });

  it('the_form_101a_bullet_keeps_its_order_and_links_form_101b_by_a_noun', () => {
    for (const [props, label] of [
      [RENDERS[1], 'Form 101A, when it is in your packet'],
      [dashboardOf(['form_101a']), 'Form 101A'],
    ] as const) {
      const group = draw(props);
      const bullet = holders(group, GUIDE_FORM_101A_LINE_11)[0].closest('li')! as HTMLElement;
      // the label inside its own bullet; the sign-place row is the whole guide's other one (PF-6)
      expect(within(bullet).getByText(label).tagName).toBe('STRONG');
      expect(within(group).getAllByText(label)).toHaveLength(2);
      const says = holders(group, FORM_101A_SAYS);
      expect(says).toHaveLength(2);
      const link = within(group).getByRole('link', { name: GUIDE_FORM_101A_FORM_101B_LINK });
      expectInOrder(group, [
        GUIDE_FORM_101A_LINE_11,
        FORM_101_LINE_11_NOTICE,
        says[0],
        FORM_101A_SERVICE_SENTENCE,
        ...FORM_101A_SERVICE_CONDITIONS,
        FORM_101A_GATE_SENTENCE,
        GUIDE_FORM_101A_BOXES_BLANK,
        GUIDE_FORM_101A_DEPOSIT,
        `${FORM_101A_DEPOSIT_WITH_CLERK} ${CLERK_PHONE_EASTERN}.`,
        says[1],
        FORM_101A_STAY_HEADING_B,
        FORM_101B_STAY_SENTENCE,
        FORM_101B_NOT_PREPARED,
        link,
      ]);
      expect(bullet.contains(link)).toBe(true);
      expect(link.getAttribute('href')).toBe(COURT_FORM_101B_URL);
      expect(within(group).queryByText(/^Get Form 101B/)).toBeNull();
      document.body.innerHTML = '';
    }
    // no Form 101A, no bullet
    expect(holders(draw(dashboardOf([])), GUIDE_FORM_101A_LINE_11)).toHaveLength(0);
  });

  it('form_108s_filing_bullet_shows_its_deadline_and_statute', () => {
    const lines = STATUTE_521_A_2_A.split('\n');
    for (const [props, label] of [
      [RENDERS[1], 'Form 108, when it is in your packet'],
      [dashboardOf(['form_108']), 'Form 108'],
    ] as const) {
      const group = draw(props);
      // the block that holds the deadline, and its label (PF-7)
      const bullet = holders(group, FORM_108_DEADLINE)[0].closest('li')! as HTMLElement;
      expect(within(bullet).getByText(label).tagName).toBe('STRONG');
      expect(holders(group, PLANS_DEADLINE_LABEL)).toHaveLength(1);
      // the bullet holds two quotes now, the form's deadline and the statute (FR-I1)
      expect(bullet.querySelectorAll('blockquote')).toHaveLength(2);
      const quote = blockquoteOf(STATUTE_521_A_2_A)(group);
      expect(Array.from(quote.children).map((p) => p.tagName)).toEqual(lines.map(() => 'P'));
      expect(Array.from(quote.children).map((p) => p.textContent)).toEqual(lines);
      expect(quote.nextElementSibling?.textContent).toBe(STATUTE_521_A_2_A_CITATION);
      expectInOrder(group, [
        PLANS_DEADLINE_LABEL,
        FORM_108_DEADLINE,
        GUIDE_FORM_108_LAW,
        quote,
        quote.nextElementSibling!,
        GUIDE_FORM_108_COPIES,
        GUIDE_FORM_108_PACKET,
        GUIDE_FORM_108_DIFFER,
      ]);
      document.body.innerHTML = '';
    }
    expect(holders(draw(dashboardOf([])), FORM_108_DEADLINE)).toHaveLength(0);
  });

  it.each([
    ['review', 'Eastern'],
    ['review', 'Western'],
    ['dashboard', 'Eastern'],
    ['dashboard', 'Western'],
  ] as const)('the_office_drop_box_and_mail_block_follow_the_division (%s, %s)', (view, div) => {
    const otherDiv = div === 'Eastern' ? 'Western' : 'Eastern';
    const mine = OFFICES[div];
    const other = OFFICES[otherDiv];
    const group = draw(
      view === 'review'
        ? // the facts name the other division: Review reads its own prop (R-7)
          {
            view,
            facts: { ...mockGuide, division: otherDiv },
            division: div,
            counselingNotYet: false,
          }
        : { view, facts: { ...mockGuide, division: div }, packet: [...BASE_PACKET, 'form_101a'] }
    );
    // present first
    expect(holders(group, mine.venue)).toHaveLength(1);
    const [name] = exactHolders(group, mine.name);
    expect(name).toBeDefined();
    expectOfficeBlock(name.closest('div')!, mine);
    expectInOrder(group, [mine.venue, GUIDE_WHERE_OFFICE, name]);
    const [mailHead] = holders(group, mine.mail[0]);
    expect(childTexts(mailHead.closest('div')!)).toEqual([...mine.mail]);
    expectInOrder(group, [ILND_PACKET_MAIL_PAYMENT_LEAD, mailHead]);
    expect(holders(group, `${FORM_101A_DEPOSIT_WITH_CLERK} ${mine.phone}.`)).toHaveLength(1);
    // then absent
    expect(holders(group, GUIDE_WHERE_BOTH)).toHaveLength(0);
    expect(holders(group, other.venue)).toHaveLength(0);
    expect(exactHolders(group, other.name)).toHaveLength(0);
    expect(exactHolders(group, `${copy.GUIDE_PHONE_LABEL} ${other.phone}`)).toHaveLength(0);
    expect(exactHolders(group, other.location)).toHaveLength(0);
    expect(exactHolders(group, other.hours)).toHaveLength(0);
    expect(holders(group, other.mail[0])).toHaveLength(0);
    expect(holders(group, FORM_101A_DEPOSIT)).toHaveLength(0);
    // I23: no pointer follows the eDB sentences
    expect(screen.queryByText(/whether it does/)).toBeNull();
  });

  it.each(['review', 'dashboard'] as const)(
    'the_office_drop_box_and_mail_block_show_both_divisions_without_one (%s)',
    (view) => {
      const group = draw(
        view === 'review'
          ? { view, facts: mockGuide, division: null, counselingNotYet: false }
          : {
              view,
              facts: { ...mockGuide, division: null },
              packet: [...BASE_PACKET, 'form_101a'],
            }
      );
      expect(holders(group, GUIDE_WHERE_BOTH)).toHaveLength(1);
      const names = [OFFICES.Eastern, OFFICES.Western].map((office) => {
        const [name] = exactHolders(group, office.name);
        expect(name, office.name).toBeDefined();
        expectOfficeBlock(name.closest('div')!, office);
        const [mailHead] = holders(group, office.mail[0]);
        expect(childTexts(mailHead.closest('div')!)).toEqual([...office.mail]);
        return name;
      });
      expectInOrder(group, [GUIDE_WHERE_BOTH, names[0], names[1]]);
      expect(holders(group, FORM_101A_DEPOSIT)).toHaveLength(1);
      expect(holders(group, FORM_101A_DEPOSIT_WITH_CLERK)).toHaveLength(0);
      expect(holders(group, VENUE_DIVISION_EASTERN)).toHaveLength(0);
      expect(holders(group, VENUE_DIVISION_WESTERN)).toHaveLength(0);
      expect(screen.queryByText(/whether it does/)).toBeNull();
    }
  );

  it('the_ways_to_file_end_with_the_edb_petition_sentence_and_no_pointer', () => {
    const group = draw(RENDERS[1]);
    expect(holders(group, GUIDE_EDB_PETITION)).toHaveLength(1);
    expectInOrder(group, [GUIDE_EDB_LIMITS, GUIDE_EDB_PETITION, GUIDE_ESR, GUIDE_ESR_DOCS]);
    // the next element is eSR's sentence, not a clerk pointer (I23)
    expect(sentenceText(holders(group, GUIDE_EDB_PETITION)[0].nextElementSibling!)).toBe(GUIDE_ESR);
  });

  it('the_fee_fills_from_the_facts', () => {
    const filled = draw(RENDERS[1]);
    expect(holders(filled, FEE_FILLED)).toHaveLength(1);
    expect(holders(filled, GUIDE_FEE_NONE)).toHaveLength(0);
    document.body.innerHTML = '';
    // a fee schedule with no row for today
    const none = draw(RENDERS[2]);
    expect(holders(none, GUIDE_FEE_NONE)).toHaveLength(1);
    expect(none.textContent).not.toContain("filing fee on the court's fee schedule is");
    document.body.innerHTML = '';
    // no facts at all (R-36): neither sentence
    const noFacts = draw(RENDERS[4]);
    expect(holders(noFacts, GUIDE_FEE_NONE)).toHaveLength(0);
    expect(noFacts.textContent).not.toContain("filing fee on the court's fee schedule is");
  });

  it('the_installment_and_waiver_blocks_follow_the_packet', () => {
    const installment = [
      FORM_103A_SAYS,
      FORM_103A_LINE_2_DEADLINE,
      FEE_TERMS_RULE,
      FEE_TERMS_JUDGE,
      FEE_TERMS_FEES_PAGE,
      FEE_TERMS_NOT_CHECKED,
    ];
    const waiver = [GUIDE_FEE_WAIVER, GUIDE_FEE_WAIVER_TABLE];
    const labelIn = (group: HTMLElement, text: string) =>
      holders(group, text)[0].parentElement!.querySelector('strong')?.textContent;

    const a = draw(dashboardOf(['form_103a']));
    for (const text of installment) expect(holders(a, text), text).toHaveLength(1);
    for (const text of waiver) expect(holders(a, text), text).toHaveLength(0);
    expect(labelIn(a, FORM_103A_SAYS)).toBe('Form 103A');
    document.body.innerHTML = '';
    const b = draw(dashboardOf(['form_103b']));
    for (const text of waiver) expect(holders(b, text), text).toHaveLength(1);
    for (const text of installment) expect(holders(b, text), text).toHaveLength(0);
    document.body.innerHTML = '';
    const review = draw(RENDERS[1]);
    for (const text of [...installment, ...waiver]) expect(holders(review, text)).toHaveLength(1);
    expect(labelIn(review, FORM_103A_SAYS)).toBe('Form 103A, when it is in your packet');
    expect(labelIn(review, GUIDE_FEE_WAIVER)).toBe('Form 103B, when it is in your packet');
    document.body.innerHTML = '';
    const plain = draw(dashboardOf([]));
    for (const text of [...installment, ...waiver]) expect(holders(plain, text)).toHaveLength(0);
  });
});

// ---- After filing and Help (Reference F items 6 and 7) ----
const feeRow = (amount: string) => ({
  amount,
  source_url: 'https://www.ilnb.uscourts.gov/fee-schedule',
  effective_date: '2026-12-01',
});
const reviewOf = (facts: FilingGuideProps['facts']): FilingGuideProps => ({
  view: 'review',
  facts,
  division: 'Eastern',
  counselingNotYet: false,
});
const amendSentence = (fee: string) => word('GUIDE_AMEND_FEE').replace('{fee}', fee);
const textOf = (group: HTMLElement) => (group.textContent ?? '').replace(/\s+/g, ' ').trim();

describe('FilingGuide After filing and Help', () => {
  it('form_108s_after_filing_bullet_shows_its_statute_and_the_two_consequence_statutes_collapsed', () => {
    const perform = word('GUIDE_FORM_108_PERFORM');
    const lines = STATUTE_521_A_2_B.split('\n');
    for (const [props, label] of [
      [RENDERS[1], 'Form 108, when it is in your packet'],
      [dashboardOf(['form_108']), 'Form 108'],
    ] as const) {
      const group = draw(props);
      const bullet = holders(group, perform)[0].closest('li')! as HTMLElement;
      // the label inside its own bullet; the Filing bullet's is the guide's other one (PF-7)
      expect(within(bullet).getByText(label).tagName).toBe('STRONG');
      const labels = Array.from(group.querySelectorAll('strong')).filter(
        (el) => el.textContent === label
      );
      expect(labels).toHaveLength(2);
      const quote = bullet.querySelector('blockquote')!;
      expect(Array.from(quote.children).map((p) => p.tagName)).toEqual(lines.map(() => 'P'));
      expect(Array.from(quote.children).map((p) => p.textContent)).toEqual(lines);
      expect(quote.nextElementSibling?.textContent).toBe(STATUTE_521_A_2_B_CITATION);
      const panels = Array.from(bullet.querySelectorAll(':scope > details'));
      expect(panels.map((d) => d.querySelector('summary')!.textContent)).toEqual([
        STATUTE_362_H_CITATION,
        STATUTE_521_A_6_CITATION,
      ]);
      for (const d of panels) expect((d as HTMLDetailsElement).open).toBe(false);
      expect(
        panels.map((d) =>
          Array.from(d.querySelectorAll('blockquote > p')).map((p) => p.textContent)
        )
      ).toEqual([STATUTE_362_H.split('\n'), STATUTE_521_A_6.split('\n')]);
      expectInOrder(group, [
        perform,
        quote,
        quote.nextElementSibling!,
        word('GUIDE_FORM_108_STATUTES'),
        panels[0],
        panels[1],
      ]);
      document.body.innerHTML = '';
    }
    const plain = draw(dashboardOf([]));
    expect(holders(plain, perform)).toHaveLength(0);
    expect(holders(plain, STATUTE_521_A_2_B_CITATION)).toHaveLength(0);
  });

  it('the_fee_and_the_amendment_fee_fill_from_the_facts', () => {
    const filled = draw(reviewOf(mockGuide));
    expect(holders(filled, FEE_FILLED)).toHaveLength(1);
    expect(holders(filled, amendSentence('$34.00'))).toHaveLength(1);
    document.body.innerHTML = '';
    const raised = draw(reviewOf({ ...mockGuide, amendment_fee: feeRow('38.00') }));
    expect(holders(raised, amendSentence('$38.00'))).toHaveLength(1);
    expect(holders(raised, amendSentence('$34.00'))).toHaveLength(0);
  });

  it('with_no_fee_in_force_the_guide_names_the_schedule_and_shows_no_figure', () => {
    const group = draw(reviewOf({ fee: null, amendment_fee: null, division: 'Eastern' }));
    expect(holders(group, GUIDE_FEE_NONE)).toHaveLength(1);
    expect(holders(group, word('GUIDE_AMEND_FEE_NONE'))).toHaveLength(1);
    expect(textOf(group)).not.toMatch(/\$\d/);
  });

  it('a_missing_amendment_fee_leaves_the_filing_fee', () => {
    const group = draw(reviewOf({ ...mockGuide, fee: feeRow('338.00'), amendment_fee: null }));
    expect(holders(group, FEE_FILLED)).toHaveLength(1);
    expect(holders(group, word('GUIDE_AMEND_FEE_NONE'))).toHaveLength(1);
    expect(holders(group, GUIDE_FEE_NONE)).toHaveLength(0);
  });

  it('a_missing_filing_fee_leaves_the_amendment_fee', () => {
    const group = draw(
      reviewOf({ fee: null, amendment_fee: feeRow('38.00'), division: 'Eastern' })
    );
    expect(holders(group, GUIDE_FEE_NONE)).toHaveLength(1);
    expect(holders(group, amendSentence('$38.00'))).toHaveLength(1);
    expect(holders(group, word('GUIDE_AMEND_FEE_NONE'))).toHaveLength(0);
  });

  it('with_no_facts_the_guide_shows_no_fee_sentence', () => {
    for (const props of [reviewOf(null), RENDERS[4]]) {
      const group = draw(props);
      expect(holders(group, GUIDE_FEE_NONE)).toHaveLength(0);
      expect(holders(group, word('GUIDE_AMEND_FEE_NONE'))).toHaveLength(0);
      expect(textOf(group)).not.toContain("filing fee on the court's fee schedule is");
      expect(textOf(group)).not.toContain('fee schedule lists $');
      expect(textOf(group)).not.toMatch(/\$\d/);
      // the two sentences that need no figure stay (R-36)
      expect(holders(group, GUIDE_FEE_LR_A)).toHaveLength(1);
      expect(holders(group, word('GUIDE_AMEND_SERVE'))).toHaveLength(1);
      document.body.innerHTML = '';
    }
  });
});

// ---- The checks over the whole guide ----
const CONDITIONAL_NAMES: Array<[FormType, RegExp]> = [
  ['form_101a', /Form 101A\b/],
  ['form_103a', /Form 103A\b/],
  ['form_103b', /Form 103B\b/],
  ['form_108', /Form 108\b/],
  ['form_122a1_supp', /Form 122A-1Supp/],
  ['form_122a2', /Form 122A-2/],
];
const WHEN_IN_PACKET = 'when it is in your packet';

describe('the guide names conditional forms only as the packet or the rule says', () => {
  it.each([
    ['no conditional form', [] as FormType[]],
    ...CONDITIONAL.map((f) => [f, [f]] as [string, FormType[]]),
  ])('the_dashboard_names_only_the_conditional_forms_its_packet_holds (%s)', (_label, extra) => {
    const text = textOf(draw(dashboardOf(extra)));
    for (const [form, pattern] of CONDITIONAL_NAMES) {
      expect(pattern.test(text), `${form} with [${extra.join(', ')}]`).toBe(extra.includes(form));
    }
    // Form 101B is named in Form 101A's bullet alone
    expect(/Form 101B\b/.test(text)).toBe(extra.includes('form_101a'));
  });

  it('review_names_every_conditional_form_by_rule', () => {
    const group = draw(RENDERS[1]);
    const walker = document.createTreeWalker(group, NodeFilter.SHOW_TEXT);
    const seen = new Set<FormType>();
    const unnamed: string[] = [];
    for (let node = walker.nextNode(); node; node = walker.nextNode()) {
      const data = node.textContent ?? '';
      const hits = CONDITIONAL_NAMES.filter(([, pattern]) => pattern.test(data));
      if (hits.length === 0) continue;
      hits.forEach(([form]) => seen.add(form));
      // the sentence or label that holds the name, or the label of the block it sits in
      const el = node.parentElement!;
      const block = el.closest('li') ?? el.closest('div')!;
      const blockLabel = block.querySelector(':scope > strong')?.textContent ?? '';
      const ok = sentenceText(el).includes(WHEN_IN_PACKET) || blockLabel.includes(WHEN_IN_PACKET);
      if (!ok) unnamed.push(data.trim().slice(0, 70));
    }
    expect(unnamed).toEqual([]);
    expect([...seen].sort()).toEqual([...CONDITIONAL].sort());
    // the bullet labels (PF-7: Form 108's shows in Filing and in After filing) and the sub-items
    const labelCount = (text: string) =>
      Array.from(group.querySelectorAll('strong')).filter((el) => el.textContent === text).length;
    expect(labelCount('Form 101A, when it is in your packet')).toBe(1);
    expect(labelCount('Form 108, when it is in your packet')).toBe(2);
    expect(labelCount('Form 122A-1Supp, when it is in your packet')).toBe(1);
    const itemLabels = Array.from(group.querySelectorAll('li')).map((li) => labelOf(li));
    expect(itemLabels).toContain('Or Form 103A, when it is in your packet');
    expect(itemLabels).toContain('Or Form 103B, when it is in your packet');
    // the Supp sentence is a by-rule sentence of its own
    expect(sentenceText(holders(group, GUIDE_SIGNING_SUPP_REVIEW)[0])).toContain(WHEN_IN_PACKET);
  });
});

// ---- The union render (R-20): every sentence of five words or more shows in some state ----
// The 19 shipped names the guide renders (a copy of upl-guide-copy.test.ts's REUSED_IN_GUIDE; that
// file's (g) ties the component's imports to the two lists)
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
const GUIDE_STRING_NAMES = Object.keys(copy).filter((key) => key.startsWith('GUIDE_'));
const wordsOf = (value: string) => value.split(/\s+/).filter(Boolean).length;
// A string constant of five words or more, a placeholder counting as a word; records, arrays and
// the shorter strings are pinned in their own contexts, by the named tests
const IN_SCOPE = [...GUIDE_STRING_NAMES, ...REUSED_IN_GUIDE].filter(
  (name) => typeof strings[name] === 'string' && wordsOf(strings[name] as string) >= 5
);
const FILLS: Record<string, Record<string, string>> = {
  GUIDE_FEE: { fee: '$338.00' },
  GUIDE_AMEND_FEE: { fee: '$38.00' },
  GUIDE_WHEN_IN_PACKET: { form: 'Form 101A' },
};
const normal = (text: string) => text.replace(/\s+/g, ' ').trim();
const filledWords = (name: string) =>
  normal(
    (strings[name] as string).replace(/\{(\w+)\}/g, (_m, key: string) => FILLS[name]?.[key] ?? '')
  );

type Which = Array<1 | 2 | 3 | 4>;
const ALL: Which = [1, 2, 3, 4];
const REVIEW_ONLY: Which = [1, 2];
const DASHBOARD_ONLY: Which = [3, 4];
// Where each constant that is not in all four renders shows, from Reference F's conditions. Eight
// constants rest on one render: VENUE_DIVISION_EASTERN, VENUE_DIVISION_WESTERN,
// GUIDE_COUNSELING_NOT_YET, GUIDE_SIGNING_SUPP, FORM_101A_DEPOSIT, GUIDE_FEE_NONE,
// GUIDE_AMEND_FEE_NONE and the $38.00 fill of GUIDE_AMEND_FEE.
const SHOWS_IN: Record<string, Which> = {
  GUIDE_SIGNING_FORMS_REVIEW: REVIEW_ONLY,
  GUIDE_SIGNING_SUPP_REVIEW: REVIEW_ONLY,
  GUIDE_WHEN_IN_PACKET: REVIEW_ONLY,
  GUIDE_SIGNING_FORMS_PACKET: DASHBOARD_ONLY,
  GUIDE_SIGNING_SUPP: [3],
  VENUE_DIVISION_WESTERN: [3],
  GUIDE_AMEND_FEE: [3],
  GUIDE_COUNSELING_NOT_YET: [1],
  VENUE_DIVISION_EASTERN: [1],
  FORM_101A_DEPOSIT: [2],
  GUIDE_FEE_NONE: [2],
  GUIDE_AMEND_FEE_NONE: [2],
  // a division
  GUIDE_CERTIFICATE_CLERK: [1, 3],
  GUIDE_WHERE_OFFICE: [1, 3],
  FORM_101A_DEPOSIT_WITH_CLERK: [1, 3],
  GUIDE_FEE: [1, 3],
  // no division
  GUIDE_CERTIFICATE_CLERK_NO_DIVISION: [2, 4],
  GUIDE_WHERE_BOTH: [2, 4],
  // a conditional block: Review names them all, render 3's packet holds them all, a base one none
  GUIDE_SUPP_TIMING: [1, 2, 3],
  GUIDE_FORM_101A_LINE_11: [1, 2, 3],
  GUIDE_FORM_101A_BOXES_BLANK: [1, 2, 3],
  GUIDE_FORM_101A_DEPOSIT: [1, 2, 3],
  GUIDE_FORM_101A_FORM_101B_LINK: [1, 2, 3],
  FORM_101B_NOT_PREPARED: [1, 2, 3],
  GUIDE_FORM_108_LAW: [1, 2, 3],
  GUIDE_FORM_108_COPIES: [1, 2, 3],
  GUIDE_FORM_108_PACKET: [1, 2, 3],
  GUIDE_FORM_108_DIFFER: [1, 2, 3],
  GUIDE_FORM_108_PERFORM: [1, 2, 3],
  GUIDE_FORM_108_STATUTES: [1, 2, 3],
  FEE_TERMS_RULE: [1, 2, 3],
  FEE_TERMS_JUDGE: [1, 2, 3],
  FEE_TERMS_FEES_PAGE: [1, 2, 3],
  FEE_TERMS_NOT_CHECKED: [1, 2, 3],
  GUIDE_FEE_WAIVER: [1, 2, 3],
  GUIDE_FEE_WAIVER_TABLE: [1, 2, 3],
};

function rendered(): Record<1 | 2 | 3 | 4, string> {
  const texts = {} as Record<1 | 2 | 3 | 4, string>;
  for (const n of ALL) {
    texts[n] = textOf(draw(RENDERS[n]));
    document.body.innerHTML = '';
  }
  return texts;
}

describe('the union render', () => {
  it('every_guide_sentence_renders_in_some_state', () => {
    // the fill guard: every in-scope value holding a placeholder has a fill entry (today three)
    const withPlaceholder = IN_SCOPE.filter((name) => (strings[name] as string).includes('{'));
    expect(withPlaceholder.sort()).toEqual(Object.keys(FILLS).sort());
    const texts = rendered();
    const missing = IN_SCOPE.filter(
      (name) => !ALL.some((n) => texts[n].includes(filledWords(name)))
    );
    expect(missing).toEqual([]);
  });

  it('each_sentence_shows_in_the_renders_its_condition_names_and_no_other', () => {
    const texts = rendered();
    const wrong = IN_SCOPE.flatMap((name) => {
      const found = ALL.filter((n) => texts[n].includes(filledWords(name)));
      const expected = SHOWS_IN[name] ?? ALL;
      return found.join() === expected.join()
        ? []
        : [`${name}: shows in ${found}, not ${expected}`];
    });
    expect(wrong).toEqual([]);
  });
});

// ---- The sweep covers what Reference B and E say it covers ----
describe('the sweep', () => {
  // written out from Reference B: its untagged names, kept where the union render shows a value of
  // five words or more (the leads, labels, headings and item lists that are shorter, or are not
  // sentences, are pinned by their own tests)
  const REFERENCE_B_UNTAGGED = [
    'GUIDE_REVISIONS_LEAD',
    'GUIDE_SIGNING_BLANK',
    'GUIDE_SIGNING_PAGE_8',
    'GUIDE_SIGNING_BLANKS',
    'GUIDE_FORM_101A_BOXES_BLANK',
    'GUIDE_COUNSELING_NOT_YET',
    'GUIDE_SOURCES_NOTE',
    'GUIDE_SIGNING_DATE',
    'GUIDE_SIGNING_LINE_15',
    'GUIDE_SIGNING_NONE',
    'GUIDE_REVISION_LIST_OF_CREDITORS',
    'GUIDE_FORM_108_DIFFER',
    'GUIDE_FEE_NONE',
    'GUIDE_COUNT_BACK',
    'GUIDE_SIGNING_SUPP',
    'GUIDE_SIGNING_SUPP_REVIEW',
    'REVIEW_COUNSELING_LIST_LINK',
    'VENUE_DIVISION_EASTERN',
    'VENUE_DIVISION_WESTERN',
    'FORM_101A_DEPOSIT',
    'FORM_101A_DEPOSIT_WITH_CLERK',
    'FORM_101B_NOT_PREPARED',
    'FEE_TERMS_NOT_CHECKED',
    'GUIDE_CERTIFICATE_FORM_LEAD',
    'GUIDE_PAGE_LABEL',
    'GUIDE_CERTIFICATE_CLERK',
    'GUIDE_CERTIFICATE_CLERK_NO_DIVISION',
    'GUIDE_FORM_101A_FORM_101B_LINK',
    'GUIDE_INTRO',
  ].filter((name) => IN_SCOPE.includes(name));

  it('the_sweep_covers_every_tag_and_every_untagged_sentence', () => {
    const expected = new Set([
      ...Object.keys(GUIDE_CITES),
      ...REFERENCE_B_UNTAGGED,
      'FORM_101A_SAYS',
    ]);
    const swept = new Set(SWEEP.map(([name]) => name.replace(/ \(.*\)$/, '')));
    expect(Object.keys(GUIDE_CITES)).toHaveLength(60);
    expect([...swept].filter((name) => !expected.has(name))).toEqual([]);
    expect([...expected].filter((name) => !swept.has(name))).toEqual([]);
    // the untagged ones render no tag (Reference B)
    for (const name of [...REFERENCE_B_UNTAGGED, 'FORM_101A_SAYS']) {
      expect(GUIDE_CITES[name], name).toBeUndefined();
    }
  });
});

// ---- Each quote sits under its lead (Reference C, PF-13) ----
type QuoteRow = {
  quote: string | readonly string[];
  lead: string;
  renders: Which;
  // how to find the quote's element when its first string alone would not
  find?: (group: HTMLElement) => Element;
};
const blockquoteOf = (text: string) => (group: HTMLElement) =>
  Array.from(group.querySelectorAll('blockquote')).find((b) => {
    const lines = text.split('\n');
    return (
      b.children.length === lines.length &&
      Array.from(b.children).every((p, i) => p.textContent === lines[i])
    );
  })!;
const panelOf = (citation: string) => (group: HTMLElement) =>
  Array.from(group.querySelectorAll('details')).find(
    (d) => d.querySelector(':scope > summary')?.textContent === citation
  )!;
const CONDITIONAL_RENDERS: Which = [1, 2, 3];
// The two Form 101 heading quotes are left out (PF-13): Reference F renders each inside one
// template string with its page label, and Task 8's sub-row test and (h) pin them
const QUOTES: QuoteRow[] = [
  { quote: FORM_101_LINE_15_NO_CERTIFICATE_NOTE, lead: GUIDE_CERTIFICATE_FORM_LEAD, renders: ALL },
  {
    quote: FORM_122A1_SUPP_INSTRUCTION,
    lead: GUIDE_SUPP_TIMING,
    renders: CONDITIONAL_RENDERS,
  },
  { quote: FORM_101_LINE_11_NOTICE, lead: GUIDE_FORM_101A_LINE_11, renders: CONDITIONAL_RENDERS },
  { quote: FORM_101A_SERVICE_SENTENCE, lead: FORM_101A_SAYS, renders: CONDITIONAL_RENDERS },
  { quote: FORM_101A_SERVICE_CONDITIONS, lead: FORM_101A_SAYS, renders: CONDITIONAL_RENDERS },
  { quote: FORM_101A_GATE_SENTENCE, lead: FORM_101A_SAYS, renders: CONDITIONAL_RENDERS },
  { quote: FORM_101A_STAY_HEADING_B, lead: FORM_101A_SAYS, renders: CONDITIONAL_RENDERS },
  { quote: FORM_101B_STAY_SENTENCE, lead: FORM_101A_SAYS, renders: CONDITIONAL_RENDERS },
  { quote: FORM_108_DEADLINE, lead: PLANS_DEADLINE_LABEL, renders: CONDITIONAL_RENDERS },
  {
    quote: STATUTE_521_A_2_A,
    lead: GUIDE_FORM_108_LAW,
    renders: CONDITIONAL_RENDERS,
    find: blockquoteOf(STATUTE_521_A_2_A),
  },
  { quote: FORM_103A_LINE_2_DEADLINE, lead: FORM_103A_SAYS, renders: CONDITIONAL_RENDERS },
  { quote: ILND_PACKET_COUNTER_PAYMENTS, lead: GUIDE_PACKET_SAYS, renders: ALL },
  { quote: ILND_PACKET_FEE_ROUTES, lead: GUIDE_FEE_EDB_LEAD, renders: ALL },
  { quote: ILND_PACKET_MAIL_PAYMENT_LEAD, lead: GUIDE_FEE_EDB_LEAD, renders: ALL },
  { quote: ILND_PACKET_MAIL_CHICAGO, lead: GUIDE_FEE_EDB_LEAD, renders: [1, 2, 4] },
  { quote: ILND_PACKET_MAIL_ROCKFORD, lead: GUIDE_FEE_EDB_LEAD, renders: [2, 3, 4] },
  { quote: ILND_DROP_BOX_LOCATION_EASTERN, lead: GUIDE_DROP_BOX_LEAD, renders: [1, 2, 4] },
  { quote: ILND_DROP_BOX_LOCATION_WESTERN, lead: GUIDE_DROP_BOX_LEAD, renders: [2, 3, 4] },
  { quote: ILND_DROP_BOX_DAYS, lead: GUIDE_DROP_BOX_LEAD, renders: ALL },
  { quote: ILND_GUIDE_DISCHARGE, lead: word('GUIDE_GUIDE_SAYS'), renders: ALL },
  {
    quote: STATUTE_521_A_2_B,
    lead: word('GUIDE_FORM_108_PERFORM'),
    renders: CONDITIONAL_RENDERS,
    find: blockquoteOf(STATUTE_521_A_2_B),
  },
  {
    quote: STATUTE_362_H,
    lead: word('GUIDE_FORM_108_STATUTES'),
    renders: CONDITIONAL_RENDERS,
    find: panelOf(STATUTE_362_H_CITATION),
  },
  {
    quote: STATUTE_521_A_6,
    lead: word('GUIDE_FORM_108_STATUTES'),
    renders: CONDITIONAL_RENDERS,
    find: panelOf(STATUTE_521_A_6_CITATION),
  },
];
// The section block a quote sits in: its list item, else the section holding its heading
function blockOf(el: Element): Element {
  const item = el.closest('li');
  if (item) return item;
  let block = el.parentElement;
  while (block && !Array.from(block.children).some((child) => /^H[35]$/.test(child.tagName))) {
    block = block.parentElement;
  }
  return block!;
}
const CITED_LEADS: Array<[string, 1 | 3]> = [
  ['GUIDE_SUPP_TIMING', 3],
  ['GUIDE_FORM_101A_LINE_11', 3],
  ['GUIDE_FORM_108_LAW', 3],
  ['GUIDE_PACKET_SAYS', 1],
  ['GUIDE_FEE_EDB_LEAD', 1],
  ['GUIDE_DROP_BOX_LEAD', 1],
  ['GUIDE_GUIDE_SAYS', 1],
  ['GUIDE_FORM_108_PERFORM', 3],
  ['GUIDE_FORM_108_STATUTES', 3],
];

describe('every quote is attributed by the lead above it', () => {
  it.each(ALL)('each_quote_sits_under_its_lead (render %i)', (n) => {
    const group = draw(RENDERS[n]);
    let checked = 0;
    for (const row of QUOTES.filter((q) => q.renders.includes(n))) {
      const first = typeof row.quote === 'string' ? row.quote : row.quote[0];
      const found = row.find ? [row.find(group)] : holders(group, first);
      expect(found.length, `${first.slice(0, 40)} renders`).toBeGreaterThan(0);
      for (const el of found) {
        expect(el, first.slice(0, 40)).toBeDefined();
        // the nearest lead before the quote, in an element of its own
        const leads = holders(group, row.lead).filter(
          (lead) =>
            lead.compareDocumentPosition(el) & Node.DOCUMENT_POSITION_FOLLOWING &&
            !lead.contains(el) &&
            !el.contains(lead)
        );
        expect(leads.length, `${row.lead} before ${first.slice(0, 40)}`).toBeGreaterThan(0);
        const lead = leads[leads.length - 1];
        expect(
          blockOf(el).contains(lead),
          `${row.lead} in the block of ${first.slice(0, 40)}`
        ).toBe(true);
        expect(sentenceText(lead).endsWith(':'), `${row.lead} ends with a colon`).toBe(true);
        // a quote carries no tag of its own
        expect(el.querySelectorAll('a[aria-label^="[S"]')).toHaveLength(0);
        checked += 1;
      }
    }
    expect(checked).toBeGreaterThan(5);
  });

  // FR-I1: a form's or the court's words sit in a <blockquote>, as every other page of the app
  // sets them, so a reader sees them as quoted and not as DigniFi's own sentence. The statutes
  // (a blockquote or a panel already) and the two Form 101 heading quotes (inline, test (h)) are
  // not in QUOTES' plain rows
  it.each(ALL)('each_form_and_court_quote_sits_in_a_blockquote (render %i)', (n) => {
    const group = draw(RENDERS[n]);
    let checked = 0;
    for (const row of QUOTES.filter((q) => q.renders.includes(n) && !q.find)) {
      const first = typeof row.quote === 'string' ? row.quote : row.quote[0];
      for (const el of holders(group, first)) {
        const quoted = el.closest('blockquote');
        expect(quoted, `${first.slice(0, 40)} is in a blockquote`).not.toBeNull();
        expect(group.contains(quoted), `${first.slice(0, 40)} is inside the guide`).toBe(true);
        checked += 1;
      }
    }
    expect(checked).toBeGreaterThan(5);
  });

  it.each(CITED_LEADS)('the_cited_lead_%s_holds_its_own_tags_after_its_colon', (name, n) => {
    const group = draw(RENDERS[n]);
    const leads = holders(group, word(name));
    expect(leads.length).toBeGreaterThan(0);
    for (const lead of leads) {
      const links = Array.from(lead.querySelectorAll('a[aria-label^="[S"]'));
      expect(links.map((a) => a.textContent)).toEqual(GUIDE_CITES[name].map((id) => `[${id}]`));
      // the sentence first, then its tags
      expect(lead.firstChild?.textContent?.trim()).toBe(word(name));
      expect(sentenceText(lead).endsWith(':')).toBe(true);
    }
  });
});

// ---- Short strings, records and arrays, each pinned in its own context ----
describe('the labels and item lists', () => {
  it.each([1, 4] as const)('the_labels_and_item_lists_render_as_approved (render %i)', (n) => {
    const group = draw(RENDERS[n]);
    const labelValues = Object.values(GUIDE_LABELS);
    expect(labelValues).toHaveLength(9);
    const strongs = Array.from(group.querySelectorAll('strong')).filter((el) =>
      labelValues.includes(el.textContent ?? '')
    );
    expect(strongs.map((el) => el.textContent)).toEqual(labelValues);
    for (const el of strongs) expect(el.tagName).toBe('STRONG');
    expect(items(listAfter(group, GUIDE_WAYS_LEAD))).toEqual(copy.GUIDE_WAYS_ITEMS);
    expect(items(listAfter(group, word('GUIDE_TRUSTEE_LEAD')))).toEqual(copy.GUIDE_TRUSTEE_ITEMS);
  });

  it('the_two_offices_are_headed_by_their_division_names_without_a_division', () => {
    const group = draw(RENDERS[2]);
    const heads = Array.from(group.querySelectorAll('strong')).filter((el) =>
      Object.values(GUIDE_DIVISION_NAMES).includes(el.textContent ?? '')
    );
    expect(heads.map((el) => el.textContent)).toEqual([
      GUIDE_DIVISION_NAMES.eastern,
      GUIDE_DIVISION_NAMES.western,
    ]);
  });
});

describe('what the guide carries and never carries', () => {
  const GUIDE_URLS = new Set([
    ...GUIDE_SOURCES.map((s) => s.url),
    ...GUIDE_SOURCES.flatMap((s) => (s.also ? [s.also.url] : [])),
    COURT_FORM_101B_URL,
  ]);

  it.each(ALL)('every_link_is_a_source_or_the_101b_page (render %i)', (n) => {
    const group = draw(RENDERS[n]);
    const hrefs = Array.from(group.querySelectorAll('a')).map((a) => a.getAttribute('href'));
    expect(hrefs.length).toBeGreaterThan(27);
    expect(hrefs.filter((href) => !GUIDE_URLS.has(href ?? ''))).toEqual([]);
  });

  it.each(ALL)(
    'the_guide_carries_no_live_region_note_alert_button_or_dashboard_class (render %i)',
    (n) => {
      const group = draw(RENDERS[n]);
      const never =
        '[role="status"], [role="alert"], [role="note"], button, input, select, textarea, ' +
        '.form-dashboard-error, .form-dashboard-progress-text, .upl-disclaimer--banner';
      expect(Array.from(group.querySelectorAll(never)).map((el) => el.outerHTML)).toEqual([]);
      expect(group.querySelectorAll('[aria-live]')).toHaveLength(0);
    }
  );

  it.each(ALL)('the_headings_sit_one_level_under_each_pages_own (render %i)', (n) => {
    const props = RENDERS[n];
    const group = draw(props);
    const [top, sub] = props.view === 'review' ? ['H4', 'H5'] : ['H2', 'H3'];
    const headings = Array.from(group.querySelectorAll('h1, h2, h3, h4, h5, h6'));
    expect(headings.map((h) => h.tagName)).toEqual([top, sub, sub, sub, sub, sub]);
    expect(headings.map((h) => h.textContent)).toEqual([
      GUIDE_TITLE,
      GUIDE_HEADING_SIGNING,
      GUIDE_HEADING_COUNSELING,
      GUIDE_HEADING_FILING,
      word('GUIDE_HEADING_AFTER'),
      GUIDE_SOURCES_HEADING,
    ]);
  });
});
