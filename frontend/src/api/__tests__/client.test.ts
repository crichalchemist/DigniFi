import { http, HttpResponse } from 'msw';
import { vi } from 'vitest';
import { server } from '../../test/mocks/server';
import { api, APIClientError, setAccessToken, setRefreshToken } from '../client';

/** The error a call rejects with, so its fields can be read. */
async function refusalOf(call: Promise<unknown>): Promise<APIClientError> {
  try {
    await call;
  } catch (err) {
    if (err instanceof APIClientError) return err;
    throw err;
  }
  throw new Error('the call was not refused');
}

// A refusal says what fixes it (step 3a1 spec §4): the wizard and the dashboard can only point
// the filer there if the client keeps it.
describe('what a refusal says fixes it', () => {
  it('keeps each reason Complete gives with its step, and drops an entry that lacks either', async () => {
    const noExpenses = {
      step: 'expense_info',
      message: 'Go through the Expenses step, even if you have no expenses to enter.',
    };
    server.use(
      http.post('http://localhost:8000/api/intake/sessions/:id/complete/', () =>
        HttpResponse.json(
          {
            message: 'Please complete all required sections before finalizing',
            errors: [
              noExpenses,
              'Expense information is required',
              { message: 'A sentence with no step' },
              { step: 'income_info' },
            ],
          },
          { status: 400 }
        )
      )
    );

    const err = await refusalOf(api.intake.completeSession(1));

    expect(err.message).toBe('Please complete all required sections before finalizing');
    expect(err.errors).toEqual([noExpenses]);
  });

  it('keeps the step or page a forms refusal names', async () => {
    server.use(
      http.post('http://localhost:8000/api/forms/generate_all/', () =>
        HttpResponse.json(
          { error: 'Finish your intake before preparing your forms.', page: '/intake' },
          { status: 422 }
        )
      ),
      http.post('http://localhost:8000/api/forms/generate/', () =>
        HttpResponse.json(
          {
            form_type: 'form_101',
            error: 'Enter your income by source on the Income step.',
            step: 'income_info',
          },
          { status: 422 }
        )
      )
    );

    const unfinished = await refusalOf(api.forms.generateAll(1));
    const notSplit = await refusalOf(api.forms.generate(1, 'form_101'));

    expect(unfinished.page).toBe('/intake');
    expect(unfinished.step).toBeUndefined();
    expect(notSplit.step).toBe('income_info');
    expect(notSplit.page).toBeUndefined();
  });

  it('keeps a refused download’s own words and the step that fixes it', async () => {
    const letter =
      "The court form can't print the letter “ą” in “Last name”. Change it to a letter without the mark.";
    server.use(
      http.get('http://localhost:8000/api/forms/:id/download/', () =>
        HttpResponse.json(
          { form_type: 'form_101', error: letter, step: 'debtor_info' },
          { status: 422 }
        )
      )
    );

    const err = await refusalOf(api.forms.downloadForm(1, 'form_101.pdf'));

    expect(err.statusCode).toBe(422);
    expect(err.message).toBe(letter);
    expect(err.serverError).toBe(letter);
    expect(err.step).toBe('debtor_info');
    expect(err.page).toBeUndefined();
  });

  // An access token lasts 30 minutes: an expired one is refreshed once before the refusal is read
  it('reads a refused download’s words only after refreshing an expired token', async () => {
    const notSplit = 'Enter your income by source on the Income step.';
    let downloads = 0;
    let refreshes = 0;
    server.use(
      http.get('http://localhost:8000/api/forms/:id/download/', () => {
        downloads += 1;
        return downloads === 1
          ? HttpResponse.json(
              { detail: 'Given token not valid for any token type' },
              { status: 401 }
            )
          : HttpResponse.json(
              { form_type: 'form_101', error: notSplit, step: 'income_info' },
              { status: 422 }
            );
      }),
      http.post('http://localhost:8000/api/token/refresh/', () => {
        refreshes += 1;
        return HttpResponse.json({ access: 'refreshed-access-token' });
      })
    );
    setRefreshToken('mock-refresh-token');

    try {
      const err = await refusalOf(api.forms.downloadForm(1, 'form_101.pdf'));

      expect(refreshes).toBe(1);
      expect(downloads).toBe(2);
      expect(err.statusCode).toBe(422);
      expect(err.message).toBe(notSplit);
      expect(err.step).toBe('income_info');
    } finally {
      setAccessToken(null);
    }
  });

  it('keeps no step or page that is not a string, such as a field error', async () => {
    server.use(
      http.post('http://localhost:8000/api/forms/generate_all/', () =>
        HttpResponse.json(
          { step: ['This field is required.'], page: { number: 2 } },
          { status: 400 }
        )
      )
    );

    const err = await refusalOf(api.forms.generateAll(1));

    expect(err.step).toBeUndefined();
    expect(err.page).toBeUndefined();
    expect(err.errors).toBeUndefined();
  });
});

