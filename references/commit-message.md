# Commit Messages

How `/nxv:build`, `/nxv:test` and `incremental-implementation` write a commit message. The project's
own convention wins: check `commitlint.config.*` / `.commitlintrc*`, CONTRIBUTING, CLAUDE.md and
`git log --oneline -15` first, and follow what they show. This file fills the gaps.

## Subject

`<type>(<scope>): <summary>` — Conventional Commits.

- **Type:** `feat` `fix` `refactor` `perf` `test` `docs` `build` `ci` `chore` `style` `revert`.
- **Scope:** the module or area (`api`, `checkout`); for a ticket fix the ticket id when the project
  does that (`fix(123): …`). Optional.
- **Summary:** imperative ("add", "fix", "remove" — not "added", "adds"), the outcome rather than the
  task number, no trailing period. Aim for 50 characters, never over 72.

## Body

Skip it when the subject says everything. Write one only for what the diff cannot show:

- the *why* when it is not obvious;
- a ticket or issue reference in the footer: `Closes #42`, `Refs #17`.

A body is **mandatory**, never compressed into the subject, for:

- **a breaking change** — `!` after the type or scope, and a `BREAKING CHANGE:` footer saying what
  callers must do;
- **a security fix** — what was exposed, without a reproduction recipe;
- **a data migration** — what it changes and whether it can be rolled back;
- **a revert** — `This reverts commit <sha>.` and why.

Wrap at 72 characters, `-` for bullets.

## Leave out

- "This commit…", "I", "we", "now", "currently" — the diff says what changed.
- A file-by-file list of the diff.
- Emoji, unless the project uses them.
- Attribution trailers (`Co-Authored-By` and the like) follow the user's and project's own rules;
  this file neither adds nor removes them.

## Check before committing

Write the message to a file, run
`python3 ${CLAUDE_PLUGIN_ROOT}/skills/issue-tracker/scripts/check-post-text.py <file>`, then commit
with `git commit -F <file>`. History cannot be edited once it is pushed. Fix every FAIL, except an
`ai-trace` FAIL on a trailer that the user's or the project's own rules ask for: that one stays.
Reword every WARN: "robust", "comprehensive", "seamless" or ", ensuring…" in a commit tell the
reader nothing the diff does not (rules in `${CLAUDE_PLUGIN_ROOT}/references/post-text-tells.md`).

## Examples

```
perf(search): cache facet counts per query for 60s

Facet counts ran one aggregate per filter on every keystroke and
held the DB at 80% CPU during the sale.

Refs #311
```

```
refactor(invoice)!: return amounts in minor units

BREAKING CHANGE: `total` and `tax` are integers in cents. Callers
that divide by 100 for display keep working; callers that send the
value back must stop multiplying by 100.
```

```
fix(452): keep cart total when a coupon expires mid-checkout
```
