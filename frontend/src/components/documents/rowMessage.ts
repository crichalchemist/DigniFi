import type { OCRResult, UploadedDocument } from '../../types/api';
import type { QueueItem } from './UploadQueue';
import {
  UPLOAD_COULD_NOT_READ,
  UPLOAD_COULD_NOT_READ_OTHER,
  UPLOAD_EARLIER_UNFINISHED,
  UPLOAD_NOTHING_FOUND,
  UPLOAD_ROW_INCOMPLETE,
  UPLOAD_ROW_NO_EMPLOYER,
  UPLOAD_ROW_NO_READER,
  UPLOAD_ROW_READ_LOCALLY,
  UPLOAD_ROW_READ_LOCALLY_PAYSTUB,
  UPLOAD_ROW_SERVICE_NOT_KEPT,
  UPLOAD_ROW_SERVICE_SAVED,
} from '../../constants/copy';

/** What one scanned file's row says: its status line, whether "Try again" shows, and its notes. */
export interface RowMessage {
  text: string;
  tryAgain: boolean;
  notes: string[];
}

/** The part of a read result a row's words depend on. */
export type RowOutcome = Pick<
  OCRResult,
  'failure_reason' | 'read_by' | 'incomplete' | 'unfinished'
>;

/** A failed read, by its reason first, then by who read it. */
export function failedMessage(
  documentType: string,
  outcome: RowOutcome,
  persist: boolean
): RowMessage {
  const { failure_reason: reason } = outcome;
  const couldNotRead = UPLOAD_COULD_NOT_READ[documentType] || UPLOAD_COULD_NOT_READ_OTHER;
  if (reason === 'service_unavailable') {
    if (outcome.unfinished) {
      return { text: UPLOAD_EARLIER_UNFINISHED, tryAgain: persist, notes: [] };
    }
    return {
      text: persist ? UPLOAD_ROW_SERVICE_SAVED : UPLOAD_ROW_SERVICE_NOT_KEPT,
      tryAgain: persist,
      notes: [],
    };
  }
  if (reason === 'no_reader') {
    return { text: UPLOAD_ROW_NO_READER, tryAgain: false, notes: [] };
  }
  if (reason === 'nothing_found') {
    if (outcome.read_by === 'local' && documentType === 'pay_stub') {
      return { text: UPLOAD_ROW_NO_EMPLOYER, tryAgain: false, notes: [] };
    }
    return {
      text: UPLOAD_NOTHING_FOUND[documentType] || couldNotRead,
      tryAgain: false,
      notes: [],
    };
  }
  return { text: couldNotRead, tryAgain: false, notes: [] };
}

/** The status line stays exactly "✓ Done"; a local read adds notes beside it, never inside it. */
export function doneMessage(documentType: string, outcome: RowOutcome): RowMessage {
  const notes: string[] = [];
  if (outcome.read_by === 'local') {
    notes.push(
      documentType === 'pay_stub' ? UPLOAD_ROW_READ_LOCALLY_PAYSTUB : UPLOAD_ROW_READ_LOCALLY
    );
    if (documentType === 'credit_report' && outcome.incomplete) {
      notes.push(UPLOAD_ROW_INCOMPLETE);
    }
  }
  return { text: '✓ Done', tryAgain: false, notes };
}

/** The row for a document the server listed: still being read, read, or failed. */
export function documentMessage(doc: UploadedDocument, persist: boolean): RowMessage {
  const ocr = doc.ocr_result;
  if (ocr?.status === 'completed' || ocr?.status === 'validated') {
    return doneMessage(doc.document_type, ocr);
  }
  if (ocr?.status === 'failed') return failedMessage(doc.document_type, ocr, persist);
  return { text: 'Reading your file…', tryAgain: false, notes: [] };
}

/** What a read result does to a row: read, failed, or still being read. */
export function patchFromOcr(ocr: OCRResult | null): Partial<QueueItem> {
  const details = {
    readBy: ocr?.read_by ?? null,
    incomplete: ocr?.incomplete ?? false,
    unfinished: ocr?.unfinished ?? false,
    draftsAdded: ocr?.drafts_added ?? 0,
  };
  if (ocr?.status === 'completed' || ocr?.status === 'validated') {
    return { status: 'done', ...details };
  }
  if (ocr?.status === 'failed') {
    return { status: 'failed', failureReason: ocr.failure_reason ?? '', ...details };
  }
  return { status: 'checking' };
}

/** Moves focus to the message of the row holding `button` (its span with tabIndex -1), so a
 * Try again that unmounts its own button leaves focus in the row, not on the page. */
export function focusRowMessage(button: HTMLElement) {
  button.closest('li')?.querySelector<HTMLElement>('[tabindex="-1"]')?.focus();
}
