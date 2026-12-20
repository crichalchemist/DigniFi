/**
 * What the server's 400 for the Form 122A-2 questions says, read the way the step shows it: the boxes
 * it refuses for not printing, and a reference to a row the intake no longer has. Moved out of the
 * page so the Means test step's hook reads refusals the same way.
 */

import { APIClientError } from '../../api/client';
import {
  MEANS_EXPLANATION_LETTER,
  MEANS_EXPLANATION_TOO_LONG,
  MEANS_LETTER,
  MEANS_NOT_A_COUNTED_DEBT,
  MEANS_NOT_A_LINE_11_VEHICLE,
  MEANS_NOT_AN_OPEN_DEBT,
  MEANS_TOO_LONG,
} from '../../constants/copy';
import type { MeansPage } from '../../types/api';
import { explanationKey, type PageState } from './pageState';

const isRecord = (value: unknown): value is Record<string, unknown> =>
  typeof value === 'object' && value !== null && !Array.isArray(value);

/** The sentences the server gives a box it refuses: a letter it can't print, or the length (F10) */
const BOX_REFUSALS: unknown[] = [MEANS_TOO_LONG, MEANS_LETTER];
/** The two sentences the server gives for an explanation it refuses */
const EXPLANATION_REFUSALS: unknown[] = [MEANS_EXPLANATION_TOO_LONG, MEANS_EXPLANATION_LETTER];

// The lists whose text boxes the server measures: each box's sentence key by the row's `_key`, and
// the sentences that box can be refused with
const FIT_BOXES: Record<
  string,
  {
    rows: (sent: PageState) => { _key: string }[];
    boxes: Record<string, (key: string) => string>;
    sentences: unknown[];
  }
> = {
  line_3_rows: {
    rows: (sent) => sent.answers.line_3_rows,
    boxes: { purpose: (key) => `line_3:${key}` },
    sentences: BOX_REFUSALS,
  },
  spouse_vehicles: {
    rows: (sent) => sent.answers.spouse_vehicles,
    boxes: { description: (key) => `spouse_vehicle:${key}:description` },
    sentences: BOX_REFUSALS,
  },
  spouse_loans: {
    rows: (sent) => sent.answers.spouse_loans,
    boxes: {
      creditor: (key) => `spouse_loan:${key}:creditor`,
      property: (key) => `spouse_loan:${key}:property`,
    },
    sentences: BOX_REFUSALS,
  },
  line_43_circumstances: {
    rows: (sent) => sent.answers.line_43_circumstances,
    boxes: { explanation: explanationKey },
    sentences: EXPLANATION_REFUSALS,
  },
};

/** Whether the page draws that box of that row, under the answers sent, as its JSX does (F1) */
function boxIsDrawn(
  list: string,
  field: string,
  index: number,
  page: MeansPage,
  sent: PageState
): boolean {
  const { answers } = sent;
  const together = page.married_together;
  if (list === 'line_3_rows') return together && answers.line_3_answer === 'yes';
  if (list === 'spouse_vehicles') return together && answers.spouse_vehicles_answer === 'yes';
  if (list === 'line_43_circumstances') return answers.line_43_answer === 'yes';
  if (list !== 'spouse_loans' || !together || answers.spouse_loans_answer !== 'yes') return false;
  const loan = answers.spouse_loans[index];
  if (field === 'creditor') return loan.on_amounts_owed === 'no';
  return loan.secured_by === 'home' || loan.secured_by === 'other';
}

/**
 * What a failed save says about the boxes sent. `fields` holds the boxes a 400 refuses for not
 * printing, keyed by `FIT_BOXES` (`line_3:<_key>`, `spouse_vehicle:<_key>:description`, ...).
 * `other` is true for any other failure, or a box the page doesn't draw: only the save sentence
 * says it.
 */
export function readRefusal(
  caught: unknown,
  sent: PageState,
  page: MeansPage
): { fields: Record<string, string>; other: boolean } {
  if (!(caught instanceof APIClientError) || caught.statusCode !== 400 || !caught.body) {
    return { fields: {}, other: true };
  }
  const fields: Record<string, string> = {};
  let other = false;
  for (const [name, value] of Object.entries(caught.body)) {
    const list = FIT_BOXES[name];
    if (list === undefined || !isRecord(value)) {
      other = true;
      continue;
    }
    for (const [index, errors] of Object.entries(value)) {
      const row = list.rows(sent)[Number(index)];
      if (row === undefined || !isRecord(errors)) {
        other = true;
        continue;
      }
      for (const [field, messages] of Object.entries(errors)) {
        const box = list.boxes[field];
        const first = Array.isArray(messages) ? messages[0] : undefined;
        if (
          box !== undefined &&
          list.sentences.includes(first) &&
          boxIsDrawn(name, field, Number(index), page, sent)
        ) {
          fields[box(row._key)] = String(first);
        } else {
          other = true;
        }
      }
    }
  }
  return { fields, other };
}

// The server's three sentences for a reference to a row the intake no longer has (apps/intake/
// means_page.py; test_means_test_copy.py pins each). DEBT_NAMED_TWICE and NOT_IN_THIS_SAVE are not
// among them: the page reads nothing again for those.
const GONE_ROW_SENTENCES = [
  MEANS_NOT_A_COUNTED_DEBT,
  MEANS_NOT_A_LINE_11_VEHICLE,
  MEANS_NOT_AN_OPEN_DEBT,
];

function holdsAGoneRowSentence(value: unknown): boolean {
  if (typeof value === 'string') return GONE_ROW_SENTENCES.includes(value);
  if (Array.isArray(value)) return value.some(holdsAGoneRowSentence);
  if (isRecord(value)) return Object.values(value).some(holdsAGoneRowSentence);
  return false;
}

/**
 * Whether a 400 names a row the intake no longer has (a debt, a vehicle, or a debt or vehicle a
 * spouse loan names), as after an edit in another tab: the page then reads the intake again (F7).
 * The body is read for the server's sentences wherever they sit, never for the shape of its keys.
 */
export function namesARowThatHasGone(caught: unknown): boolean {
  if (!(caught instanceof APIClientError) || caught.statusCode !== 400) return false;
  return holdsAGoneRowSentence(caught.body);
}
