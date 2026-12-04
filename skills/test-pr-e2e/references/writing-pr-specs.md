# Writing the spec for a PR

One spec file per PR: `<workspace>/tests/<site>/pr-<site>-<number>.spec.ts` (e.g.
`tests/shop-fan/pr-shop-fan-3161.spec.ts`). It stays in the local workspace so the check can be
run again later. Read the workspace `README.md` once if you have not seen it.

## Template

```ts
import { expect, test, waitUntilSettled } from '../../evidence-test';

test('01 Log in from settings returns to settings', async ({ page }) => {
  await test.step('Open /settings', async () => {
    await page.goto('/settings');
    await waitUntilSettled(page);
  });

  await test.step('Arrives back on /settings', async () => {
    await expect(page).toHaveURL(/\/settings$/);
    await expect(page.getByRole('heading', { name: 'Account settings' })).toBeVisible();
  });
});

test.describe(() => {
  test.use({ storageState: { cookies: [], origins: [] } });

  test('02 Logged out member is sent to the login page', async ({ page }) => {
    // ...
  });
});
```

## Rules and why

- **Import `test` / `expect` from `../../evidence-test`**, not `@playwright/test`. That fixture
  records the Chrome window (address bar included), saves the final screenshot to
  `evidence/<env>/<run id>/<site>/`, and blurs the account's email and display name. A plain import
  records nothing.
- **Title = `NN <English sentence>`** matching the plan item, with its letter when the plan has one
  (`01a`, `01b`; see "Numbering" in `SKILL.md` Step 4). The title becomes the evidence file name
  (`01_Log_in_from_settings_returns_to_settings.mov`), and the number ties each file to its step in
  the PR and in the comment. Keep it under ~80 characters, ASCII only.
- **One test per plan item.** One video per item is what the comment links to.
- **Logged-out items** go in an anonymous `test.describe(() => { test.use({ storageState: { cookies: [], origins: [] } }) })`.
  Sites with `login` start logged in by default (the `<site>-login` setup project). The anonymous
  describe adds nothing to the file name.
- **Paths**: absolute paths (`/settings`) are fine when the site URL is a bare host. When the site
  URL already contains a path (`https://host/artists/<artist>`), use relative paths (`./`,
  `./news`): an absolute path would drop that part.
- **Wait for the page, then assert what a reviewer would look at**: call `waitUntilSettled(page)`
  after each navigation; assert URL, visible text and headings. The final screenshot is taken
  after the last step, so end each test on the screen that proves the item.
- **Never use `page.waitForTimeout` to synchronize.** Wait on a URL, an element or a response.
  The fixture already holds the last frame for the video.
- **Selectors**: prefer `getByRole`, `getByText`, `getByLabel`; check them with
  `pnpm recon <site> <path>` first (it lists buttons, links and inputs with their text and names).
- **Data that differs per environment** (a group the account belongs to, an artist) comes from
  `.env.<env>`, never hard-coded: e.g. `const group = process.env.SHOP_FAN_MEMBER_GROUP ?? ''`. Add
  the variable to the workspace's `.env.example` with a comment, and ask the user for its value.
- **Items that cannot run here are skipped inside the test, not for the whole file**, so the other
  items still run: `test.skip(!group, 'The account is not a member of any group')` or
  `test.skip(target === 'local', 'Needs an https origin (STG only)')` (`target` from `../../sites`)
  as the first line of that test. A skipped test leaves no evidence files; report it as ⚠️ or
  Not checked with that reason.
- **Do not weaken an assertion to make a test pass.** If the page does not do what the PR says,
  that is the result.
- **State-changing actions** (payment, cancelling a membership, deleting data, sending mail,
  changing the shared account's settings) are only written when the user approved that item in the
  plan, and must restore the state afterwards when possible.
