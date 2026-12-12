import { useState, useCallback, useEffect, useRef } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { FileDropZone } from '../components/documents/FileDropZone';
import { UploadQueue, type QueueItem } from '../components/documents/UploadQueue';
import { EarlierUploads } from '../components/documents/EarlierUploads';
import {
  uploadDocument,
  listDocuments,
  getDocumentReaders,
  pollDocument,
  rereadDocument,
  APIClientError,
} from '../api/client';
import { useIntake } from '../context/IntakeContext';
import type { DocumentReaders, UploadedDocument } from '../types/api';
import { WIZARD_STEPS } from '../constants/wizardSteps';
import {
  PAYSTUB_UPLOAD_HELP,
  UPLOAD_DISCLOSURE_FIRST,
  UPLOAD_DISCLOSURE_LOCAL_FALLBACK,
  UPLOAD_DISCLOSURE_LOCAL_ONLY,
  UPLOAD_DISCLOSURE_OPT_OUT,
  UPLOAD_DISCLOSURE_PASSES_TO,
  UPLOAD_DISCLOSURE_PASSES_TO_UNKNOWN,
  UPLOAD_DISCLOSURE_SECOND,
  UPLOAD_DISCLOSURE_TEXT_PDF_ONLY,
  UPLOAD_HELP_BILL,
  UPLOAD_HELP_CREDIT_REPORT,
  UPLOAD_INTRO,
  UPLOAD_NEW_DEBTS_WAITING,
  UPLOAD_NO_READER,
} from '../constants/copy';

const ILND_DISTRICT_ID = 1;

const UPLOAD_AREAS = [
  {
    type: 'creditor_bill',
    label: 'Bills and statements',
    help: UPLOAD_HELP_BILL,
  },
  {
    type: 'pay_stub',
    label: 'Pay stubs',
    help: PAYSTUB_UPLOAD_HELP,
  },
  {
    type: 'credit_report',
    label: 'Credit report',
    help: UPLOAD_HELP_CREDIT_REPORT,
  },
] as const;

type UploadType = (typeof UPLOAD_AREAS)[number]['type'];

/** How the summary names what was read, as [one, many]. */
const READ_NAMES: Record<UploadType, [string, string]> = {
  creditor_bill: ['bill or statement', 'bills or statements'],
  pay_stub: ['pay stub', 'pay stubs'],
  credit_report: ['credit report', 'credit reports'],
};

/** "We read 2 bills or statements and 1 pay stub." Only files that were read count. */
function readSummary(queue: QueueItem[]): string {
  const parts = UPLOAD_AREAS.flatMap(({ type }) => {
    const count = queue.filter(
      (item) => item.documentType === type && item.status === 'done'
    ).length;
    if (!count) return [];
    const [one, many] = READ_NAMES[type];
    return [`${count} ${count === 1 ? one : many}`];
  });
  if (!parts.length) return '';
  const last = parts.pop();
  return `We read ${parts.length ? `${parts.join(', ')} and ${last}` : last}.`;
}

// What the server says OpenRouter's model is made by, when it knows no maker.
const UNKNOWN_MAKER = 'another AI company';
const EARLIER_POLL_MS = 3000;
const EARLIER_POLL_MAX_MS = 60000;

/** The disclosure, sentence by sentence, from what the server says can read. */
function disclosureSentences(readers: DocumentReaders): string[] {
  const sentences: string[] = [];
  readers.hosted.slice(0, 2).forEach((reader, index) => {
    sentences.push(
      index === 0
        ? UPLOAD_DISCLOSURE_FIRST.replace('{company}', reader.company)
        : UPLOAD_DISCLOSURE_SECOND.replace('{company}', readers.hosted[0].company).replace(
            '{company2}',
            reader.company
          )
    );
    if (reader.passes_to) {
      sentences.push(
        reader.passes_to === UNKNOWN_MAKER
          ? UPLOAD_DISCLOSURE_PASSES_TO_UNKNOWN.replace('{company}', reader.company)
          : UPLOAD_DISCLOSURE_PASSES_TO.replace('{company}', reader.company).replaceAll(
              '{passes_to}',
              reader.passes_to
            )
      );
    }
  });
  if (readers.local) {
    sentences.push(
      readers.hosted.length ? UPLOAD_DISCLOSURE_LOCAL_FALLBACK : UPLOAD_DISCLOSURE_LOCAL_ONLY
    );
    if (readers.local === 'text_pdf') sentences.push(UPLOAD_DISCLOSURE_TEXT_PDF_ONLY);
  }
  return sentences;
}

