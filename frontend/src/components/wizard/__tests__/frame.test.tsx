import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { axe } from 'vitest-axe';
import { SectionIntro } from '../SectionIntro';
import { FramingLine } from '../FramingLine';
import { PublicRecordNotice } from '../PublicRecordNotice';
import { WhatDoesThisMean } from '../WhatDoesThisMean';
import {
  CLERK_PHONE_EASTERN,
  CLERK_PHONE_WESTERN,
  PUBLIC_RECORD_NOTICE,
  PUBLIC_RECORD_NOTICE_WITH_CLERK,
  SECTION_INTRO_PAUSE,
  WHAT_DOES_THIS_MEAN,
} from '../../../constants/copy';

describe('the frame components', () => {
  it('SectionIntro prints what the step asks, why, how long and that the filer can pause', () => {
    render(
      <SectionIntro asks="This step asks about your business." why="The court asks." minutes={5} />
    );
    expect(screen.getByText('This step asks about your business.')).toBeInTheDocument();
    expect(screen.getByText('The court asks.')).toBeInTheDocument();
    expect(screen.getByText('This step takes about 5 minutes.')).toBeInTheDocument();
    expect(screen.getByText(SECTION_INTRO_PAUSE)).toBeInTheDocument();
    expect(document.body.textContent).not.toContain('{n}');
  });

  it('FramingLine renders its child as help text', () => {
    render(<FramingLine>The court asks every filer this.</FramingLine>);
    const line = screen.getByText('The court asks every filer this.');
    expect(line).toHaveClass('form-help-text');
  });

  it('PublicRecordNotice renders the notice as a note', () => {
    render(<PublicRecordNotice division={null} />);
    expect(screen.getByRole('note')).toHaveTextContent(PUBLIC_RECORD_NOTICE);
  });

  it('PublicRecordNotice names the clerk by division and no number before a county is chosen', () => {
    // A Boone County filer files in Rockford, so the Chicago clerk's number would send them to
    // the wrong office (Review Focus 8)
    const { rerender } = render(<PublicRecordNotice division="Western" />);
    expect(screen.getByRole('note')).toHaveTextContent(
      `${PUBLIC_RECORD_NOTICE_WITH_CLERK} ${CLERK_PHONE_WESTERN}.`
    );
    expect(screen.getByRole('note')).not.toHaveTextContent(CLERK_PHONE_EASTERN);

    rerender(<PublicRecordNotice division="Eastern" />);
    expect(screen.getByRole('note')).toHaveTextContent(
      `${PUBLIC_RECORD_NOTICE_WITH_CLERK} ${CLERK_PHONE_EASTERN}.`
    );

    rerender(<PublicRecordNotice division={null} />);
    const note = screen.getByRole('note');
    expect(note.textContent).toBe(PUBLIC_RECORD_NOTICE);
    expect(note.textContent).toMatch(/options exist\.$/);
    expect(note.textContent).not.toMatch(/\(\d{3}\)/);
  });

  it('WhatDoesThisMean is collapsed until the filer opens it, then shows the words and citation', async () => {
    render(
      <WhatDoesThisMean citation="11 U.S.C. section 101">
        The words of the statute.
      </WhatDoesThisMean>
    );
    const details = screen.getByText(WHAT_DOES_THIS_MEAN).closest('details');
    expect(details).not.toHaveAttribute('open');
    await userEvent.click(screen.getByText(WHAT_DOES_THIS_MEAN));
    expect(details).toHaveAttribute('open');
    expect(screen.getByText('The words of the statute.')).toBeVisible();
    expect(screen.getByText('11 U.S.C. section 101')).toBeVisible();
  });

  it('a definition with a label is named by it', async () => {
    // Two definitions on one step must be told apart (4d-R21), and the name a screen reader reads
    // is the words on screen, with no differing aria-label (WCAG 2.5.3, Ruling M)
    render(
      <WhatDoesThisMean label="What does “a term” mean?" citation="11 U.S.C. section 101">
        The words of the statute.
      </WhatDoesThisMean>
    );
    const summary = screen.getByText('What does “a term” mean?');
    expect(summary.tagName).toBe('SUMMARY');
    expect(summary).not.toHaveAttribute('aria-label');
    expect(screen.queryByText(WHAT_DOES_THIS_MEAN)).not.toBeInTheDocument();
    await userEvent.click(summary);
    expect(screen.getByText('The words of the statute.')).toBeVisible();
  });

  it('a definition with no citation draws no citation line, and one with a citation does (PL-5)', () => {
    // Words whose label already says where they come from have no source to cite
    const { container, rerender } = render(
      <WhatDoesThisMean label="Form 101 says:" describedBy="the-choice">
        The form's words.
      </WhatDoesThisMean>
    );
    expect(container.querySelector('p.form-help-text')).toBeNull();
    expect(container.querySelector('summary')).toHaveAttribute('aria-describedby', 'the-choice');
    rerender(
      <WhatDoesThisMean label="Form 101 says:" citation="Form 101 line 15">
        The form's words.
      </WhatDoesThisMean>
    );
    expect(screen.getByText('Form 101 line 15')).toBeInTheDocument();
    expect(container.querySelector('summary')).not.toHaveAttribute('aria-describedby');
  });

  it('has no accessibility violations with the four together', async () => {
    const { container } = render(
      <main>
        <SectionIntro
          asks="This step asks about your business."
          why="The court asks."
          minutes={5}
        />
        <FramingLine>The court asks every filer this.</FramingLine>
        <PublicRecordNotice division={null} />
        <WhatDoesThisMean citation="11 U.S.C. section 101">
          The words of the statute.
        </WhatDoesThisMean>
      </main>
    );
    const results = await axe(container, { rules: { 'color-contrast': { enabled: false } } });
    expect(results).toHaveNoViolations();
  });
});
