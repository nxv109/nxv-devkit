# PR comment format

The comment is read by developers and often by the customer (the process notes say who). Write it
in English, as a person reporting a manual check would. Do not name the tooling: no "Playwright",
"automated", "e2e", "headless", "script", "spec", "test run", "bot" or "AI". Do not include local
paths, the test account's email or name, or anything from `.env.*`.

## Title

| Outcome | Title |
|---|---|
| Every check item passed | `## ✅ Check passed — <site label> (<env>)` |
| At least one item failed | `## ❌ Check failed — <site label> (<env>)` |
| Nothing failed, but an item could not be completed (blocked by the environment, data or account) | `## ⚠️ Check incomplete — <site label> (<env>)` |

`<site label>`: the collect script's `site_label` (`e2e.sites.<site>.label`). `<env>`: `STG` or
`local`.

Steps the approved plan left out (➖ below) do not change the title. ⚠️ is for an item the plan
meant to run that was blocked at run time.

## Body

```md
## ✅ Check passed — shop fan site (STG)

Environment: STG (https://stg.shop.example)

1. ✅ Settings → change the email address → the confirmation page shows the required "Current password" field; "Send" is disabled while it is empty.
   Evidence: 01a_Email_change_confirmation_asks_for_the_current_password.mov
   - ✅ Clearing the password shows "Current password is required." and "Send" stays disabled.
     Evidence: 01b_Cleared_or_blank_current_password_keeps_send_disabled.mov
2. ✅ The login page part: `/login?email_switched=true` shows "Your email address has been changed. …", and closing it removes the query.
   Evidence: 02_Login_page_explains_the_switch_to_a_verified_email_address.mov
   - ➖ Not checked: the switch itself needs the API PR, which is not on STG yet.
3. ➖ Not checked: the session version API is not on STG yet.

Also checked:
- ✅ `/login` without these queries shows the login form and neither dialog.
  Evidence: 04_Plain_login_page_shows_neither_new_dialog.png

Not checked:
- "Back" being disabled while sending (needs exact timing).
```

Rules:

- **Environment line**: STG with the site URL, or `local build of this PR` (add `against the dev
  API` when the local build calls one).
  Nothing else: no commit and no date (the commit checked stays in `plan.md` / `result.md`).
- **One numbered item per plan number**, in order, so that the numbers match the PR's list. Every
  step of that list appears, also the ones not run. Start with ✅ or ❌, then one sentence: what was
  done and what was seen. For ❌ add a second sentence with what was expected.
- **Several items under one number** (`01a`, `01b`): the first is the numbered line, each other one
  is an indented sub-bullet (`- ✅ …`) with its own Evidence line.
- **Checked first, not checked after**: in a step checked only in part, the ✅ / ❌ line and its
  Evidence come first, and what was not checked follows as a sub-bullet
  `- ➖ Not checked: <what> — <reason>`. A step not run at all is one line:
  `N. ➖ Not checked: <reason>`. A step blocked at run time is `N. ⚠️ <what blocked it>`.
- **Evidence line**: one file name per item, as plain text (no backticks): the screenshot or the
  video, never both.
  - The screenshot when the final screen shows everything the item claims: a page that opened, a
    text, a layout, an error under a field.
  - The video when the item is about what happens along the way: a button that turns on after
    typing, two messages one after the other, a dialog that closes and changes the URL, a redirect
    after an action. The screenshot only shows the end of it.
  Open the screenshot (Read) to decide. The names are placeholders: after posting, the user edits
  the comment and drags each file onto its line (GitHub uploads it and inserts the link). If the
  user converted to mp4, use the `.mp4` name.
- **Also checked**: items numbered after the PR's list (from the issue or inferred), as bullets
  with their Evidence line. Omit the section when there are none.
- **Not checked**: only what has no number of its own, each with the reason in a few words. Omit
  the section when it is empty.
- **Layout and accessibility**: only when a UI audit ran and found something from this PR that you
  confirmed on a screenshot. After "Also checked", one bullet per problem: the page, the screen width,
  what is wrong in plain words and what was expected, then its Evidence line (the screenshot of that
  width). Write it as an observation, never as a tool's output: "`/pricing` at 360px scrolls sideways;
  the plan table is wider than the screen." Problems that were already there before this PR are left
  out. These bullets do not change the title. Omit the section when there is nothing to report.
- No sign-off, no attribution line.
