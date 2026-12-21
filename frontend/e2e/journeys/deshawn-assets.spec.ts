/**
 * DeShawn Mitchell — Asset-Heavy Homeowner
 *
 * Below median but owns home ($180k, $160k mortgage).
 * Tests multi-asset entry and exemption awareness.
 */

import { test, expect } from '@playwright/test';
import { DESHAWN } from '../fixtures/personas';
import { LandingPage } from '../pages/landing.page';
import { RegisterPage } from '../pages/register.page';
import { WizardPage } from '../pages/wizard.page';
import { DocumentsPage } from '../pages/documents.page';
import { FilingFeePage } from '../pages/filing-fee.page';
import { ExemptionsPage } from '../pages/exemptions.page';
import { MeansTestPage } from '../pages/means-test.page';
import { DashboardPage } from '../pages/dashboard.page';

test.describe('DeShawn Mitchell — Assets', () => {
  test('enters 3 assets and 4 debts successfully', async ({ page }) => {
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
    await register.register(DESHAWN.username, DESHAWN.debtor.email, DESHAWN.password);

    // Step 1: Debtor Info
    await wizard.fillDebtorInfo(DESHAWN.debtor);
    await wizard.fillPetitionQuestions(DESHAWN.petition);
    await wizard.nextStep();

    // Uploads come between basic info and Income; this journey types everything in
    await documents.skip();

    // Step 2: Income (living with his spouse, no dependents, $3,500/mo plus the spouse's $1,000)
    await wizard.fillIncomeInfo(DESHAWN.income);
    await wizard.nextStep();

    // Step 3: Take-home pay
    await wizard.fillTakeHomePay(DESHAWN.deductions, DESHAWN.spouse_deductions);
    await wizard.nextStep();

    // Step 4: Expenses
    await wizard.fillExpenses(DESHAWN);
    await wizard.nextStep();

    // Should pass means test (below median for HH of 2)
    // (the result reads income alone, so it shows once income is saved)
    await wizard.waitForMeansTestResult();
    const preview = await wizard.getMeansTestPreview();
    expect(preview.toLowerCase()).toContain('at or below the median');

    // Step 5: Assets — his home (line 1), the truck (line 3) and his 401(k) (line 21),
    // with the household goods and accounts, Part by Part. The walk fails if a row
    // has no line to sit on.
    await wizard.walkAssets(DESHAWN);

    // Step 6: Debts — 4 debts (mortgage, credit card, utility, medical)
    await wizard.walkDebts(DESHAWN);

    // Step 7: Contracts & Leases (answered from the persona)
    await wizard.walkContracts(DESHAWN);

    // Step 8: Codebtors (answered from the persona)
    await wizard.walkCodebtors(DESHAWN);

    // Step 9: Your Plans (Form 108, the persona's choices)
    await wizard.walkPlans(DESHAWN);

    // Step 10: The last few years, part 1 (Form 107, the persona's answers)
    await wizard.walkLastFewYears1(DESHAWN);
    await wizard.walkLastFewYears2(DESHAWN);

    // Step 12: Filing fee. DeShawn pays in installments (3f spec §10), so Form 103A joins his
    // packet and Form 103B leaves it
    await filingFee.answer(
      wizard,
      DESHAWN.filing_fee.payment_choice,
      DESHAWN.filing_fee.waiver,
      DESHAWN.filing_fee.schedule
    );

    // Step 13: Exempt property
    await exemptions.answer(wizard, DESHAWN.exemptions);

    // Step 14: Means test. Below the median, the step has no questions
    await meansTest.noQuestions();
    await wizard.nextStep();

    // Step 15: Review & Complete; the forms dashboard follows Complete
    await wizard.fillReview(DESHAWN.review);
    await wizard.completeIntake();

    // Generate forms (passes means test)
    // He pays in installments, so Form 103A and no Form 103B; his mortgage brings Form 108
    await dashboard.generateAllForms(17);
    const count = await dashboard.getGeneratedCount();
    expect(count).toBe(17);
  });
});
