---
name: project-claude-md
description: Use when a project has no CLAUDE.md (none at the repo root or in .claude/) and work is about to start there, or when asked to create, set up, bootstrap or update a CLAUDE.md, project instructions for Claude, or coding guidelines for agents. Drafts one from what the repo shows (commands, layout, conventions) plus behavioral guidelines against common LLM coding mistakes, and writes it only after an explicit yes.
---

# Project CLAUDE.md

## Overview

A CLAUDE.md is loaded into every session in the project. Without one, each session rediscovers
the build command, the test command and the house rules, and the agent falls back on habits that
cause noisy diffs: guessing instead of asking, over-building, touching code it was not asked to
touch. This skill proposes one short file: facts about this project, then four behavioral
guidelines. It suggests; the person decides.

## When to Use

- The session-start note says the project has no CLAUDE.md
- No CLAUDE.md at the git toplevel or in `.claude/`, and the user is about to build, fix or review
- The user asks to create or update CLAUDE.md, or to add coding guidelines for agents

**When NOT to use:** not a git repo or a throwaway folder; the user already declined in this
session; a CLAUDE.md exists and the user did not ask to change it.

## The Process

### Step 1: Find the target file

```bash
top=$(git rev-parse --show-toplevel 2>/dev/null || pwd)
ls "$top/CLAUDE.md" "$top/.claude/CLAUDE.md" "$top/AGENTS.md" 2>/dev/null
```

The target is the file that will hold the rules:

| Found | Target | Mode |
|-------|--------|------|
| No CLAUDE.md, no AGENTS.md | a new `CLAUDE.md` at the toplevel | new → Step 2 |
| No CLAUDE.md, `AGENTS.md` | `AGENTS.md`, plus a new `CLAUDE.md` holding the line `@AGENTS.md` | merge → Step 2 |
| One CLAUDE.md | that file | merge → Step 3 |
| Both `CLAUDE.md` and `.claude/CLAUDE.md` | ask with AskUserQuestion which one to update (the root one recommended); never split the rules across both | merge → Step 3 |

A CLAUDE.md whose lines are only `@path` imports (`@AGENTS.md`, `@docs/agents.md`) is a pointer:
the target is the imported file; several imports → ask which. Read the target whole before
going on. Claude Code does not read AGENTS.md on its own, so never drop an `@AGENTS.md` line.

### Step 2: Suggest, once

When the user is in the middle of a request, finish that first or put the suggestion in one line
at the end of the reply. Write it in the user's language:

```
This repo has no CLAUDE.md. Want me to draft one (commands, conventions, coding guidelines)? I'll show it before writing.
```

With AGENTS.md: "…has AGENTS.md but no CLAUDE.md, so Claude Code skips it. Want a CLAUDE.md that
imports it, plus what it lacks?" No, or no answer → drop it for the session. Point out the
opt-out once: `suggest_claude_md: false` in `.claude/nxv-devkit.yml`.

### Step 3: Ask the languages

Merge mode: a language the target already states (a reply language, a docs language) is kept and
not asked. Ask only what is missing, in one AskUserQuestion call, unless the user already said it:

| Question | Options | Recommended |
|----------|---------|-------------|
| Language for Claude's replies in this project? | Vietnamese / English / Japanese | `language` from `.claude/nxv-devkit.yml`, else the user's message language |
| Language for docs (README, `docs/`, specs, ticket notes)? | Vietnamese / English / Japanese | the language the existing docs are written in |

Put the recommended option first, labelled `(Recommended)`. The answers fill the template's
Language section. Code, comments, commit messages and PR titles and bodies are always English: not asked.

### Step 4: Read the repo, then draft

Gather only facts the repo shows. Never invent a command:

- **Stack and commands:** `package.json` scripts, `Makefile`, `pyproject.toml`, `composer.json`,
  `Gemfile`, `go.mod`, `Cargo.toml`, CI workflows (the commands CI actually runs win)
- **Layout:** top-level folders and what lives in each, from the tree and the README
- **Conventions:** lint / format config, test folder and naming, commit style from `git log -20`,
  branch naming, docs folders (`docs/`, `CONTRIBUTING.md`)

New mode: build the draft from `references/claude-md-template.md`: the project section filled
from those facts, a line marked `TODO(owner):` for anything unknown, then the Language and
generated text section and the behavioral guidelines.

Merge mode: keep every line of the target. Before adding anything, check each item of the
template against it and build a coverage table; an item counts as covered when a line already
says the same thing in other words:

```
| Template item          | Covered by (quote, line) | Action       |
| Test command           | "npm test" (L12)         | keep         |
| Surgical changes       | "Keep diffs minimal" (L30) | keep       |
| No AI trace            | -                        | add          |
| Simplicity first       | "Prefer abstractions" (L41) | conflict |
```

A row covered in part is `add missing points`: add only the points the file lacks, next to the
line that covers the rest. Add only `add` rows and those points, under headings that match the
file's own style. A `conflict` row keeps the existing rule and is listed for the user to decide.
Nothing is added twice.

Keep it short. CLAUDE.md costs tokens in every session: target under 100 lines, one line per
rule, no prose about what the code already shows.

### Step 5: Attribution settings

Read `.claude/settings.json` and `.claude/settings.local.json` (missing is fine). Then:

- No `attribution` key → propose the block from the template.
- `attribution` already empties both `commit` and `pr` → nothing to do.
- A non-empty `commit` or `pr` (the team's own trailer or line) → ask with AskUserQuestion:
  replace with empty values (Recommended, it is what the no-AI-trace rule needs) / keep theirs.
- `settings.local.json` sets a non-empty `attribution` → it overrides the project file on that
  machine; tell the user. It is personal: never edit it.

### Step 6: Show, then write

Show the whole draft in new mode. In merge mode show the coverage table and only the added lines,
each under the heading it goes into, never the whole file again. Then the conflicts and the
attribution change. The CLAUDE.md rule alone is only an instruction; the setting is what
stops Claude Code adding its trailer and PR line. Ask for an explicit yes. Then write the target
(and the `@AGENTS.md` CLAUDE.md when Step 1 called for it), and merge the attribution keys into
`.claude/settings.json`: create it when missing, otherwise parse it, set only `attribution` and
keep every other key. Never write before the yes.

Do not commit; say which files changed and that they belong in version control so the whole team
gets them.

## Red Flags

- A command in the draft that no file in the repo shows
- Overwriting or reordering an existing CLAUDE.md or AGENTS.md
- Adding a rule the file already states in other words
- Rules written into CLAUDE.md when it only imports AGENTS.md, or split across two CLAUDE.md files
- Raising the suggestion again after a no, or before the user's current request is handled
- A CLAUDE.md that restates the README or describes code line by line
- Secrets, hostnames or personal data copied into the file
- Languages guessed when the user was never asked and never said; asked again when the file says
- A team's own `attribution` value replaced without asking, or `settings.local.json` edited
- `.claude/settings.json` rewritten from scratch, or its other keys dropped

## Verification

- [ ] The rules went into the target from Step 1; an `@AGENTS.md` import is still present
- [ ] Every command in the file appears in a repo file (scripts, Makefile, CI)
- [ ] Unknowns are `TODO(owner):` lines, not guesses
- [ ] Reply and docs languages come from the file, the user's answer or their own words
- [ ] Merge mode: a coverage table was shown and every added item was an `add` row
- [ ] The no-AI-trace rule and the behavioral guidelines are each present once
- [ ] `.claude/settings.json` has empty attribution (or the user chose to keep theirs) and still parses
- [ ] Written only after an explicit yes; an existing file kept intact
