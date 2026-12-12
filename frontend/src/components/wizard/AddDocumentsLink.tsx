/**
 * The link to the upload page that the wizard's footer and two hints share (5-0a, A1-A3). It is a
 * real link to /documents, so it reads as one; a plain click runs the wizard's handler, which saves
 * the step and then goes to `/documents?from=<step key>`.
 */
import type { MouseEvent } from 'react';
import { UPLOAD_ADD_DOCUMENTS } from '../../constants/copy';

interface AddDocumentsLinkProps {
  onAddDocuments: () => void | Promise<void>;
  className?: string;
}

export function AddDocumentsLink({ onAddDocuments, className }: AddDocumentsLinkProps) {
  const handleClick = (event: MouseEvent<HTMLAnchorElement>) => {
    // A modified click (new tab) keeps the link's own behaviour
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.button !== 0) return;
    event.preventDefault();
    void onAddDocuments();
  };
  return (
    <a href="/documents" className={className} onClick={handleClick}>
      {UPLOAD_ADD_DOCUMENTS}
    </a>
  );
}

/** A hint sentence from copy.ts whose `{link}` is filled with the link element */
export function SentenceWithLink({
  sentence,
  onAddDocuments,
}: {
  sentence: string;
  onAddDocuments: () => void | Promise<void>;
}) {
  const [before, after] = sentence.split('{link}');
  return (
    <>
      {before}
      <AddDocumentsLink onAddDocuments={onAddDocuments} />
      {after}
    </>
  );
}
