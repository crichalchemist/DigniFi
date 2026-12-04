/**
 * Form 103B lines 17-19 on the filing-fee page (forms step 4h)
 *
 * No journey answers Yes on lines 17-19 (H11), so one case file holds the page's answers, the
 * body it sends and what the server stores, run here and by the server
 * (backend/apps/intake/tests/test_filing_fee.py), so the browser's literals meet the server's
 * (Ruling 4h-14). Its amounts table holds the "How much" rule on both sides: the page trims, the
 * server checks as sent, and the page never sends what the server refuses.
 */

import { describe, it, expect } from 'vitest';
import raw from '../paymentLinesCases.json?raw';
import { paymentAmountError, paymentLinesBody, type PaymentLineKey } from '../PaymentLines';
import type { FilingFee } from '../../../types/api';

type Lines = Pick<FilingFee, PaymentLineKey>;
interface Case {
  name: string;
  answers: Lines;
  body: Partial<FilingFee>;
  stored: Lines;
}
interface Amount {
  value: string;
  page_error: boolean;
  server_error: boolean;
}
const { cases, amounts }: { cases: Case[]; amounts: Amount[] } = JSON.parse(raw);

// Nothing answered: the record's unanswered shape
const UNANSWERED: Lines = {
  paid_anyone_answer: null,
  paid_whom: null,
  paid_other_name: '',
  paid_amount: '',
  promised_to_pay_answer: null,
  promised_whom: null,
  promised_other_name: '',
  promised_amount: '',
  someone_paid_answer: null,
  someone_paid_whom: null,
  someone_paid_other_name: '',
  someone_paid_by: null,
  someone_paid_by_other_name: '',
  someone_paid_amount: '',
};

describe('Form 103B lines 17-19, as the page sends them', () => {
  it('every payment-lines case gives its body', () => {
    expect(cases.length).toBeGreaterThan(0);
    for (const c of cases) {
      expect(paymentLinesBody(c.answers), c.name).toEqual(c.body);
    }
  });

  it("every amount in the shared file is held as the server's rule says", () => {
    expect(amounts.length).toBeGreaterThan(0);
    for (const a of amounts) {
      expect(paymentAmountError(a.value) !== null, JSON.stringify(a.value)).toBe(a.page_error);
    }
  });

  it('sends every amount trimmed', () => {
    for (const a of amounts) {
      const body = paymentLinesBody({
        ...UNANSWERED,
        paid_anyone_answer: 'yes',
        paid_amount: a.value,
      });
      expect(body.paid_amount, JSON.stringify(a.value)).toBe(a.value.trim());
    }
  });
});
