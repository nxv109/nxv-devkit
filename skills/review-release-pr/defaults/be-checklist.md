# BE pre-release checklist (default, Rails APIs)

Fifteen items. Under each: what to read, when the item is OK, and what to report when it is
not. JSON fields are those of
`collect-review-context.py`.

Result is OK or NG, nothing else. "NG, to confirm" below is an NG whose note starts with
"To confirm:" and says exactly what a person must check (the code cannot answer it). Notes go
into the PR body, so write them in English.

This is the plugin's default, written for Rails APIs (PostgreSQL, Pundit, Sidekiq). A project
replaces it with its own file through `release.checklists.be`; keep the `## N. Name` headings,
they are the item names the result table must cover. Before item 1, learn the repo's layout:

- how controllers authenticate (`before_action :authenticate_user!` or similar) and which base
  controllers exist (API, admin);
- authorization: Pundit `authorize` / `policy_scope`, policies in `app/policies/`;
- jobs in `app/jobs/` (ActiveJob, `queue_as`), workers in `app/workers/` (`sidekiq_options`),
  queues in `config/sidekiq.yml`, cron in `config/schedule.rb`;
- config and secrets: ENV (the `.env.example` at the root), `Rails.application.credentials`;
- large tables: users, payments, orders, histories, and any table with millions of rows.

## 1. Schema Check

Read: `schema` (null = `db/schema.rb` unchanged). Every line in `schema.removed_lines` must be
explained by a migration in the release (`remove_column`, `rename_column`, `drop_table`...).
Also check that every migration added in `new_files` appears in `schema.rb` at head.

- OK: version not lower than master, every removed line has its migration, every new migration
  is reflected.
- NG: `version_rolled_back`, a column or index gone with no migration (typical of a merge
  conflict, see item 2), or a migration missing from `schema.rb`.

## 2. Merge Commit Review

Same method as FE item 1 (see `fe-checklist.md`): read `merges.path`, and for each line a
resolution dropped, check the file at the PR head. `db/schema.rb` and `config/routes*.rb` are
the usual victims. Also NG on a non-empty `conflicts_with_master` or `behind_by > 0`.

- OK: no resolution, or every dropped line is back at head or was removed on purpose; nothing
  conflicts with master and master has no commit the release lacks.

## 3. Caching

Read: `hints.caching`. For each new or changed cache: what the cached data depends on (user,
member, account, organization, tenant, locale, plan) and whether every one of those is in the key;
how it expires or is cleared when the data changes.

- OK: no cache change, or the key covers the whole scope and the cache is cleared on update.
- NG: a key missing a scope it depends on (one organization's data served to another, one member's
  data to another); per-user data cached under a shared key.

## 4. Race condition

Read: `hints.race` (payment paths first) and every new write path in `diff-app.patch`. Look for
check-then-act without a lock or unique index (`exists?` then `create`, read balance then update),
double submit of the same payment, a job enqueued inside a transaction that may roll back, and
`find_or_create_by` without a unique index behind it.

- OK: concurrent requests cannot double charge, double create or lose an update.
- NG: name the path, the two requests that collide and the result (e.g. two charges).

## 5. 3rd service integration

Read: `hints.third_party` and the calls around them (payment gateways, Stripe, Shopify, AWS, SMS...).

- OK: no new external call, or it has a timeout, handles errors and 429 / rate limits, and its
  retries cannot repeat a non-idempotent action (charging twice).
- NG: no timeout, no error handling, retry on a charge without an idempotency key, a loop of
  calls that ignores the provider's limit.

## 6. API Compatibility

Read: `hints.routes`, `removed_files`, and controller / serializer / jbuilder changes in
`diff-app.patch`. For each endpoint removed or renamed, parameter made required, or response
field removed, renamed or retyped, search the frontends (`paired_targets`) on master:
`grep-paired-repo.py <fe-target> "<path or field>" -- src`. Remember the admin screens are
served by the API itself (`app/views`, `app/javascript`).

- OK: no frontend on master uses what changed.
- NG: a frontend on master calls it. Give the FE file:line. If that FE code is unreachable (the
  screen is commented out or removed), say so and write the note as "To confirm: ...".

## 7. Safe Migrations

Read: `hints.migrations` and every file in `db/migrate/` from `new_files`. Migrations run before
the old code stops: the old code must still work on the new schema.

- OK: additive changes only, or a remove / rename already prepared by an earlier release
  (`ignored_columns`, a column no longer read).
- NG: remove / rename / type change of a column the current master code still reads; a data
  update with no way back; NOT NULL added without a default on a table with rows.

## 8. Table Locking

Read: the same migrations. On PostgreSQL these hold long locks on a large table: `add_index`
without `algorithm: :concurrently` (and `disable_ddl_transaction!`), `change_column` type
changes, a volatile default, `add_foreign_key` without `validate: false`, `update_all` /
backfill over the whole table in one statement.

- OK: no migration on a large table, or only the safe forms above.
- NG: name the migration, the table and the locking statement.

## 9. Backward Compatibility

Read: `hints.workers` (`def perform` lines, added and removed). Jobs already queued, scheduled or
waiting for retry run on the new code with the old arguments.

- OK: `perform` signatures unchanged, or new arguments are optional with a default; no job or
  worker class renamed or removed while jobs for it may still be queued.
- NG: a removed, reordered or newly required argument; a renamed or deleted job class.

## 10. Queue Config

Read: new files under `app/workers/` / `app/jobs/` (`new_files`), `queue_as` /
`sidekiq_options queue:` in the diff, and `config/sidekiq.yml` / `config/schedule.rb` at head
(`git -C <clone> show <head>:config/sidekiq.yml`).

- OK: no new queue, or each queue a job uses is listed in `sidekiq.yml`.
- NG: a job on a queue no Sidekiq process listens to (it never runs).
- NG, to confirm: a new cron entry or a heavy job that may need its own concurrency limit.

## 11. ENV Variables

Read: `env.vars`, `env.credentials`, `env.example_file`, and new keys in
`config/settings*.yml` that read ENV.

- OK: no new ENV variable and no new credentials key.
- NG: a new variable missing from `.env.example`.
- NG, to confirm: a new variable (or credentials key) that is in place in the repo. The code
  cannot show whether it is set on STG / production; name it and ask.

## 12. Sensitive Data

Same method as FE item 3: `secrets.values`, `secrets.sensitive_files`, plus a read of added
lines in `config/` and `config/settings*.yml`. Also NG: a secret written to the logs (a new
`Rails.logger` / `puts` line printing a password, token, card number or payment gateway password).

- OK: nothing that looks real, and no secret written to the logs.

## 13. Policies

Read: new controllers and actions (`new_files`, new `def` lines in controllers), `hints.policies`,
`hints.auth_skip`. For each new or changed action: is there an `authorize` or `policy_scope`
(admin), or is the record looked up through the current user / organization
(`current_user.xxx.find`, tenant scope) rather than a bare `Model.find(params[:id])`?

- OK: every new action checks permission and every query is scoped to what the caller may see.
- NG: an action with no check, or a lookup by id that returns another user's or organization's data.

## 14. Public Endpoints

Read: `hints.routes` (added lines) and `hints.auth_skip`. For each new route: its controller
action must sit behind `authenticate_user!` / `authenticate_request`, unless it is public by
nature (login, sign-up, password reset, webhooks with a signature check, public profile pages).
An added `skip_before_action` on an auth filter needs that reason too.

- OK: no new route, or every new public one has a clear reason.
- NG: a new route reachable without login that returns or changes non-public data. Give the route
  and the controller line.

## 15. Quality Floor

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
