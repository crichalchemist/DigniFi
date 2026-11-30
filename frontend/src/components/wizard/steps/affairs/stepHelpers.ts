/**
 * The helpers steps 10 and 11 share (Form 107 lines 1-12 and 13-28): one copy, moved here from
 * LastFewYears1Step.tsx, never forked (Ruling 4gii-8), so both steps read an answer, name a hidden
 * block and cap a box the same way.
 */
import { HIDDEN_ROWS_MANY, HIDDEN_ROWS_ONE } from '../../../../constants/copy';
import { AFFAIRS_TEXT_LIMITS } from '../../../../constants/affairsLimits';
import type { AffairsYesNo } from '../../../../types/api';
import { fill } from '../assets/assetGaps';
import type { Form107List } from './affairsGaps';

/** A stored line answer, or null for anything that isn't a Yes or a No */
export function yesNoOf(value: unknown): AffairsYesNo | null {
  return value === 'yes' || value === 'no' ? value : null;
}

/** The hidden line's sentence for a line's rows kept under a No */
export function hiddenRowsSentence(count: number): string {
  return count === 1 ? HIDDEN_ROWS_ONE : fill(HIDDEN_ROWS_MANY, { count: String(count) });
}

/** A line's legend id (`l7` → `l7_legend`): its hidden line's Show and Delete are named by it */
export function legendOf(block: string): string {
  return `${block}_legend`;
}

/** A list's measured caps by cell, its `<list>.` prefix dropped (for PartyAddressFields) */
export function capsOf(list: Form107List): Record<string, number> {
  return Object.fromEntries(
    Object.entries(AFFAIRS_TEXT_LIMITS)
      .filter(([key]) => key.startsWith(`${list}.`))
      .map(([key, cap]) => [key.slice(list.length + 1), cap])
  );
}
