/**
 * useFilingFeeStep - the Filing fee step's answers, read on show and saved by autosave
 *
 * Form 101 line 8, Form 103A's schedule and Form 103B's questions, over the filing-fee endpoint.
 * The body, the held rows, the server's refusals and "filed and unchanged" are the old page's
 * (FilingFeePage.tsx), moved here. The pieces useEndpointStep calls (fromReply, refresh, bodyOf and
 * every updater) are pure: React may run them twice.
 */

import { useCallback, useRef } from 'react';
import { api, APIClientError } from '../api/client';
import { FEE_CHOICE_MISSING, FEE_SAVE_FAILED } from '../constants/copy';
import type { FilingFee } from '../types/api';
import type { ServerGaps } from '../pages/filingFee/InstallmentRows';
import { paymentAmountError, paymentLinesBody } from '../pages/filingFee/PaymentLines';
import {
  scheduleGaps,
  sentInstallments,
  type InstallmentRow,
} from '../pages/filingFee/installmentGaps';
import { useEndpointStep, type EndpointStep } from './useEndpointStep';

// The filer's answers; the information, the fee and the day are the server's and never sent
export type FilingFeeAnswers = Omit<
  FilingFee,
  'information' | 'information_gap' | 'fee' | 'fill_date' | 'form_103a_filed'
>;

// Form 103B lines 17-19's "How much" boxes, which a 400 can name
export type AmountKey = 'paid_amount' | 'promised_amount' | 'someone_paid_amount';
const AMOUNT_KEYS: AmountKey[] = ['paid_amount', 'promised_amount', 'someone_paid_amount'];
type AmountErrors = Partial<Record<AmountKey, string>>;

// 103B lines 4, 7 and 9: the answer, and the text its Yes asks for
const WAIVER_TEXTS = [
  ['income_change_answer', 'income_change_explanation'],
  ['others_covered_answer', 'others_covered_who'],
  ['expense_change_answer', 'expense_change_explanation'],
] as const;

const NO_SERVER_GAPS: ServerGaps = { byKey: {}, total: [] };

export interface FilingFeeBody {
  filing_fee: Partial<FilingFeeAnswers>;
  /** The screen row of each payment sent, so a 400's reasons find their rows */
  keys: string[];
}

/** What the step holds: the filer's typing beside what the server last said */
export interface FilingFeeState {
  answers: FilingFeeAnswers;
  information: FilingFee['information'];
  informationGap: FilingFee['information_gap'];
  // The fee in force and the day the server checks the schedule against (R-32)
  fee: FilingFee['fee'];
  fillDate: string;
  rows: InstallmentRow[];
  // The rows as they loaded, and whether Form 103A is filed: a filed form is never checked
  // again, so an unchanged schedule holds nothing and is not sent (FR-1 (c), owner H14). Null once
  // a save that carried the schedule is sent, and a failure doesn't bring it back, since a failed
  // save may still have been stored: no typing is "as it loaded" until a read sets it again (R7b)
  loadedRows: InstallmentRow[] | null;
  form103aFiled: boolean;
  serverGaps: ServerGaps;
  amountErrors: AmountErrors;
  message: string | null;
}

export interface FilingFeeView {
  state: FilingFeeState | null;
  filedAndUnchanged: boolean;
  scheduleUnchanged: boolean;
  set: <K extends keyof FilingFeeAnswers>(key: K, value: FilingFeeAnswers[K]) => void;
  setLine: <K extends keyof FilingFeeAnswers>(key: K, value: FilingFeeAnswers[K]) => void;
  changeRows: (next: InstallmentRow[]) => void;
  /** A new row's browser-only key, from a counter (no crypto.randomUUID, which plain HTTP lacks) */
  newKey: () => string;
}

const isRecord = (value: unknown): value is Record<string, unknown> =>
  typeof value === 'object' && value !== null && !Array.isArray(value);
const isWords = (value: unknown): value is string[] =>
  Array.isArray(value) && value.every((item) => typeof item === 'string');

