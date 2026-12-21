/**
 * James Washington — Borderline Case
 *
 * Just below single-filer median ($73,180). Tests near-threshold messaging.
 */

import { test, expect } from '@playwright/test';
import {
  FORM_108_DEADLINE,
  STATUTE_362_H_CITATION,
  STATUTE_521_A_6_CITATION,
} from '../../src/constants/formText';
import { JAMES } from '../fixtures/personas';
import { LandingPage } from '../pages/landing.page';
import { RegisterPage } from '../pages/register.page';
import { WizardPage } from '../pages/wizard.page';
import { DocumentsPage } from '../pages/documents.page';
import { FilingFeePage } from '../pages/filing-fee.page';
import { ExemptionsPage } from '../pages/exemptions.page';
import { MeansTestPage } from '../pages/means-test.page';
import { DashboardPage } from '../pages/dashboard.page';

test.describe('James Washington — Borderline', () => {
  test('completes intake near median threshold', async ({ page }) => {
    const landing = new LandingPage(page);
    const register = new RegisterPage(page);
    const wizard = new WizardPage(page);
    const documents = new DocumentsPage(page);
    const filingFee = new FilingFeePage(page);
    const exemptions = new ExemptionsPage(page);
    const meansTest = new MeansTestPage(page);
    const dashboard = new DashboardPage(page);

    await landing.goto();
    await landing.clickGetStarted();
    await register.register(JAMES.username, JAMES.debtor.email, JAMES.password);

    // Step 1: Debtor Info
    await wizard.fillDebtorInfo(JAMES.debtor);
    await wizard.fillPetitionQuestions(JAMES.petition);
    await wizard.nextStep();

    // Uploads come between basic info and Income; this journey types everything in
    await documents.skip();

    // Step 2: Income (borderline — $5,833/mo × 12 = $69,996 < $73,180 median)
    await wizard.fillIncomeInfo(JAMES.income);
    await wizard.nextStep();

    // Step 3: Take-home pay
    await wizard.fillTakeHomePay(JAMES.deductions, JAMES.spouse_deductions);
    await wizard.nextStep();

    // Step 4: Expenses
    await wizard.fillExpenses(JAMES);
    await wizard.nextStep();

    // Means test should still pass (just under)
    // (the result reads income alone, so it shows once income is saved)
    await wizard.waitForMeansTestResult();
    const preview = await wizard.getMeansTestPreview();
    expect(preview.toLowerCase()).toContain('at or below the median');

    // Step 5: Assets (vehicle, household goods, bank account), Part by Part
    await wizard.walkAssets(JAMES);

    // Step 6: Debts (includes secured auto loan)
    await wizard.walkDebts(JAMES);

    // Step 7: Contracts & Leases (answered from the persona)
    await wizard.walkContracts(JAMES);

    // Step 8: Codebtors (answered from the persona)
    await wizard.walkCodebtors(JAMES);

    // Step 9: Your Plans (Form 108, the persona's choices)
    await wizard.walkPlans(JAMES);

    // Step 10: The last few years, part 1 (Form 107, the persona's answers)
    await wizard.walkLastFewYears1(JAMES);
    await wizard.walkLastFewYears2(JAMES);

    // Step 12: Filing fee. James pays the fee in full.
    await filingFee.answer(wizard, JAMES.filing_fee.payment_choice);

    // Step 13: Exempt property
    await exemptions.answer(wizard, JAMES.exemptions);

    // Step 14: Means test. Below the median, the step has no questions
    await meansTest.noQuestions();
    await wizard.nextStep();

    // Step 15: Review & Complete; the forms dashboard follows Complete
    await wizard.fillReview(JAMES.review);
    await wizard.completeIntake();

    // Forms generated (passes means test). James pays in full, so Form 103B is not in his
    // packet; his car loan brings Form 108.
    await dashboard.generateAllForms(16);
    const count = await dashboard.getGeneratedCount();
    expect(count).toBe(16);

    // His packet holds Form 108, so the guide gives the form's deadline and shows both statutes
    // behind collapsed summaries
    const guide = dashboard.filingGuide();
    await expect(guide).toContainText(FORM_108_DEADLINE);
    await expect(guide.locator('summary', { hasText: STATUTE_362_H_CITATION })).toBeVisible();
    await expect(guide.locator('summary', { hasText: STATUTE_521_A_6_CITATION })).toBeVisible();
  });
});
