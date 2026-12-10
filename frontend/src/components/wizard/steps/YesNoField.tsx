import type { YesNo } from '../../../types/api';

interface YesNoFieldProps {
  legend: string;
  name: string;
  answer: YesNo | null | undefined;
  onAnswer: (answer: YesNo) => void;
  required?: boolean;
}

/** A yes/no question for answers stored as "yes" or "no", Yes first, nothing checked until the filer answers. */
export function YesNoField({ legend, name, answer, onAnswer, required }: YesNoFieldProps) {
  return (
    <fieldset className="form-field fee-waiver-question">
      <legend className="form-label">
        {legend}
        {required && (
          <>
            {' '}
            <span className="required-indicator" aria-label="required">
              *
            </span>
          </>
        )}
      </legend>
      <label className="fee-waiver-checkbox">
        <input
          type="radio"
          name={name}
          value="yes"
          aria-required={required || undefined}
          checked={answer === 'yes'}
          onChange={() => onAnswer('yes')}
        />{' '}
        Yes
      </label>
      <label className="fee-waiver-checkbox">
        <input
          type="radio"
          name={name}
          value="no"
          aria-required={required || undefined}
          checked={answer === 'no'}
          onChange={() => onAnswer('no')}
        />{' '}
        No
      </label>
    </fieldset>
  );
}
