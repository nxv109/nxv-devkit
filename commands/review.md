---
description: Conduct a five-axis code review — correctness, readability, architecture, security, performance — plus a Spec axis against the ticket or spec
argument-hint: "[PR URL | owner/repo#n] [full]"
model: sonnet
effort: high
---

Invoke the `nxv:code-review-and-quality` skill.

**A PR given** (`$ARGUMENTS` holds a PR URL or `owner/repo#n`, `full` forces a first review): run
`python3 ${CLAUDE_PLUGIN_ROOT}/skills/code-review-and-quality/scripts/review-mode.py <PR> [--full]`
and open the review with `Mode: <MODE>, <REASON>`.
- `first`: review the whole PR as below. Read its review threads first
  (`gh api --paginate repos/<owner>/<repo>/pulls/<n>/comments`): do not raise a point a thread
  already raised, and list the open threads on one `Threads:` line.
- `re-review`: review only `SINCE..HEAD` per
  `${CLAUDE_PLUGIN_ROOT}/skills/code-review-and-quality/references/re-review.md`, not the five axes
  over the whole PR.
- `up-to-date`: no commit since your review. List your threads still open and stop.
- Exit 2: say why in one line, then review the whole PR.

**Route first.** Judge the change against `${CLAUDE_PLUGIN_ROOT}/references/model-escalation.md`. If it is
high-risk and you have an Agent tool, spawn one `nxv:code-reviewer` subagent with `model: opus`
instead of reviewing here. Its brief is short: the diff command, the ticket, spec or plan path, any
finding the user already accepted, the mode line with `SINCE..HEAD` for a re-review, and "run `nxv:code-review-and-quality` and answer in your Output
Format". The axes, floor guard, categories and output format are in the skill and the agent file, so
do not paste them. Check its report per "Trusting a
subagent's report" in `${CLAUDE_PLUGIN_ROOT}/references/orchestration-patterns.md`, then give it to
the user. Otherwise review in this session.

Review the current changes (staged or recent commits) across all five axes:

1. **Correctness** — Does it match the spec? Edge cases handled? Tests adequate?
2. **Readability** — Clear names? Straightforward logic? Well-organized?
3. **Architecture** — Follows existing patterns? Clean boundaries? Right abstraction level?
4. **Security** — Input validated? Secrets safe? Auth checked? (Use the `nxv:security-and-hardening` skill)
5. **Performance** — No N+1 queries? No unbounded ops? (Use the `nxv:performance-optimization` skill)

Plus the **Spec axis**, run in parallel by a fresh-context subagent when a ticket or spec exists:
missing or partial requirements, scope creep, requirements implemented wrongly — reported under
its own `## Spec` heading (see the skill). Match the diff against the smell baseline in
`${CLAUDE_PLUGIN_ROOT}/references/code-smell-baseline.md` as judgement calls.

Run the floor guard the skill describes (Step 2) and report its findings under Correctness.

Categorize findings as Critical, Required, Optional, or Nit, each with its verdict (Confirmed or
Plausible) and an ID (`C1`, `R1`…). The ID, the severity word and the verdict sit on the finding's
own line: `C1 src/users.js:10: Critical Confirmed: <what>. <fix>.` Group them under headings if you
like, but a heading or a bold line above the finding does not replace the severity word on it.
An axis with no finding is reported on a `Searched:` line (axis, then what was read or searched),
never as a bare "no issues". Output a structured review with specific file:line references and fix recommendations, opening
with "In short" per `${CLAUDE_PLUGIN_ROOT}/references/plain-writing.md`. Keep each finding short;
security, data-loss and architectural findings get full sentences per its "When short is not enough".
