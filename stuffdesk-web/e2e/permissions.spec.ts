import { test, expect } from '@playwright/test';
import { loginAs } from './helpers';

// This spec logs in as the second seeded user (from
// demo_seed_permissions.run()), whose Employee record is HR-EMP-00002
// with no direct reports. It proves the browser never displays
// Administrator's full-profile data (name, designation, joining date,
// reports).

const EMPLOYEE_USR = 'test.employee@stuffdesk.localhost';
const EMPLOYEE_PWD = 'TestEmp@2025!StuffDesk';

// Administrator's reports — must NEVER appear on the Employee user's
// pages, because the Employee user has no reports of their own.
const ADMIN_REPORT_NAMES = [
  'Aisha Khan',
  'Omar Farooq',
  'Layla Ahmed',
  'Yusuf Ali',
  'Fatima Hassan',
];

// Administrator's full-profile attributes — must NEVER appear.
// NOTE: the string "HR-EMP-00001" IS allowed to appear on the
// Employee user's own profile, because that is the value of their
// own "Reports to" field (their manager). It is their own data.
// What is forbidden is Administrator's personal information.
const ADMIN_PROFILE_ATTRIBUTES = [
  'Demo Employee',
  'Senior Demo Engineer', // Administrator's designation
  '2024-01-01', // Administrator's date of joining
];

test.describe('Permission boundary (Employee user)', () => {
  test.beforeEach(async ({ page }) => {
    await loginAs(page, { usr: EMPLOYEE_USR, pwd: EMPLOYEE_PWD });
    await expect(
      page.getByRole('heading', { name: 'My profile' })
    ).toBeVisible();
  });

  test('profile shows the Employee user’s own data', async ({ page }) => {
    await expect(page.getByText('HR-EMP-00002')).toBeVisible();
    await expect(page.getByText('Test Employee').first()).toBeVisible();
  });

  test('profile does not leak Administrator’s profile data', async ({
    page,
  }) => {
    // Own employee ID is visible.
    await expect(page.getByText('HR-EMP-00002')).toBeVisible();

    // Their own "Reports to" field legitimately shows the manager's
    // employee ID — that is part of the Employee user's own data.
    await expect(page.getByText('HR-EMP-00001')).toBeVisible();

    // Administrator's full-profile attributes must be absent.
    for (const attr of ADMIN_PROFILE_ATTRIBUTES) {
      await expect(page.getByText(attr)).toHaveCount(0);
    }

    // Administrator's reports must be absent (Employee has 0 reports).
    for (const name of ADMIN_REPORT_NAMES) {
      await expect(page.getByText(name)).toHaveCount(0);
    }
  });

  test('org chart is a single node with no reports', async ({ page }) => {
    await page.getByRole('link', { name: 'Org chart' }).click();
    await expect(
      page.getByRole('heading', { name: 'My org chart' })
    ).toBeVisible();

    // Own employee name is visible as the root.
    await expect(page.getByText('Test Employee').first()).toBeVisible();

    // No nested report lists may render for the Employee user.
    await expect(
      page.locator('ul[aria-label^="Reports of"]')
    ).toHaveCount(0);

    // Administrator's reports must not appear.
    for (const name of ADMIN_REPORT_NAMES) {
      await expect(page.getByText(name)).toHaveCount(0);
    }
  });

  test('navigating between pages never reveals Administrator profile data', async ({
    page,
  }) => {
    // Profile -> Org chart -> Profile. At every step Administrator's
    // full-profile attributes must remain absent.
    for (const route of ['/profile', '/org-chart', '/profile']) {
      await page.goto(route);
      await page.waitForLoadState('networkidle');
      for (const attr of ADMIN_PROFILE_ATTRIBUTES) {
        await expect(page.getByText(attr)).toHaveCount(0);
      }
    }
  });
});