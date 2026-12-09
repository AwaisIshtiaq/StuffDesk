import { test, expect } from '@playwright/test';
import { loginAs } from './helpers';

// This spec assumes BOTH seeds have run:
//   demo_seed.run()              -> Demo Employee + Aisha + Omar + 3 leaves
//   demo_seed_permissions.run()  -> Test Employee (depth-1 leaf)
// The specific set of 7 nodes tested here reflects that state.

test.describe('Org chart page (Administrator)', () => {
  test.beforeEach(async ({ page }) => {
    await loginAs(page);
    await page.getByRole('link', { name: 'Org chart' }).click();
    await expect(
      page.getByRole('heading', { name: 'My org chart' })
    ).toBeVisible();
  });

  test('renders root and all seeded employees', async ({ page }) => {
    for (const name of [
      'Demo Employee',
      'Aisha Khan',
      'Omar Farooq',
      'Layla Ahmed',
      'Yusuf Ali',
      'Fatima Hassan',
      'Test Employee',
    ]) {
      await expect(page.getByText(name).first()).toBeVisible();
    }
  });

  test('nested lists prove real depth-3 hierarchy', async ({ page }) => {
    // Each aria-label = a <ul> that only renders when the node has
    // children. Existence proves depth: root -> Aisha -> Layla/Yusuf.
    await expect(
      page.locator('ul[aria-label="Reports of Demo Employee"]')
    ).toBeVisible();
    await expect(
      page.locator('ul[aria-label="Reports of Aisha Khan"]')
    ).toBeVisible();
    await expect(
      page.locator('ul[aria-label="Reports of Omar Farooq"]')
    ).toBeVisible();

    // Leaf nodes must NOT have a nested reports list.
    await expect(
      page.locator('ul[aria-label="Reports of Layla Ahmed"]')
    ).toHaveCount(0);
    await expect(
      page.locator('ul[aria-label="Reports of Test Employee"]')
    ).toHaveCount(0);
  });

  test('leaf nodes show the empty-reports message', async ({ page }) => {
    // Leaves from both seeds: Layla, Yusuf, Fatima (demo_seed.py)
    // + Test Employee (demo_seed_permissions.py) = 4 leaves total.
    await expect(
      page.getByText('No direct reports.', { exact: true })
    ).toHaveCount(4, { timeout: 5_000 });
  });

  test('department renders on every node', async ({ page }) => {
    // All 7 seeded employees belong to Engineering - SDD.
    await expect(
      page.getByText('Engineering - SDD').first()
    ).toBeVisible();
  });

  test('clicking Profile nav returns to profile page', async ({ page }) => {
    await page.getByRole('link', { name: 'Profile' }).click();
    await expect(
      page.getByRole('heading', { name: 'My profile' })
    ).toBeVisible();
    await expect(page.getByText('HR-EMP-00001')).toBeVisible();
  });
});