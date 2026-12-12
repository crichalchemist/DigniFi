import { render, screen, waitFor, fireEvent, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Routes, Route, useLocation } from 'react-router-dom';
import { http, HttpResponse } from 'msw';
import { server } from '../../test/mocks/server';
import { IntakeProvider } from '../../context/IntakeContext';
import { setAccessToken } from '../../api/client';
import {
  UPLOAD_COULD_NOT_READ,
  UPLOAD_DISCLOSURE_FIRST,
  UPLOAD_DISCLOSURE_LOCAL_FALLBACK,
  UPLOAD_DISCLOSURE_LOCAL_ONLY,
  UPLOAD_DISCLOSURE_OPT_OUT,
  UPLOAD_DISCLOSURE_PASSES_TO,
  UPLOAD_DISCLOSURE_TEXT_PDF_ONLY,
  UPLOAD_EARLIER_UNFINISHED,
  UPLOAD_NEW_DEBTS_WAITING,
  UPLOAD_NO_READER,
  UPLOAD_ROW_GONE,
  UPLOAD_ROW_INCOMPLETE,
  UPLOAD_ROW_NO_EMPLOYER,
  UPLOAD_ROW_NO_READER,
  UPLOAD_ROW_READ_LOCALLY,
  UPLOAD_ROW_READ_LOCALLY_PAYSTUB,
  UPLOAD_ROW_SERVICE_NOT_KEPT,
  UPLOAD_ROW_SERVICE_SAVED,
  UPLOAD_TRY_AGAIN,
} from '../../constants/copy';
import { DocumentUploadPage } from '../DocumentUploadPage';

const API = 'http://localhost:8000/api';
const UPLOAD = `${API}/documents/upload/`;
const DOCUMENT = `${API}/documents/:id/`;
const READERS = `${API}/documents/readers/`;
const LIST = `${API}/documents/`;
const REREAD = `${API}/documents/:id/reread/`;

function Where() {
  const { pathname, search } = useLocation();
  return <p>{`at ${pathname}${search}`}</p>;
}

function renderUploadPage(entry = '/documents') {
  // A test's own `/documents/:id/` handler would also answer `readers/`; this one goes last.
  server.use(
    http.get(READERS, () =>
      currentReaders ? HttpResponse.json(currentReaders) : new HttpResponse(null, { status: 500 })
    )
  );
  return render(
    <MemoryRouter initialEntries={[entry]}>
      <IntakeProvider>
        <Routes>
          <Route path="/documents" element={<DocumentUploadPage />} />
          <Route path="/intake" element={<Where />} />
        </Routes>
      </IntakeProvider>
    </MemoryRouter>
  );
}

function dropZone(label: string) {
  return screen.getByRole('button', { name: `${label}: drop files here or click to upload` });
}

async function readyZone(label: string) {
  await waitFor(() => expect(dropZone(label)).toHaveAttribute('aria-disabled', 'false'));
  return dropZone(label);
}

function pdf(name: string) {
  return new File(['%PDF-1.4'], name, { type: 'application/pdf' });
}

let currentReaders: Record<string, unknown> | null = {
  hosted: [{ company: 'OpenAI' }],
  local: false,
  persist: true,
};

function readers(body: Record<string, unknown>) {
  currentReaders = { persist: true, ...body };
}

type Ocr = Record<string, unknown>;

function ocr(patch: Ocr = {}) {
  return {
    status: 'completed',
    failure_reason: '',
    confidence_scores: {},
    overall_confidence: 0.9,
    user_validated: false,
    read_by: 'ai',
    incomplete: false,
    drafts_added: 0,
    unfinished: false,
    ...patch,
  };
}

function doc(id: number, type: string, patch: Ocr = {}, name = `file-${id}.pdf`) {
  return {
    id,
    document_type: type,
    original_filename: name,
    uploaded_at: '2026-01-20T10:00:00Z',
    ocr_result: ocr(patch),
  };
}

/** Every upload gets id 1 and reads as `patch`. */
function serveOneUpload(type: string, patch: Ocr) {
  server.use(
    http.post(UPLOAD, () => HttpResponse.json({ id: 1, status: 'processing' }, { status: 202 })),
    http.get(DOCUMENT, ({ params }) => HttpResponse.json(doc(Number(params.id), type, patch)))
  );
}

