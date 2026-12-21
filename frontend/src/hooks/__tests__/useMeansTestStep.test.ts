/**
 * useMeansTestStep - the Means test step's hook, with the real useAutoSave and MSW for the network.
 * Each test is named for the rule it pins (step 5-0b PR 2, Task 3).
 */

import { describe, it, expect } from 'vitest';
import { renderHook, act, waitFor } from '@testing-library/react';
import type { MutableRefObject } from 'react';
import { http, HttpResponse } from 'msw';
import { server } from '../../test/mocks/server';
import { PRIYA_ANSWERS, priyaPage, meansPage } from '../../test/fixtures/meansPage';
import { useAutoSave } from '../useAutoSave';
import { useMeansTestStep, type MeansStoppedOn } from '../useMeansTestStep';
import { MEANS_NOT_AN_OPEN_DEBT, MEANS_TOO_LONG } from '../../constants/copy';
import type { MeansPage, MeansTestUpdate } from '../../types/api';
import { firstMeansGap } from '../../pages/meansTest/meansTestGaps';
import { gapStateOf, type PageState } from '../../pages/meansTest/pageState';

const URL = 'http://localhost:8000/api/intake/sessions/:id/means-test/';
const SESSION = 1;

/** Priya's shape: spouse rows, circumstances, vehicle claims and per-debt answers all given */
function richPage(): MeansPage {
  const page = priyaPage();
  page.answers = {
    ...PRIYA_ANSWERS,
    spouse_vehicles_answer: 'yes',
    spouse_vehicles: [{ ref: 'spouse-1', description: 'Ford F-150', leased: 'no', claimed: 'yes' }],
    spouse_loans_answer: 'yes',
    spouse_loans: [
      {
        ref: 'spouse-1',
        on_amounts_owed: 'no',
        debt: null,
        creditor: 'Pine Credit',
        secured_by: 'spouse-1',
        property: '',
        payment: '300.00',
        payments_left: 10,
        payment_changes: 'no',
        total_60_months: null,
        taxes_or_insurance: null,
        necessary_for_support: null,
        cure: null,
      },
    ],
    vehicle_choice: ['asset-7', 'spouse-1'],
    line_43_answer: 'yes',
    line_43_circumstances: [
      {
        happened: 'Job loss',
        change: 'Lower pay',
        choices: 'None',
        papers: 'Letter',
        amount: '100.00',
        explanation: 'My spouse lost a job.',
        original_explanation: null,
      },
    ],
  };
  return page;
}

/** A pretend server: keeps the saved page, gives a new spouse row its id, and records every PUT */
function simulate(start: MeansPage) {
  const sim = {
    page: start,
    puts: [] as MeansTestUpdate[],
    gets: 0,
    nextId: 100,
    // Each PUT's reply may be changed, or held back until the promise settles, by its place
    tweak: new Map<number, (reply: MeansPage) => MeansPage>(),
    hold: new Map<number, Promise<void>>(),
    refuse: new Map<number, unknown>(),
    // The GET answers with the page as it stood when asked, once this promise settles
    holdGet: null as Promise<void> | null,
  };
  const apply = (body: MeansTestUpdate): MeansPage => {
    const next = structuredClone(sim.page);
    const renamed = new Map<string, string>();
    const spouseVehicles = (body.spouse_vehicles ?? []).map((row) => {
      if (!row.ref.startsWith('new-')) return row;
      const ref = `spouse-${++sim.nextId}`;
      renamed.set(row.ref, ref);
      return { ...row, ref };
    });
    const rename = (ref: string | null) => (ref === null ? null : (renamed.get(ref) ?? ref));
    const { debts, ...answers } = body;
    next.answers = {
      ...next.answers,
      ...answers,
      spouse_vehicles: spouseVehicles,
      spouse_loans: (body.spouse_loans ?? []).map((row) => ({
        ...row,
        secured_by: rename(row.secured_by),
      })),
      vehicle_choice: [
        rename(body.vehicle_choice?.[0] ?? null),
        rename(body.vehicle_choice?.[1] ?? null),
      ],
    };
    next.debts = next.debts.map((debt) => {
      const sent = debts?.find((row) => row.id === debt.id);
      return sent ? { ...debt, ...sent } : debt;
    });
    sim.page = next;
    return structuredClone(next);
  };
  server.use(
    http.get(URL, async () => {
      sim.gets += 1;
      const asked = structuredClone(sim.page);
      if (sim.holdGet !== null) await sim.holdGet;
      return HttpResponse.json(asked);
    }),
    http.put(URL, async ({ request }) => {
      const n = sim.puts.length;
      sim.puts.push((await request.json()) as MeansTestUpdate);
      const refusal = sim.refuse.get(n);
      if (refusal !== undefined) return HttpResponse.json(refusal, { status: 400 });
      let reply = apply(sim.puts[n]);
      reply = sim.tweak.get(n)?.(reply) ?? reply;
      sim.page = structuredClone(reply);
      await sim.hold.get(n);
      return HttpResponse.json(reply);
    })
  );
  return sim;
}

