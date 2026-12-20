/**
 * A stand-in for the wizard around a step that reads its own endpoint: the step's hook and
 * component with the real useAutoSave, wired as the wizard wires them. The layout's Continue
 * waits for the read, `canSave` and the step's `gate`, saves with `saveNow` and then says it
 * moved on; two buttons hide and show the step, as leaving and coming back to it do. Mock only
 * the network (MSW).
 */

import { useState, type ComponentType } from 'react';
import { render } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { useAutoSave } from '../hooks/useAutoSave';
import type { EndpointStep } from '../hooks/useEndpointStep';

const SESSION_ID = 1;

interface StepProps<Step> {
  step: Step;
  onGoToStep: (key: string) => void;
}

// eslint-disable-next-line react-refresh/only-export-components
function Harness<Body, Step extends EndpointStep<Body>>({
  useStep,
  Component,
  goneTo,
}: {
  useStep: (sessionId: number | undefined, shown: boolean) => Step;
  Component: ComponentType<StepProps<Step>>;
  goneTo: string[];
}) {
  const [shown, setShown] = useState(true);
  const [movedOn, setMovedOn] = useState(false);
  const step = useStep(SESSION_ID, shown);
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
          <Component step={step} onGoToStep={(key) => goneTo.push(key)} />
        </main>
      )}
      <button
        type="button"
        disabled={step.read !== 'done' || !step.canSave || step.gate !== null}
        onClick={async () => {
          if (await saveNow()) setMovedOn(true);
        }}
      >
        Continue
      </button>
      {movedOn && <p>moved on</p>}
    </>
  );
}

/** Mounts a step's hook and component as the wizard will. `goneTo` lists each `onGoToStep` key. */
export function renderEndpointStep<Body, Step extends EndpointStep<Body>>(
  useStep: (sessionId: number | undefined, shown: boolean) => Step,
  Component: ComponentType<StepProps<Step>>
) {
  const goneTo: string[] = [];
  const result = render(
    <MemoryRouter>
      <Harness<Body, Step> useStep={useStep} Component={Component} goneTo={goneTo} />
    </MemoryRouter>
  );
  return { ...result, goneTo };
}
