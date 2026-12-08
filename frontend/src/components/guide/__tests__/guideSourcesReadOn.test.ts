import { GUIDE_SOURCES_READ_ON } from '../guideSourcesReadOn';

it('the_read_date_is_one_real_day', () => {
  expect(GUIDE_SOURCES_READ_ON).toMatch(/^\d{4}-\d{2}-\d{2}$/);
  expect(new Date(`${GUIDE_SOURCES_READ_ON}T00:00:00Z`).toISOString().slice(0, 10)).toBe(
    GUIDE_SOURCES_READ_ON
  );
  // Never in the future: today in Chicago, as YYYY-MM-DD.
  const today = new Intl.DateTimeFormat('en-CA', { timeZone: 'America/Chicago' }).format(
    new Date()
  );
  expect(GUIDE_SOURCES_READ_ON <= today).toBe(true);
});
