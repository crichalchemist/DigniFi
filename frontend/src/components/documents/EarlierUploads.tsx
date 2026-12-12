import type { UploadedDocument } from '../../types/api';
import { UPLOAD_EARLIER_TITLE, UPLOAD_ROW_GONE, UPLOAD_TRY_AGAIN } from '../../constants/copy';
import { documentMessage, focusRowMessage } from './rowMessage';

interface EarlierUploadsProps {
  documents: UploadedDocument[];
  /** Whether the server keeps an uploaded file, so "Try again" has a file to read. */
  persist: boolean;
  onReread: (id: number) => void;
  /** Files a Try again found gone; each says so instead of offering the button again. */
  goneIds?: number[];
}

/** Files from earlier visits, apart from this visit's queue. Filenames are shown as text. */
export function EarlierUploads({
  documents,
  persist,
  onReread,
  goneIds = [],
}: EarlierUploadsProps) {
  if (documents.length === 0) return null;
  return (
    <section aria-labelledby="earlier-uploads-title">
      <h2 id="earlier-uploads-title">{UPLOAD_EARLIER_TITLE}</h2>
      <ul aria-label={UPLOAD_EARLIER_TITLE} className="upload-queue">
        {documents.map((doc) => {
          const gone = goneIds.includes(doc.id);
          const message = gone
            ? { text: UPLOAD_ROW_GONE, tryAgain: false, notes: [] as string[] }
            : documentMessage(doc, persist);
          return (
            <li key={doc.id} className="upload-queue-item">
              <span>{doc.original_filename}</span>
              {/* Announced when a Try again settles; focus waits here while the row is read. */}
              <span aria-live="polite" tabIndex={-1}>
                {message.text}
              </span>
              {message.notes.map((note) => (
                <span key={note} className="upload-queue-note text-muted">
                  {note}
                </span>
              ))}
              {message.tryAgain && (
                <button
                  type="button"
                  className="button button--secondary button--sm"
                  onClick={(event) => {
                    // The button goes away as the row turns to being read: keep focus in the row.
                    focusRowMessage(event.currentTarget);
                    onReread(doc.id);
                  }}
                >
                  {UPLOAD_TRY_AGAIN}
                </button>
              )}
            </li>
          );
        })}
      </ul>
    </section>
  );
}
