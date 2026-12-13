import { useEffect } from 'react';
import { pollDocument, rereadDocument, APIClientError } from '../../api/client';
import type { OCRFailureReason, OCRResult } from '../../types/api';
import { UPLOAD_ROW_GONE, UPLOAD_TRY_AGAIN } from '../../constants/copy';
import {
  doneMessage,
  failedMessage,
  focusRowMessage,
  patchFromOcr,
  type RowMessage,
} from './rowMessage';

export type UploadStatus =
  | 'waiting'
  | 'uploading'
  | 'checking'
  | 'done'
  | 'failed'
  | 'not_uploaded'
  | 'unchecked'
  | 'gone';

export interface QueueItem {
  /** Client-side key: a row exists before the server gives the file an id. */
  key: number;
  filename: string;
  documentType: string;
  docId: number | null;
  status: UploadStatus;
  failureReason: OCRFailureReason | '';
  /** The upload was refused with a 400, which is how the server rejects a file type. */
  wrongFileType: boolean;
  readBy?: OCRResult['read_by'];
  incomplete?: boolean;
  unfinished?: boolean;
  /** Draft debts this file added, which the page says are waiting when it was read late. */
  draftsAdded?: number;
}

interface UploadQueueProps {
  items: QueueItem[];
  /** Whether the server keeps an uploaded file, so a failed read can be tried again. */
  persist: boolean;
  onSettled: (key: number, patch: Partial<QueueItem>) => void;
}

const CHECK_INTERVAL_MS = 3000;
// The upload POST returns only after the file has been read, so the first check
// is normally the final answer. This ceiling only stops a row from waiting forever.
const GIVE_UP_AFTER_MS = 120000;

function messageOf(item: QueueItem, persist: boolean): RowMessage {
  const outcome = {
    failure_reason: item.failureReason,
    read_by: item.readBy ?? null,
    incomplete: item.incomplete ?? false,
    unfinished: item.unfinished ?? false,
  };
  const none = (text: string): RowMessage => ({ text, tryAgain: false, notes: [] });
  switch (item.status) {
    case 'waiting':
      return none('Waiting…');
    case 'uploading':
    case 'checking':
      return none('Reading your file…');
    case 'done':
      return doneMessage(item.documentType, outcome);
    case 'failed':
      return failedMessage(item.documentType, outcome, persist);
    case 'gone':
      return none(UPLOAD_ROW_GONE);
    case 'not_uploaded':
      return none(
        item.wrongFileType
          ? "This file didn't upload. You can try again. Please use a PDF, JPEG, or PNG file."
          : "This file didn't upload. You can try again."
      );
    case 'unchecked':
      return none(
        "We couldn't check on this file. If we read it, what we found will still be used."
      );
  }
}

function QueueRow({
  item,
  persist,
  onSettled,
}: {
  item: QueueItem;
  persist: boolean;
  onSettled: UploadQueueProps['onSettled'];
}) {
  const { key, docId, status } = item;

  // Each row checks on its own file, so adding files never restarts another row.
  useEffect(() => {
    if (status !== 'checking' || docId === null) return;

    let cancelled = false;
    let timer: ReturnType<typeof setTimeout> | undefined;
    let busyReplies = 0;
    const startedAt = Date.now();

    const check = async () => {
      let wait = CHECK_INTERVAL_MS;
      try {
        const ocr = (await pollDocument(docId)).ocr_result;
        if (cancelled) return;
        if (
          ocr?.status === 'completed' ||
          ocr?.status === 'validated' ||
          ocr?.status === 'failed'
        ) {
          onSettled(key, patchFromOcr(ocr));
          return;
        }
        busyReplies = 0;
      } catch (err) {
        if (cancelled) return;
        const busy =
          !(err instanceof APIClientError) || err.statusCode === 429 || err.statusCode >= 500;
        if (!busy) {
          onSettled(key, { status: 'unchecked' });
          return;
        }
        // Back off on 429, 5xx and network errors: 6 s, 12 s, 24 s, ...
        busyReplies += 1;
        wait = CHECK_INTERVAL_MS * 2 ** busyReplies;
      }
      const elapsed = Date.now() - startedAt;
      if (elapsed >= GIVE_UP_AFTER_MS) {
        onSettled(key, { status: 'unchecked' });
        return;
      }
      timer = setTimeout(check, Math.min(wait, GIVE_UP_AFTER_MS - elapsed));
    };

    check();
    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, [key, docId, status, onSettled]);

  // One press is one send. A 410 means the file is gone, a 409 that another tab is reading it
  // (this row goes on checking), and anything else (a throttle, an outage, a stale tab) shows what
  // the server now holds for the row; only if that read fails too does the row say it could not read.
  const tryAgain = async () => {
    if (docId === null) return;
    onSettled(key, { status: 'uploading' });
    try {
      const doc = await rereadDocument(docId);
      onSettled(key, patchFromOcr(doc.ocr_result));
    } catch (err) {
      if (err instanceof APIClientError && err.statusCode === 410) {
        onSettled(key, { status: 'gone' });
      } else if (err instanceof APIClientError && err.statusCode === 409) {
        onSettled(key, { status: 'checking' });
      } else {
        try {
          onSettled(key, patchFromOcr((await pollDocument(docId)).ocr_result));
        } catch {
          onSettled(key, { status: 'failed', failureReason: 'processing_error' });
        }
      }
    }
  };

  const message = messageOf(item, persist);
  return (
    <li className="upload-queue-item">
      <span>{item.filename}</span>
      <span aria-live="polite" tabIndex={-1}>
        {message.text}
      </span>
      {message.notes.map((note) => (
        <span key={note} className="upload-queue-note text-muted">
          {note}
        </span>
      ))}
      {message.tryAgain && docId !== null && (
        <button
          type="button"
          className="button button--secondary button--sm"
          onClick={(event) => {
            // The button goes away as the row turns to uploading: keep focus in the row.
            focusRowMessage(event.currentTarget);
            tryAgain();
          }}
        >
          {UPLOAD_TRY_AGAIN}
        </button>
      )}
    </li>
  );
}

export function UploadQueue({ items, persist, onSettled }: UploadQueueProps) {
  return (
    <ul aria-label="Upload queue" className="upload-queue">
      {items.map((item) => (
        <QueueRow key={item.key} item={item} persist={persist} onSettled={onSettled} />
      ))}
    </ul>
  );
}
