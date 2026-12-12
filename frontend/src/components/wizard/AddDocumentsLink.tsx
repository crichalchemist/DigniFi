/**
 * The link to the upload page that the wizard's footer and two hints share (5-0a, A1-A3). It is a
 * real link to /documents, so it reads as one; a plain click runs the wizard's handler, which saves
 * the step and then goes to `/documents?from=<step key>`.
 */
import type { MouseEvent } from 'react';
import { UPLOAD_ADD_DOCUMENTS } from '../../constants/copy';

interface AddDocumentsLinkProps {
  onAddDocuments: () => void | Promise<void>;
  /** The step's key: the href keeps the way back even for "Open in new tab" */
  from: string;
  className?: string;
}

export function AddDocumentsLink({ onAddDocuments, from, className }: AddDocumentsLinkProps) {
  // Every click, a modified one included, saves first and goes in-app: a bare new tab would
  // leave this wizard holding a debts list that a later save would write over the upload
  const handleClick = (event: MouseEvent<HTMLAnchorElement>) => {
    event.preventDefault();
    void onAddDocuments();
  };
  // A middle click does nothing
  const handleAuxClick = (event: MouseEvent<HTMLAnchorElement>) => event.preventDefault();
  return (
    <a
      href={`/documents?from=${from}`}
      className={className}
      onClick={handleClick}
      onAuxClick={handleAuxClick}
    >
      {UPLOAD_ADD_DOCUMENTS}
    </a>
  );
}

/** A hint sentence from copy.ts whose `{link}` is filled with the link element */
export function SentenceWithLink({
  sentence,
  onAddDocuments,
  from,
}: {
  sentence: string;
  onAddDocuments: () => void | Promise<void>;
  from: string;
}) {
  const [before, after] = sentence.split('{link}');
  return (
    <>
      {before}
      <AddDocumentsLink onAddDocuments={onAddDocuments} from={from} />
      {after}
    </>
  );
}
