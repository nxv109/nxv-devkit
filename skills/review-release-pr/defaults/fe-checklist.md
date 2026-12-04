# FE pre-release checklist (default, Next.js / React frontends)

Seven items. Under each: what to read, when the item is OK, and what to report when it is not. JSON fields are those of
`collect-review-context.py`.

Result is OK or NG, nothing else. "NG, to confirm" below is an NG whose note starts with
"To confirm:" and says exactly what a person must check (the code cannot answer it). Notes go
into the PR body, so write them in English.

This is the plugin's default. A project replaces it with its own file through
`release.checklists.fe`; keep the `## N. Name` headings, they are the item names the result
table must cover. Before item 1, learn how the repo is built: where API calls live (an axios
instance, `fetch` wrappers) and which layer handles 401 for the whole app, whether data
fetching (SWR, React Query) has a global error handler, how server-side code handles API errors,
and the name of the env example file (`.env.example`, `.env-example`).

## 1. Merge Commit Review

Read: `merges.with_resolution` and the `merges.path` file (`git show --remerge-diff` of each
merge: the conflict markers git would have produced, then the lines the person kept).
Also `conflicts_with_master` (files that conflict when the branch is merged into master now)
and `behind_by`.

For every line a resolution dropped (`-` lines inside `<<<<<<< ... >>>>>>>`, or any `-` line of
a merge with no conflict = a hand edit inside the merge), check the file at the PR head:
`git -C <clone> show <head>:<file>`. It is a finding only if the line is still gone at head and no
PR in the release removed it on purpose (look in `diff-app.patch` and the PR titles).

- OK: no resolution, or every dropped line is back at head or was removed on purpose.
- NG: code of another feature is missing at head. Name the merge sha, the file and the lost code.
- NG: `conflicts_with_master` is not empty, or `behind_by > 0` (master has commits the release
  lacks).

## 2. Environment & Config

Read: `env.vars` (`in_example`, `in_example_on_master`, `also_removed`), `env.example_file`, and
config files in `files.app` (`next.config.*`, `middleware.*`, `Dockerfile*`, hosting config,
`.github/workflows/*`, `package.json` scripts / engines).

A variable is new when the release adds a read of it and `in_example_on_master` is false.
If `also_removed` is true it was probably only moved; confirm in the diff.

- OK: no new variable and no config change that infra must apply.
- NG: a new variable missing from the example (`in_example` false).
- NG, to confirm: a new variable that is in the example. The code cannot show whether infra
  set it on STG / production. Name the variable and ask.
- NG, to confirm: a build or runtime config change that needs infra work (Node version, build
  command, headers, rewrites).

## 3. Sensitive Data

Read: `secrets.values` (values are masked; open the file and line to judge) and
`secrets.sensitive_files`. Also read added lines of `diff-app.patch` for keys, tokens or
credentials passed as literals.

Hits with `in_test: true` and kind `hardcoded_value` are usually fake fixtures: OK unless the
value looks real. Any other kind in a test file still counts (a real key in a test is a leak).
`NEXT_PUBLIC_*` values are public by design and must never hold a secret.

- OK: nothing that looks real.
- NG: a real-looking secret in code, or a committed `.env` / key file. Give file:line and the
  masked value, never the full value.

## 4. API & Integration

Read: `hints.api_calls` and the service files in `diff-app.patch`. For every endpoint, method,
parameter or response field the release starts using, check the API (`paired_targets`) with
`grep-paired-repo.py <api-target> <pattern>`:

- on `master`: what production has today;
- on the API's open release branch, if any (`--ref release_vX.Y.Z`): what ships with it.

- OK: every endpoint and field the FE needs is already on API master.
- NG: the FE needs something that is on no API branch.
- NG, to confirm: it exists only in the API release. The FE breaks if it deploys first; state the
  required order (API first).

## 5. Error Handling

Read: every API call the release adds or changes (`hints.api_calls`), with the code around it,
and `hints.error_handling`. 401 is handled by the axios interceptor unless the call uses a client
that bypasses it (a raw `fetch`, a new axios instance).

- OK: each new or changed call handles failure: `useSWR` uses `error` / `onError`; an awaited
  call has try/catch; server-side code redirects or returns `notFound`; the user is not left on a
  blank or endless loading screen.
- NG: a new call with no error path (unhandled promise, `data` used without checking `error`,
  `getServerSideProps` that throws on 404/500). Give file:line and the missing case.

## 6. Backward Compat

During the deploy, the new FE can talk to the current API (master), and the old FE can talk to
the new API. Check item 4's endpoints against API master: a new required parameter, a renamed
field, or a response field read without a fallback breaks the new FE on the old API.

- OK: the new FE works against API master as it is.
- NG: it fails against API master (give the call and what is missing).
- NG, to confirm: it works only if the API deploys first. Say so, so the deploy order is set.

## 7. Quality Floor

Read: `floor` (the release diff scanned for moves that lower the bar: `rule` and `where`, never
the line text) and the hunks it points at, in `diff_app` / `diff_test`. Rules: `silenced-checker`
(a new `@ts-ignore`, `eslint-disable`, `rubocop:disable`, `# noqa`, `istanbul ignore`, …),
`test-made-easier` (an added `.skip`, `.only`, `xit`, `skip "…"`, `pending`), `test-deleted`,
`assertion-removed` (a test file that stayed lost more assertions than it gained),
`unfinished-work` (a `TODO`, an empty `catch` / `rescue nil`, a "not implemented" stub).

- OK: `floor` is empty, or every finding is explained by the release itself: a test deleted with
  the feature it tested, a suppression on a line whose reason is written next to it, a `TODO`
  that only moved. Note `-`, or the explained findings in one line.
- NG: a finding the release does not explain (a test skipped or focused to get green, assertions
  dropped from a test that still runs, an empty `catch` swallowing an error). Give `where` and,
  when the commit says why, the commit sha.
