/**
 * useMeansTestStep - the Means test step's answers, read on show and saved by autosave
 *
 * Form 122A-2's questions, over the means-test endpoint. The old page's rules moved
 * here: what a save sends, how its reply is taken, how a refusal is placed, and whether Continue
 * may leave (a gap, or a result that changed under the filer). The pieces useEndpointStep calls
 * (fromReply, refresh, bodyOf) are pure: React may run them twice.
 *
 * The result the filer last stopped on is not this hook's state, which a read replaces: the wizard
 * holds it per session in a ref it passes in (P1). Only `mayLeave` updates it (P2).
 */

import { useCallback, useEffect, useRef, useState, type MutableRefObject } from 'react';
import { api } from '../api/client';
import { firstMeansGap } from '../pages/meansTest/meansTestGaps';
import {
  aboveLine43,
  adoptRefs,
  fromReply as pageFromReply,
  gapStateOf,
  toPutBody,
  withGoneSpouseVehiclesAsNew,
  withLatestIntake,
  withSentRefs,
  type PageState,
} from '../pages/meansTest/pageState';
import { namesARowThatHasGone, readRefusal } from '../pages/meansTest/refusals';
import type { MeansPage, MeansTestUpdate } from '../types/api';
import { useEndpointStep, type EndpointStep } from './useEndpointStep';

export interface MeansTestBody {
  means_test: MeansTestUpdate;
}

/** The result the filer last stopped on, in one session (P1) */
export interface MeansStoppedOn {
  sessionId: number;
  outcome: string | null;
}

type Notice = 'changed' | 'updated';

/** What the step holds: the server's reply, the filer's answers over it, and what to say about them */
interface MeansStepState {
  page: MeansPage;
  state: PageState;
  /** What sits above line 43 as last loaded or landed: line 43's arithmetic is true of it */
  savedAbove: string;
  fieldErrors: Record<string, string>;
  notice: Notice | null;
  saveFailed: boolean;
  /** Continue has been pressed and went through a save: a gap may be shown for an empty step */
  pressed: boolean;
}

export interface MeansStepView {
  /** The session the step reads and saves (line 43's polish request names it) */
  sessionId: number | undefined;
  /** Null until the read lands */
  page: MeansPage | null;
  state: PageState | null;
  /** A change to the answers: it also takes the last reply's gap and notice off the screen */
  edit: (change: (current: PageState) => PageState) => void;
  fieldErrors: Record<string, string>;
  clearFieldError: (key: string) => void;
  setFieldError: (key: string, message: string) => void;
  notice: Notice | null;
  saveFailed: boolean;
  /** A press has been made: a step nobody began says nothing about a gap until then */
  pressed: boolean;
  savedAbove: string | null;
  /** Goes up when the result should take focus: the component focuses it */
  resultFocus: number;
  /** A `new-<n>` for a spouse row, never used twice */
  nextKey: () => string;
}

const NO_ERRORS: Record<string, string> = {};

/** The parts of the reply the server owns: what a save or a read takes whatever the filer typed */
function serverParts(page: MeansPage, reply: MeansPage): MeansPage {
  return {
    ...page,
    applies: reply.applies,
    applies_gap: reply.applies_gap,
    married_together: reply.married_together,
    debts: reply.debts,
    vehicles: reply.vehicles,
    amounts_owed_loans: reply.amounts_owed_loans,
    debt_lines: reply.debt_lines,
    information: reply.information,
    outcome: reply.outcome,
    family_size: reply.family_size,
    tables_gap: reply.tables_gap,
    open_on: reply.open_on,
    gap: reply.gap,
    debts_answered_on: reply.debts_answered_on,
  };
}

/** A body only while the form applies: otherwise the step has no questions and nothing to send */
function bodyOf(held: { page: MeansPage; state: PageState }): MeansTestBody | null {
  return held.page.applies === true
    ? { means_test: toPutBody(withSentRefs(held.page, held.state)) }
    : null;
}

