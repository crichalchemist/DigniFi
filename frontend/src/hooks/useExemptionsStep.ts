/**
 * useExemptionsStep - the Exempt property step's answers, read on show and saved by autosave
 *
 * Schedule C's line 1, the filer's claims, "not claiming", line 3 and Form 101 line 17's estimate,
 * over the exemptions endpoint. The claims, the gaps and the server's refusals are the old page's
 * (ExemptionsPage.tsx), moved here. The pieces useEndpointStep calls (fromReply, refresh, bodyOf
 * and every updater) are pure: React may run them twice.
 *
 * Every PUT of `claims` is the whole list and the server deletes a stored claim missing from it,
 * so a body is only ever built from a list that was read, and a claim with an id is always in it.
 */

import { useCallback, useRef } from 'react';
import { api, APIClientError } from '../api/client';
import { EXEMPTIONS_LINE_17_GAP, EXEMPTIONS_SAVE_FAILED } from '../constants/copy';
import {
  claimAmountError,
  firstExemptionGap,
  type ClaimRow,
} from '../pages/exemptions/exemptionGaps';
import { parseAmount } from '../utils/parseAmount';
import type {
  ExemptionCatalog,
  ExemptionClaim,
  ExemptionItem,
  Exemptions,
  ExemptionsUpdate,
  ExemptState,
} from '../types/api';
import { useEndpointStep, type EndpointStep } from './useEndpointStep';

export type ExemptionsAnswers = Pick<
  Exemptions,
  'line_1' | 'line_3' | 'line_3_1' | 'funds_available' | 'no_claims'
>;

type SentClaim = ExemptionClaim & { _key: string };

export interface ExemptionsBody {
  exemptions: Omit<ExemptionsUpdate, 'claims'> & { claims: SentClaim[] };
}

// The server's refusals of a short description or a typed law Schedule C can't hold, by row key
type FitErrors = Record<string, { description?: true; otherLaw?: true }>;

/** What the step holds: the filer's typing beside what the server last said */
export interface ExemptionsState {
  answers: ExemptionsAnswers;
  claims: ClaimRow[];
  items: ExemptionItem[];
  catalog: ExemptionCatalog | null;
  catalogGap: Exemptions['catalog_gap'];
  fitErrors: FitErrors;
  message: string | null;
}

export interface ExemptionsView {
  state: ExemptionsState | null;
  /** A step nobody has touched says nothing yet */
  started: boolean;
  set: <K extends keyof ExemptionsAnswers>(key: K, value: ExemptionsAnswers[K]) => void;
  addClaim: () => void;
  changeClaim: (next: ClaimRow) => void;
  removeClaim: (key: string) => void;
}

const isRecord = (value: unknown): value is Record<string, unknown> =>
  typeof value === 'object' && value !== null && !Array.isArray(value);

const claimRowOf = (claim: ExemptionClaim): ClaimRow => ({
  _key: `claim-${claim.id}`,
  id: claim.id,
  asset: claim.asset,
  law: claim.law,
  otherLawChosen: claim.law === null && claim.other_law.trim() !== '',
  other_law: claim.other_law,
  amount_kind: claim.amount_kind,
  amount: claim.amount ?? '',
  short_description: claim.short_description ?? '',
  itemGone: claim.item_gone === true,
});

// A claim as the PUT takes it: the typed law only while "Another law" is chosen, an amount only
// under a dollar claim, a shorter description only when the property's name doesn't fit
const claimRequestOf = (row: ClaimRow, items: ExemptionItem[]): ExemptionClaim => {
  const item = items.find((candidate) => candidate.id === row.asset);
  const short = row.short_description.trim();
  // To the cent, as the server takes it: "100.000" goes as "100.00" and "-0" as "0.00". Continue
  // waits while claimAmountError refuses the figure, so it has two places at most here.
  const amount = row.amount_kind === 'dollars' ? parseAmount(row.amount) : undefined;
  return {
    id: row.id,
    asset: row.asset,
    law: row.otherLawChosen ? null : row.law,
    other_law: row.otherLawChosen ? row.other_law.trim() : '',
    amount_kind: row.amount_kind,
    amount: amount === undefined ? null : amount.toFixed(2),
    short_description: item && !item.description_fits && short !== '' ? short : null,
  };
};

