import type { ReactNode, Ref } from 'react';
import { NOT_ANSWERED_YET } from '../../constants/copy';
import type { YesNo } from '../../types/api';
import { REQUIRED_MARK } from './steps/assets/AssetRowFields';

const YES_NO: YesNo[] = ['no', 'yes'];

interface YesNoThenDetailsProps {
  question: string;
  name: string;
  /** Nothing is checked while this is null */
  value: YesNo | null;
  onChange: (next: YesNo) => void;
  /** Help under the question; several strings are several paragraphs */
  note?: string | readonly string[];
  /** Drawn after the note and before the answer, for help that is more than paragraphs, such as
   *  a form's own words set apart as a quotation */
  beforeAnswer?: ReactNode;
  /** Goes on the fieldset, so a link can name it */
  id?: string;
  /** Goes on the question's own words in the legend, never its required mark, so a control under
   *  the answer can be named by the question alone */
  legendId?: string;
  /** With a ref, the legend takes focus (tabIndex -1) so the page can move it there */
  legendRef?: Ref<HTMLLegendElement>;
  /** Says "Not answered yet" under the radios, for a caller that has seen the filer skip it */
  unanswered?: boolean;
  /** False hides the required mark and `aria-required`: for a question shown only to be read or
   *  changed, and for the household questions, which Complete still names (owner J2). It doesn't
   *  change what Complete requires (default true) */
  required?: boolean;
  /** The details: drawn inside the fieldset, under the answer */
  children?: ReactNode;
}

/**
 * A Yes/No question, No then Yes, with its details under the answer: the filer answers the
 * yes/no before Continue, the details may wait and print blank. `required` only decides whether
 * the required mark and `aria-required` show; it doesn't change what Complete requires.
 */
export function YesNoThenDetails({
  question,
  name,
  value,
  onChange,
  note,
  beforeAnswer,
  id,
  legendId,
  legendRef,
  unanswered,
  required = true,
  children,
}: YesNoThenDetailsProps) {
  return (
    <fieldset
      id={id}
      className="form-field fee-waiver-question"
      aria-describedby={unanswered ? `${name}-unanswered` : undefined}
    >
      <legend
        className="form-label"
        ref={legendRef}
        tabIndex={legendRef === undefined ? undefined : -1}
      >
        {legendId === undefined ? question : <span id={legendId}>{question}</span>}
        {required && REQUIRED_MARK}
      </legend>
      {(typeof note === 'string' ? [note] : (note ?? [])).map((paragraph) => (
        <p key={paragraph} className="form-help-text">
          {paragraph}
        </p>
      ))}
      {beforeAnswer}
      <div className="ab-yes-no">
        {YES_NO.map((choice) => (
          <label key={choice} className="ab-choice ab-answer">
            <input
              type="radio"
              name={name}
              value={choice}
              aria-required={required || undefined}
              checked={value === choice}
              onChange={() => onChange(choice)}
            />
            {choice === 'yes' ? 'Yes' : 'No'}
          </label>
        ))}
      </div>
      {unanswered && (
        <p id={`${name}-unanswered`} className="form-help-text">
          {NOT_ANSWERED_YET}
        </p>
      )}
      {children}
    </fieldset>
  );
}
