/**
 * A stand-in for the wizard around a step that reads its own endpoint: the step's hook and
 * component with the real useAutoSave, wired as the wizard wires them. The layout's Continue
 * waits for the read, `canSave` and the step's `gate`, saves with `saveNow` and then says it
 * moved on; two buttons hide and show the step, as leaving and coming back to it do. A step that
 * has `movesOnWithoutSave` moves on with no save while it says so, and one that has `mayLeave`
 * moves on only when `mayLeave` says yes: after the save, or with no save when the step has no
 * questions, as the wizard asks them. Mock only the network (MSW).
 */

import { useRef, useState, type ComponentType, type MutableRefObject } from 'react';
import { render } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { useAutoSave } from '../hooks/useAutoSave';
import type { EndpointStep } from '../hooks/useEndpointStep';
import type { MeansStoppedOn } from '../hooks/useMeansTestStep';

const SESSION_ID = 1;

interface StepProps<Step> {
  step: Step;
  onGoToStep: (key: string) => void;
  /** For a step that brings one control into view when it opens (the Means test step's line 43) */
  focusLine43: boolean;
  onLine43Focused: () => void;
}

/** What a step may add to the common interface: the wizard's two questions about Continue */
type LeavingStep = { movesOnWithoutSave?: boolean; mayLeave?: () => boolean };

// eslint-disable-next-line react-refresh/only-export-components
function Harness<Body, Step extends EndpointStep<Body> & LeavingStep>({
  useStep,
  Component,
  goneTo,
  focusLine43,
}: {
  useStep: (
    sessionId: number | undefined,
    shown: boolean,
    stoppedOn: MutableRefObject<MeansStoppedOn | null>
  ) => Step;
  Component: ComponentType<StepProps<Step>>;
  goneTo: string[];
  focusLine43: boolean;
}) {
  const [shown, setShown] = useState(true);
  const [movedOn, setMovedOn] = useState(false);
  const [focusPending, setFocusPending] = useState(focusLine43);
  // The wizard's ref of the result the filer last stopped on (a step that has none ignores it)
  const stoppedOn = useRef<MeansStoppedOn | null>(null);
  const step = useStep(SESSION_ID, shown, stoppedOn);
  const { saveNow } = useAutoSave({
    data: step.body,
    dataKey: step.saveKey,
    onSave: async (data) => (data === null ? undefined : step.save(data)),
    enabled: step.read === 'done' && step.canSave && step.body !== null,
  });

  return (
    <>
      <button type="button" onClick={() => setShown(false)}>
        Hide step
      </button>
      <button type="button" onClick={() => setShown(true)}>
        Show step
      </button>
      {shown && (
        <main>
          <Component
            step={step}
            onGoToStep={(key) => goneTo.push(key)}
            focusLine43={focusPending}
            onLine43Focused={() => setFocusPending(false)}
          />
        </main>
      )}
      <button
        type="button"
        disabled={step.read !== 'done' || !step.canSave || step.gate !== null}
        onClick={async () => {
          if (step.movesOnWithoutSave) {
            if (step.mayLeave && !step.mayLeave()) return;
            setMovedOn(true);
            return;
          }
          if (!(await saveNow())) return;
          if (step.mayLeave && !step.mayLeave()) return;
          setMovedOn(true);
        }}
      >
        Continue
      </button>
      {movedOn && <p>moved on</p>}
    </>
  );
}

/**
 * Mounts a step's hook and component as the wizard will. `goneTo` lists each `onGoToStep` key.
 * `focusLine43` is the wizard's request to bring line 43 into view once the step opens.
 */
export function renderEndpointStep<Body, Step extends EndpointStep<Body> & LeavingStep>(
  useStep: (
    sessionId: number | undefined,
    shown: boolean,
    stoppedOn: MutableRefObject<MeansStoppedOn | null>
  ) => Step,
  Component: ComponentType<StepProps<Step>>,
  options: { focusLine43?: boolean } = {}
) {
  const goneTo: string[] = [];
  const result = render(
    <MemoryRouter>
      <Harness<Body, Step>
        useStep={useStep}
        Component={Component}
        goneTo={goneTo}
        focusLine43={options.focusLine43 ?? false}
      />
    </MemoryRouter>
  );
  return { ...result, goneTo };
}