// One press is one send (3h4 R21): a retry would send the filer's words to the AI service again
// without another press, so the polish call goes through the single-attempt fetch.
describe('the polish request', () => {
  it('a polish request is never retried', async () => {
    const fetchSpy = vi.spyOn(globalThis, 'fetch').mockImplementation(
      async () =>
        new Response(JSON.stringify({ error: 'Demo refusal' }), {
          status: 503,
          headers: { 'Content-Type': 'application/json' },
        })
    );
    try {
      await expect(
        api.intake.meansTest.polish(1, 'Demo', new AbortController().signal)
      ).rejects.toBeInstanceOf(APIClientError);
      expect(fetchSpy).toHaveBeenCalledTimes(1);
    } finally {
      fetchSpy.mockRestore();
    }
  });
});

// R20: withRetry could send an older save again after a newer one was stored, and the older
// answers would stay, so the two saves that replace stored answers go through the single-attempt
// fetch (one token refresh, no retry).
describe.each([
  [
    'the filing-fee save',
    () => api.intake.filingFee.put(1, {}),
    '/api/intake/sessions/1/filing-fee/',
  ],
  [
    'the exemptions save',
    () => api.intake.exemptions.put(1, { claims: [] }),
    '/api/intake/sessions/1/exemptions/',
  ],
])('%s', (_name, put, path) => {
  it('is never retried', async () => {
    let puts = 0;
    server.use(
      http.put(`http://localhost:8000${path}`, () => {
        puts += 1;
        return HttpResponse.json({ detail: 'Demo' }, { status: 503 });
      })
    );
    await expect(put()).rejects.toBeInstanceOf(APIClientError);
    expect(puts).toBe(1);
  });

  it('is sent once more after a 401 and a refreshed token', async () => {
    let puts = 0;
    let refreshes = 0;
    server.use(
      http.put(`http://localhost:8000${path}`, () => {
        puts += 1;
        return puts === 1
          ? HttpResponse.json({ detail: 'expired' }, { status: 401 })
          : HttpResponse.json({ ok: true });
      }),
      http.post('http://localhost:8000/api/token/refresh/', () => {
        refreshes += 1;
        return HttpResponse.json({ access: 'refreshed-access-token' });
      })
    );
    setRefreshToken('mock-refresh-token');
    try {
      await put();
      expect(refreshes).toBe(1);
      expect(puts).toBe(2);
    } finally {
      setAccessToken(null);
    }
  });
});

// Review reads what is missing from the server's one list (step 4a); the read changes nothing, so
// it is a GET.
describe('the gap list request', () => {
  it('gaps GETs the session’s gaps', async () => {
    const seen: { url: string; method: string }[] = [];
    const gap = { message: 'Enter your income by source on the Income step.', step: 'income_info' };
    server.use(
      http.get('http://localhost:8000/api/intake/sessions/:id/gaps/', ({ request }) => {
        seen.push({ url: new URL(request.url).pathname, method: request.method });
        return HttpResponse.json({ gaps: [{ ...gap, kind: 'gate' }] });
      })
    );

    const reply = await api.intake.gaps(7);

    expect(seen).toEqual([{ url: '/api/intake/sessions/7/gaps/', method: 'GET' }]);
    expect(reply).toEqual({ gaps: [{ ...gap, kind: 'gate' }] });
  });
});

// The dashboard's signing guide reads its fees and division from the packet reply (4i-iii R-7); the
// client maps the reply field by field, so a field it doesn't name is dropped.
describe('the packet request', () => {
  it('the_packet_reply_keeps_the_guides_facts', async () => {
    const GUIDE = {
      fee: {
        amount: '338.00',
        source_url: 'https://www.ilnb.uscourts.gov/fee-schedule',
        effective_date: '2023-12-01',
      },
      amendment_fee: {
        amount: '38.00',
        source_url: 'https://www.ilnb.uscourts.gov/fee-schedule',
        effective_date: '2026-12-01',
      },
      division: 'Western' as const,
    };
    server.use(
      http.get('http://localhost:8000/api/forms/packet/', () =>
        HttpResponse.json({ session: 7, form_types: ['form_101'], tables: [], guide: GUIDE })
      )
    );

    expect((await api.forms.packet(7)).guide).toEqual(GUIDE);
  });
});