/**
 * What a failed save says, placed where the filer can act on it: an `installments` list beside
 * the total, its `"<i>"` messages beside the screen row the save's `keys` name (nothing for a row
 * removed meanwhile), and an amount's beside its box. `other` is true when the failure says
 * anything else, so only the save-failed sentence can tell the filer about it (R-33).
 */
function readRefusal(
  caught: unknown,
  keys: string[]
): { gaps: ServerGaps; amounts: AmountErrors; other: boolean } {
  const gaps: ServerGaps = { byKey: {}, total: [] };
  const amounts: AmountErrors = {};
  if (!(caught instanceof APIClientError) || caught.statusCode !== 400 || !caught.body) {
    return { gaps, amounts, other: true };
  }
  let other = false;
  for (const [name, value] of Object.entries(caught.body)) {
    if (name === 'installments' && isWords(value)) {
      gaps.total = value;
    } else if (name === 'installments' && isRecord(value)) {
      for (const [index, words] of Object.entries(value)) {
        const key = keys[Number(index)];
        if (key === undefined || !isWords(words)) other = true;
        else gaps.byKey[key] = words;
      }
    } else if ((AMOUNT_KEYS as string[]).includes(name) && isWords(value) && value.length > 0) {
      amounts[name as AmountKey] = value[0];
    } else {
      other = true;
    }
  }
  return { gaps, amounts, other };
}

// A stored schedule loads as it is, with no blank row added; none stored starts one empty. The
// blank row's key is fixed, since this runs inside a state update: newKey's counts start at 1.
function fromReply(reply: FilingFee): FilingFeeState {
  const { information, information_gap, fee, fill_date, form_103a_filed, ...answers } = reply;
  const rows: InstallmentRow[] = answers.installments
    ? answers.installments.map((row, i) => ({ _key: `loaded-${i}`, ...row }))
    : [{ _key: 'new-0' }];
  return {
    answers,
    information,
    informationGap: information_gap,
    fee,
    fillDate: fill_date,
    rows,
    loadedRows: rows,
    form103aFiled: form_103a_filed,
    serverGaps: NO_SERVER_GAPS,
    amountErrors: {},
    message: null,
  };
}

// What the server says anew; the filer's answers and rows stay as they are
function refresh(state: FilingFeeState, reply: FilingFee): FilingFeeState {
  return {
    ...state,
    information: reply.information,
    informationGap: reply.information_gap,
    fee: reply.fee,
    fillDate: reply.fill_date,
    form103aFiled: reply.form_103a_filed,
  };
}

// With Form 103A filed and the schedule as it loaded, the schedule stays out of the body and holds
// nothing (Ruling 4h-FR1-3: any difference from what loaded, retyped values included, is a change
// and is checked whole)
function filedAndUnchanged(state: FilingFeeState): boolean {
  return state.form103aFiled && scheduleUnchanged(state);
}

// The schedule is the stored one, as it loaded: loaded rows, and what would be sent equals them.
// A sent save of the schedule ends it (loadedRows is null, R7b). The Mark as Filed sentence reads
// this too (R25).
function scheduleUnchanged(state: FilingFeeState): boolean {
  return (
    state.loadedRows !== null &&
    JSON.stringify(sentInstallments(state.rows).sent) ===
      JSON.stringify(sentInstallments(state.loadedRows).sent)
  );
}

// Only what the choice shows is sent. A text behind No is left out, so the server keeps it, and
// typing the current choice hides is not kept across a visit: the server keeps the last saved one
// (R8).
// Under installments the schedule always goes, null with no row left, which clears a stored one;
// under any other choice it stays out, so a stored schedule is kept (R-34).
function bodyOf(state: FilingFeeState): FilingFeeBody | null {
  const a = state.answers;
  if (!a.payment_choice) return null;
  if (a.payment_choice === 'installments') {
    if (filedAndUnchanged(state))
      return { filing_fee: { payment_choice: a.payment_choice }, keys: [] };
    const { sent, keys } = sentInstallments(state.rows);
    return { filing_fee: { payment_choice: a.payment_choice, installments: sent }, keys };
  }
  if (a.payment_choice !== 'waiver')
    return { filing_fee: { payment_choice: a.payment_choice }, keys: [] };
  const body: Partial<FilingFeeAnswers> = {
    payment_choice: a.payment_choice,
    income_change_answer: a.income_change_answer,
    installments_explanation: a.installments_explanation,
    others_covered_answer: a.others_covered_answer,
    expense_change_answer: a.expense_change_answer,
  };
  for (const [answer, text] of WAIVER_TEXTS) {
    if (a[answer] === 'yes') body[text] = a[text];
  }
  return { filing_fee: { ...body, ...paymentLinesBody(a) }, keys: [] };
}

