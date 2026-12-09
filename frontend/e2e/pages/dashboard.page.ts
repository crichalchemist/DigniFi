/**
 * FormDashboard Page Object — form generation and survey interaction.
 */

import { expect, type Locator, type Page } from '@playwright/test';
import { GUIDE_TITLE } from '../../src/constants/copy';

export class DashboardPage {
  constructor(private page: Page) {}

  /**
   * @param expectedCount The persona's packet size: 15 forms for a below-median
   * filer, plus Form 103A for one who pays in installments and Form 103B for one who asks for
   * the fee waiver (Form 101 line 8),
   * Form 122A-2 for one above the median, and Form 108 for one with a secured debt
   * or a lease of personal property.
   */
  async generateAllForms(expectedCount: number) {
    const btn = this.page.getByRole('button', { name: /generate all/i });
    await btn.click();

    // Acknowledge the UPL confirmation modal that gates generation
    await this.page.locator('.upl-modal-checkbox').check();
    await this.page
      .locator('.upl-modal-footer')
      .getByRole('button', { name: /continue/i })
      .click();

    // Wait until every form in the packet has generated, or Generate All shows a refusal: it
    // lists a form's refusal (or a whole-call one) in the dashboard's alert, not on the card, and
    // a refusal fails at once with its words, instead of the progress text timing out (T5.2b)
    const progress = this.page
      .locator('.form-dashboard-progress-text')
      .filter({ hasText: `${expectedCount} of ${expectedCount}` });
    const refusal = this.page.locator('.form-dashboard-error').first();
    await expect(progress.or(refusal)).toBeVisible({ timeout: 60000 });
    if (await refusal.isVisible()) {
      throw new Error(`A form was refused: ${await refusal.innerText()}`);
    }
  }

  async getFormStatuses(): Promise<string[]> {
    // Each FormCard shows a status badge
    const cards = this.page.locator('.form-card');
    const count = await cards.count();
    const statuses: string[] = [];
    for (let i = 0; i < count; i++) {
      const status = await cards.nth(i).locator('.form-card-status').textContent();
      statuses.push((status ?? '').trim().toLowerCase());
    }
    return statuses;
  }

  async getGeneratedCount(): Promise<number> {
    const progressText = await this.page.locator('.form-dashboard-progress-text').textContent();
    const match = (progressText ?? '').match(/(\d+) of/);
    return match ? parseInt(match[1], 10) : 0;
  }

  async isSurveyVisible(): Promise<boolean> {
    return this.page.locator('.post-task-survey').isVisible();
  }

  async submitSurvey(responses: Record<string, number | string>) {
    for (const [questionId, value] of Object.entries(responses)) {
      if (typeof value === 'number') {
        // Likert scale — click the nth radio
        await this.page.locator(`input[name="${questionId}"][value="${value}"]`).check();
      } else {
        // Text area
        await this.page.locator(`#survey-${questionId}`).fill(value);
      }
    }
    await this.page.getByRole('button', { name: /submit feedback/i }).click();
  }

  async skipSurvey() {
    await this.page.locator('.survey-skip').click();
  }

  uplDisclaimer() {
    return this.page.locator('.upl-disclaimer--banner');
  }

  /** The signing and filing guide: a `<section>` named by its heading, after the cards (4i-iii) */
  filingGuide(): Locator {
    return this.page.getByRole('region', { name: GUIDE_TITLE });
  }
}