export function DocumentUploadPage() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const fromParam = searchParams.get('from');
  const fromIndex = WIZARD_STEPS.findIndex((step) => step.key === fromParam);
  const debtsIndex = WIZARD_STEPS.findIndex((step) => step.key === 'debts');
  const { session, isLoading, createSession } = useIntake();

  // Auto-create a session for new users who arrive here before the intake wizard.
  useEffect(() => {
    if (!isLoading && !session) {
      createSession(ILND_DISTRICT_ID).catch(() => {});
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isLoading]);
  const [queue, setQueue] = useState<QueueItem[]>([]);
  const [error, setError] = useState<string>('');
  const nextKey = useRef(1);
  // null until a usable read lands: the page then shows the closing line only, and the zones stay
  // off, since no file may go before the page has named who reads it (R-F2).
  const [readers, setReaders] = useState<DocumentReaders | null>(null);
  const [readersFails, setReadersFails] = useState(0);
  const [earlier, setEarlier] = useState<UploadedDocument[]>([]);
  const [goneIds, setGoneIds] = useState<number[]>([]);
  const [rereadDrafts, setRereadDrafts] = useState(0);

  // A failed read is tried again after 3 s, then twice as long each time, up to a minute.
  useEffect(() => {
    let live = true;
    const read = () =>
      getDocumentReaders()
        .then((reply) => {
          if (!live) return;
          if (Array.isArray(reply?.hosted)) setReaders(reply);
          else setReadersFails((n) => n + 1);
        })
        .catch(() => {
          if (live) setReadersFails((n) => n + 1);
        });
    if (readersFails === 0) {
      read();
      return () => {
        live = false;
      };
    }
    const timer = setTimeout(
      read,
      Math.min(EARLIER_POLL_MS * 2 ** (readersFails - 1), EARLIER_POLL_MAX_MS)
    );
    return () => {
      live = false;
      clearTimeout(timer);
    };
  }, [readersFails]);

  const sessionId = session?.id;
  useEffect(() => {
    if (!sessionId) return;
    listDocuments(sessionId)
      .then((docs) => setEarlier(Array.isArray(docs) ? docs : []))
      .catch(() => setEarlier([]));
  }, [sessionId]);

  const replaceEarlier = useCallback((doc: UploadedDocument) => {
    setEarlier((prev) => prev.map((row) => (row.id === doc.id ? doc : row)));
  }, []);

  // An earlier upload still pending or processing is checked on until the server settles it: the
  // server, not this page, decides when a read has been lost (a released row is failed).
  const beingRead = earlier.filter(
    (doc) => doc.ocr_result?.status === 'pending' || doc.ocr_result?.status === 'processing'
  );
  const beingReadKey = beingRead.map((doc) => doc.id).join(',');
  // A round that fails (429, 5xx, network) is tried again after twice as long as the one before,
  // like a queue row's checks; a round that answers resets the wait. The next round is timed from
  // the end of the last (`rounds` counts them), and never starts while one is in flight.
  const [pollFails, setPollFails] = useState(0);
  const [rounds, setRounds] = useState(0);
  const roundInFlight = useRef(false);
  useEffect(() => {
    if (!beingReadKey) return;
    const ids = beingReadKey.split(',').map(Number);
    const timer = setTimeout(
      async () => {
        if (roundInFlight.current) return; // its end schedules the next round
        roundInFlight.current = true;
        const answers = await Promise.allSettled(
          ids.map((id) => pollDocument(id).then(replaceEarlier))
        );
        roundInFlight.current = false;
        setPollFails((n) => (answers.some((answer) => answer.status === 'rejected') ? n + 1 : 0));
        setRounds((n) => n + 1);
      },
      Math.min(EARLIER_POLL_MS * 2 ** pollFails, EARLIER_POLL_MAX_MS)
    );
    return () => clearTimeout(timer);
  }, [beingReadKey, replaceEarlier, pollFails, rounds]);

  const rereadEarlier = async (id: number) => {
    const before = earlier.find((doc) => doc.id === id);
    if (!before?.ocr_result) return;
    setPollFails(0); // a press starts checking afresh, not at an earlier outage's wait
    // unfinished: false, so the row is polled again whatever the server says next (a 409 included).
    replaceEarlier({
      ...before,
      ocr_result: { ...before.ocr_result, status: 'processing', unfinished: false },
    });
    try {
      const doc = await rereadDocument(id);
      replaceEarlier(doc);
      setRereadDrafts((n) => n + (doc.ocr_result?.drafts_added ?? 0));
    } catch (err) {
      if (err instanceof APIClientError && err.statusCode === 410) {
        setGoneIds((prev) => [...prev, id]);
        replaceEarlier(before);
      } else if (err instanceof APIClientError && err.statusCode === 409) {
        // Another tab is reading it: the row stays "being read" and is checked on.
      } else {
        // A throttle, an outage or a stale tab: show what the server holds for the row.
        try {
          replaceEarlier(await pollDocument(id));
        } catch {
          replaceEarlier({
            ...before,
            ocr_result: {
              ...before.ocr_result,
              status: 'failed',
              failure_reason: 'processing_error',
              unfinished: false,
            },
          });
        }
      }
    }
  };

  const updateItem = useCallback((key: number, patch: Partial<QueueItem>) => {
    setQueue((prev) => prev.map((item) => (item.key === key ? { ...item, ...patch } : item)));
  }, []);

  const handleFiles = async (files: File[], documentType: UploadType) => {
    if (!session?.id) {
      setError('No active session. Please start from the beginning.');
      return;
    }
    setError('');

    // Every chosen file gets a row straight away, before anything is sent.
    const added: QueueItem[] = files.map((file) => ({
      key: nextKey.current++,
      filename: file.name,
      documentType,
      docId: null,
      status: 'waiting',
      failureReason: '',
      wrongFileType: false,
    }));
    setQueue((prev) => [...prev, ...added]);

    // One file at a time: each upload holds a server worker until the file is read.
    for (const [index, file] of files.entries()) {
      const { key } = added[index];
      updateItem(key, { status: 'uploading' });
      try {
        const res = await uploadDocument(session.id, file, documentType);
        updateItem(key, { status: 'checking', docId: res.id });
      } catch (err) {
        updateItem(key, {
          status: 'not_uploaded',
          wrongFileType: err instanceof APIClientError && err.statusCode === 400,
        });
      }
    }
  };

  const sending = queue.some((item) => item.status === 'waiting' || item.status === 'uploading');
  const settled = queue.every(
    (item) => item.status !== 'waiting' && item.status !== 'uploading' && item.status !== 'checking'
  );
  const anyRead = queue.some((item) => item.status === 'done');
  const summary = settled ? readSummary(queue) : '';

  const noReader = readers !== null && readers.hosted.length === 0 && !readers.local;
  const persist = readers?.persist ?? false;
  const disclosure = readers ? disclosureSentences(readers) : [];
  const queueIds = new Set(queue.map((item) => item.docId));
  const earlierRows = earlier.filter((doc) => !queueIds.has(doc.id));
  // Drafts a file added after the filer had passed Amounts Owed: judged by position, not number.
  const lateDrafts =
    fromIndex > debtsIndex &&
    (rereadDrafts > 0 || queue.some((item) => (item.draftsAdded ?? 0) > 0));
  const backSearch = fromIndex >= 0 ? `?step=${WIZARD_STEPS[fromIndex].key}` : '';

  return (
    <main className="document-page">
      <h1>Upload your documents</h1>
      <p>{UPLOAD_INTRO}</p>
      <p className="text-muted">
        {noReader ? UPLOAD_NO_READER : [...disclosure, UPLOAD_DISCLOSURE_OPT_OUT].join(' ')}
      </p>

      {error && (
        <p role="alert" className="text-error">
          {error}
        </p>
      )}

      {UPLOAD_AREAS.map((area) => (
        <section key={area.type} aria-labelledby={`upload-area-${area.type}`}>
          <h2 id={`upload-area-${area.type}`}>{area.label}</h2>
          <p>{area.help}</p>
          <FileDropZone
            label={area.label}
            onFiles={(files) => handleFiles(files, area.type)}
            disabled={sending || !session || noReader || readers === null}
          />
        </section>
      ))}

      {queue.length > 0 && <UploadQueue items={queue} persist={persist} onSettled={updateItem} />}

      <EarlierUploads
        documents={earlierRows}
        persist={persist}
        onReread={rereadEarlier}
        goneIds={goneIds}
      />

      {/* Present from the start: screen readers can skip a live region added with its text. */}
      <p role="status" className="text-success">
        {summary}
      </p>

      {/* Not a second role="status": the page keeps exactly one. */}
      <p aria-live="polite">{lateDrafts ? UPLOAD_NEW_DEBTS_WAITING : ''}</p>

      <div className="page-actions">
        <button
          onClick={() => navigate('/intake' + backSearch)}
          disabled={sending}
          className="button button--primary button--md"
        >
          {anyRead ? 'Continue' : 'Skip for now'}
        </button>
      </div>
    </main>
  );
}
