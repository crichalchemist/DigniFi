import { affairsGate, openAffairsGaps } from '../affairsGaps';
import cases from '../affairsGapCases.json';
import { isBlankPetitionRow } from '../../petition/petitionGaps';
import {
  AFFAIRS_DETAIL_L7_NONE,
  AFFAIRS_GATE_L2,
  AFFAIRS_GATE_L6,
  AFFAIRS_GATE_L6_STALE,
} from '../../../../../constants/copy';
import type { FinancialAffairs } from '../../../../../types/api';

// Step 10's Continue and its notes must say what Complete says: a line the step calls finished and
// Review calls open (or the other way) tells the filer two things. The server runs the same cases
// (test_affairs_frontend_copy.py).

const allNo: FinancialAffairs = {
  l2_answer: 'no',
  l4_answer: 'no',
  l5_answer: 'no',
  l6_answer: 'no',
  l6_branch: 'consumer',
  l7_answer: 'no',
  l8_answer: 'no',
  l9_answer: 'no',
  l10_answer: 'no',
  l11_answer: 'no',
  l12_answer: 'no',
};

describe("the browser's gaps are the server's", () => {
  it.each(cases)('$name', ({ answers, debt_nature, gaps }) => {
    expect(openAffairsGaps(answers as FinancialAffairs, debt_nature)).toEqual(gaps);
  });
});

describe('affairsGate', () => {
  it('names the first unanswered line, for Continue', () => {
    expect(affairsGate({}, 'consumer')).toBe(AFFAIRS_GATE_L2);
    expect(affairsGate({ ...allNo, l6_answer: null, l6_branch: null }, 'consumer')).toBe(
      AFFAIRS_GATE_L6
    );
  });

  it('holds Continue while line 6 was answered for the other kind of debts', () => {
    expect(affairsGate(allNo, 'business')).toBe(AFFAIRS_GATE_L6_STALE);
  });

  it('lets Continue through once every line is answered, whatever a Yes leaves open', () => {
    expect(affairsGate({ ...allNo, l7_answer: 'yes' }, 'consumer')).toBeNull();
    expect(openAffairsGaps({ ...allNo, l7_answer: 'yes' }, 'consumer')).toEqual([
      { message: AFFAIRS_DETAIL_L7_NONE, kind: 'detail' },
    ]);
  });

  // The browser's own keys (a row's _key, a line 8 pick's _pickedReason) never reach the server,
  // which would count only what the filer typed
  it("doesn't count a row holding only the browser's own keys", () => {
    const answers = { ...allNo, l7_answer: 'yes' as const, l7_rows: [{ _key: 'new-1' }] };
    expect(openAffairsGaps(answers, 'consumer')).toEqual([
      { message: AFFAIRS_DETAIL_L7_NONE, kind: 'detail' },
    ]);
    const picked = { ...answers, l7_rows: [{ _key: 'new-1', _pickedReason: 'Demo Bank' }] };
    expect(openAffairsGaps(picked, 'consumer')).toEqual([
      { message: AFFAIRS_DETAIL_L7_NONE, kind: 'detail' },
    ]);
  });

  it('counts a row only when it holds something', () => {
    // The browser's twin of test_a_tick_only_row_and_a_picked_only_row_count (DIG-560): blank
    // exactly where the server's is_counted_row is False. The case file pins the other three
    // rows on both sides; a picked id lives only here, since the server's case runner prunes
    // an id naming no debt
    expect(isBlankPetitionRow({ car: 'yes' })).toBe(false);
    expect(isBlankPetitionRow({ debt_id: '5' })).toBe(false);
    expect(isBlankPetitionRow({ _key: 'new-1' })).toBe(true);
    expect(isBlankPetitionRow({ name: '\t ' })).toBe(true);
  });
});
