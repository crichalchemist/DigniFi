/**
 * Means test step (wizard step 14): Form 122A-2's questions, in the form's own words, when the form
 * applies (3h2 spec §8; step 5-0b spec §5.2). The step's hook holds the answers and saves them; the
 * wizard draws Continue and the disclaimer. Three views of one step:
 *   - the form applies: the result and every question (`MeansQuestions`);
 *   - the form doesn't apply: the result, and a sentence saying there are no questions;
 *   - DigniFi can't yet say: the reason, in the status region.
 */

import { Button } from '../../common';
import { FORM_122A2_TITLE } from '../../../constants/formText';
import {
  LOADING_YOUR_INFORMATION,
  MEANS_PAGE_READ_FAILED,
  MEANS_PAGE_UPDATED,
  MEANS_RESULT_CHANGED,
  MEANS_STEP_NO_QUESTIONS,
} from '../../../constants/copy';
import type { useMeansTestStep } from '../../../hooks/useMeansTestStep';
import { MeansResult } from '../../../pages/meansTest/MeansResult';
import { MeansQuestions } from './means/MeansQuestions';
import { useResultFocus } from './means/useResultFocus';

interface MeansTestStepProps {
  step: ReturnType<typeof useMeansTestStep>;
  onGoToStep: (key: string) => void;
  /** The wizard was asked for line 43: bring its legend into view and focus it once */
  focusLine43: boolean;
  onLine43Focused: () => void;
}

export function MeansTestStep({
  step,
  onGoToStep,
  focusLine43,
  onLine43Focused,
}: MeansTestStepProps) {
  const { page, state } = step.view;
  const resultRef = useResultFocus(step.view.resultFocus);

  // A status, not an alert, and always mounted, so a screen reader reads a sentence that arrives.
  // A notice (the result changed, or the intake did) comes before the reason.
  const { notice } = step.view;
  const statusRegion = (reason: string | null) => {
    const text =
      notice === 'changed'
        ? MEANS_RESULT_CHANGED
        : notice === 'updated'
          ? MEANS_PAGE_UPDATED
          : reason;
    return (
      <div role="status">
        {text !== null && (
          <div className="info-box">
            <p className="info-message">{text}</p>
          </div>
        )}
      </div>
    );
  };

  return (
    // Not `filing-fee-page`: that class is a page's own 640px column and padding, and the wizard
    // already pads and centres its column. `means-test-page` keeps the 44px boxes.
    <div className="wizard-endpoint-step means-test-page">
      <h3>{FORM_122A2_TITLE}</h3>

      {step.read === 'pending' && <p>{LOADING_YOUR_INFORMATION}</p>}

      {step.read === 'failed' && (
        <div className="filing-fee-error">
          <p role="alert">{MEANS_PAGE_READ_FAILED}</p>
          <Button type="button" onClick={step.retry}>
            Try again
          </Button>
        </div>
      )}

      {step.read === 'done' && page && state && page.applies === true && (
        <MeansQuestions
          view={step.view}
          page={page}
          state={state}
          onGoToStep={onGoToStep}
          focusLine43={focusLine43}
          onLine43Focused={onLine43Focused}
          resultRef={resultRef}
        />
      )}

      {step.read === 'done' && page && page.applies === false && (
        <>
          <MeansResult
            page={page}
            place="dashboard"
            onGoToDebts={() => onGoToStep('debts')}
            ref={resultRef}
          />
          <p>{MEANS_STEP_NO_QUESTIONS}</p>
          {statusRegion(null)}
        </>
      )}

      {step.read === 'done' && page && page.applies === null && statusRegion(page.applies_gap)}
    </div>
  );
}
