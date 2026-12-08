import {
  COURT_FEES_URL,
  COURT_INSTALLMENT_INFO_URL,
  UST_COUNSELING_AGENCIES_URL,
} from '../../../constants/copy';
import { GUIDE_CITES, GUIDE_SOURCES } from '../guideSources';
import source from '../guideSources.ts?raw';
import { GUIDE_SOURCES_READ_ON } from '../guideSourcesReadOn';

// S13, S22 and S23 are reserved and never shipped
const IDS = [
  'S1',
  'S2',
  'S3',
  'S4',
  'S5',
  'S6',
  'S7',
  'S8',
  'S9',
  'S10',
  'S11',
  'S12',
  'S14',
  'S15',
  'S16',
  'S17',
  'S18',
  'S19',
  'S20',
  'S21',
  'S24',
  'S25',
  'S26',
  'S27',
  'S28',
  'S29',
  'S30',
];

const HOSTS = ['www.ilnb.uscourts.gov', 'www.law.cornell.edu', 'www.justice.gov'];

it('the_record_lists_the_27_sources_the_guide_cites_and_reserves_S13_S22_S23', () => {
  expect(GUIDE_SOURCES.map((s) => s.id)).toEqual(IDS);
  expect(IDS).toHaveLength(27);
});

it('every_source_was_read_on_the_one_date', () => {
  for (const s of GUIDE_SOURCES) expect(s.read).toBe(GUIDE_SOURCES_READ_ON);
  expect(source).not.toMatch(/\d{4}-\d{2}-\d{2}/);
});

it('every_link_is_https_on_the_courts_cornell_or_justice_gov', () => {
  const urls = GUIDE_SOURCES.flatMap((s) => (s.also ? [s.url, s.also.url] : [s.url]));
  expect(urls).toHaveLength(28);
  for (const u of urls) {
    const parsed = new URL(u);
    expect(parsed.protocol).toBe('https:');
    expect(HOSTS).toContain(parsed.hostname);
  }
});

it('the_reused_links_are_their_sources', () => {
  const url = (id: string) => GUIDE_SOURCES.find((s) => s.id === id)?.url;
  expect(url('S7')).toBe(UST_COUNSELING_AGENCIES_URL);
  expect(url('S29')).toBe(COURT_FEES_URL);
  expect(url('S15')).toBe(COURT_INSTALLMENT_INFO_URL);
});

it('only_S14_has_a_second_page', () => {
  expect(GUIDE_SOURCES.filter((s) => s.also).map((s) => s.id)).toEqual(['S14']);
});

// Reference B, written out: the 60 sentences that carry a tag, in the approved words' order.
// GUIDE_FORM_108_DIFFER and GUIDE_FEE_NONE carry none (PL-3, PL-11), and I23 replaced the eDB
// sentence that was false against the court's page with GUIDE_EDB_PETITION.
const APPROVED_TAGS = {
  GUIDE_SIGNING_HAND: ['S1', 'S2'],
  GUIDE_SIGNING_FORMS_REVIEW: ['S3', 'S4'],
  GUIDE_SIGNING_FORMS_PACKET: ['S3', 'S4'],
  GUIDE_COPIES: ['S1'],
  GUIDE_PHOTO_ID: ['S4'],
  GUIDE_COUNSELING_180: ['S6'],
  GUIDE_COUNSELING_EXCEPTIONS: ['S6'],
  GUIDE_COUNSELING_HOW: ['S4'],
  REVIEW_COUNSELING_LIST: ['S7'],
  GUIDE_COUNSELING_PACKET_LIST: ['S1'],
  GUIDE_CERTIFICATE_CHECKLIST: ['S4'],
  GUIDE_CERTIFICATE_GUIDE: ['S9'],
  GUIDE_CERTIFICATE_DIFFER: ['S4', 'S9'],
  GUIDE_AT_FILING_LEAD: ['S4'],
  GUIDE_AT_FILING_PAGE_9: ['S4'],
  GUIDE_SUPP_TIMING: ['S4'],
  GUIDE_REST_LEAD: ['S8', 'S9'],
  GUIDE_REST_LATER: ['S9'],
  GUIDE_PAY_ADVICES: ['S8', 'S10'],
  GUIDE_FORM_101A_LINE_11: ['S4'],
  GUIDE_FORM_101A_DEPOSIT: ['S1', 'S3', 'S4', 'S5', 'S9'],
  GUIDE_FORM_108_LAW: ['S10'],
  GUIDE_FORM_108_COPIES: ['S8'],
  GUIDE_FORM_108_PACKET: ['S1'],
  GUIDE_WAYS_LEAD: ['S9'],
  GUIDE_EDB_LIMITS: ['S2'],
  GUIDE_EDB_PETITION: ['S2'],
  GUIDE_ESR: ['S27'],
  GUIDE_ESR_DOCS: ['S27'],
  GUIDE_WHERE_OFFICE: ['S9'],
  GUIDE_WHERE_BOTH: ['S9'],
  GUIDE_DROP_BOX_LEAD: ['S11'],
  GUIDE_FEE: ['S12'],
  GUIDE_FEE_LR_A: ['S5', 'S30'],
  GUIDE_FEE_LR_C: ['S5'],
  GUIDE_PACKET_SAYS: ['S1'],
  GUIDE_FEE_EDB_LEAD: ['S1'],
  FEE_TERMS_RULE: ['S5'],
  FEE_TERMS_JUDGE: ['S15'],
  FEE_TERMS_FEES_PAGE: ['S29'],
  GUIDE_FEE_WAIVER: ['S9'],
  GUIDE_FEE_WAIVER_TABLE: ['S1'],
  GUIDE_MEETING: ['S9', 'S16'],
  GUIDE_MEETING_ZOOM: ['S9', 'S17'],
  GUIDE_MEETING_OATH: ['S24'],
  GUIDE_TRUSTEE_TAX: ['S10', 'S9'],
  GUIDE_TRUSTEE_LEAD: ['S9', 'S18'],
  GUIDE_TRUSTEE_PREFERENCES: ['S19'],
  GUIDE_COURSE: ['S9'],
  GUIDE_COURSE_LIST: ['S20'],
  GUIDE_GUIDE_SAYS: ['S9'],
  GUIDE_COURSE_DISCHARGE: ['S21'],
  GUIDE_COURSE_CERTIFICATE: ['S8'],
  GUIDE_COURSE_NOTICE: ['S26'],
  GUIDE_FORM_108_PERFORM: ['S10'],
  GUIDE_FORM_108_STATUTES: ['S25', 'S10'],
  GUIDE_AMEND_FEE: ['S12', 'S14'],
  GUIDE_AMEND_FEE_NONE: ['S12', 'S14'],
  GUIDE_AMEND_SERVE: ['S5'],
  PLANS_EFFECTS_HELP: ['S28', 'S9'],
};

it('every_source_the_guide_cites_is_listed_and_every_listed_source_is_cited', () => {
  const cited = new Set(Object.values(GUIDE_CITES).flat());
  const listed = new Set(GUIDE_SOURCES.map((s) => s.id));
  expect(cited).toEqual(listed);
  expect(listed.size).toBe(27);
});

it('the_tags_are_the_approved_words_sources', () => {
  expect(GUIDE_CITES).toEqual(APPROVED_TAGS);
  expect(Object.keys(GUIDE_CITES)).toHaveLength(60);
  expect(Object.keys(GUIDE_CITES)).not.toContain('GUIDE_FORM_108_DIFFER');
  expect(Object.keys(GUIDE_CITES)).not.toContain('GUIDE_FEE_NONE');
});
