import { type Page } from '@playwright/test';

export interface LoginOptions {
  usr?: string;
  pwd?: string;
}

// Navigates to /profile (which renders the login form when no session
// cookie exists) and submits credentials. Caller waits for the profile
// heading afterward to confirm success.
export async function loginAs(
  page: Page,
  options: LoginOptions = {}
): Promise<void> {
  const usr = options.usr ?? 'Administrator';
  const pwd = options.pwd ?? 'admin';

  await page.goto('/profile');
  await page.getByLabel('Username').fill(usr);
  await page.getByLabel('Password').fill(pwd);
  await page.getByRole('button', { name: 'Sign in', exact: true }).click();
}