// A new row with nothing in it stays out of the body; a stored claim never does
const isEmpty = (row: ClaimRow) =>
  row.id === null &&
  row.asset === null &&
  row.law === null &&
  row.other_law.trim() === '' &&
  row.amount_kind === null &&
  row.amount.trim() === '' &&
  row.short_description.trim() === '';

// A claim as the server takes it, without the browser's own key
const withoutKey = (claim: SentClaim) =>
  Object.fromEntries(Object.entries(claim).filter(([name]) => name !== '_key')) as ExemptionClaim;

const blankClaim = (key: string): ClaimRow => ({
  _key: key,
  id: null,
  asset: null,
  law: null,
  otherLawChosen: false,
  other_law: '',
  amount_kind: null,
  amount: '',
  short_description: '',
  itemGone: false,
});

function fromReply(reply: Exemptions): ExemptionsState {
  return {
    answers: {
      line_1: reply.line_1,
      line_3: reply.line_3,
      line_3_1: reply.line_3_1,
      funds_available: reply.funds_available ?? null,
      no_claims: reply.no_claims,
    },
    claims: reply.claims.map((claim) => claimRowOf(claim)),
    items: reply.items,
    catalog: reply.catalog,
    catalogGap: reply.catalog_gap,
    fitErrors: {},
    message: null,
  };
}

// What the server says anew; the filer's answers and claims stay, and a claim whose property has
// left the list reads as a fresh read gives it: no property, called gone
function refresh(state: ExemptionsState, reply: Exemptions): ExemptionsState {
  return {
    ...state,
    items: reply.items,
    catalog: reply.catalog,
    catalogGap: reply.catalog_gap,
    // A claim with no id was never stored with a property, as the server reads it: it is asked
    // for like a new one, never called gone
    claims: state.claims.map((row) =>
      row.asset !== null && !reply.items.some((item) => item.id === row.asset)
        ? { ...row, asset: null, itemGone: row.id !== null }
        : row
    ),
  };
}

// Every claim goes: the server deletes a stored claim that is missing from the list
function bodyOf(state: ExemptionsState): ExemptionsBody {
  const { answers } = state;
  return {
    exemptions: {
      line_1: answers.line_1,
      line_3: answers.line_3,
      line_3_1: answers.line_3 === 'yes' ? answers.line_3_1 : null,
      funds_available: answers.funds_available,
      no_claims: answers.no_claims,
      claims: state.claims
        .filter((row) => !isEmpty(row))
        .map((row) => ({ _key: row._key, ...claimRequestOf(row, state.items) })),
    },
  };
}

const bodyJson = (state: ExemptionsState) => JSON.stringify(bodyOf(state));

const lawKeysOf = (state: ExemptionsState) =>
  new Set(state.catalog?.laws.map((law) => law.key) ?? []);

// Form 101 line 17's estimate is no Schedule C gap (R-20), so it sits after the page's own
function gateOf(state: ExemptionsState): string | null {
  return (
    firstExemptionGap(state.answers, state.claims, state.items, lawKeysOf(state)) ??
    (state.answers.funds_available === null ? EXEMPTIONS_LINE_17_GAP : null)
  );
}

// An amount the server would refuse, or a box holding part of a number, holds Continue; a blank
// amount saves as null and the gate names it
const refused = (state: ExemptionsState) =>
  state.claims.some((row) => claimAmountError(row) !== undefined || row.amountPartial === true);

// What a reason about a box belongs to: the value that box would send
const boxValue = (row: ClaimRow, items: ExemptionItem[], field: 'description' | 'otherLaw') => {
  const request = claimRequestOf(row, items);
  return field === 'description' ? request.short_description : request.other_law;
};

