/**
 * What the Means test step's test files share: the stand-in server, the render through the wizard
 * stand-in (`endpointStepHarness`) and the queries. The names are the old page tests' own
 * (`renderPage`, `serve`, `ready`, `gapRegion`, `pressContinue`), so a test reads the same over
 * the step. `DASHBOARD` is what the harness says once Continue moves on.
 */
import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { http, HttpResponse } from 'msw';
import { server } from '../../../../test/mocks/server';
import { renderEndpointStep } from '../../../../test/endpointStepHarness';
import { useMeansTestStep, type MeansTestBody } from '../../../../hooks/useMeansTestStep';
import { MeansTestStep } from '../MeansTestStep';
import { FORM_122A2_TITLE } from '../../../../constants/formText';
import {
  LOADING_YOUR_INFORMATION,
  MEANS_LINE_43_LEGEND,
  MEANS_POLISH_BUTTON,
  MEANS_TEST_PREVIEW_TITLE,
} from '../../../../constants/copy';
import { priyaPage } from '../../../../test/fixtures/meansPage';
import type { MeansCircumstance, MeansPage } from '../../../../types/api';

export const URL = 'http://localhost:8000/api/intake/sessions/:id/means-test/';
export const POLISH_URL = 'http://localhost:8000/api/intake/sessions/:id/means-test/polish/';
/** What the harness shows once Continue moves the filer on */
export const DASHBOARD = 'moved on';

export type Body = Record<string, unknown>;

/** Serve `saved`; each PUT is recorded and answered with `reply` (the saved page by default) */
export function serve(
  saved: MeansPage,
  options: { status?: number; reply?: MeansPage; body?: Body } = {}
) {
  const sent: Body[] = [];
  server.use(
    http.get(URL, () => HttpResponse.json(saved)),
    http.put(URL, async ({ request }) => {
      sent.push((await request.json()) as Body);
      if (options.status !== undefined && options.status !== 200) {
        return HttpResponse.json(options.body ?? { detail: 'Bad request' }, {
          status: options.status,
        });
      }
      return HttpResponse.json(options.reply ?? saved);
    })
  );
  return sent;
}

/**
 * Serve the polish endpoint; each POST body is recorded. `hold` keeps a reply back until the test
 * resolves it. The reply is `{ rewrite: 'Demo rewrite words' }` unless `body` says otherwise.
 */
export function servePolish(
  options: { status?: number; body?: unknown; hold?: Promise<void> } = {}
) {
  const sent: Body[] = [];
  server.use(
    http.post(POLISH_URL, async ({ request }) => {
      sent.push((await request.json()) as Body);
      await options.hold;
      if (options.status !== undefined && options.status !== 200) {
        return HttpResponse.json(options.body ?? { detail: 'Bad request' }, {
          status: options.status,
        });
      }
      return HttpResponse.json(options.body ?? { rewrite: 'Demo rewrite words' });
    })
  );
  return sent;
}

/** The polish button's name: its own words then its circumstance's legend (aria-labelledby) */
export const polishName = (n: number) =>
  `${MEANS_POLISH_BUTTON} ${MEANS_LINE_43_LEGEND.split('{n}').join(String(n))}`;

export const circumstance = (over: Partial<MeansCircumstance> = {}): MeansCircumstance => ({
  happened: '',
  change: '',
  choices: '',
  papers: '',
  amount: '400.00',
  explanation: null,
  original_explanation: null,
  ...over,
});

/** Priya's filled page, line 43 Yes, a presumption with line 39c, and these circumstances */
export function line43Page(circumstances: MeansCircumstance[] = [circumstance()]): MeansPage {
  const page = priyaPage();
  page.answers.line_43_answer = 'yes';
  page.answers.line_43_circumstances = circumstances;
  page.information!.line_39c = '2188.40';
  return page;
}

/** Mounts the step as the wizard will; an entry ending in `#line-43` is the wizard asking for line 43 */
export function renderPage(entry = '/means-test') {
  return renderEndpointStep<MeansTestBody, ReturnType<typeof useMeansTestStep>>(
    useMeansTestStep,
    MeansTestStep,
    {
      focusLine43: entry.endsWith('#line-43'),
    }
  );
}

/** The step has read its answers: its title shows through every view, so wait out the loading line */
export const ready = async () => {
  const title = await screen.findByRole('heading', { level: 3, name: FORM_122A2_TITLE });
  await waitFor(() => expect(screen.queryByText(LOADING_YOUR_INFORMATION)).toBeNull());
  return title;
};
export const field = (name: string) =>
  document.querySelector(`input[name="${name}"]`) as HTMLInputElement;
export const radio = (name: string, value: string) =>
  document.querySelector(`input[name="${name}"][value="${value}"]`) as HTMLInputElement;
export const gapRegion = () =>
  document.querySelector('.means-test-page > div[role="status"]') as HTMLElement;
export const result = () => screen.getByRole('status', { name: MEANS_TEST_PREVIEW_TITLE });
export const pressContinue = () =>
  userEvent.click(screen.getByRole('button', { name: 'Continue' }));
