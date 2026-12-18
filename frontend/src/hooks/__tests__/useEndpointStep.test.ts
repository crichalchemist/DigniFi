import { describe, it, expect, vi } from 'vitest';
import { useLayoutEffect } from 'react';
import { renderHook, act } from '@testing-library/react';
import { useEndpointStep } from '../useEndpointStep';

interface Reply {
  answer: string;
  server: string;
}
interface Body {
  answer: string;
}

/** A `get` the test resolves by hand, one deferred call at a time */
function manualGet() {
  const calls: { resolve: (r: Reply) => void; reject: (e: Error) => void }[] = [];
  const get = vi.fn(
    () =>
      new Promise<Reply>((resolve, reject) => {
        calls.push({ resolve, reject });
      })
  );
  return { get, calls };
}

const original: Reply = { answer: 'original', server: 's1' };

function setup(get: (sessionId: number) => Promise<Reply>) {
  const commits: { read: string; body: Body | null }[] = [];
  const hook = renderHook(
    (props: { shown: boolean; sessionId: number | undefined }) => {
      const step = useEndpointStep<Reply, Reply, Body>({
        name: 'fee',
        sessionId: props.sessionId,
        shown: props.shown,
        get,
        fromReply: (reply) => reply,
        refresh: (held, reply) => ({ ...held, server: reply.server }),
        bodyOf: (state) => ({ answer: state.answer }),
      });
      useLayoutEffect(() => {
        commits.push({ read: step.read, body: step.body });
      });
      return step;
    },
    { initialProps: { shown: true, sessionId: 7 as number | undefined } }
  );
  const show = () => hook.rerender({ shown: true, sessionId: 7 });
  const hide = () => hook.rerender({ shown: false, sessionId: 7 });
  const land = async (call: { resolve: (r: Reply) => void }, reply: Reply) => {
    await act(async () => call.resolve(reply));
  };
  const edit = (answer: string) =>
    act(() => hook.result.current.edit((current) => ({ ...current, answer })));
  return { ...hook, commits, show, hide, land, edit };
}

