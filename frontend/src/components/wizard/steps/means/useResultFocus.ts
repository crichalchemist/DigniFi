import { useEffect, useRef } from 'react';

/**
 * A ref for the result block, which takes focus whenever the counter goes up (a press that
 * brought a new result, or stopped on one). Not on mount: opening the step moves no focus.
 */
export function useResultFocus(counter: number) {
  const resultRef = useRef<HTMLElement>(null);
  const last = useRef(counter);
  useEffect(() => {
    if (counter === last.current) return;
    last.current = counter;
    resultRef.current?.focus();
  }, [counter]);
  return resultRef;
}
