import { affairsBody } from '../affairsBody';
import { AFFAIRS_KEYS } from '../affairsGaps';
import type { FinancialAffairs } from '../../../../../types/api';

// Step 10's save sends every answer the step holds, as the server reads it, and nothing the server
// owns (PD §4.4), so a visit that changes nothing sends what the load would.

describe("step 10's save", () => {
  it("the body leaves out the server's values and keeps hidden answers", () => {
    const loaded = {
      l4_answer: 'no',
      l4_current_wages: '1200',
      l12_answer: 'no',
      l12_statement: [{ _key: 'loaded-0', text: 'A receiver held my car' }],
      l7_answer: 'no',
      l7_rows: [{ _key: 'loaded-0', name: 'Demo Sister', paid: '300' }],
      // The server's own: never sent
      l4_year: 2026,
      fill_year: 2026,
      answered_on: '2026-10-16',
    } as FinancialAffairs;

    const body = affairsBody(loaded).financial_affairs;

    expect(Object.keys(body)).toEqual([...AFFAIRS_KEYS]);
    expect(body).not.toHaveProperty('l4_year');
    expect(body).not.toHaveProperty('fill_year');
    expect(body).not.toHaveProperty('answered_on');
    // Kept under a No, so a mistaken No loses nothing typed
    expect(body.l4_current_wages).toBe('1200');
    expect(body.l12_statement).toEqual([{ _key: 'loaded-0', text: 'A receiver held my car' }]);
    expect(body.l7_rows).toEqual([{ _key: 'loaded-0', name: 'Demo Sister', paid: '300' }]);
    // An answer not given goes as null
    expect(body.l2_answer).toBeNull();
    expect(body.l2_rows).toBeNull();
    expect(body.l6_branch).toBeNull();
  });

  it('the body is built the same from loaded and edited data', () => {
    // As the session read gives it: only the keys the record stores
    const loaded: FinancialAffairs = {
      l2_answer: 'yes',
      l2_rows: [{ _key: 'loaded-0', street: '1 Demo Way', city: 'Chicago' }],
      l6_answer: 'yes',
      l6_branch: 'consumer',
      l6_rows: [{ _key: 'loaded-0', debt_id: '7', name: 'Demo Card Bank', paid: '600.00' }],
    };
    // The same answers reached by edits, with the keys the filer never touched set to null
    const edited: FinancialAffairs = {
      l2_answer: null,
      l4_answer: null,
      l12_statement: null,
    };
    edited.l2_answer = 'yes';
    edited.l2_rows = [{ _key: 'loaded-0', street: '1 Demo Way', city: 'Chicago' }];
    edited.l6_answer = 'yes';
    edited.l6_branch = 'consumer';
    edited.l6_rows = [{ _key: 'loaded-0', debt_id: '7', name: 'Demo Card Bank', paid: '600.00' }];

    expect(affairsBody(edited)).toEqual(affairsBody(loaded));
  });

  it('a list with no row left goes as null, as Form 101 sends its lists', () => {
    // Add alone, Add then Remove, and Delete under a No each leave a list with nothing in it,
    // which goes as the load's own null, so a visit that only did that saves nothing
    const body = affairsBody({
      l2_rows: [],
      l7_rows: [{ _key: 'new-1' }],
      // Only the browser's own keys: still a blank row
      l6_rows: [{ _key: 'new-2', _pickedOwed: '9800.00', _pickedReason: 'Demo Card Bank' }],
      l8_rows: [{ _key: 'new-3', name: ' ', reason: '' }],
    }).financial_affairs;

    expect(body.l2_rows).toBeNull();
    expect(body.l7_rows).toBeNull();
    expect(body.l6_rows).toBeNull();
    expect(body.l8_rows).toBeNull();
    expect(affairsBody({ l7_rows: [] })).toEqual(affairsBody({}));
  });
});
