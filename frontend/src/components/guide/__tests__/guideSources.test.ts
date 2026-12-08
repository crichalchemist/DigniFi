import {
  COURT_FEES_URL,
  COURT_INSTALLMENT_INFO_URL,
  UST_COUNSELING_AGENCIES_URL,
} from '../../../constants/copy';
import { GUIDE_SOURCES } from '../guideSources';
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
