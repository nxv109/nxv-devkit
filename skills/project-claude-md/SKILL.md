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

### Step 1: Check

```bash
top=$(git rev-parse --show-toplevel 2>/dev/null || pwd)
ls "$top/CLAUDE.md" "$top/.claude/CLAUDE.md" 2>/dev/null
```

- Neither exists → Step 2.
- One exists and the user asked for an update → read it whole, go to Step 3 in merge mode.

### Step 2: Suggest, once

When the user is in the middle of a request, finish that first or put the suggestion in one line
at the end of the reply. Write it in the user's language:

```
This repo has no CLAUDE.md. Want me to draft one (commands, conventions, coding guidelines)? I'll show it before writing.
```

No, or no answer → drop it for the session. Point out the opt-out once:
`suggest_claude_md: false` in `.claude/nxv-devkit.yml`.

### Step 3: Ask the languages

One AskUserQuestion call with two questions, unless the user already stated them:

| Question | Options | Recommended |
|----------|---------|-------------|
| Language for Claude's replies in this project? | Vietnamese / English / Japanese | `language` from `.claude/nxv-devkit.yml`, else the user's message language |
| Language for docs (README, `docs/`, specs, PR bodies, ticket notes)? | Vietnamese / English / Japanese | the language the existing docs are written in |

Put the recommended option first, labelled `(Recommended)`. The answers fill the template's
Language section. Code, comments and commit messages are always English: not asked.

### Step 4: Read the repo, then draft

Gather only facts the repo shows. Never invent a command:

- **Stack and commands:** `package.json` scripts, `Makefile`, `pyproject.toml`, `composer.json`,
  `Gemfile`, `go.mod`, `Cargo.toml`, CI workflows (the commands CI actually runs win)
- **Layout:** top-level folders and what lives in each, from the tree and the README
- **Conventions:** lint / format config, test folder and naming, commit style from `git log -20`,
  branch naming, docs folders (`docs/`, `CONTRIBUTING.md`)

Build the draft from `references/claude-md-template.md`: the project section filled from those
facts, a line marked `TODO(owner):` for anything unknown, then the Language and generated
text section and the behavioral guidelines.

Merge mode: keep every line of the existing file; add only the sections or guidelines it lacks.
A guideline that contradicts an existing rule → keep the existing rule and list the conflict.

Keep it short. CLAUDE.md costs tokens in every session: target under 100 lines, one line per
rule, no prose about what the code already shows.

### Step 5: Show, then write

Show the whole draft (merge mode: only what is added) and the attribution block for
`.claude/settings.json` from the template, which makes Claude Code itself stop adding its commit
trailer and PR line; the CLAUDE.md rule alone is only an instruction. Ask for an explicit yes.
Then write `CLAUDE.md` at the git toplevel (or update the file that exists) and merge the block
into `.claude/settings.json`: create the file when missing, otherwise parse it, set only the
`attribution` keys and keep every other key. Never write before the yes.

Do not commit; say which file changed and that it belongs in version control so the whole team
gets it.

## Red Flags

- A command in the draft that no file in the repo shows
- Overwriting or reordering an existing CLAUDE.md
- Raising the suggestion again after a no, or before the user's current request is handled
- A CLAUDE.md that restates the README or describes code line by line
- Secrets, hostnames or personal data copied into the file
- Languages guessed when the user was never asked and never said
- `.claude/settings.json` rewritten from scratch, or its other keys dropped

## Verification

- [ ] Every command in the file appears in a repo file (scripts, Makefile, CI)
- [ ] Unknowns are `TODO(owner):` lines, not guesses
- [ ] Reply and docs languages come from the user's answer or their own words
- [ ] The no-AI-trace rule and the behavioral guidelines are each present once
- [ ] `.claude/settings.json` has the attribution block and still parses; its other keys unchanged
- [ ] Written only after an explicit yes; an existing file kept intact