describe('useEndpointStep', () => {
  it('sends nothing and shows no answers until the first read lands', async () => {
    const { get, calls } = manualGet();
    const t = setup(get);
    expect(t.result.current.read).toBe('pending');
    expect(t.result.current.state).toBeNull();
    expect(t.result.current.body).toBeNull();
    expect(t.result.current.saveKey).toBe('fee:pending');
    expect(get).toHaveBeenCalledWith(7);

    await t.land(calls[0], original);
    expect(t.result.current.read).toBe('done');
    expect(t.result.current.state).toEqual(original);
    expect(t.result.current.body).toEqual({ answer: 'original' });
    expect(t.result.current.saveKey).toBe('fee:1');
  });

  it('a clean return reads again and counts as loaded', async () => {
    const { get, calls } = manualGet();
    const t = setup(get);
    await t.land(calls[0], original);
    t.hide();
    t.show();
    expect(t.result.current.read).toBe('pending');
    expect(t.result.current.body).toBeNull();
    await t.land(calls[1], { answer: 'changed elsewhere', server: 's2' });
    expect(t.result.current.read).toBe('done');
    expect(t.result.current.state).toEqual({ answer: 'changed elsewhere', server: 's2' });
    expect(t.result.current.saveKey).toBe('fee:2');
  });

  it('typing not yet saved survives leaving and coming back', async () => {
    const { get, calls } = manualGet();
    const t = setup(get);
    await t.land(calls[0], original);
    t.edit('typed');
    t.hide();
    t.show();
    expect(t.result.current.read).toBe('done');
    expect(t.result.current.body).toEqual({ answer: 'typed' });
    await t.land(calls[1], { answer: 'older', server: 's2' });
    expect(t.result.current.state).toEqual({ answer: 'typed', server: 's2' });
    expect(t.result.current.saveKey).toBe('fee:1');
  });

  it('a read that started before an edit never replaces it', async () => {
    const { get, calls } = manualGet();
    const t = setup(get);
    await t.land(calls[0], original);
    t.hide();
    t.show();
    expect(t.result.current.read).toBe('pending');
    t.edit('typed while reading');
    await t.land(calls[1], { answer: 'older', server: 's2' });
    expect(t.result.current.state).toEqual({ answer: 'typed while reading', server: 's2' });
    expect(t.result.current.read).toBe('done');
    expect(t.result.current.saveKey).toBe('fee:1');
  });

  it('a read that raced a save in flight never brings the older answers back', async () => {
    const { get, calls } = manualGet();
    const t = setup(get);
    await t.land(calls[0], original);
    t.edit('typed');
    let save!: ReturnType<typeof t.result.current.beginSave>;
    act(() => {
      save = t.result.current.beginSave();
    });
    t.hide();
    t.show();
    expect(t.result.current.read).toBe('done');
    act(() => save.landed({ answer: 'typed' }));
    await t.land(calls[1], original);
    expect(t.result.current.state).toEqual({ answer: 'typed', server: 's1' });
    expect(t.result.current.saveKey).toBe('fee:1');
  });

  it('only the newest save marks typing as saved', async () => {
    const { get, calls } = manualGet();
    const t = setup(get);
    await t.land(calls[0], original);
    t.edit('a');
    let first!: ReturnType<typeof t.result.current.beginSave>;
    let second!: ReturnType<typeof t.result.current.beginSave>;
    act(() => {
      first = t.result.current.beginSave();
    });
    t.edit('b');
    act(() => {
      second = t.result.current.beginSave();
    });
    expect(first.isNewest()).toBe(false);
    expect(second.isNewest()).toBe(true);

    // The older save lands while the newer is still on its way: typing is not saved
    act(() => first.landed({ answer: 'a' }));
    t.hide();
    t.show();
    expect(t.result.current.read).toBe('done');
    await t.land(calls[1], original);
    expect(t.result.current.state?.answer).toBe('b');

    // The newer lands, then the older again: the newer's copy stays the saved one
    act(() => second.landed({ answer: 'b' }));
    act(() => first.landed({ answer: 'a' }));
    t.hide();
    t.show();
    expect(t.result.current.read).toBe('pending');
    await t.land(calls[2], { answer: 'from server', server: 's3' });
    expect(t.result.current.state?.answer).toBe('from server');
  });

  it('a save that failed leaves its typing unsaved', async () => {
    const { get, calls } = manualGet();
    const t = setup(get);
    await t.land(calls[0], original);
    t.edit('typed');
    let save!: ReturnType<typeof t.result.current.beginSave>;
    act(() => {
      save = t.result.current.beginSave();
    });
    act(() => save.failed());
    t.hide();
    t.show();
    expect(t.result.current.read).toBe('done');
    expect(t.result.current.body).toEqual({ answer: 'typed' });
  });

  it('an answer changed and changed back is not unsaved typing', async () => {
    const { get, calls } = manualGet();
    const t = setup(get);
    await t.land(calls[0], original);
    t.edit('typed');
    t.edit('original');
    t.hide();
    t.show();
    expect(t.result.current.read).toBe('pending');
    await t.land(calls[1], { answer: 'new', server: 's2' });
    expect(t.result.current.state).toEqual({ answer: 'new', server: 's2' });
    expect(t.result.current.saveKey).toBe('fee:2');
  });

  it('the first render of a second visit is already pending', async () => {
    const { get, calls } = manualGet();
    const t = setup(get);
    await t.land(calls[0], original);
    t.hide();
    t.commits.length = 0;
    t.show();
    expect(t.commits.length).toBeGreaterThan(0);
    for (const commit of t.commits) {
      expect(commit.read).toBe('pending');
      expect(commit.body).toBeNull();
    }
  });

  it('a failed read offers retry', async () => {
    const { get, calls } = manualGet();
    const t = setup(get);
    await act(async () => calls[0].reject(new Error('down')));
    expect(t.result.current.read).toBe('failed');
    expect(t.result.current.body).toBeNull();
    expect(t.result.current.state).toBeNull();

    act(() => t.result.current.retry());
    expect(t.result.current.read).toBe('pending');
    expect(get).toHaveBeenCalledTimes(2);
    await t.land(calls[1], original);
    expect(t.result.current.read).toBe('done');
    expect(t.result.current.state).toEqual(original);
  });

  it('a failed read with unsaved typing leaves the step usable', async () => {
    const { get, calls } = manualGet();
    const t = setup(get);
    await t.land(calls[0], original);
    t.edit('typed');
    t.hide();
    t.show();
    await act(async () => calls[1].reject(new Error('down')));
    expect(t.result.current.read).toBe('done');
    expect(t.result.current.body).toEqual({ answer: 'typed' });
  });

  it('a failed read after a clean visit sends nothing', async () => {
    const { get, calls } = manualGet();
    const t = setup(get);
    await t.land(calls[0], original);
    t.hide();
    t.show();
    await act(async () => calls[1].reject(new Error('down')));
    expect(t.result.current.read).toBe('failed');
    expect(t.result.current.body).toBeNull();
  });

  it('a read that lands after leaving writes nothing', async () => {
    const { get, calls } = manualGet();
    const t = setup(get);
    t.hide();
    await t.land(calls[0], original);
    expect(t.result.current.state).toBeNull();
    expect(t.result.current.saveKey).toBe('fee:pending');
  });

  it('answers held for one session are dropped when the session changes', async () => {
    const { get, calls } = manualGet();
    const t = setup(get);
    await t.land(calls[0], original);
    t.edit('typed');
    t.rerender({ shown: true, sessionId: 8 });
    expect(t.result.current.read).toBe('pending');
    expect(t.result.current.state).toBeNull();
    expect(get).toHaveBeenLastCalledWith(8);
    await t.land(calls[1], { answer: 'other session', server: 'x' });
    expect(t.result.current.state).toEqual({ answer: 'other session', server: 'x' });
  });

  it('reads nothing without a session', () => {
    const { get } = manualGet();
    const t = setup(get);
    t.rerender({ shown: true, sessionId: undefined });
    expect(get).toHaveBeenCalledTimes(1);
    expect(t.result.current.read).toBe('pending');
  });

  it('keeps its functions the same between renders', async () => {
    const { get, calls } = manualGet();
    const t = setup(get);
    await t.land(calls[0], original);
    const first = t.result.current;
    t.edit('typed');
    t.hide();
    t.show();
    const later = t.result.current;
    expect(later.retry).toBe(first.retry);
    expect(later.edit).toBe(first.edit);
    expect(later.patch).toBe(first.patch);
    expect(later.beginSave).toBe(first.beginSave);
  });

  it('a patch changes the answers without counting as typing', async () => {
    const { get, calls } = manualGet();
    const t = setup(get);
    await t.land(calls[0], original);
    act(() => t.result.current.patch((current) => ({ ...current, server: 'ids' })));
    t.hide();
    t.show();
    expect(t.result.current.read).toBe('pending');
  });

  it('a cancelled read writes nothing and the one after it lands, as when an effect runs twice', async () => {
    const { get, calls } = manualGet();
    const t = setup(get);
    t.hide();
    t.show();
    expect(calls.length).toBe(2);
    await t.land(calls[0], { answer: 'cancelled', server: 'c' });
    expect(t.result.current.state).toBeNull();
    await t.land(calls[1], original);
    expect(t.result.current.state).toEqual(original);
  });
});
