import { propertyBody } from '../propertyBody';
import { PROPERTY_AFFAIRS_KEYS } from '../propertyGaps';
import bodyCase from '../propertyBodyCase.json';
import type { PropertyAffairs } from '../../../../../types/api';

// Step 11's save sends every answer the step holds, as the server reads it, and nothing the server
// owns, so a visit that changes nothing sends what the load would (D§6.3). The backend PATCHes
// propertyBodyCase.json's body and reads it back off Form 107 (test_form_107_prints.py), so the
// body this file pins is the one that prints.

const TICKS = ['l27_sole_proprietor', 'l27_llc', 'l27_partner', 'l27_officer', 'l27_owner'];

describe("step 11's save", () => {
  it('a visit sends what the load would', () => {
    // As the session read gives it: only the keys the record stores, each row keyed by the wizard
    const loaded: PropertyAffairs = {
      l13_answer: 'no',
      l13_rows: [{ _key: 'loaded-0', name: 'Demo Friend', value_1: '700' }],
      l20_answer: 'yes',
      l20_rows: [{ _key: 'loaded-0', name: 'Demo Savings Bank', checking: 'yes' }],
      l27_answer: 'yes',
      l27_llc: 'yes',
    };
    // The same answers reached by edits, with the keys the filer never touched set to null
    const edited: PropertyAffairs = { l13_answer: null, l14_answer: null, l27_owner: null };
    edited.l13_answer = 'no';
    edited.l13_rows = [{ _key: 'loaded-0', name: 'Demo Friend', value_1: '700' }];
    edited.l20_answer = 'yes';
    edited.l20_rows = [{ _key: 'loaded-0', name: 'Demo Savings Bank', checking: 'yes' }];
    edited.l27_answer = 'yes';
    edited.l27_llc = 'yes';

    expect(propertyBody(edited)).toEqual(propertyBody(loaded));
    const body = propertyBody(loaded).property_affairs;
    expect(Object.keys(body)).toEqual([...PROPERTY_AFFAIRS_KEYS]);
    // Kept under a No, so a mistaken No loses nothing typed; an answer not given goes as null
    expect(body.l13_rows).toEqual([{ _key: 'loaded-0', name: 'Demo Friend', value_1: '700' }]);
    expect(body.l28_answer).toBeNull();
    expect(body.l28_rows).toBeNull();
  });

  it('an all-blank row stays out and a list with none left goes as null', () => {
    const body = propertyBody({
      l13_rows: [
        { _key: 'new-1' },
        { _key: 'new-2', name: ' ', description: '' },
        { _key: 'loaded-0', name: 'Demo Friend' },
      ],
      // Add alone, or Add then Remove, leaves nothing to send: the load's own null
      l14_rows: [{ _key: 'new-3' }],
      l15_rows: [],
      // A row holding only a tick is a row (DIG-560), judged without the browser's own keys
      l20_rows: [{ _key: 'new-4', checking: 'yes' }],
    }).property_affairs;

    expect(body.l13_rows).toEqual([{ _key: 'loaded-0', name: 'Demo Friend' }]);
    expect(body.l14_rows).toBeNull();
    expect(body.l15_rows).toBeNull();
    expect(body.l20_rows).toEqual([{ _key: 'new-4', checking: 'yes' }]);
    expect(propertyBody({ l13_rows: [] })).toEqual(propertyBody({}));
  });

  it('the five connection boxes go as held or null', () => {
    const body = propertyBody({ l27_answer: 'yes', l27_partner: 'yes' }).property_affairs;

    expect(Object.fromEntries(TICKS.map((key) => [key, body[key]]))).toEqual({
      l27_sole_proprietor: null,
      l27_llc: null,
      l27_partner: 'yes',
      l27_officer: null,
      l27_owner: null,
    });
  });

  it("a Delete's nulls go", () => {
    // What Delete leaves behind a No: the line's list, line 27's five boxes and line 20's Other
    // words cleared, each sent so the server forgets them (R1-8)
    const body = propertyBody({
      l13_answer: 'no',
      l13_rows: null,
      l27_answer: 'no',
      ...Object.fromEntries(TICKS.map((key) => [key, null])),
      l20_answer: 'yes',
      l20_rows: [{ _key: 'loaded-0', name: 'Demo Savings Bank', other_text: undefined }],
    }).property_affairs;

    expect(body.l13_rows).toBeNull();
    for (const key of TICKS) expect(body[key]).toBeNull();
    // The cleared cell leaves the request, as an untick does, so the server keeps no words
    const sent = JSON.parse(JSON.stringify(body)) as Record<string, Record<string, string>[]>;
    expect(sent.l20_rows).toEqual([{ _key: 'loaded-0', name: 'Demo Savings Bank' }]);
  });

  it('answered_on never goes', () => {
    const read = { l13_answer: 'no', answered_on: '2026-10-16' } as PropertyAffairs;

    expect(propertyBody(read).property_affairs).not.toHaveProperty('answered_on');
  });

  it('makes the body propertyBodyCase.json holds', () => {
    // The backend PATCHes this body and reads each line's first row off the form (R2-9)
    expect(propertyBody(bodyCase.answers as PropertyAffairs)).toEqual(bodyCase.body);
  });
});
