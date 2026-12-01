/**
 * Filing Fee Page Object — Form 101 line 8, "How you will pay the fee", which every filer
 * answers after Complete, with Form 103A's payments under installments and 103B lines 4, 5, 7, 9
 * and 17-19 under the waiver. Continues to /exemptions.
 */

import { expect, type Page } from '@playwright/test';
import { businessDayAfter } from '../fixtures/fillDate';
import type { PaymentChoice, PersonaInstallment, PersonaWaiverAnswers } from '../fixtures/personas';

export class FilingFeePage {
  constructor(private page: Page) {}

  /** The page shows its choices only once the saved answers are read */
  async waitForLoad() {
    await this.page.waitForURL('**/filing-fee');
    await expect(this.page.locator('h1')).toHaveText('How you will pay the filing fee');
    await expect(this.page.locator('input[name="payment_choice"]').first()).toBeVisible();
  }

  /** The court's limit for the filer's family, as the page words it; limit as "$1,995.00" */
  limitSentence(familySize: number, limit: string) {
    return this.page.getByText(
      `150% of the official poverty line for a family of ${familySize}: ${limit} a month.`
    );
  }

  /**
   * Choose, type Form 103A's payments under installments, answer 103B's questions under the
   * waiver, and continue to the exemptions page
   */
  async answer(
    choice: PaymentChoice,
    waiver?: PersonaWaiverAnswers,
    schedule?: PersonaInstallment[]
  ) {
    await this.waitForLoad();
    await this.page.locator(`input[name="payment_choice"][value="${choice}"]`).check();
    if (choice === 'installments' && schedule) {
      for (const [i, payment] of schedule.entries()) {
        if (i > 0) await this.page.getByRole('button', { name: 'Add a payment' }).click();
        if (i === 0) {
          const on = payment.on === 'with_petition' ? 'with_petition' : 'date';
          await this.page.locator(`input[name="installment_0_on"][value="${on}"]`).check();
        }
        if (payment.on !== 'with_petition') {
          await this.page
            .locator(`input[name="installment_${i}_date"]`)
            .fill(businessDayAfter(payment.on));
        }
        await this.page.locator(`input[name="installment_${i}_amount"]`).fill(payment.amount);
      }
    }
    if (waiver) {
      const questions = [
        'income_change_answer',
        'others_covered_answer',
        'expense_change_answer',
        'paid_anyone_answer',
        'promised_to_pay_answer',
        'someone_paid_answer',
      ];
      for (const name of questions as (keyof PersonaWaiverAnswers)[]) {
        await this.page.locator(`input[name="${name}"][value="${waiver[name]}"]`).check();
      }
      await this.page
        .locator('textarea[name="installments_explanation"]')
        .fill(waiver.installments_explanation);
    }
    await this.page.getByRole('button', { name: 'Continue', exact: true }).click();
    await this.page.waitForURL('**/exemptions');
  }
}
