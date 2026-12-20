import type { Ref } from 'react';
import { Button } from '../../components/common';
import {
  MEANS_DEBTS_STEP_PHRASE,
  MEANS_LINE_43_LINK,
  MEANS_OUTCOME_ANSWER_DEBTS,
  MEANS_STALE_ANSWERS,
  MEANS_TEST_PREVIEW_TITLE,
} from '../../constants/copy';
import { UPL_MEANS_TEST_DISCLAIMER } from '../../constants/upl';
import type { MeansPage } from '../../types/api';
import { formatMonthYear } from '../../utils/formatMonthYear';
import { meansOutcomeSentences, type OutcomePlace } from '../../utils/meansOutcome';

interface MeansResultProps {
  page: MeansPage;
  /** The in-page link's click: the step focuses line 43's legend (a hash link focuses no fieldset) */
  linkToLine43?: () => void;
  /** The Amounts Owed phrase's click: the wizard goes to that step */
  onGoToDebts: () => void;
  /** Where the sentences are shown; the step with no questions says 'dashboard' */
  place?: OutcomePlace;
  ref?: Ref<HTMLElement>;
}

// The sentence that points to Amounts Owed, with the step's name as the button (4d-R27)
const [debtsBefore, debtsAfter] = MEANS_OUTCOME_ANSWER_DEBTS.split(MEANS_DEBTS_STEP_PHRASE);

/**
 * The result at the top of the step (F13, H21): the stale-answers notice, the outcome's sentences
 * in plain text (the one that waits on Amounts Owed has that step's name as a button), under a
 * presumption the link to line 43, then the court sentence once, last.
 */
export function MeansResult({
  page,
  linkToLine43,
  onGoToDebts,
  place = 'page',
  ref,
}: MeansResultProps) {
  const sentences = meansOutcomeSentences(
    page.outcome,
    page.family_size,
    page.tables_gap,
    page.open_on,
    place
  );
  const answered = page.debts_answered_on;
  // The month of both dates, read from the ISO text (never through a Date and its time zone).
  // A step with no questions has no answers to check, so it never says so.
  const stale =
    place === 'page' && answered !== null && answered.slice(0, 7) !== page.fill_date.slice(0, 7);

  return (
    <section role="status" aria-label={MEANS_TEST_PREVIEW_TITLE} tabIndex={-1} ref={ref}>
      {stale && <p>{MEANS_STALE_ANSWERS.replace('{month}', formatMonthYear(answered))}</p>}
      {sentences.map((sentence) =>
        sentence === MEANS_OUTCOME_ANSWER_DEBTS ? (
          <p key={sentence}>
            {debtsBefore}
            <Button type="button" variant="text" size="sm" onClick={onGoToDebts}>
              {MEANS_DEBTS_STEP_PHRASE}
            </Button>
            {debtsAfter}
          </p>
        ) : (
          <p key={sentence}>{sentence}</p>
        )
      )}
      {page.outcome === 'presumption' && linkToLine43 && (
        <p>
          <a
            href="#line-43"
            onClick={(event) => {
              event.preventDefault();
              linkToLine43();
            }}
          >
            {MEANS_LINE_43_LINK}
          </a>
        </p>
      )}
      {sentences.length > 0 && <p>{UPL_MEANS_TEST_DISCLAIMER}</p>}
    </section>
  );
}
