/**
 * Step 14, Review: the questions Form 101 still asks (4i-i, T5a2). Line 15 (credit counseling,
 * with the app's own "not yet"), page 8's two awareness questions and the paid preparer with the
 * name. Nothing starts answered or is worded to steer. Line 15 is a detail, so it carries no
 * required mark; the four gates carry it, as step 1's gates do. What was typed under another
 * answer stays stored behind one hidden line with Show and Delete (4d-R15, 4e-R16). There is no
 * control for the exigent choice's explanation (I6): the form's own sentence about the separate
 * sheet shows as information and DigniFi asks for nothing more.
 */
import { useState } from 'react';
import type { ReactNode } from 'react';
import { FormField } from '../../../common';
import { YesNoThenDetails } from '../../YesNoThenDetails';
import { WhatDoesThisMean } from '../../WhatDoesThisMean';
import { REQUIRED_MARK } from '../assets/AssetRowFields';
import { UPL_FORM_GENERATION_CONFIRMATION } from '../../../../constants/upl';
import {
  FORM_101_SAYS,
  HIDDEN_ANSWERS,
  REVIEW_COUNSELING_180,
  REVIEW_COUNSELING_HEADING,
  REVIEW_COUNSELING_LIST,
  REVIEW_COUNSELING_LIST_LINK,
  REVIEW_COUNSELING_NOT_YET,
  REVIEW_COUNSELING_NOT_YET_NOTE,
  REVIEW_EXIGENT_SHEET,
  REVIEW_FRAUD_FRAMING,
  REVIEW_NOT_REQUIRED_FRAMING,
  REVIEW_PREPARER_PRINTS,
  UST_COUNSELING_AGENCIES_URL,
} from '../../../../constants/copy';
import {
  FORM_101_LINE_15,
  FORM_101_LINE_15_ACTIVE_DUTY,
  FORM_101_LINE_15_CERTIFICATE,
  FORM_101_LINE_15_CERTIFICATE_NOTE,
  FORM_101_LINE_15_DISABILITY,
  FORM_101_LINE_15_EXIGENT,
  FORM_101_LINE_15_EXIGENT_NOTE,
  FORM_101_LINE_15_EXIGENT_SHEET,
  FORM_101_LINE_15_INCAPACITY,
  FORM_101_LINE_15_LEAD,
  FORM_101_LINE_15_MOTION,
  FORM_101_LINE_15_NO_CERTIFICATE,
  FORM_101_LINE_15_NO_CERTIFICATE_NOTE,
  FORM_101_LINE_15_NOT_REQUIRED,
  FORM_101_PAGE_8_AWARE_CONSEQUENCES,
  FORM_101_PAGE_8_AWARE_FRAUD,
  FORM_101_PAGE_8_FORM_119,
  FORM_101_PAGE_8_HEADING,
  FORM_101_PAGE_8_PAID_PREPARER,
  FORM_101_PAGE_8_PREPARER_NAME,
} from '../../../../constants/formText';
import { PETITION_TEXT_LIMITS } from '../../../../constants/petitionLimits';
import type { PetitionAnswers, YesNo } from '../../../../types/api';
import { HiddenLine } from './PetitionQuestions';

type Counseling = NonNullable<PetitionAnswers['credit_counseling']>;
type Reason = NonNullable<PetitionAnswers['not_required_reason']>;

const REASONS: [Reason, string][] = [
  ['incapacity', FORM_101_LINE_15_INCAPACITY],
  ['disability', FORM_101_LINE_15_DISABILITY],
  ['active_duty', FORM_101_LINE_15_ACTIVE_DUTY],
];

const choiceId = (choice: Counseling) => `review-counseling-${choice}`;
// The paid preparer question's words, which also name the kept name's Show and Delete
const PAID_PREPARER_LEGEND = 'review-paid-preparer';

const blank = (value: string | null | undefined) =>
  value === null || value === undefined || value.trim() === '';

const yesNoOf = (value: unknown): YesNo | null =>
  value === 'yes' || value === 'no' ? value : null;

interface ReviewQuestionsProps {
  answers: PetitionAnswers;
  onChange: (next: PetitionAnswers) => void;
}

