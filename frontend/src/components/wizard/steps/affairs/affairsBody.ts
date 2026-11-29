import type { AffairsRow, FinancialAffairs } from '../../../../types/api';
import { isBlankPetitionRow } from '../petition/petitionGaps';
import { AFFAIRS_KEYS, AFFAIRS_LIST_CELLS } from './affairsGaps';

const LISTS: ReadonlySet<string> = new Set(Object.keys(AFFAIRS_LIST_CELLS));

/**
 * Step 10's save (PD §4.4): every answer the record asks, as held or null, and nothing the server
 * owns (`l4_year`, `fill_year`, `answered_on`). Answers kept under a No still go, so a mistaken No
 * loses nothing typed. Each list leaves out its all-blank rows, judged without the browser's own
 * `_`-prefixed keys, so a row holding only a picked `debt_id` stays. Line 6's answer and branch go
 * exactly as held: the step sets both on a click, and nothing works the branch out again from the
 * debts answer (R-5). The rows keep `_key` and `_pickedReason`: taking them out of the request is
 * the wizard's job (Ruling PF-1). Built the same from loaded and edited data, so a visit sends
 * nothing.
 */
export function affairsBody(answers: FinancialAffairs): {
  financial_affairs: Record<string, unknown>;
} {
  const body: Record<string, unknown> = {};
  for (const key of AFFAIRS_KEYS) {
    const value = answers[key];
    body[key] =
      LISTS.has(key) && Array.isArray(value)
        ? (value as AffairsRow[]).filter((row) => !isBlankPetitionRow(row))
        : (value ?? null);
  }
  return { financial_affairs: body };
}
