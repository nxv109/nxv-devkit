import { expect, test as setup } from '@playwright/test';

import { sites, storageStatePath } from '../sites';

// Logs in once per site that needs it (e2e.sites.<site>.login) and saves the session for its tests.
// The form selectors come from e2e.sites.<site>.login_form; change them there, then refresh the workspace.
setup('log in and save the session', async ({ page }, testInfo) => {
  const siteName = testInfo.project.metadata.site as string;
  const site = sites.find((s) => s.name === siteName);
  if (!site?.login) throw new Error(`No login account in .env for ${siteName}`);
  const form = site.loginForm;

  await page.goto(form.path);
  await page.locator(form.email).fill(site.login.email);
  await page.locator(form.password).fill(site.login.password);
  await page.locator(form.submit).click();
  const loginPath = new URL(form.path, 'http://x').pathname.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  await expect(page).not.toHaveURL(new RegExp(`${loginPath}(\\?|$)`), { timeout: 30_000 });

  await page.context().storageState({ path: storageStatePath(siteName) });
});