export function ReviewQuestions({ answers, onChange }: ReviewQuestionsProps) {
  // Show fixes a hidden block's visibility for the visit, so clearing its last box never unmounts
  // it mid-typing (the 4d-R15 pattern)
  const [reasonShown, setReasonShown] = useState(false);
  const [nameShown, setNameShown] = useState(false);
  const set = (changes: Partial<PetitionAnswers>) => onChange({ ...answers, ...changes });

  const counseling = answers.credit_counseling ?? null;
  const preparer = yesNoOf(answers.paid_preparer);

  const choice = (value: Counseling, words: string, panel?: ReactNode, below?: ReactNode) => (
    <div key={value}>
      <label className="ab-choice">
        <input
          type="radio"
          name="credit_counseling"
          value={value}
          checked={counseling === value}
          onChange={() => set({ credit_counseling: value })}
        />
        <span id={choiceId(value)}>{words}</span>
      </label>
      {below}
      {panel}
    </div>
  );

  const panel = (value: Counseling, body: ReactNode) => (
    <WhatDoesThisMean label={FORM_101_SAYS} describedBy={choiceId(value)}>
      {body}
    </WhatDoesThisMean>
  );

  const reasonsBlock =
    counseling === 'not_required' || reasonShown ? (
      <>
        <p className="form-help-text">{REVIEW_NOT_REQUIRED_FRAMING}</p>
        {REASONS.map(([value, words]) => (
          <label key={value} className="ab-choice">
            <input
              type="radio"
              name="not_required_reason"
              value={value}
              checked={answers.not_required_reason === value}
              onChange={() => set({ not_required_reason: value })}
            />
            {words}
          </label>
        ))}
      </>
    ) : (
      !blank(answers.not_required_reason) && (
        <HiddenLine
          sentence={HIDDEN_ANSWERS}
          onShow={() => setReasonShown(true)}
          onDelete={() => set({ not_required_reason: null })}
          labelledby={choiceId('not_required')}
        />
      )
    );

  const nameBlock =
    preparer === 'yes' || nameShown ? (
      <>
        <FormField
          label={FORM_101_PAGE_8_PREPARER_NAME}
          name="preparer_name"
          type="text"
          maxLength={PETITION_TEXT_LIMITS.preparer_name}
          value={answers.preparer_name ?? ''}
          onChange={(e) => set({ preparer_name: e.target.value })}
        />
        {/* Under Yes only, even while Show keeps the box open under No (PL-16) */}
        {preparer === 'yes' && <p className="form-help-text">{FORM_101_PAGE_8_FORM_119}</p>}
      </>
    ) : (
      !blank(answers.preparer_name) && (
        <HiddenLine
          sentence={HIDDEN_ANSWERS}
          onShow={() => setNameShown(true)}
          onDelete={() => set({ preparer_name: null })}
          labelledby={PAID_PREPARER_LEGEND}
        />
      )
    );

  return (
    <div className="petition-questions">
      <section>
        <h4 className="review-section-title">{REVIEW_COUNSELING_HEADING}</h4>
        <p className="form-help-text">{REVIEW_COUNSELING_180}</p>
        <p className="form-help-text">{REVIEW_COUNSELING_LIST}</p>
        <p className="form-help-text">
          <a href={UST_COUNSELING_AGENCIES_URL} target="_blank" rel="noopener noreferrer">
            {REVIEW_COUNSELING_LIST_LINK}
          </a>
        </p>
        <p className="form-help-text">{FORM_101_SAYS}</p>
        <blockquote>
          {FORM_101_LINE_15_LEAD.map((paragraph) => (
            <p key={paragraph}>{paragraph}</p>
          ))}
        </blockquote>
        <fieldset className="form-field fee-waiver-question">
          <legend className="form-label">{FORM_101_LINE_15}</legend>
          {choice(
            'certificate',
            FORM_101_LINE_15_CERTIFICATE,
            panel('certificate', FORM_101_LINE_15_CERTIFICATE_NOTE)
          )}
          {choice(
            'no_certificate',
            FORM_101_LINE_15_NO_CERTIFICATE,
            panel('no_certificate', FORM_101_LINE_15_NO_CERTIFICATE_NOTE)
          )}
          {choice(
            'exigent',
            FORM_101_LINE_15_EXIGENT,
            panel(
              'exigent',
              FORM_101_LINE_15_EXIGENT_NOTE.map((paragraph) => <p key={paragraph}>{paragraph}</p>)
            ),
            <>
              <p className="form-help-text">{FORM_101_LINE_15_EXIGENT_SHEET}</p>
              <p className="form-help-text">{REVIEW_EXIGENT_SHEET}</p>
            </>
          )}
          <div>
            <label className="ab-choice">
              <input
                type="radio"
                name="credit_counseling"
                value="not_required"
                checked={counseling === 'not_required'}
                onChange={() => set({ credit_counseling: 'not_required' })}
              />
              <span id={choiceId('not_required')}>{FORM_101_LINE_15_NOT_REQUIRED}</span>
            </label>
            {reasonsBlock}
            {panel('not_required', FORM_101_LINE_15_MOTION)}
          </div>
          <hr />
          <label className="ab-choice">
            <input
              type="radio"
              name="credit_counseling"
              value="not_yet"
              checked={counseling === 'not_yet'}
              onChange={() => set({ credit_counseling: 'not_yet' })}
            />
            {REVIEW_COUNSELING_NOT_YET}
          </label>
          <p className="form-help-text">{REVIEW_COUNSELING_NOT_YET_NOTE}</p>
        </fieldset>
      </section>

      <section>
        <h4 className="review-section-title">{FORM_101_PAGE_8_HEADING}</h4>
        <YesNoThenDetails
          question={FORM_101_PAGE_8_AWARE_CONSEQUENCES}
          name="aware_consequences"
          value={yesNoOf(answers.aware_consequences)}
          onChange={(next) => set({ aware_consequences: next })}
        />
        <YesNoThenDetails
          question={FORM_101_PAGE_8_AWARE_FRAUD}
          name="aware_fraud"
          value={yesNoOf(answers.aware_fraud)}
          onChange={(next) => set({ aware_fraud: next })}
        />
        <p className="form-help-text">{REVIEW_FRAUD_FRAMING}</p>
        <YesNoThenDetails
          question={FORM_101_PAGE_8_PAID_PREPARER}
          name="paid_preparer"
          legendId={PAID_PREPARER_LEGEND}
          value={preparer}
          onChange={(next) => set({ paid_preparer: next })}
        >
          {nameBlock}
        </YesNoThenDetails>
        <p className="form-help-text">{REVIEW_PREPARER_PRINTS}</p>
      </section>

      <div className="review-acknowledgment">
        <label className="ab-choice">
          <input
            type="checkbox"
            name="upl_acknowledged"
            value="yes"
            aria-required="true"
            checked={answers.upl_acknowledged === 'yes'}
            onChange={(e) => set({ upl_acknowledged: e.target.checked ? 'yes' : null })}
          />
          <span>
            {UPL_FORM_GENERATION_CONFIRMATION} {REQUIRED_MARK}
          </span>
        </label>
      </div>
    </div>
  );
}