/** A promise the test settles by hand */
function gate() {
  let open!: () => void;
  const promise = new Promise<void>((resolve) => {
    open = resolve;
  });
  return { promise, open };
}

const pause = (ms: number) => act(async () => void (await new Promise((r) => setTimeout(r, ms))));

function setup(
  start: MeansPage,
  options: { stoppedOn?: MeansStoppedOn | null; sessionId?: number } = {}
) {
  const sim = simulate(start);
  const stoppedOn: MutableRefObject<MeansStoppedOn | null> = { current: options.stoppedOn ?? null };
  const bodies: string[] = [];
  const hook = renderHook(
    (props: { shown: boolean; sessionId: number | undefined }) => {
      const step = useMeansTestStep(props.sessionId, props.shown, stoppedOn);
      const auto = useAutoSave({
        data: step.body,
        dataKey: step.saveKey,
        onSave: async (data) => (data === null ? undefined : step.save(data)),
        enabled: step.read === 'done' && step.canSave && step.body !== null,
        debounceMs: 20,
      });
      if (step.read === 'done') bodies.push(JSON.stringify(step.body));
      return { step, auto };
    },
    {
      initialProps: {
        shown: true,
        sessionId: (options.sessionId ?? SESSION) as number | undefined,
      },
    }
  );
  const step = () => hook.result.current.step;
  const loaded = () => waitFor(() => expect(step().read).toBe('done'));
  const edit = (change: (state: PageState) => PageState) => act(() => step().view.edit(change));
  const answer = (key: 'line_16' | 'line_17', value: string) =>
    edit((s) => ({ ...s, answers: { ...s.answers, [key]: value } }));
  const show = (sessionId: number | undefined = options.sessionId ?? SESSION) =>
    hook.rerender({ shown: true, sessionId });
  const hide = () => hook.rerender({ shown: false, sessionId: options.sessionId ?? SESSION });
  /** What the wizard's Continue does: save, then ask whether the filer may leave */
  const press = async () => {
    let saved = false;
    await act(async () => {
      saved = await hook.result.current.auto.saveNow();
    });
    let left = false;
    if (saved) act(() => void (left = step().mayLeave()));
    return { saved, left };
  };
  return { ...hook, sim, stoppedOn, bodies, step, loaded, edit, answer, show, hide, press };
}

