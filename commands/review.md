---
description: Conduct a five-axis code review — correctness, readability, architecture, security, performance — plus a Spec axis against the ticket or spec
---

Invoke the `nxv:code-review-and-quality` skill.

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
Plausible) and an ID (`C1`, `R1`…).
Output a structured review with specific file:line references and fix recommendations, opening
with "In short" per `${CLAUDE_PLUGIN_ROOT}/references/plain-writing.md`. Keep each finding short;
security, data-loss and architectural findings get full sentences per its "When short is not enough".