// An edit clears the save-failed sentence only when it changes what would be sent (R10), and a
// sentence about a box only when what that box would send changes
function edited(before: ExemptionsState, after: ExemptionsState): ExemptionsState {
  const fitErrors: FitErrors = {};
  for (const [key, flags] of Object.entries(before.fitErrors)) {
    const was = before.claims.find((row) => row._key === key);
    const now = after.claims.find((row) => row._key === key);
    if (!was || !now) continue;
    for (const field of ['description', 'otherLaw'] as const) {
      if (
        flags[field] &&
        boxValue(was, before.items, field) === boxValue(now, after.items, field)
      ) {
        fitErrors[key] = { ...fitErrors[key], [field]: true };
      }
    }
  }
  return {
    ...after,
    fitErrors,
    message: bodyJson(before) === bodyJson(after) ? before.message : null,
  };
}

// What a failed save says about the claims sent. The 400 is {claims: {"<index>": {short_description:
// [...], other_law: [...]}}}, the index being the row's place in the list sent. `other` is true
// when the failure says anything else, or names a box the row doesn't show: only the save-failed
// sentence can tell the filer about those.
function readRefusal(
  caught: unknown,
  sent: SentClaim[],
  items: ExemptionItem[]
): { fit: FitErrors; other: boolean } {
  if (!(caught instanceof APIClientError) || caught.statusCode !== 400 || !caught.body) {
    return { fit: {}, other: true };
  }
  const fit: FitErrors = {};
  let other = false;
  for (const [name, value] of Object.entries(caught.body)) {
    if (name !== 'claims' || !isRecord(value)) {
      other = true;
      continue;
    }
    for (const [index, errors] of Object.entries(value)) {
      const row = sent[Number(index)];
      if (row === undefined || !isRecord(errors)) {
        other = true;
        continue;
      }
      const item = items.find((candidate) => candidate.id === row.asset);
      for (const field of Object.keys(errors)) {
        if (field === 'short_description' && item && !item.description_fits) {
          fit[row._key] = { ...fit[row._key], description: true };
        } else if (field === 'other_law' && row.other_law !== '') {
          fit[row._key] = { ...fit[row._key], otherLaw: true };
        } else {
          other = true;
        }
      }
    }
  }
  return { fit, other };
}

