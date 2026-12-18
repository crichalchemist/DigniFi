/**
 * The numbered progress row (T6-LAYOUT, G2)
 *
 * Each column must be as wide as "Complete" (92.52px at the 16px text floor) with about 3px to
 * spare, wherever the row shows. The row's `max-width` and the breakpoint below which the summary
 * takes its place are read from global.css, so a fifteenth step that outgrows them fails here.
 */
import { describe, expect, it } from 'vitest';
import css from '../styles/global.css?raw';
import { WIZARD_STEPS } from '../constants/wizardSteps';

const COLUMN_FLOOR = 95.5;
const COMPLETE_WITH_SPARE = 95.52;

function ruleBody(selector: string): string {
  const start = css.indexOf(`\n${selector} {`);
  expect(start).toBeGreaterThan(-1);
  return css.slice(start, css.indexOf('}', start));
}

function numberOf(body: string, property: string): number {
  const match = body.match(new RegExp(`${property}:\\s*(\\d+)px`));
  expect(match).not.toBeNull();
  return Number(match![1]);
}

/** The breakpoint of the `@media (max-width: …px)` block that hides `.progress-steps`. */
function summaryBreakpoint(): number {
  const found: number[] = [];
  for (const match of css.matchAll(/@media \(max-width: (\d+)px\) \{/g)) {
    const open = match.index! + match[0].length;
    let depth = 1;
    let end = open;
    while (depth > 0 && end < css.length) {
      depth += css[end] === '{' ? 1 : css[end] === '}' ? -1 : 0;
      end += 1;
    }
    const block = css.slice(open, end);
    if (/\.progress-steps\s*\{[^}]*display:\s*none/.test(block)) found.push(Number(match[1]));
  }
  expect(found).toHaveLength(1);
  return found[0];
}

describe('the progress row', () => {
  it('fourteen steps fit the numbered row with room to spare', () => {
    const maxWidth = numberOf(ruleBody('.wizard-progress'), 'max-width');
    expect((maxWidth - 32) / WIZARD_STEPS.length).toBeGreaterThanOrEqual(COMPLETE_WITH_SPARE);
  });

  it('the summary takes over before the row gets too narrow', () => {
    // The row's own 32px, the header's 48px and a 17px scrollbar come off the viewport.
    expect(summaryBreakpoint() + 1).toBeGreaterThanOrEqual(WIZARD_STEPS.length * COLUMN_FLOOR + 97);
  });
});
