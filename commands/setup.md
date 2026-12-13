---
description: Create the project's .claude/nxv-devkit.yml from what the repo shows, after one round of questions and an explicit yes. Writes only keys that differ from the kit's defaults; never overwrites an existing file without --force; never commits.
argument-hint: "[--force]"
disable-model-invocation: true
model: sonnet
effort: low
---

Read `${CLAUDE_PLUGIN_ROOT}/references/config-schema.md` first: its "Keys" table is the only list of
keys and defaults. The sample file is `${CLAUDE_PLUGIN_ROOT}/templates/nxv-devkit.example.yml`.

`$ARGUMENTS`: `--force` allows replacing an existing config. Pass it on only when the user typed it.

## 1. Find the target

- Project root: `git rev-parse --show-toplevel`; outside a git repo, the current directory.
- Target: `<root>/.claude/nxv-devkit.yml`.
- Target exists and no `--force` → say so, point at the file and stop. Changing a single key is an
  edit, not a setup.

## 2. Read the repo (read-only)

Collect a proposal per key; never ask for what the repo already answers.

| Key | Where to look |
|---|---|
| `base_branch` | `git remote`: an `upstream` remote → its default branch; else `origin`'s. Skip the key when this equals the schema default. |
| `trackers.default` | `git remote get-url origin`: a GitHub host → `github`. Redmine cannot be told from the repo; ask. |
| `spec.path`, `plan.path`, `requirements.path` | Existing folders: `docs/specs`, `specs`, `docs/plans`, `plans`, `docs/requirements`. Propose a path only when the project's layout differs from the schema default. |
| `glossary` | A file named like `glossary*` under the root or `docs/`. |
| `language` | The language of the user's messages in this session. |

## 3. Ask once

One message, not one question per key. List each proposal with its source ("from `git remote`",
"found `docs/specs/`") and the default that applies when the key is left out. The user answers
with changes, or "keep" to take them all. Always include:

- the tracker, when it could be Redmine (then also its URL);
- the language to write reports in, when the session gives no clear answer.

Do not ask about `e2e`, `release`, `layers`, `repos`, `agents` or `pr`. They need project knowledge
the repo does not hold; step 5 tells the user how to add them.

## 4. Preview, then write only after a yes

Draft the file with only the keys the user kept that differ from the schema default, under this
header:

```yaml
# nxv-devkit project config. Every key is optional; schema and defaults:
# references/config-schema.md in the nxv-devkit plugin.
# Never put secrets here: API keys stay in env vars or ~/.config/nxv-devkit/redmine.env.
```

Show the whole file and ask whether to write it to the target path. On an explicit yes, create
`.claude/` if needed and write the file. Anything else → write nothing. Never `git add` or commit.

Redmine chosen → give the `~/.config/nxv-devkit/redmine.env` steps from the README ("Redmine
credentials") and write no credential anywhere.

## 5. Report

Open with "In short" per `${CLAUDE_PLUGIN_ROOT}/references/plain-writing.md`: the file written (or
not), the keys in it, and that it is meant to be committed so the whole team shares it. Then one
line: the optional sections (`e2e`, `release`, `layers`, `repos`, `agents`, `pr`) are not in the
file; copy the block you need from `${CLAUDE_PLUGIN_ROOT}/templates/nxv-devkit.example.yml` and
replace its sample values.
