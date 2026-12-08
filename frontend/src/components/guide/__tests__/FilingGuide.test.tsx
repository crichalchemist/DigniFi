import { render, screen, within } from '@testing-library/react';
import { createElement } from 'react';
import { describe, expect, it } from 'vitest';
import {
  CLERK_PHONE_EASTERN,
  CLERK_PHONE_WESTERN,
  GUIDE_CERTIFICATE_CLERK,
  GUIDE_CERTIFICATE_CLERK_NO_DIVISION,
  GUIDE_COUNSELING_NOT_YET,
  GUIDE_COUNT_BACK,
  GUIDE_FROM_THE_FORM,
  GUIDE_HEADING_SIGNING,
  GUIDE_INTRO,
  GUIDE_REVISION_LIST_OF_CREDITORS,
  GUIDE_REVISIONS_LEAD,
  GUIDE_SIGNING_BLANKS,
  GUIDE_SIGNING_PAGE_8,
  GUIDE_SIGNING_SUPP,
  GUIDE_SIGNING_SUPP_REVIEW,
  GUIDE_SOURCES_HEADING,
  GUIDE_SOURCES_NOTE,
  GUIDE_TITLE,
} from '../../../constants/copy';
import * as copy from '../../../constants/copy';
import { FORM_101_LINE_15_NO_CERTIFICATE_NOTE } from '../../../constants/formText';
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

const SWEEP: Row[] = [
  ...CITED_HERE.map((name) => keyed(name)),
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
  it('names every GUIDE_CITES key of Signing and Credit counseling', () => {
    const named = new Set(SWEEP.map(([name]) => name));
    for (const name of CITED_HERE) expect(named.has(name), name).toBe(true);
    for (const name of CITED_HERE) expect(GUIDE_CITES[name], name).toBeDefined();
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

  it.each(VIEWS)('the_opening_signing_counseling_and_sources_come_in_order (%s)', (_label, n) => {
    const group = draw(RENDERS[n]);
    const heading = (name: string) => within(group).getByRole('heading', { name, hidden: true });
    expectInOrder(group, [
      GUIDE_INTRO,
      GUIDE_COUNT_BACK,
      GUIDE_REVISIONS_LEAD,
      listAfter(group, GUIDE_REVISIONS_LEAD),
      heading(GUIDE_HEADING_SIGNING),
      heading(word('GUIDE_HEADING_COUNSELING')),
      heading(GUIDE_SOURCES_HEADING),
      GUIDE_SOURCES_NOTE,
    ]);
  });
});
