/**
 * Form 107 line 6 (R-5, P2, P4): the form asks one question for consumer debts and another for
 * business debts or neither, so the step asks the one Form 101 line 16's answer on Amounts Owed
 * leads to. Until that answer is given, a sentence and a way to that step stand in place of the
 * question, and nothing here holds Continue. No sum, count or comparison shows beside the rows
 * (R-28), and no tick is set from a debt's type.
 */
import type { ReactNode } from 'react';
import { Button } from '../../../common';
import { YesNoThenDetails } from '../../YesNoThenDetails';
import {
  AFFAIRS_LINE_6_DEBT_NATURE_FIRST,
  AFFAIRS_LINE_6_FOLLOWS,
  GO_TO_AMOUNTS_OWED,
} from '../../../../constants/copy';
import {
  FORM_107_LINE_6_CONSUMER,
  FORM_107_LINE_6_CONSUMER_YES,
  FORM_107_LINE_6_FOOTNOTE,
  FORM_107_LINE_6_OTHER,
  FORM_107_LINE_6_OTHER_YES,
} from '../../../../constants/formText';
import { WIZARD_STEPS } from '../../../../constants/wizardSteps';
import type { AffairsYesNo } from '../../../../types/api';

const DEBTS_STEP_NUMBER = WIZARD_STEPS.find((step) => step.key === 'debts')!.number;

export function LineSixQuestion({
  branch,
  answer,
  onAnswer,
  onGoToStep,
  unanswered,
  rowsOpen,
  legendId,
  children,
}: {
  /** The question Form 101 line 16's answer leads to, or null before one is given */
  branch: 'consumer' | 'other' | null;
  /** The answer given for the question shown, or null (a stale branch reads as unanswered) */
  answer: AffairsYesNo | null;
  onAnswer: (next: AffairsYesNo) => void;
  onGoToStep: (stepNumber: number) => void;
  unanswered: boolean;
  /** The rows show, so the form's sentence above them shows too */
  rowsOpen: boolean;
  /** The question's id, which names the rows' hidden line (T5-NAMES) */
  legendId: string;
  /** The rows, or the line that keeps them */
  children: ReactNode;
}) {
  if (branch === null) {
    return (
      <div className="form-field">
        <p className="form-help-text">{AFFAIRS_LINE_6_DEBT_NATURE_FIRST}</p>
        <Button
          variant="outline"
          size="sm"
          type="button"
          onClick={() => onGoToStep(DEBTS_STEP_NUMBER)}
        >
          {GO_TO_AMOUNTS_OWED}
        </Button>
      </div>
    );
  }
  const consumer = branch === 'consumer';
  return (
    <>
      <p className="form-help-text">{AFFAIRS_LINE_6_FOLLOWS}</p>
      <YesNoThenDetails
        question={consumer ? FORM_107_LINE_6_CONSUMER : FORM_107_LINE_6_OTHER}
        name="l6_answer"
        legendId={legendId}
        value={answer}
        onChange={onAnswer}
        // The asterisk is in the question, so its footnote shows with it, as on the paper form
        note={consumer ? undefined : FORM_107_LINE_6_FOOTNOTE}
        unanswered={unanswered}
      >
        {rowsOpen && (
          <p className="form-help-text">
            {consumer ? FORM_107_LINE_6_CONSUMER_YES : FORM_107_LINE_6_OTHER_YES}
          </p>
        )}
        {children}
      </YesNoThenDetails>
    </>
  );
}
