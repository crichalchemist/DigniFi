/**
 * Maria Torres — Happy Path
 *
 * Below-median single parent who asks for a fee waiver.
 * Tests the complete intake → form generation flow.
 */

import { test, expect } from '@playwright/test';
import { GUIDE_SIGN_PLACES, GUIDE_WHEN_IN_PACKET } from '../../src/constants/copy';
import { fill } from '../../src/components/wizard/steps/assets/assetGaps';
import { MARIA } from '../fixtures/personas';
import { chicagoToday, daysBefore } from '../fixtures/fillDate';
import { LandingPage } from '../pages/landing.page';
import { RegisterPage } from '../pages/register.page';
import { WizardPage } from '../pages/wizard.page';
import { DocumentsPage } from '../pages/documents.page';
import { FilingFeePage } from '../pages/filing-fee.page';
import { ExemptionsPage } from '../pages/exemptions.page';
import { MeansTestPage } from '../pages/means-test.page';
import { DashboardPage } from '../pages/dashboard.page';

test.describe('Maria Torres — Happy Path', () => {
  test('completes full intake and generates all forms', async ({ page }) => {
    const landing = new LandingPage(page);
    const register = new RegisterPage(page);
    const wizard = new WizardPage(page);
    const documents = new DocumentsPage(page);
    const filingFee = new FilingFeePage(page);
    const exemptions = new ExemptionsPage(page);
    const meansTest = new MeansTestPage(page);
    const dashboard = new DashboardPage(page);

    // Landing → Register
    await landing.goto();
    await expect(landing.title()).toContainText('financial relief');
    await landing.clickGetStarted();

    // Register a new account
    await register.register(MARIA.username, MARIA.debtor.email, MARIA.password);

    // Step 1: Debtor Info
    await wizard.fillDebtorInfo(MARIA.debtor);
    await wizard.fillPetitionQuestions(MARIA.petition);
    await wizard.nextStep();

    // Uploads come between basic info and Income; this journey types everything in
    await documents.skip();

    // Step 2: Income
    await wizard.fillIncomeInfo(MARIA.income);
    await wizard.nextStep();

    // Step 3: Take-home pay
    await wizard.fillTakeHomePay(MARIA.deductions, MARIA.spouse_deductions);
    await wizard.nextStep();

    // Step 4: Expenses
    await wizard.fillExpenses(MARIA);
    await wizard.nextStep();

    // Means test sidebar should say her income is at or below the median
    // (the result reads income alone, so it shows once income is saved)
    await wizard.waitForMeansTestResult();
    const preview = await wizard.getMeansTestPreview();
    expect(preview.toLowerCase()).toContain('at or below the median');

    // Step 5: Assets
    await wizard.walkAssets(MARIA);

    // Step 6: Debts (trauma-informed: "Amounts Owed")
    await wizard.walkDebts(MARIA);

    // Step 7: Contracts & Leases (answered from the persona)
    await wizard.walkContracts(MARIA);

    // Step 8: Codebtors (answered from the persona)
    await wizard.walkCodebtors(MARIA);

    // Step 9: Your Plans (Form 108 doesn't apply)
    await wizard.walkPlans(MARIA);

    // Step 10: The last few years, part 1 (Form 107, the persona's answers)
    await wizard.walkLastFewYears1(MARIA);
    await wizard.walkLastFewYears2(MARIA);

    // Step 12: Filing fee. Maria asks for the waiver (3f spec §10)
    await filingFee.answer(wizard, MARIA.filing_fee.payment_choice, MARIA.filing_fee.waiver);

    // Going back from Exempt property shows her waiver answers again, as the step reads them on
    // every show, and Continue takes her forward again
    await exemptions.waitForLoad();
    await page.getByRole('button', { name: 'Go Back' }).click();
    await filingFee.waitForLoad();
    await expect(
      page.locator(`input[name="payment_choice"][value="${MARIA.filing_fee.payment_choice}"]`)
    ).toBeChecked();
    await expect(
      page.locator(
        `input[name="income_change_answer"][value="${MARIA.filing_fee.waiver!.income_change_answer}"]`
      )
    ).toBeChecked();
    await wizard.nextStep();

    // Step 13: Exempt property
    await exemptions.answer(wizard, MARIA.exemptions);

    // Step 14: Means test. Below the median, the step has no questions
    await meansTest.noQuestions();
    await wizard.nextStep();

    // Step 15: Review & Complete
    await wizard.fillReview(MARIA.review);

    // The signing and filing guide on Review names Form 103B, her waiver form, as in her packet
    await wizard.openFilingGuide();
    await expect(wizard.filingGuide()).toContainText(
      fill(GUIDE_WHEN_IN_PACKET, { form: GUIDE_SIGN_PLACES.form_103b })
    );
    await wizard.completeIntake();

    // Dashboard — generate all forms
    await dashboard.generateAllForms(16); // 15 forms + Form 103B (she asks for the waiver)
    const count = await dashboard.getGeneratedCount();
    expect(count).toBe(16);

    // The guide on the dashboard: her waiver form, the fee and the amendment fee (the table's row
    // in force on the real date), and the Eastern Division's office. Nothing of Form 103A or the
    // Western Division's office, since neither applies to her.
    const guide = dashboard.filingGuide();
    await expect(guide).toContainText(GUIDE_SIGN_PLACES.form_103b);
    await expect(guide).toContainText('$338.00');
    await expect(guide).toContainText('$38.00');
    await expect(guide).toContainText('219 South Dearborn Street');
    await expect(guide).not.toContainText('Form 103A');
    await expect(guide).not.toContainText('Rockford');

    // Download Form 107
    const form107Card = page.locator('.form-card').filter({ hasText: /form 107/i });
    await expect(form107Card).toBeVisible({ timeout: 10000 });

    const downloadPromise = page.waitForEvent('download');
    await form107Card.getByRole('button', { name: /download/i }).click();
    const download = await downloadPromise;

    // Assert the downloaded file is a PDF
    expect(download.suggestedFilename()).toMatch(/\.pdf$/i);

    // Read the file bytes to verify it's a valid PDF
    const stream = await download.createReadStream();
    const chunks: Buffer[] = [];
    for await (const chunk of stream) {
      chunks.push(chunk as Buffer);
    }
    const head = Buffer.concat(chunks).subarray(0, 5).toString();
    expect(head).toBe('%PDF-');

    // UPL disclaimer visible on dashboard
    await expect(dashboard.uplDisclaimer()).toBeVisible();

    // Post-task survey appears
    expect(await dashboard.isSurveyVisible()).toBe(true);
  });

  // The journeys type Form 107's dates and months from the fill date the server uses, today in
  // Chicago, never the UTC day: three hours into January 1 UTC is still December 31 there (R-33)
  test('chicagoToday reads the day in Chicago', () => {
    expect(chicagoToday(new Date('2027-01-01T03:00:00Z'))).toEqual({
      year: 2026,
      month: 12,
      day: 31,
    });
    expect(daysBefore(14, new Date('2026-10-16T17:00:00Z'))).toBe('10/02/2026');
  });
});