// Continue waits while the choice shown has a gap: a schedule with one (an empty schedule saves,
// H3), or a lines 17-19 amount the form can't print under its line's Yes (Ruling 4h-15). Under
// any other choice a stored schedule, stale or broken, holds nothing.
function held(state: FilingFeeState): boolean {
  const a = state.answers;
  if (a.payment_choice === 'installments') {
    if (filedAndUnchanged(state)) return false;
    const { sent } = sentInstallments(state.rows);
    return (
      sent !== null && scheduleGaps(sent, state.fillDate, state.fee?.amount ?? null).length > 0
    );
  }
  if (a.payment_choice === 'waiver') {
    const lines = paymentLinesBody(a);
    return AMOUNT_KEYS.some((key) => {
      const amount = lines[key];
      return amount !== undefined && paymentAmountError(amount) !== null;
    });
  }
  return false;
}

const bodyJson = (state: FilingFeeState) => JSON.stringify(bodyOf(state));

// What a payment row would send, by its screen key: a row that would send the same is the same
function sentByKey(rows: InstallmentRow[]): Map<string, string> {
  const { sent, keys } = sentInstallments(rows);
  return new Map(keys.map((key, i) => [key, JSON.stringify(sent?.[i])]));
}

// An edit clears the save-failed sentence only when it changes what would be sent (R10): one that
// leaves the body equal brings no new save to say again that it failed
function edited(before: FilingFeeState, after: FilingFeeState): FilingFeeState {
  return { ...after, message: bodyJson(before) === bodyJson(after) ? before.message : null };
}

