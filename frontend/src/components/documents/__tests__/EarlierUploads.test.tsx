import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { vi } from 'vitest';
import type { UploadedDocument } from '../../../types/api';
import {
  UPLOAD_COULD_NOT_READ_OTHER,
  UPLOAD_EARLIER_UNFINISHED,
  UPLOAD_ROW_GONE,
  UPLOAD_ROW_SERVICE_NOT_KEPT,
  UPLOAD_TRY_AGAIN,
} from '../../../constants/copy';
import { EarlierUploads } from '../EarlierUploads';

function failedDoc(id: number, unfinished = false): UploadedDocument {
  return {
    id,
    document_type: 'creditor_bill',
    original_filename: `<b>bill-${id}</b>.pdf`,
    uploaded_at: '2026-01-20T10:00:00Z',
    ocr_result: {
      status: 'failed',
      failure_reason: 'service_unavailable',
      confidence_scores: {},
      overall_confidence: 0,
      user_validated: false,
      read_by: null,
      incomplete: false,
      drafts_added: 0,
      unfinished,
    },
  };
}

describe('EarlierUploads', () => {
  it('renders nothing for no earlier uploads', () => {
    const { container } = render(
      <EarlierUploads documents={[]} persist={true} onReread={() => {}} />
    );
    expect(container).toBeEmptyDOMElement();
  });

  it('shows a filename as text and asks to read a kept file again', async () => {
    const onReread = vi.fn();
    render(<EarlierUploads documents={[failedDoc(5)]} persist={true} onReread={onReread} />);
    const list = screen.getByRole('list', { name: 'Earlier uploads' });
    expect(within(list).getByText('<b>bill-5</b>.pdf')).toBeInTheDocument();
    await userEvent.click(within(list).getByRole('button', { name: UPLOAD_TRY_AGAIN }));
    expect(onReread).toHaveBeenCalledWith(5);
  });

  it('offers no Try again where files are not kept, and none for a file that is gone', () => {
    render(
      <EarlierUploads
        documents={[failedDoc(5), failedDoc(6, true)]}
        persist={false}
        onReread={() => {}}
        goneIds={[6]}
      />
    );
    expect(screen.getByText(UPLOAD_ROW_SERVICE_NOT_KEPT)).toBeInTheDocument();
    expect(screen.getByText(UPLOAD_ROW_GONE)).toBeInTheDocument();
    expect(screen.queryByText(UPLOAD_EARLIER_UNFINISHED)).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: UPLOAD_TRY_AGAIN })).not.toBeInTheDocument();
  });

  it("announces a row's result and keeps focus in the row when Try again is pressed", async () => {
    // The button goes away as the row turns to "being read"; focus must not fall to the page.
    render(<EarlierUploads documents={[failedDoc(5, true)]} persist={true} onReread={() => {}} />);
    const message = screen.getByText(UPLOAD_EARLIER_UNFINISHED);
    expect(message).toHaveAttribute('aria-live', 'polite');
    await userEvent.click(screen.getByRole('button', { name: UPLOAD_TRY_AGAIN }));
    expect(message).toHaveFocus();
  });

  it('names no step for a file of a type the upload page never sends that could not be read', () => {
    // Only an API client stores such a type, and no wizard step is the place to type it in.
    const doc = failedDoc(7);
    doc.document_type = 'bank_statement';
    doc.ocr_result = { ...doc.ocr_result!, failure_reason: 'processing_error' };
    render(<EarlierUploads documents={[doc]} persist={true} onReread={() => {}} />);
    expect(screen.getByText(UPLOAD_COULD_NOT_READ_OTHER)).toBeInTheDocument();
  });
});
