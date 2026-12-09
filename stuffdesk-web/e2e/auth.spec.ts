import { test, expect, type Page } from '@playwright/test';

// Shared login helper — used by every test that needs an authenticated
// session. The portal layout renders the inline login form when the
// session cookie is absent (Phase 1.7 documented limitation).
async function login(
  page: Page,
  usr = 'Administrator',
  pwd = 'admin'
): Promise<void> {
  await page.goto('/profile');
  await page.getByLabel('Username').fill(usr);
  await page.getByLabel('Password').fill(pwd);
  await page.getByRole('button', { name: 'Sign in', exact: true }).click();
}

test.describe('Authentication flow', () => {
  test('valid login shows the profile page', async ({ page }) => {
    await login(page);

    await expect(
      page.getByRole('heading', { name: 'My profile' })
    ).toBeVisible();

    // The seeded Administrator employee ID must appear in the profile
    // field grid — this proves the full BFF → Frappe round-trip worked.
    await expect(page.getByText('HR-EMP-00001')).toBeVisible();
    await expect(page.getByText('Demo Employee').first()).toBeVisible();
  });

  test('invalid password shows an error message', async ({ page }) => {
    await login(page, 'Administrator', 'wrong-password-1234');

    await expect(
      page.getByText(/invalid username or password/i)
    ).toBeVisible();

    // Form must still be visible — failed login does not navigate away.
    await expect(
      page.getByRole('button', { name: 'Sign in', exact: true })
    ).toBeVisible();
  });

  test('logout returns to unauthenticated state', async ({ page }) => {
    await login(page);
    await expect(
      page.getByRole('heading', { name: 'My profile' })
    ).toBeVisible();

    await page.getByRole('button', { name: 'Logout', exact: true }).click();

    // Nav pushes to '/' on logout.
    await expect(page).toHaveURL('/');

    // Re-visit /profile — the cookie is gone, so the login form
    // appears instead of the profile heading.
    await page.goto('/profile');
    await expect(
      page.getByRole('button', { name: 'Sign in', exact: true })
    ).toBeVisible();
    await expect(
      page.getByRole('heading', { name: 'My profile' })
    ).not.toBeVisible();
  });

  test('session survives a page reload', async ({ page }) => {
    await login(page);
    await expect(
      page.getByRole('heading', { name: 'My profile' })
    ).toBeVisible();

    await page.reload();

    // httpOnly cookie persists across reloads; the profile must
    // reappear without re-entering credentials.
    await expect(
      page.getByRole('heading', { name: 'My profile' })
    ).toBeVisible();
    await expect(page.getByText('HR-EMP-00001')).toBeVisible();
  });
});