export function useFilingFeeStep(
  sessionId: number | undefined,
  shown: boolean
): EndpointStep<FilingFeeBody> & { view: FilingFeeView } {
  const step = useEndpointStep<FilingFee, FilingFeeState, FilingFeeBody>({
    name: 'filing_fee',
    sessionId,
    shown,
    get: (id) => api.intake.filingFee.get(id),
    fromReply,
    refresh,
    bodyOf,
  });
  const { edit, patch, beginSave } = step;
  const newRows = useRef(0);

  const set = useCallback(
    <K extends keyof FilingFeeAnswers>(key: K, value: FilingFeeAnswers[K]) =>
      edit((s) => edited(s, { ...s, answers: { ...s.answers, [key]: value } })),
    [edit]
  );

  // A 103B amount's server reason goes once that amount changes, as a row's does (Ruling 4h-16)
  const setLine = useCallback(
    <K extends keyof FilingFeeAnswers>(key: K, value: FilingFeeAnswers[K]) =>
      edit((s) => {
        const next = { ...s, answers: { ...s.answers, [key]: value } };
        const amountErrors = { ...s.amountErrors };
        const amount = (state: FilingFeeState) => paymentLinesBody(state.answers)[key as AmountKey];
        if (amount(s) !== amount(next)) delete amountErrors[key as AmountKey];
        return edited(s, { ...next, amountErrors });
      }),
    [edit]
  );

  // A row's server reason goes once what that row would send changes or the row is removed
  // (Ruling 4h-16), and the whole schedule's once the schedule sent changes: an autosave could
  // otherwise leave a stale total beside a row the filer has fixed. A change that sends the same
  // body, a blank row added, clears nothing (R10).
  const changeRows = useCallback(
    (next: InstallmentRow[]) =>
      edit((s) => {
        const before = sentByKey(s.rows);
        const after = sentByKey(next);
        const byKey = { ...s.serverGaps.byKey };
        for (const key of Object.keys(byKey)) {
          if (before.get(key) !== after.get(key)) delete byKey[key];
        }
        const same =
          JSON.stringify(sentInstallments(s.rows).sent) ===
          JSON.stringify(sentInstallments(next).sent);
        return edited(s, {
          ...s,
          rows: next,
          serverGaps: { byKey, total: same ? s.serverGaps.total : [] },
        });
      }),
    [edit]
  );

  const newKey = useCallback(() => {
    newRows.current += 1;
    return `new-${newRows.current}`;
  }, []);

  // Rethrows a failure after placing its reasons, so useAutoSave and Continue both see it. A save
  // a newer one has overtaken writes nothing from its reply or its failure.
  const save = async (body: FilingFeeBody): Promise<void> => {
    if (sessionId === undefined) return;
    const mine = beginSave();
    // What the save sent, to tell which reasons still belong where they would go (H-B, R10)
    const sentRows = body.filing_fee.installments ?? null;
    const sentEntries = new Map(
      body.keys.map((key, i) => [key, JSON.stringify(sentRows?.[i])] as const)
    );
    // The amounts went as paymentLinesBody built them, trimmed
    const sentAmounts = body.filing_fee;
    // The server's last reasons go as the next save is sent (Ruling 4h-16). A schedule sent may be
    // stored, landed or not, so what loaded stops counting now (R7b)
    const carriesSchedule = 'installments' in body.filing_fee;
    patch((s) => ({
      ...s,
      serverGaps: NO_SERVER_GAPS,
      amountErrors: {},
      message: null,
      loadedRows: carriesSchedule ? null : s.loadedRows,
    }));
    try {
      const reply = await api.intake.filingFee.put(sessionId, body.filing_fee);
      if (mine.isNewest()) patch((s) => refresh(s, reply));
      mine.landed(body);
    } catch (caught) {
      const newest = mine.isNewest();
      mine.failed();
      if (newest) {
        const { gaps, amounts, other } = readRefusal(caught, body.keys);
        const placed =
          gaps.total.length > 0 ||
          Object.keys(gaps.byKey).length > 0 ||
          Object.keys(amounts).length > 0;
        // A reason goes where it was sent for: a row that would still send the same amount and
        // date, the total while the schedule sent is the same, an amount still as sent. What
        // changed since is sent again or held.
        patch((s) => {
          const byKey: ServerGaps['byKey'] = {};
          for (const [key, words] of Object.entries(gaps.byKey)) {
            const sent = sentEntries.get(key);
            if (sent !== undefined && sentByKey(s.rows).get(key) === sent) byKey[key] = words;
          }
          const kept: AmountErrors = {};
          for (const key of AMOUNT_KEYS) {
            // As paymentLinesBody sends it, trimmed: typing a space changes nothing it sent
            if (
              amounts[key] !== undefined &&
              paymentLinesBody(s.answers)[key] === sentAmounts[key]
            ) {
              kept[key] = amounts[key];
            }
          }
          return {
            ...s,
            serverGaps: {
              byKey,
              total:
                JSON.stringify(sentInstallments(s.rows).sent) === JSON.stringify(sentRows)
                  ? gaps.total
                  : [],
            },
            amountErrors: kept,
            message: other || !placed ? FEE_SAVE_FAILED : null,
          };
        });
      }
      throw caught;
    }
  };

  const state = step.state;
  return {
    read: step.read,
    retry: step.retry,
    saveKey: step.saveKey,
    body: step.body,
    canSave: state === null ? true : !held(state),
    gate: state !== null && !state.answers.payment_choice ? FEE_CHOICE_MISSING : null,
    save,
    view: {
      state,
      filedAndUnchanged: state !== null && filedAndUnchanged(state),
      scheduleUnchanged: state !== null && scheduleUnchanged(state),
      set,
      setLine,
      changeRows,
      newKey,
    },
  };
}
