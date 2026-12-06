# CLAUDE.md template

Fill the project section from repo facts only. Drop a section the repo gives nothing for, or
leave one `TODO(owner):` line in it. Fill the two languages from the user's answers. Copy the
generated-text rule and the behavioral guidelines as written; adapt the wording only to fit a
rule the project already has.

````markdown
# CLAUDE.md

## Project

<one line: what this is and who uses it>

- Stack: <language, framework, database>
- Layout: `<dir>/` <what lives there> · `<dir>/` <what lives there>

## Commands

- Install: `<command>`
- Dev server: `<command>`
- Test (all / one file): `<command>` / `<command>`
- Lint / format: `<command>`
- Build: `<command>`

## Conventions

- <code style or lint rule that is not enforced by a tool>
- Tests live in `<path>`, named `<pattern>`
- Commits: <style seen in git log>; branches: <pattern>
- Docs: <where specs, ADRs or API docs live>

## Language and generated text

- Reply to the user in <reply language>.
- Write docs (README, `docs/`, specs, ticket notes) in <docs language>.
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
````

## `.claude/settings.json` attribution block

Project scope, so it holds for everyone on the repo. An empty string removes the commit trailer
and the PR line; `sessionUrl: false` drops the session link. The deprecated `includeCoAuthoredBy`
is ignored once these are set.

```json
{
  "attribution": {
    "commit": "",
    "pr": "",
    "sessionUrl": false
  }
}
```