export function useExemptionsStep(
  sessionId: number | undefined,
  shown: boolean,
  // Called as a save goes out: the function it returns takes the reply's states, and ignores them
  // when a later request that can set them has gone out since (Q-B)
  beginExemptStates: () => (states: Record<string, ExemptState>) => void
): EndpointStep<ExemptionsBody> & { view: ExemptionsView } {
  const step = useEndpointStep<Exemptions, ExemptionsState, ExemptionsBody>({
    name: 'exemptions',
    sessionId,
    shown,
    get: (id) => api.intake.exemptions.get(id),
    fromReply,
    refresh,
    bodyOf,
  });
  const { edit, patch, beginSave } = step;
  // A new claim's browser-only key, from a counter (no crypto.randomUUID, which plain HTTP lacks)
  const newClaims = useRef(0);

  const set = useCallback(
    <K extends keyof ExemptionsAnswers>(key: K, value: ExemptionsAnswers[K]) =>
      edit((s) =>
        edited(s, {
          ...s,
          answers: {
            ...s.answers,
            [key]: value,
            // Line 3-1 is asked only under line 3's Yes
            ...(key === 'line_3' && value === 'no' ? { line_3_1: null } : {}),
          },
        })
      ),
    [edit]
  );

  const addClaim = useCallback(() => {
    newClaims.current += 1;
    const key = `new-${newClaims.current}`;
    edit((s) =>
      edited(s, {
        ...s,
        claims: [...s.claims, blankClaim(key)],
        answers: { ...s.answers, no_claims: false },
      })
    );
  }, [edit]);

  const changeClaim = useCallback(
    (next: ClaimRow) =>
      edit((s) =>
        edited(s, {
          ...s,
          // The held row's id, not the render's: a reply may have given it one since
          claims: s.claims.map((row) => (row._key === next._key ? { ...next, id: row.id } : row)),
        })
      ),
    [edit]
  );

  const removeClaim = useCallback(
    (key: string) =>
      edit((s) => edited(s, { ...s, claims: s.claims.filter((row) => row._key !== key) })),
    [edit]
  );

  // Rethrows a failure after placing its reasons, so useAutoSave and Continue both see it. A save
  // a newer one has overtaken writes nothing from its reply or its failure.
  const save = async (body: ExemptionsBody): Promise<ExemptionsBody | void> => {
    if (sessionId === undefined) return;
    const mine = beginSave();
    const landExemptStates = beginExemptStates();
    const sent = body.exemptions.claims;
    patch((s) => ({ ...s, fitErrors: {}, message: null }));
    let reply: Exemptions;
    try {
      reply = await api.intake.exemptions.put(sessionId, {
        ...body.exemptions,
        claims: sent.map(withoutKey),
      });
      // The reply lists the claims in the order sent: a different count can't be paired
      if (mine.isNewest() && reply.claims.length !== sent.length) {
        throw new Error('The reply holds a different number of claims than the save sent');
      }
    } catch (caught) {
      const newest = mine.isNewest();
      mine.failed();
      if (newest) {
        const sentByKey = new Map(sent.map((claim) => [claim._key, claim]));
        // A reason goes where it was sent for: a claim that would still send the same short
        // description or typed law. What changed since is sent again or held.
        patch((s) => {
          // Judged on the latest state: the property list may have changed while the save ran
          const { fit, other } = readRefusal(caught, sent, s.items);
          const kept: FitErrors = {};
          for (const [key, flags] of Object.entries(fit)) {
            const was = sentByKey.get(key);
            const row = s.claims.find((candidate) => candidate._key === key);
            if (!was || !row) continue;
            const now = claimRequestOf(row, s.items);
            if (flags.description && now.short_description === was.short_description) {
              kept[key] = { ...kept[key], description: true };
            }
            if (flags.otherLaw && now.other_law === was.other_law) {
              kept[key] = { ...kept[key], otherLaw: true };
            }
          }
          return {
            ...s,
            fitErrors: kept,
            message: other || Object.keys(kept).length === 0 ? EXEMPTIONS_SAVE_FAILED : null,
          };
        });
      }
      throw caught;
    }
    if (!mine.isNewest()) {
      mine.landed(body);
      return;
    }
    // Each id goes into the row with that key, wherever it now sits; a row removed meanwhile gets
    // none. The copy is the body with those ids, built the way bodyOf builds it, so what landed
    // equals what the next body will be and autosave sends nothing more.
    const ids = reply.claims.map((claim) => claim.id);
    const keys = sent.map((claim) => claim._key);
    const copy: ExemptionsBody = {
      exemptions: {
        ...body.exemptions,
        claims: sent.map((claim, i) => ({ ...claim, id: ids[i] })),
      },
    };
    patch((s) => ({
      ...s,
      claims: s.claims.map((row) => {
        const i = keys.indexOf(row._key);
        return i < 0 ? row : { ...row, id: ids[i] };
      }),
    }));
    mine.landed(copy);
    landExemptStates(reply.intention_exempt);
    return copy;
  };

  const state = step.state;
  return {
    read: step.read,
    retry: step.retry,
    saveKey: step.saveKey,
    body: step.body,
    canSave: state === null ? true : !refused(state),
    gate: state === null ? null : gateOf(state),
    save,
    view: {
      state,
      started:
        state !== null &&
        (state.answers.line_1 !== null ||
          state.answers.line_3 !== null ||
          state.answers.funds_available !== null ||
          state.answers.no_claims ||
          state.claims.length > 0),
      set,
      addClaim,
      changeClaim,
      removeClaim,
    },
  };
}