describe('useMeansTestStep', () => {
  it("opening the step on Priya's completed intake sends no PUT, also after the GET's debts and outcome changed", async () => {
    const t = setup(richPage());
    await t.loaded();
    await pause(150);
    expect(t.sim.puts).toHaveLength(0);
    // Every render held one body: the opening read and its body never differ
    expect(new Set(t.bodies).size).toBe(1);
    expect(JSON.parse(t.bodies[0]).means_test.spouse_vehicles).toHaveLength(1);

    // The server moved on: a debt was added and the result changed
    t.hide();
    t.sim.page = {
      ...t.sim.page,
      outcome: 'no_presumption',
      debts: [
        ...t.sim.page.debts,
        { ...t.sim.page.debts[0], id: 12, ref: 'debt-12', creditor: 'Second Lender' },
      ],
    };
    t.show();
    await waitFor(() => expect(t.step().view.page?.outcome).toBe('no_presumption'));
    expect(t.step().view.page?.debts).toHaveLength(2);
    const second = t.bodies.length;
    await pause(150);
    expect(t.sim.puts).toHaveLength(0);
    // The read replaced what was held, and the body after it never changed again
    expect(new Set(t.bodies.slice(second - 1)).size).toBe(1);
    expect(JSON.parse(t.bodies[second - 1]).means_test.debts).toHaveLength(2);
  });

  it('nothing is sent before the read lands or after it fails', async () => {
    const held = gate();
    const puts: unknown[] = [];
    server.use(
      http.get(URL, async () => {
        await held.promise;
        return HttpResponse.json(richPage());
      }),
      http.put(URL, async ({ request }) => {
        puts.push(await request.json());
        return HttpResponse.json(richPage());
      })
    );
    const stoppedOn = { current: null as MeansStoppedOn | null };
    const hook = renderHook(() => useMeansTestStep(SESSION, true, stoppedOn));
    expect(hook.result.current.read).toBe('pending');
    expect(hook.result.current.body).toBeNull();
    await pause(100);
    expect(puts).toHaveLength(0);
    held.open();
    await waitFor(() => expect(hook.result.current.read).toBe('done'));
    hook.unmount();

    // A failed read: no state, no body, no PUT
    server.use(http.get(URL, () => HttpResponse.json({ detail: 'Not found' }, { status: 404 })));
    const failed = renderHook(() => useMeansTestStep(SESSION, true, stoppedOn));
    await waitFor(() => expect(failed.result.current.read).toBe('failed'));
    expect(failed.result.current.body).toBeNull();
    expect(failed.result.current.view.state).toBeNull();
    await pause(100);
    expect(puts).toHaveLength(0);
  });

  it('typing during an in-flight save is kept and sent next', async () => {
    const t = setup(richPage());
    await t.loaded();
    const slow = gate();
    t.sim.hold.set(0, slow.promise);
    await t.answer('line_16', '2301.00');
    await waitFor(() => expect(t.sim.puts).toHaveLength(1));
    // Typed while the first save is on its way
    await t.answer('line_17', '5.00');
    slow.open();
    await waitFor(() => expect(t.sim.puts).toHaveLength(2));
    expect(t.sim.puts[0].line_17).toBe('0.00');
    expect(t.sim.puts[1].line_16).toBe('2301.00');
    expect(t.sim.puts[1].line_17).toBe('5.00');
    await pause(150);
    expect(t.sim.puts).toHaveLength(2);
    expect(t.step().view.state?.answers.line_17).toBe('5.00');
  });

  it('an older reply that lands last adopts nothing', async () => {
    const t = setup(richPage());
    await t.loaded();
    const slow = gate();
    t.sim.hold.set(0, slow.promise);
    t.sim.tweak.set(0, (reply) => ({ ...reply, outcome: 'no_presumption', gap: 'An older gap' }));
    t.sim.tweak.set(1, (reply) => ({ ...reply, outcome: 'presumption', gap: null }));
    await t.answer('line_16', '2301.00');
    await waitFor(() => expect(t.sim.puts).toHaveLength(1));
    await t.answer('line_16', '2302.00');
    await waitFor(() => expect(t.sim.puts).toHaveLength(2));
    await waitFor(() => expect(t.step().view.page?.gap).toBeNull());
    slow.open();
    await pause(100);
    // The newest reply's parts stand; the older reply's outcome and gap were never taken
    expect(t.step().view.page?.outcome).toBe('presumption');
    expect(t.step().view.page?.gap).toBeNull();
    expect(t.step().view.state?.answers.line_16).toBe('2302.00');
    // ...and it left the saved copy alone, so nothing more is sent
    expect(t.sim.puts).toHaveLength(2);
  });

  it.each([['last'], ['first']])(
    'two overlapping saves of a new spouse vehicle named by a loan leave one vehicle and the loan names it (the older reply lands %s)',
    async (order) => {
      const start = richPage();
      start.answers.spouse_vehicles = [];
      start.answers.spouse_loans = [];
      start.answers.vehicle_choice = [null, null];
      const t = setup(start);
      await t.loaded();
      const slow = gate();
      const later = gate();
      t.sim.hold.set(0, slow.promise);
      if (order === 'first') t.sim.hold.set(1, later.promise);
      const addVehicleAndLoan = (description: string) =>
        t.edit((s) => ({
          ...s,
          answers: {
            ...s.answers,
            spouse_vehicles: [
              { _key: 'new-1', ref: 'new-1', description, leased: 'no', claimed: 'yes' },
            ],
            spouse_loans: [
              {
                _key: 'new-2',
                ref: 'new-2',
                on_amounts_owed: 'no',
                debt: null,
                creditor: 'Pine Credit',
                secured_by: 'new-1',
                property: '',
                payment: '300.00',
                payments_left: 10,
                payment_changes: 'no',
                total_60_months: null,
                taxes_or_insurance: null,
                necessary_for_support: null,
                cure: null,
              },
            ],
          },
        }));
      await addVehicleAndLoan('Ford');
      await waitFor(() => expect(t.sim.puts).toHaveLength(1));
      await addVehicleAndLoan('Ford F-150');
      await waitFor(() => expect(t.sim.puts).toHaveLength(2));
      if (order === 'last') {
        await waitFor(() =>
          expect(t.step().view.state?.answers.spouse_vehicles[0].ref).toMatch(/^spouse-/)
        );
      }
      if (order === 'first') {
        // The older reply comes back before the newer one
        slow.open();
        await pause(60);
        later.open();
      } else {
        slow.open();
      }
      await pause(100);

      const { spouse_vehicles, spouse_loans } = t.step().view.state!.answers;
      expect(t.sim.page.answers.spouse_vehicles).toHaveLength(1);
      expect(spouse_vehicles).toHaveLength(1);
      expect(spouse_vehicles[0].ref).toBe(t.sim.page.answers.spouse_vehicles[0].ref);
      expect(spouse_loans[0].secured_by).toBe(spouse_vehicles[0].ref);

      // The next visit sends nothing
      t.hide();
      t.show();
      await t.loaded();
      await pause(150);
      expect(t.sim.puts).toHaveLength(2);
    }
  );

  it('a gone-row refusal on an autosave reads the step again, keeps the typing and moves no focus', async () => {
    const t = setup(richPage());
    await t.loaded();
    t.sim.refuse.set(0, { debts: [MEANS_NOT_AN_OPEN_DEBT] });
    // The intake changed in another tab: the debt is gone and the result moved
    t.sim.page = { ...t.sim.page, debts: [], outcome: 'no_presumption' };
    await t.answer('line_16', '2301.00');
    await waitFor(() => expect(t.step().view.notice).toBe('updated'));
    expect(t.sim.gets).toBeGreaterThanOrEqual(2);
    expect(t.step().view.page?.debts).toEqual([]);
    expect(t.step().view.page?.outcome).toBe('no_presumption');
    expect(t.step().view.state?.answers.line_16).toBe('2301.00');
    expect(t.step().view.saveFailed).toBe(false);
    // The re-read changed the result, but an autosave never moves focus (P2)
    expect(t.step().view.resultFocus).toBe(0);
    // Autosave sends the refreshed answers again; the notice stays until the filer edits or presses
    await waitFor(() => expect(t.sim.puts).toHaveLength(2));
    expect(t.sim.puts[1].debts).toEqual([]);
    expect(t.sim.puts[1].line_16).toBe('2301.00');
    expect(t.step().view.notice).toBe('updated');
  });

  it('a gone-row re-read that lands after a newer save changes nothing', async () => {
    const t = setup(richPage());
    await t.loaded();
    t.sim.refuse.set(0, { debts: [MEANS_NOT_AN_OPEN_DEBT] });
    t.sim.page = { ...t.sim.page, debts: [], outcome: 'no_presumption' };
    t.sim.tweak.set(1, (reply) => ({ ...reply, outcome: 'presumption', gap: 'Newest gap' }));
    const reread = gate();
    t.sim.holdGet = reread.promise;
    const getsBefore = t.sim.gets;
    // The first save is refused; its re-read of the step waits
    const body = t.step().body!;
    const first = t.step().save(body).catch(() => undefined);
    await waitFor(() => expect(t.sim.gets).toBe(getsBefore + 1));
    // A newer save goes out and lands while the re-read is out
    const newer = structuredClone(body);
    newer.means_test.line_17 = '5.00';
    await act(async () => void (await t.step().save(newer)));
    await waitFor(() => expect(t.step().view.page?.gap).toBe('Newest gap'));
    reread.open();
    await first;
    await pause(50);
    expect(t.step().view.notice).not.toBe('updated');
    expect(t.step().view.page?.outcome).toBe('presumption');
    expect(t.step().view.page?.gap).toBe('Newest gap');
    expect(t.sim.puts[1].line_17).toBe('5.00');
  });

  it('a refusal that is no known box, and any other failure, says the save failed', async () => {
    const t = setup(richPage());
    await t.loaded();
    t.sim.refuse.set(0, { line_3_rows: { '0': { purpose: ['x'] } } });
    await t.answer('line_16', '2301.00');
    await waitFor(() => expect(t.step().view.saveFailed).toBe(true));
    expect(t.step().view.fieldErrors).toEqual({});
  });

  it('a refused box keeps its sentence and the save is not called failed', async () => {
    const t = setup(richPage());
    await t.loaded();
    t.sim.refuse.set(0, { line_3_rows: { '0': { purpose: [MEANS_TOO_LONG] } } });
    await t.answer('line_16', '2301.00');
    await waitFor(() => expect(Object.keys(t.step().view.fieldErrors)).toHaveLength(1));
    expect(t.step().view.fieldErrors).toEqual({ 'line_3:loaded-0': MEANS_TOO_LONG });
    expect(t.step().view.saveFailed).toBe(false);
  });

  it('a press that stays on a gap clears the notice of an earlier press', async () => {
    const t = setup(richPage());
    await t.loaded();
    t.sim.refuse.set(0, { debts: [MEANS_NOT_AN_OPEN_DEBT] });
    await t.answer('line_16', '2301.00');
    await waitFor(() => expect(t.step().view.notice).toBe('updated'));
    await pause(60);
    t.sim.tweak.set(1, (reply) => ({ ...reply, gap: 'A gap' }));
    const leave = await t.press();
    expect(leave.left).toBe(false);
    expect(t.step().view.notice).toBeNull();
    expect(t.step().view.page?.gap).toBe('A gap');
  });

  it("mayLeave stays when the browser's own copy has a gap and the reply has none", async () => {
    const t = setup(richPage());
    await t.loaded();
    await t.edit((s) => ({ ...s, answers: { ...s.answers, line_16: null } }));
    await waitFor(() => expect(t.sim.puts).toHaveLength(1));
    await pause(60);
    const { page, state } = t.step().view;
    expect(firstMeansGap(gapStateOf(page!, state!))).not.toBeNull();
    expect(page!.gap).toBeNull();
    const leave = await t.press();
    expect(leave.left).toBe(false);
    expect(t.step().view.notice).toBeNull();
  });

  it('a reply that says the form no longer applies sends nothing more', async () => {
    const t = setup(richPage());
    await t.loaded();
    t.sim.tweak.set(0, (reply) => ({ ...reply, applies: false, outcome: 'at_or_below_median' }));
    await t.answer('line_16', '2301.00');
    await waitFor(() => expect(t.step().movesOnWithoutSave).toBe(true));
    await pause(150);
    expect(t.sim.puts).toHaveLength(1);
    expect(t.step().body).toBeNull();
    // A save asked for with no body sends nothing
    await act(async () => void (await t.step().save(null as never)));
    expect(t.sim.puts).toHaveLength(1);
  });

  it('mayLeave stays on a gap, stops once on a changed result, then goes', async () => {
    const t = setup(richPage());
    await t.loaded();
    expect(t.stoppedOn.current).toEqual({ sessionId: SESSION, outcome: 'presumption' });
    await t.answer('line_16', '2301.00');
    await waitFor(() => expect(t.sim.puts).toHaveLength(1));
    await pause(60);
    // 1: the result moved and a gap stands: the result takes focus, the stopped-on result stays
    t.sim.tweak.set(1, (reply) => ({ ...reply, outcome: 'no_presumption', gap: 'A gap' }));
    let leave = await t.press();
    expect(leave).toEqual({ saved: true, left: false });
    expect(t.step().view.resultFocus).toBe(1);
    expect(t.step().view.notice).toBeNull();
    expect(t.stoppedOn.current?.outcome).toBe('presumption');
    // 2: no gap, the result still differs from the one stopped on: it stops once with a notice
    t.sim.tweak.set(2, (reply) => ({ ...reply, gap: null }));
    leave = await t.press();
    expect(leave.left).toBe(false);
    expect(t.step().view.notice).toBe('changed');
    expect(t.step().view.resultFocus).toBe(2);
    expect(t.stoppedOn.current?.outcome).toBe('no_presumption');
    // 3: nothing changed: it goes
    leave = await t.press();
    expect(leave.left).toBe(true);
    expect(t.step().view.resultFocus).toBe(2);
  });

  it('a result an autosave changed still stops the next Continue', async () => {
    const t = setup(richPage());
    await t.loaded();
    t.sim.tweak.set(0, (reply) => ({ ...reply, outcome: 'no_presumption' }));
    await t.answer('line_16', '2301.00');
    await waitFor(() => expect(t.sim.puts).toHaveLength(1));
    await waitFor(() => expect(t.step().view.page?.outcome).toBe('no_presumption'));
    // The autosave neither moved focus nor stopped anyone
    expect(t.step().view.resultFocus).toBe(0);
    expect(t.step().view.notice).toBeNull();
    const leave = await t.press();
    expect(leave.left).toBe(false);
    expect(t.step().view.notice).toBe('changed');
    expect(t.step().view.resultFocus).toBe(1);
    expect((await t.press()).left).toBe(true);
  });

  it('the stopped-on result survives hiding and showing the step', async () => {
    const t = setup(richPage());
    await t.loaded();
    expect(t.stoppedOn.current?.outcome).toBe('presumption');
    t.hide();
    t.sim.page = { ...t.sim.page, outcome: 'no_presumption' };
    t.show();
    await waitFor(() => expect(t.step().view.page?.outcome).toBe('no_presumption'));
    // The second read didn't take the result as the one stopped on
    expect(t.stoppedOn.current?.outcome).toBe('presumption');
    expect((await t.press()).left).toBe(false);
    expect(t.step().view.notice).toBe('changed');
    // Another session starts over from its own first read
    t.hide();
    t.show(2);
    await waitFor(() => expect(t.stoppedOn.current?.sessionId).toBe(2));
    expect(t.stoppedOn.current?.outcome).toBe('no_presumption');
  });

  it("sends no PUT in the not-applies and can't-tell views", async () => {
    const below = { ...meansPage(), applies: false, outcome: 'at_or_below_median' as const };
    const t = setup(below);
    await t.loaded();
    expect(t.step().body).toBeNull();
    expect(t.step().movesOnWithoutSave).toBe(true);
    expect(t.step().canSave).toBe(true);
    expect(t.step().gate).toBeNull();
    await pause(100);
    expect(t.sim.puts).toHaveLength(0);
    // The same result as the one stopped on: it goes
    let left = false;
    act(() => void (left = t.step().mayLeave()));
    expect(left).toBe(true);
    t.unmount();

    const cannotTell = {
      ...meansPage(),
      applies: null,
      applies_gap: 'Enter your income by source on the Income step.',
      outcome: null,
    };
    const u = setup(cannotTell, { stoppedOn: { sessionId: SESSION, outcome: 'presumption' } });
    await u.loaded();
    expect(u.step().body).toBeNull();
    expect(u.step().movesOnWithoutSave).toBe(true);
    await pause(100);
    expect(u.sim.puts).toHaveLength(0);
  });

  it('under applies null a changed stored result does not stop Continue', async () => {
    const cannotTell = {
      ...meansPage(),
      applies: null,
      applies_gap: 'Enter your income by source on the Income step.',
      outcome: null,
    };
    const t = setup(cannotTell, { stoppedOn: { sessionId: SESSION, outcome: 'presumption' } });
    await t.loaded();
    let left = false;
    act(() => void (left = t.step().mayLeave()));
    expect(left).toBe(true);
    expect(t.step().view.notice).toBeNull();
    expect(t.step().view.resultFocus).toBe(0);
    // The result stopped on stays as it was
    expect(t.stoppedOn.current?.outcome).toBe('presumption');
    t.hide();
    // A later read that can say whether the form applies, with the changed result, stops once
    t.sim.page = { ...priyaPage(), outcome: 'no_presumption' };
    t.show();
    await waitFor(() => expect(t.step().view.page?.applies).toBe(true));
    act(() => void (left = t.step().mayLeave()));
    expect(left).toBe(false);
    expect(t.step().view.notice).toBe('changed');
    act(() => void (left = t.step().mayLeave()));
    expect(left).toBe(true);
  });
});