async function uploadOne(area: string, name = 'file.pdf') {
  fireEvent.drop(await readyZone(area), { dataTransfer: { files: [pdf(name)] } });
}

afterEach(() => {
  currentReaders = { hosted: [{ company: 'OpenAI' }], local: false, persist: true };
  setAccessToken(null);
});

describe('the upload page disclosure', () => {
  it('names the one company documents go to', async () => {
    readers({ hosted: [{ company: 'OpenAI' }], local: false });
    renderUploadPage();
    const first = UPLOAD_DISCLOSURE_FIRST.replace('{company}', 'OpenAI');
    expect(await screen.findByText(new RegExp(first))).toBeInTheDocument();
    expect(screen.getByText(new RegExp(UPLOAD_DISCLOSURE_OPT_OUT))).toBeInTheDocument();
  });

  it('names both companies in order and who OpenRouter passes to', async () => {
    readers({
      hosted: [{ company: 'OpenAI' }, { company: 'OpenRouter', passes_to: 'Anthropic' }],
      local: false,
    });
    renderUploadPage();
    const text = (await screen.findByText(/If OpenAI isn't working/)).textContent ?? '';
    const passes = UPLOAD_DISCLOSURE_PASSES_TO.replace('{company}', 'OpenRouter').replaceAll(
      '{passes_to}',
      'Anthropic'
    );
    expect(text.indexOf('send them to OpenAI')).toBeLessThan(
      text.indexOf('send them to OpenRouter')
    );
    expect(text).toContain(passes);
    expect(text.indexOf(passes)).toBeGreaterThan(text.indexOf('send them to OpenRouter'));
  });

  it('says the local program reads when AI is down', async () => {
    readers({ hosted: [{ company: 'OpenAI' }], local: 'full' });
    renderUploadPage();
    expect(
      await screen.findByText(new RegExp(UPLOAD_DISCLOSURE_LOCAL_FALLBACK))
    ).toBeInTheDocument();
  });

  it('says documents stay on this computer when no AI is configured', async () => {
    readers({ hosted: [], local: 'full' });
    renderUploadPage();
    expect(await screen.findByText(new RegExp(UPLOAD_DISCLOSURE_LOCAL_ONLY))).toBeInTheDocument();
    expect(screen.queryByText(new RegExp(UPLOAD_DISCLOSURE_TEXT_PDF_ONLY))).not.toBeInTheDocument();
  });

  it("says photos can't be read under a text-PDF-only reader", async () => {
    readers({ hosted: [], local: 'text_pdf' });
    renderUploadPage();
    expect(
      await screen.findByText(new RegExp(UPLOAD_DISCLOSURE_TEXT_PDF_ONLY))
    ).toBeInTheDocument();
  });

  it('disables the zones and says so when nothing can read', async () => {
    readers({ hosted: [], local: false });
    renderUploadPage();
    expect(await screen.findByText(UPLOAD_NO_READER)).toBeInTheDocument();
    await waitFor(() => {
      for (const label of ['Bills and statements', 'Pay stubs', 'Credit report']) {
        expect(dropZone(label)).toHaveAttribute('aria-disabled', 'true');
      }
    });
    expect(screen.queryByText(new RegExp(UPLOAD_DISCLOSURE_OPT_OUT))).not.toBeInTheDocument();
  });

  it('falls back to the closing line alone when the readers read fails', async () => {
    currentReaders = null;
    renderUploadPage();
    expect(await screen.findByText(UPLOAD_DISCLOSURE_OPT_OUT)).toBeInTheDocument();
    expect(screen.queryByText(/we send them to/)).not.toBeInTheDocument();
  });
});

describe('the upload page row messages', () => {
  it('shows the saved message and Try again where files are kept', async () => {
    readers({ hosted: [{ company: 'OpenAI' }], local: false });
    serveOneUpload('creditor_bill', { status: 'failed', failure_reason: 'service_unavailable' });
    renderUploadPage();
    await uploadOne('Bills and statements');
    expect(await screen.findByText(UPLOAD_ROW_SERVICE_SAVED)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: UPLOAD_TRY_AGAIN })).toBeInTheDocument();
  });

  it('shows the upload-again message where files are not kept', async () => {
    readers({ hosted: [{ company: 'OpenAI' }], local: false, persist: false });
    serveOneUpload('creditor_bill', { status: 'failed', failure_reason: 'service_unavailable' });
    renderUploadPage();
    await uploadOne('Bills and statements');
    expect(await screen.findByText(UPLOAD_ROW_SERVICE_NOT_KEPT)).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: UPLOAD_TRY_AGAIN })).not.toBeInTheDocument();
  });

  it('shows the gone message after a 410', async () => {
    readers({ hosted: [{ company: 'OpenAI' }], local: false });
    serveOneUpload('creditor_bill', { status: 'failed', failure_reason: 'service_unavailable' });
    server.use(http.post(REREAD, () => new HttpResponse(null, { status: 410 })));
    renderUploadPage();
    await uploadOne('Bills and statements');
    await userEvent.click(await screen.findByRole('button', { name: UPLOAD_TRY_AGAIN }));
    expect(await screen.findByText(UPLOAD_ROW_GONE)).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: UPLOAD_TRY_AGAIN })).not.toBeInTheDocument();
  });

  it('reads the file again on Try again', async () => {
    readers({ hosted: [{ company: 'OpenAI' }], local: false });
    serveOneUpload('creditor_bill', { status: 'failed', failure_reason: 'service_unavailable' });
    server.use(http.post(REREAD, () => HttpResponse.json(doc(1, 'creditor_bill'))));
    renderUploadPage();
    await uploadOne('Bills and statements');
    await userEvent.click(await screen.findByRole('button', { name: UPLOAD_TRY_AGAIN }));
    expect(await screen.findByText('✓ Done')).toBeInTheDocument();
  });

  it('keeps "✓ Done" and adds the local note', async () => {
    readers({ hosted: [], local: 'full' });
    serveOneUpload('creditor_bill', { read_by: 'local' });
    renderUploadPage();
    await uploadOne('Bills and statements');
    const status = await screen.findByText('✓ Done');
    expect(status.textContent).toBe('✓ Done');
    const note = screen.getByText(UPLOAD_ROW_READ_LOCALLY);
    expect(note).not.toBe(status);
    expect(status).not.toContainElement(note);
  });

  it('adds the incomplete note for a local credit report', async () => {
    readers({ hosted: [], local: 'full' });
    serveOneUpload('credit_report', { read_by: 'local', incomplete: true });
    renderUploadPage();
    await uploadOne('Credit report');
    expect(await screen.findByText(UPLOAD_ROW_READ_LOCALLY)).toBeInTheDocument();
    expect(screen.getByText(UPLOAD_ROW_INCOMPLETE)).toBeInTheDocument();
  });

  it('shows the pay stub local note', async () => {
    readers({ hosted: [], local: 'full' });
    serveOneUpload('pay_stub', { read_by: 'local' });
    renderUploadPage();
    await uploadOne('Pay stubs');
    expect(await screen.findByText(UPLOAD_ROW_READ_LOCALLY_PAYSTUB)).toBeInTheDocument();
    expect(screen.queryByText(UPLOAD_ROW_READ_LOCALLY)).not.toBeInTheDocument();
  });

  it('shows the no-employer message for a local pay stub', async () => {
    readers({ hosted: [], local: 'full' });
    serveOneUpload('pay_stub', {
      status: 'failed',
      failure_reason: 'nothing_found',
      read_by: 'local',
    });
    renderUploadPage();
    await uploadOne('Pay stubs');
    expect(await screen.findByText(UPLOAD_ROW_NO_EMPLOYER)).toBeInTheDocument();
  });

  it('shows the no-reader message', async () => {
    readers({ hosted: [], local: 'text_pdf' });
    serveOneUpload('creditor_bill', { status: 'failed', failure_reason: 'no_reader' });
    renderUploadPage();
    await uploadOne('Bills and statements');
    expect(await screen.findByText(UPLOAD_ROW_NO_READER)).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: UPLOAD_TRY_AGAIN })).not.toBeInTheDocument();
  });
});

