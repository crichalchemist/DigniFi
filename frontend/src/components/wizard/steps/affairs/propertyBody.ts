import type { AffairsRow, PropertyAffairs } from '../../../../types/api';
import { counted } from './affairsGaps';
import { PROPERTY_AFFAIRS_KEYS, PROPERTY_LIST_CELLS } from './propertyGaps';

const LISTS: ReadonlySet<string> = new Set(Object.keys(PROPERTY_LIST_CELLS));

/**
 * Step 11's save (D§6.3): every answer PropertyAffairsAnswers asks, as held or null, and never the
 * server's `answered_on`. It copies step 10's `affairsBody` for Form 107 lines 13-28 on purpose
 * (PF-84): a rule change goes in both copies, and propertyBodyCase.json, which the backend PATCHes
 * and reads back off the form, is the arbiter. Answers kept under a No still go, so a mistaken No
 * loses nothing typed. Each list leaves out its all-blank rows, judged without the browser's own
 * `_`-prefixed keys (`counted`, DIG-560), so a row holding only a tick stays, and a list with no
 * row left goes as null: Add alone, or Add then Remove, sends what the load would. Line 27's five
 * connection boxes go as held or null. The rows keep `_key`: taking it out of the request is the
 * wizard's job (Ruling PF-1). Built the same from loaded and edited data, so a visit sends nothing.
 */
export function propertyBody(answers: PropertyAffairs): {
  property_affairs: Record<string, unknown>;
} {
  const body: Record<string, unknown> = {};
  for (const key of PROPERTY_AFFAIRS_KEYS) {
    const value = answers[key];
    if (LISTS.has(key)) {
      const kept = counted(value as AffairsRow[] | null | undefined);
      body[key] = kept.length === 0 ? null : kept;
    } else body[key] = value ?? null;
  }
  return { property_affairs: body };
}
