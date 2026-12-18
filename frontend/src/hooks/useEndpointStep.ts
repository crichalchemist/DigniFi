/**
 * useEndpointStep - the timing rules for a wizard step whose answers have an endpoint of their own
 *
 * The step is read each time it is shown, so typing is never lost and unread or stale answers
 * are never sent. A read replaces what the step holds only if the filer has typed nothing
 * unsaved; otherwise the server's parts are merged in and the typing stays.
 *
 * "Unsaved typing" is the body, as JSON, differing from the last copy loaded or landed, or a save
 * being in flight. It is judged by value, not by counting edits: useAutoSave skips a body equal
 * to its saved copy, so counting would stick on an answer changed and changed back.
 */

import { useState, useEffect, useRef, useCallback, useMemo } from 'react';

export type StepRead = 'pending' | 'done' | 'failed';

/** What the wizard needs from a step whose answers have an endpoint of their own */
export interface EndpointStep<Body> {
  read: StepRead;
  retry: () => void;
  saveKey: string; // useAutoSave's dataKey
  body: Body | null; // null: nothing to send
  canSave: boolean; // false while a box holds what the server would refuse
  gate: string | null; // what Continue waits for beyond canSave
  save: (body: Body) => Promise<Body | void>; // rethrows a failure, after placing its reasons
}

interface Held<State> {
  sessionId: number | undefined;
  shown: boolean;
  read: StepRead;
  state: State | null;
  /** How many reads have replaced the state: it counts as loaded, not as an edit. Never reset, so a save key is never reused */
  loads: number;
  /** Goes up each time the hook starts over for another session: a save begun earlier is dead */
  epoch: number;
  /** The highest save number whose copy has landed */
  landedSave: number;
  /** The last body loaded or landed, as JSON */
  saved: string | null;
  inFlight: number;
  /** The newest save begun */
  newest: number;
  /** Goes up with every edit and every save begun, so a read can tell nothing happened since */
  touched: number;
  attempt: number;
}

function fresh<State>(sessionId: number | undefined, before?: Held<State>): Held<State> {
  return {
    sessionId,
    shown: false,
    read: 'pending',
    state: null,
    loads: before?.loads ?? 0,
    epoch: (before?.epoch ?? 0) + 1,
    landedSave: 0,
    saved: null,
    inFlight: 0,
    newest: 0,
    touched: 0,
    attempt: 0,
  };
}

function hasUnsavedTyping<State, Body>(held: Held<State>, bodyOf: (state: State) => Body | null) {
  if (held.inFlight > 0) return true;
  return held.state !== null && JSON.stringify(bodyOf(held.state)) !== held.saved;
}

export function useEndpointStep<Reply, State, Body>(options: {
  name: string;
  sessionId: number | undefined;
  shown: boolean;
  get: (sessionId: number) => Promise<Reply>;
  fromReply: (reply: Reply) => State;
  refresh: (held: State, reply: Reply) => State;
  bodyOf: (state: State) => Body | null;
}) {
  const { name, sessionId, shown, bodyOf } = options;
  const [held, setHeld] = useState<Held<State>>(() => fresh<State>(sessionId));

  // The wizard calls this on every render, so the latest options live in a ref for the callbacks
  const optionsRef = useRef(options);
  const heldRef = useRef(held);
  const newestSaveRef = useRef(0);
  useEffect(() => {
    optionsRef.current = options;
    heldRef.current = held;
  });

  // What was held belongs to another session: start over
  if (held.sessionId !== sessionId) {
    setHeld(fresh<State>(sessionId, held));
  } else if (held.shown !== shown) {
    // Adjusted while rendering, so the first render of a visit already says pending
    setHeld({
      ...held,
      shown,
      read: shown ? (hasUnsavedTyping(held, bodyOf) ? 'done' : 'pending') : held.read,
    });
  }

  useEffect(() => {
    if (!shown || sessionId === undefined) return;
    const { get, fromReply, refresh, bodyOf: bodyOfNow } = optionsRef.current;
    const started = heldRef.current;
    const startedUnsaved = hasUnsavedTyping(started, bodyOfNow);
    const mark = started.touched;
    let cancelled = false;

    get(sessionId).then(
      (reply) => {
        if (cancelled) return;
        setHeld((h) => {
          if (h.state === null || (!startedUnsaved && h.touched === mark)) {
            const state = fromReply(reply);
            return {
              ...h,
              state,
              loads: h.loads + 1,
              saved: JSON.stringify(bodyOfNow(state)),
              read: 'done',
            };
          }
          return { ...h, state: refresh(h.state, reply), read: 'done' };
        });
      },
      () => {
        if (cancelled) return;
        setHeld((h) => ({
          ...h,
          read: h.read === 'done' || hasUnsavedTyping(h, bodyOfNow) ? 'done' : 'failed',
        }));
      }
    );
    return () => {
      cancelled = true;
    };
  }, [shown, sessionId, held.attempt]);

  const retry = useCallback(() => {
    setHeld((h) => ({
      ...h,
      attempt: h.attempt + 1,
      read: h.read === 'failed' ? 'pending' : h.read,
    }));
  }, []);

  const edit = useCallback((change: (current: State) => State) => {
    setHeld((h) =>
      h.state === null ? h : { ...h, state: change(h.state), touched: h.touched + 1 }
    );
  }, []);

  const patch = useCallback((change: (current: State) => State) => {
    setHeld((h) => (h.state === null ? h : { ...h, state: change(h.state) }));
  }, []);

  const beginSave = useCallback(() => {
    const mine = ++newestSaveRef.current;
    const epoch = heldRef.current.epoch;
    let finished = false;
    setHeld((h) =>
      h.epoch !== epoch
        ? h
        : { ...h, inFlight: h.inFlight + 1, newest: mine, touched: h.touched + 1 }
    );
    const finish = (change: (h: Held<State>) => Held<State>) => {
      if (finished) return;
      finished = true;
      setHeld((h) => (h.epoch !== epoch ? h : change({ ...h, inFlight: h.inFlight - 1 })));
    };
    return {
      // The newest begun, and not begun before the hook started over for another session
      isNewest: () => newestSaveRef.current === mine && heldRef.current.epoch === epoch,
      // The copy is the saved one when this save is newer than the last that landed
      landed: (copy: Body) =>
        finish((h) =>
          mine > h.landedSave ? { ...h, saved: JSON.stringify(copy), landedSave: mine } : h
        ),
      failed: () => finish((h) => h),
    };
  }, []);

  const sending = held.shown && held.read === 'done';
  const bodyNow = sending && held.state !== null ? bodyOf(held.state) : null;
  // The same object while its JSON is unchanged: useAutoSave's effect depends on its identity,
  // and a new one every render would send a refused save again every debounce
  const bodyJson = JSON.stringify(bodyNow);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  const body = useMemo(() => bodyNow, [bodyJson]);
  return {
    read: held.read,
    retry,
    saveKey: held.state === null ? `${name}:pending` : `${name}:${held.loads}`,
    state: held.state,
    body,
    edit,
    patch,
    beginSave,
  };
}
