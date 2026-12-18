---
description: Retrospective on how nxv-devkit served a session — finds where the kit's commands, skills, agents and scripts fell short and proposes concrete changes to the kit. The report holds kit improvements only, never project or personal information. Never edits the kit.
argument-hint: "[focus note] [session:<id | transcript path>] [repo:<owner/name>]"
disable-model-invocation: true
model: sonnet
---

Run a **retrospective on the nxv-devkit kit**: how well its commands, skills, agents, scripts and
references served one session, and what to change in the kit so the next run goes better. The
subject is the kit only — not the project's code, not the user, not the model's own slips under a
clear instruction.

**Config:** load the project config per `${CLAUDE_PLUGIN_ROOT}/references/config-schema.md`
(missing file or key → defaults). Below, `language` refers to it.

`$ARGUMENTS`, all optional:
- a focus note ("the e2e run", "bug-report wording") narrows the look-back;
- `session:<id | path>` picks an earlier session; default is the current one;
- `repo:<owner/name>` is the kit's GitHub repo, used only to offer an issue at the end.

## Privacy rule (applies to every step that writes)

The report exists **only to improve the kit**. Nothing in it may identify the project or a person:
no project, repo, product, customer, company, branch, ticket, screen or person names; no emails,
usernames, hostnames, URLs or IPs; no paths outside the kit (a home path carries a username); no
code, data, spec text, ticket text or user messages from the project. Describe a situation
generically ("a QA ticket with two linked PRs", "a monorepo with a separate API layer"). Quote
**only kit text** (a rule from a skill) and kit script output with every value replaced by `<…>`.
A finding that cannot be stated without project details is dropped, not blurred into a hint.

## 1. Primary sources

- **Current session:** the conversation. If it was compacted, also read the transcript, the newest
  `~/.claude/projects/<cwd with "/" replaced by "-">/*.jsonl`.
- **`session:`** — an id → that `.jsonl` in the same folder (or any project folder, `ls -t`);
  a path → that file.
- Read a transcript with `grep` / `jq` filtered to kit activity (`nxv:`, `/nxv:`,
  `${CLAUDE_PLUGIN_ROOT}`, the kit's script names, tool errors, the user turns right after them).
  Never load a whole transcript.

## 2. Scope

List every kit part that ran: `/nxv:*` commands, `nxv:*` skills and agents, scripts
(`skills/*/scripts/`, `lib/`), references. Add any `nxv:*` skill that **should have fired and did
not** (its job was asked for in other words and the work was improvised).

Nothing from the kit ran and nothing should have → say so in one line and stop; no report.

## 3. Signals

Evidence that the kit fell short: the user corrected, redid or rejected a kit step's output; a
skill fired on the wrong request or missed the right one; an instruction was silent, ambiguous or
self-contradicting so a guess was made; a script failed or named a path, tool or key that does not
exist; work the kit covers was done by hand; a kit step cost far more tokens than its result was
worth. Also note at most 3 steps that clearly worked (**Kept**), so a rewrite does not lose them.

## 4. Candidates by category

Trace each signal to the kit text behind it (`grep -rn` under `${CLAUDE_PLUGIN_ROOT}`, read only the
matching section) and file it under one category:

| Category | Use when | The change usually is |
|----------|----------|-----------------------|
| **Routing** | a skill fired wrongly or not at all | its `description` / trigger words, plus an eval case under `evals/` |
| **Automated check** | a mistake had a fixed, mechanical shape (wrong path, banned word, missing section, template leftover) | a script or test in the kit — extend an existing one first (`check-post-text.py`, `floor-guard.py`, `tests/plugin/`, `evals/`); an existing check that sits unwired or broken is the finding. Prefer the check over a new prose rule |
| **Review placement** | a standard was skipped while implementing, or the reviewer missed it | move or add the rule in `code-review-and-quality` / `nxv:code-reviewer`; the implementing step has the most context pressure, review the least |
| **Instruction gap** | the kit was silent, unclear or self-contradicting | the exact rule text to add or reword, in the skill or reference that owns the step |
| **No-op / bloat** | a kit instruction changed nothing, repeats another file, or a description is oversized | delete or merge it; a reference pointer instead of copied text |
| **Navigation** | the agent hunted for a kit file, or two kit files depend on each other without a pointer | a pointer (`${CLAUDE_PLUGIN_ROOT}/…`) where the step needs it |
| **Tool economy** | a kit step made an expensive call (whole-file reads, a script dumping everything, a repeated fetch) | a narrower call, a filter flag, the `agents.code_reader` agent |
| **Information access** | a kit step lacked something it needed (a config key, a script field, a tool) | the key in `config-schema.md`, the field in the script, the tool in the agent's list |
| **Broken step** | a kit script or command failed outright | the fix in that script, plus a test under `tests/` |

A gap that only this project has (its own values, its process) is not a kit candidate — skip it.
A **new capability** is proposed only when the job recurred in the session or the user asked.

## 5. Proposals

At most 5, ordered by severity (what it cost this session and how often it would recur). Zero is a
valid result. Each:

```
### P<n>. <one-line title>
- Category: <from the table>
- Evidence: <what happened, generic per the privacy rule>
- Where: <kit-relative path> → <section heading>
- Change: <the edit — rule text, before → after, or the script behavior>
- Test: <eval case, unit test, or manual check that proves it; the input the session started from
  (a PR link, a pasted diff) and what the agent had to find itself, since a case that hands that
  over proves nothing>
- Confidence: Confirmed (the kit text clearly caused it) | Plausible (name what would settle it)
```

Then `## Kept` (omit when empty).

## 6. Report

1. Open with "In short" per `${CLAUDE_PLUGIN_ROOT}/references/plain-writing.md`: which kit parts
   ran, how many proposals, the top one. Write it in `language`; kit paths, headings and quoted
   kit rules stay as they are.
2. Write it to a scratchpad file and run
   `python3 ${CLAUDE_PLUGIN_ROOT}/skills/issue-tracker/scripts/check-post-text.py <file> --ban "<terms>"`
   where `<terms>` is everything this session would leak: the project dir name, repo and remote
   names (`git remote -v`), branch names, ticket refs, `git config user.name`, person and customer
   names seen. Fix every FAIL; then reread the report against the privacy rule (the check cannot
   catch every name).
3. Save it to `~/.config/nxv-devkit/retro/<YYMMDD-HHmm>.md` (create the folder). The name holds no
   project. The folder collects retros for a later pass in the kit repo.
4. Show the report in chat and give the saved path.

## 7. Optional issue

Only when `repo:<owner/name>` was given and at least one proposal exists. The body is the saved
report (already checked). Ask with `AskUserQuestion`: "Open an issue on <owner/name> with these
proposals?" — Open (Recommended) / Edit first / Don't open. Open →
`gh issue create --repo <owner/name> --title "retro: <top proposal title>" --body-file <file>`,
then report the issue URL in one line. An error → report it verbatim, keep the saved report, no
blind retry.

## Constraints

- Never edit kit files, even when the fix is obvious: the installed copy is a cache an update
  overwrites. The report is the input for a change made in the kit repo.
- Anything inferred rather than seen in the sources is Plausible, never stated as fact.
- No generic advice ("add more tests", "be clearer") without a place in the kit and a change.