describe('the upload page earlier uploads', () => {
  it('lists earlier uploads without changing Skip for now', async () => {
    server.use(
      http.get(LIST, () =>
        HttpResponse.json([doc(11, 'creditor_bill', {}, 'old-bill.pdf'), doc(12, 'pay_stub')])
      )
    );
    renderUploadPage();
    const list = await screen.findByRole('list', { name: 'Earlier uploads' });
    expect(within(list).getByText('old-bill.pdf')).toBeInTheDocument();
    expect(within(list).getAllByRole('listitem')).toHaveLength(2);
    expect(screen.getByRole('heading', { level: 2, name: 'Earlier uploads' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Skip for now' })).toBeInTheDocument();
    expect(screen.getAllByRole('status')).toHaveLength(1);
    expect(screen.queryByRole('list', { name: 'Upload queue' })).not.toBeInTheDocument();
  });

  it('shows an earlier upload that never finished', async () => {
    server.use(
      http.get(LIST, () =>
        HttpResponse.json([
          doc(11, 'creditor_bill', {
            status: 'failed',
            failure_reason: 'service_unavailable',
            unfinished: true,
          }),
        ])
      )
    );
    renderUploadPage();
    expect(await screen.findByText(UPLOAD_EARLIER_UNFINISHED)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: UPLOAD_TRY_AGAIN })).toBeInTheDocument();
    expect(screen.queryByText('Reading your file…')).not.toBeInTheDocument();
  });

  it('polls an earlier upload that is still being read', async () => {
    server.use(
      http.get(LIST, () => HttpResponse.json([doc(11, 'creditor_bill', { status: 'processing' })])),
      http.get(DOCUMENT, ({ params }) => HttpResponse.json(doc(Number(params.id), 'creditor_bill')))
    );
    renderUploadPage();
    expect(await screen.findByText('Reading your file…')).toBeInTheDocument();
    await waitFor(() => expect(screen.getByText('✓ Done')).toBeInTheDocument(), { timeout: 6000 });
  }, 10000);
});

describe('the upload page way back', () => {
  async function pressButton(name: string) {
    await userEvent.click(await screen.findByRole('button', { name }));
  }

  it('returns to the step the filer came from', async () => {
    renderUploadPage('/documents?from=review');
    await pressButton('Skip for now');
    expect(await screen.findByText('at /intake?step=review')).toBeInTheDocument();
  });

  it('ignores an unknown from', async () => {
    renderUploadPage('/documents?from=nonsense');
    await pressButton('Skip for now');
    expect(await screen.findByText('at /intake')).toBeInTheDocument();
  });

  it('says new debts are waiting when a late upload added drafts', async () => {
    serveOneUpload('creditor_bill', { drafts_added: 1 });
    renderUploadPage('/documents?from=review');
    await uploadOne('Bills and statements');
    const sentence = await screen.findByText(UPLOAD_NEW_DEBTS_WAITING);
    expect(sentence).toHaveAttribute('aria-live', 'polite');
    expect(sentence).not.toHaveAttribute('role');
    expect(screen.getAllByRole('status')).toHaveLength(1);
  });

  it.each(['debts', 'income_info', 'debtor_info'])(
    'says nothing about new debts when from is %s, Amounts Owed or earlier',
    async (from) => {
      serveOneUpload('creditor_bill', { drafts_added: 1 });
      renderUploadPage(`/documents?from=${from}`);
      await uploadOne('Bills and statements');
      await screen.findByText('✓ Done');
      expect(screen.queryByText(UPLOAD_NEW_DEBTS_WAITING)).not.toBeInTheDocument();
    }
  );
});

describe('the upload page when a Try again or a poll fails', () => {
  const failed = { status: 'failed', failure_reason: 'service_unavailable' };

  /** A document read that fails first, then answers as the server now holds the row. */
  function polledAfter(type: string, first: Ocr, then: Ocr) {
    let reads = 0;
    server.use(
      http.get(DOCUMENT, ({ params }) =>
        HttpResponse.json(doc(Number(params.id), type, reads++ === 0 ? first : then))
      )
    );
  }

  async function pressTryAgain() {
    await userEvent.click(await screen.findByRole('button', { name: UPLOAD_TRY_AGAIN }));
  }

  it('keeps Try again on an upload row after a 429', async () => {
    let rereads = 0;
    serveOneUpload('creditor_bill', failed);
    server.use(
      http.post(REREAD, () => {
        rereads += 1;
        return new HttpResponse(null, { status: 429 });
      })
    );
    renderUploadPage();
    await uploadOne('Bills and statements');
    await pressTryAgain();
    await waitFor(() => expect(rereads).toBe(1));
    expect(await screen.findByRole('button', { name: UPLOAD_TRY_AGAIN })).toBeInTheDocument();
    expect(screen.getByText(UPLOAD_ROW_SERVICE_SAVED)).toBeInTheDocument();
    expect(screen.queryByText(UPLOAD_COULD_NOT_READ)).not.toBeInTheDocument();
  });

  it('shows Done on an upload row when another tab already read the file (400)', async () => {
    polledAfter('creditor_bill', failed, {});
    server.use(
      http.post(UPLOAD, () => HttpResponse.json({ id: 1, status: 'processing' }, { status: 202 })),
      http.post(REREAD, () => new HttpResponse(null, { status: 400 }))
    );
    renderUploadPage();
    await uploadOne('Bills and statements');
    await pressTryAgain();
    expect(await screen.findByText('✓ Done')).toBeInTheDocument();
    expect(screen.queryByText(UPLOAD_COULD_NOT_READ)).not.toBeInTheDocument();
  });

  it('says it could not read the file only when the row cannot be read either', async () => {
    serveOneUpload('creditor_bill', failed);
    server.use(http.post(REREAD, () => new HttpResponse(null, { status: 400 })));
    renderUploadPage();
    await uploadOne('Bills and statements');
    await screen.findByRole('button', { name: UPLOAD_TRY_AGAIN });
    server.use(http.get(DOCUMENT, () => new HttpResponse(null, { status: 404 })));
    await pressTryAgain();
    expect(await screen.findByText(UPLOAD_COULD_NOT_READ)).toBeInTheDocument();
  });

  it('keeps Try again on an earlier row after a 429', async () => {
    let rereads = 0;
    server.use(
      http.get(LIST, () => HttpResponse.json([doc(11, 'creditor_bill', failed)])),
      http.get(DOCUMENT, ({ params }) =>
        HttpResponse.json(doc(Number(params.id), 'creditor_bill', failed))
      ),
      http.post(REREAD, () => {
        rereads += 1;
        return new HttpResponse(null, { status: 429 });
      })
    );
    renderUploadPage();
    await pressTryAgain();
    await waitFor(() => expect(rereads).toBe(1));
    expect(await screen.findByRole('button', { name: UPLOAD_TRY_AGAIN })).toBeInTheDocument();
    expect(screen.queryByText(UPLOAD_COULD_NOT_READ)).not.toBeInTheDocument();
  });

  it('shows Done on an earlier row when another tab already read the file (400)', async () => {
    server.use(
      http.get(LIST, () => HttpResponse.json([doc(11, 'creditor_bill', failed)])),
      http.get(DOCUMENT, ({ params }) =>
        HttpResponse.json(doc(Number(params.id), 'creditor_bill'))
      ),
      http.post(REREAD, () => new HttpResponse(null, { status: 400 }))
    );
    renderUploadPage();
    await pressTryAgain();
    expect(await screen.findByText('✓ Done')).toBeInTheDocument();
    expect(screen.queryByText(UPLOAD_COULD_NOT_READ)).not.toBeInTheDocument();
  });

  it('keeps polling an earlier row after a 429 and settles it', async () => {
    server.use(
      http.get(LIST, () => HttpResponse.json([doc(11, 'creditor_bill', { status: 'processing' })]))
    );
    let polls = 0;
    server.use(
      http.get(DOCUMENT, ({ params }) => {
        polls += 1;
        return polls === 1
          ? new HttpResponse(null, { status: 429 })
          : HttpResponse.json(doc(Number(params.id), 'creditor_bill'));
      })
    );
    renderUploadPage();
    expect(await screen.findByText('Reading your file…')).toBeInTheDocument();
    await waitFor(() => expect(screen.getByText('✓ Done')).toBeInTheDocument(), {
      timeout: 12000,
    });
    expect(polls).toBe(2);
  }, 16000);

  it('polls an earlier row again after a 409 on Try again', async () => {
    server.use(
      http.get(LIST, () =>
        HttpResponse.json([doc(11, 'creditor_bill', { ...failed, unfinished: true })])
      ),
      http.get(DOCUMENT, ({ params }) =>
        HttpResponse.json(doc(Number(params.id), 'creditor_bill'))
      ),
      http.post(REREAD, () => new HttpResponse(null, { status: 409 }))
    );
    renderUploadPage();
    await pressTryAgain();
    await waitFor(() => expect(screen.getByText('✓ Done')).toBeInTheDocument(), { timeout: 6000 });
  }, 10000);
});
