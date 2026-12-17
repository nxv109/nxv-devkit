# CLAUDE.md

## Project

nxv-devkit: a Claude Code plugin (`nxv`, marketplace `nxv-devkit`) with a spec → plan → build → test → review → ship workflow, QA bug analysis and release skills. Used by dev teams through `/nxv:<command>`.

- Stack: Markdown skills, commands and agents; Python 3 (stdlib `unittest`, PyYAML) for `lib/` and tests; shell hooks
- Layout: `commands/` slash commands · `skills/<name>/SKILL.md` + `references/` · `agents/` subagents · `hooks/` session hooks · `lib/` Python helpers (`devkit`, `e2e`, `release`) · `references/` shared checklists and templates · `templates/` example config · `evals/` prompt + graders per skill · `tests/` unittest suites · `.github/` CI and upstream watch

## Commands

- Install: `python -m pip install pyyaml`
- Test (all): `for s in plugin text release e2e review upstream; do python -m unittest discover -s tests/$s; done` (CI runs these on Python 3.9 and 3.12)
- Test (one suite / one file): `python -m unittest discover -s tests/plugin` / `python -m unittest discover -s tests/plugin -p test_frontmatter.py`
- Secret scan: CI runs `gitleaks git` over the full history; keep `.env*` and tokens out of the repo
- TODO(owner): no lint, format or build command found in the repo

## Conventions

- The plugin holds no project-specific values; paths, trackers and languages come from the user's `.claude/nxv-devkit.yml` (keys in `references/config-schema.md`, example in `templates/nxv-devkit.example.yml`)
- `SKILL.md` stays under 200 lines (caps in `tests/plugin/test_skill_size.py` may only go down); put detail in the skill's `references/`
- Everything under `skills/` and `evals/` is English only (`tests/plugin/test_skills_language.py`)
- Output text a skill produces follows `references/post-text-tells.md` and `references/plain-writing.md`: no em dashes, no slop words
- New or changed skill behavior gets an `evals/<name>/` case (`prompt.md` + `graders/`)
- User-visible changes go under "Unreleased" in `CHANGELOG.md`
- Commits: Conventional Commits, `feat(scope): summary` (see `references/commit-message.md`); branches: `feat/<topic>`; merged by PR
- Docs: `README.md`, `CHANGELOG.md`, `docs/`; credit adapted upstream work in `NOTICE`

## Language and generated text

- Reply to the user in Vietnamese.
- Write docs (README, `docs/`, specs, ticket notes) in English.
- Write code, identifiers, code comments, commit messages and PR titles and bodies in English.
- Nothing written to the repo or posted for others carries a trace of AI: no "Generated with
  Claude Code" or 🤖 line in PR bodies, no `Co-Authored-By: Claude` trailer in commits, no
  "As an AI", "Certainly!" or other chat residue in commits, PRs, comments, docs or ticket notes.
  This rule overrides any default attribution.

## Behavioral guidelines

These bias toward caution over speed. For a trivial task, use judgment.

### 1. Think before coding

Don't assume. Don't hide confusion. Surface trade-offs.

- State your assumptions. If unsure, ask.
- Several readings of the request → list them; don't pick one silently.
- A simpler approach exists → say so, and push back when it is warranted.
- Something is unclear → stop, name what is unclear, ask.

### 2. Simplicity first

The least code that solves the problem. Nothing speculative.

- No features beyond what was asked.
- No abstraction for code used once.
- No flexibility or configuration nobody asked for.
- No error handling for cases that cannot happen.
- 200 lines that could be 50 → rewrite.

Check: would a senior engineer call this overcomplicated? Then simplify.

### 3. Surgical changes

Touch only what you must. Clean up only your own mess.

- Don't "improve" nearby code, comments or formatting; don't refactor what isn't broken.
- Match the existing style, even where you would do it differently.
- Unrelated dead code → mention it, don't delete it.
- Remove imports, variables and functions that your change made unused; leave older dead code
  unless asked.

Test: every changed line traces back to the request.

### 4. Goal-driven execution

Define what done means. Loop until it is verified.

- "Add validation" → write tests for the invalid inputs, then make them pass.
- "Fix the bug" → write a test that reproduces it, then make it pass.
- "Refactor X" → tests pass before and after.

For multi-step work, state a short plan where each step names its check:

```
1. <step> → verify: <check>
2. <step> → verify: <check>
```

Clear success criteria let you work on your own; "make it work" needs constant clarification.
