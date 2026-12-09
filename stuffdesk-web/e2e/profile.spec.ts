import { test, expect } from '@playwright/test';
import { loginAs } from './helpers';

test.describe('Profile page (Administrator)', () => {
  test.beforeEach(async ({ page }) => {
    await loginAs(page);
    await expect(
      page.getByRole('heading', { name: 'My profile' })
    ).toBeVisible();
  });

  test('shows employee ID, name, and initials', async ({ page }) => {
    await expect(page.getByText('HR-EMP-00001')).toBeVisible();
    await expect(page.getByText('Demo Employee').first()).toBeVisible();
    // image is null in the seed, so the fallback initials render.
    // First "Demo" + Last "Employee" => "DE".
    await expect(page.getByText('DE', { exact: true })).toBeVisible();
  });

  test('shows company and department from the seed', async ({ page }) => {
    await expect(page.getByText('StuffDesk Demo')).toBeVisible();
    await expect(page.getByText('Engineering - SDD')).toBeVisible();
  });

  test('shows employment status and joining date', async ({ page }) => {
    await expect(page.getByText('Active', { exact: true })).toBeVisible();
    await expect(page.getByText('2024-01-01')).toBeVisible();
  });

  test('renders all expected field labels', async ({ page }) => {
    // These labels come from lib/i18n/en.ts. Testing them by exact
    // text proves the translation layer is wired correctly.
    for (const label of [
      'Employee ID',
      'Status',
      'Company',
      'Department',
      'Designation',
      'Date of joining',
      'Reports to',
    ]) {
      await expect(page.getByText(label, { exact: true })).toBeVisible();
    }
  });

  test('does not display salary or bank fields', async ({ page }) => {
    // Rule 21 regression: the profile page must never leak salary or
    // bank data. The repository allowlist excludes those fields, so
    // they cannot appear even if the API changed shape.
    for (const forbidden of [
      /salary/i,
      /bank/i,
      /iban/i,
      /account number/i,
    ]) {
      await expect(page.getByText(forbidden)).toHaveCount(0);
    }
  });
});