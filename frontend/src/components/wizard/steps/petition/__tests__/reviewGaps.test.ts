import { openReviewGaps, reviewGate } from '../petitionGaps';
import cases from '../reviewGapCases.json';
import { PETITION_TEXT_LIMITS } from '../../../../../constants/petitionLimits';
import type { PetitionAnswers } from '../../../../../types/api';

// Review's gap list must say what Complete says: a question Review calls finished and the server
// calls open (or the other way) tells the filer two things. The server runs the same cases
// (test_review_gaps.py).

type Case = { name: string; answers: PetitionAnswers; gaps: { kind: string; message: string }[] };
const all = cases as Case[];

describe("the browser's step 12 gaps are the server's", () => {
  it.each(all.map((c) => [c.name, c] as const))('%s', (_name, c) => {
    expect(openReviewGaps(c.answers)).toEqual(c.gaps);
    const firstGate = c.gaps.find((g) => g.kind === 'gate');
    expect(reviewGate(c.answers)).toBe(firstGate ? firstGate.message : null);
  });

  it("the case file is sized from the browser's cap", () => {
    const exact = all.find((c) => c.name === 'a name of exactly the cap under Yes');
    expect(exact?.answers.preparer_name?.length).toBe(PETITION_TEXT_LIMITS.preparer_name);
  });
});