export function useMeansTestStep(
  sessionId: number | undefined,
  shown: boolean,
  stoppedOn: MutableRefObject<MeansStoppedOn | null>
): EndpointStep<MeansTestBody> & {
  view: MeansStepView;
  movesOnWithoutSave: boolean;
  mayLeave: () => boolean;
} {
  const [resultFocus, setResultFocus] = useState(0);
  // One counter for every list a row is added to, so a `new-<n>` is never used twice
  const newRows = useRef(0);
  const nextKey = useCallback(() => {
    newRows.current += 1;
    return `new-${newRows.current}`;
  }, []);

  const step = useEndpointStep<MeansPage, MeansStepState, MeansTestBody>({
    name: 'means_test',
    sessionId,
    shown,
    // The first read of a session is the result the filer starts from (P1)
    get: (id) =>
      api.intake.meansTest.get(id).then((reply) => {
        if (stoppedOn.current === null || stoppedOn.current.sessionId !== id) {
          stoppedOn.current = { sessionId: id, outcome: reply.outcome };
        }
        return reply;
      }),
    fromReply: (reply) => ({
      page: reply,
      state: pageFromReply(reply),
      savedAbove: aboveLine43(pageFromReply(reply)),
      fieldErrors: NO_ERRORS,
      notice: null,
      saveFailed: false,
      pressed: false,
    }),
    // A read over unsaved typing: the typing stays over the server's latest intake
    refresh: (held, reply) => ({
      ...held,
      page: serverParts(held.page, reply),
      state: withGoneSpouseVehiclesAsNew(withLatestIntake(held.state, reply), reply, nextKey),
      savedAbove: aboveLine43(pageFromReply(reply)),
    }),
    bodyOf,
  });
  const { beginSave, patch } = step;

  // The latest page and answers, kept in step with what the hook holds. `save` sets it before it
  // resolves, since React may not have rendered the save's reply when the wizard asks `mayLeave`.
  const held = step.state;
  const latest = useRef<{ page: MeansPage; state: PageState } | null>(null);
  useEffect(() => {
    latest.current = held === null ? null : { page: held.page, state: held.state };
  });

  const edit = useCallback(
    (change: (current: PageState) => PageState) =>
      step.edit((s) => ({
        ...s,
        state: change(s.state),
        // The last reply's gap and notice describe answers the filer has now changed
        page: s.page.gap === null ? s.page : { ...s.page, gap: null },
        notice: null,
      })),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [step.edit]
  );
  const clearFieldError = useCallback(
    (key: string) =>
      patch((s) => {
        const { [key]: gone, ...rest } = s.fieldErrors;
        void gone;
        return { ...s, fieldErrors: rest };
      }),
    [patch]
  );
  const setFieldError = useCallback(
    (key: string, message: string) =>
      patch((s) => ({ ...s, fieldErrors: { ...s.fieldErrors, [key]: message } })),
    [patch]
  );

  // A refused save, placed as the page placed it (readRefusal); a 400 naming a row that has gone
  // reads the step again and keeps the typing
  const place = async (
    caught: unknown,
    sent: PageState,
    page: MeansPage,
    id: number,
    mine: { isNewest: () => boolean }
  ) => {
    const { fields, other } = readRefusal(caught, sent, page);
    patch((s) => ({ ...s, fieldErrors: fields }));
    if (namesARowThatHasGone(caught)) {
      try {
        const reply = await api.intake.meansTest.get(id);
        // A newer save went out while this read was out: its reply is the later word
        if (!mine.isNewest()) return;
        const now = latest.current;
        if (now === null) return;
        const merged = {
          page: serverParts(now.page, reply),
          state: withGoneSpouseVehiclesAsNew(withLatestIntake(now.state, reply), reply, nextKey),
        };
        latest.current = merged;
        patch((s) => ({
          ...s,
          ...merged,
          savedAbove: aboveLine43(pageFromReply(reply)),
          notice: 'updated',
        }));
      } catch {
        if (mine.isNewest()) patch((s) => ({ ...s, saveFailed: true }));
      }
      return;
    }
    if (other || Object.keys(fields).length === 0) patch((s) => ({ ...s, saveFailed: true }));
  };

  const save = async (body: MeansTestBody): Promise<MeansTestBody | void> => {
    const before = latest.current;
    // No body, no questions: nothing to send
    if (body === null || sessionId === undefined || before === null) return;
    // The controls hold still while a press saves, so this is what the body was built from
    const { page, state: sent } = before;
    const mine = beginSave();
    patch((s) => ({ ...s, fieldErrors: NO_ERRORS, saveFailed: false }));
    let reply: MeansPage;
    try {
      reply = await api.intake.meansTest.put(sessionId, body.means_test);
    } catch (caught) {
      const newest = mine.isNewest();
      mine.failed();
      if (newest) await place(caught, sent, page, sessionId, mine);
      throw caught;
    }
    if (!mine.isNewest()) {
      // An older reply takes nothing: its ids, outcome and server parts are already out of date
      mine.landed(body);
      return;
    }
    // The reply is the GET body: the intake as it stands now, so a debt added elsewhere is asked.
    // The landed copy is what the server holds. The held state also keeps what was typed since the
    // save went out, so an id taken by position reaches a row wherever it now sits.
    const now = latest.current ?? before;
    const landedPage = serverParts(now.page, reply);
    const landedState = withLatestIntake(adoptRefs(sent, sent, reply), reply);
    const copy = bodyOf({ page: landedPage, state: landedState });
    latest.current = {
      page: landedPage,
      state: withLatestIntake(adoptRefs(now.state, sent, reply), reply),
    };
    patch((s) => ({
      ...s,
      page: serverParts(s.page, reply),
      state: withLatestIntake(adoptRefs(s.state, sent, reply), reply),
      savedAbove: aboveLine43(landedState),
    }));
    // A reply that says the form no longer applies has no body to hold: null is what bodyOf gives,
    // and returning it as well makes useAutoSave keep the same copy as the one landed here
    mine.landed(copy as MeansTestBody);
    return copy as MeansTestBody;
  };

  /**
   * Whether Continue may leave (P2), asked right after a save went through, or with no save when
   * the step has no questions. A changed result takes focus at once; under an open gap the filer
   * stays and the result stopped on stays as it was; otherwise a changed result stops once.
   */
  const mayLeave = () => {
    const now = latest.current;
    if (now === null || sessionId === undefined) return true;
    const { page, state } = now;
    // R10: with the form's applicability unknown the view shows no result, and the stored outcome
    // is not one worked out now, so there is nothing to stop on and no gap to hold
    if (page.applies === null) {
      patch((s) => ({ ...s, pressed: true, notice: null }));
      return true;
    }
    const differs = stoppedOn.current !== null && page.outcome !== stoppedOn.current.outcome;
    if (differs) setResultFocus((count) => count + 1);
    const gap =
      page.applies === true &&
      (firstMeansGap(gapStateOf(page, state)) !== null || page.gap !== null);
    // A press clears the last notice; only a stop on a changed result sets one
    const stops = differs && !gap;
    patch((s) => ({ ...s, pressed: true, notice: stops ? 'changed' : null }));
    if (stops) stoppedOn.current = { sessionId, outcome: page.outcome };
    return !gap && !stops;
  };

  const state = step.state;
  return {
    read: step.read,
    retry: step.retry,
    saveKey: step.saveKey,
    body: step.body,
    canSave: step.read === 'done',
    gate: null,
    save,
    movesOnWithoutSave: step.read === 'done' && state !== null && state.page.applies !== true,
    mayLeave,
    view: {
      sessionId,
      page: state?.page ?? null,
      state: state?.state ?? null,
      edit,
      fieldErrors: state?.fieldErrors ?? NO_ERRORS,
      clearFieldError,
      setFieldError,
      notice: state?.notice ?? null,
      saveFailed: state?.saveFailed ?? false,
      pressed: state?.pressed ?? false,
      savedAbove: state?.savedAbove ?? null,
      resultFocus,
      nextKey,
    },
  };
}
