---
description: Run the pre-launch checklist via parallel fan-out to specialist personas, then synthesize a go/no-go decision
disable-model-invocation: true
model: opus
effort: high
---

Invoke the `nxv:shipping-and-launch` skill.

`/nxv:ship` is a **fan-out orchestrator**. It runs three specialist personas in parallel against the current change, then merges their reports into a single go/no-go decision with a rollback plan. The personas operate independently — no shared state, no ordering — which is what makes parallel execution safe and useful here.

**Config:** load the project config per `${CLAUDE_PLUGIN_ROOT}/references/config-schema.md` (missing file or key → defaults). Below, `agents.*` and `layers` refer to it.

> **Layer gates:** when the change touches a `layers[]` entry that sets `gates`, the go/no-go requires that layer's gate evidence lines per its doc (gate IDs, statuses, named profiles) — never ad-hoc commands, never a silent skip. A gate the doc allows to skip locally is a go only once the matching CI job of the PR is green.

## Phase A — Parallel fan-out

Spawn three subagents concurrently using the Agent tool. **Issue all three Agent tool calls in a single assistant turn so they execute in parallel** — sequential calls defeat the purpose of this command.

Each call passes `subagent_type` from the config (defaults in parentheses):

1. **`agents.reviewer`** (`nxv:code-reviewer`) — Run a five-axis review (correctness, readability, architecture, security, performance) plus the Spec pass against the ticket or spec, on the staged changes or recent commits. Output the standard review template. When the change is high-risk per `${CLAUDE_PLUGIN_ROOT}/references/model-escalation.md`, pass `model: opus` on this call; the other two personas keep their own defaults.
2. **`agents.security`** (`nxv:security-auditor`) — Run a vulnerability and threat-model pass. Check OWASP Top 10, secrets handling, auth/authz, dependency CVEs. Output the standard audit report.
3. **`agents.tests`** (`nxv:test-engineer`) — Analyze test coverage for the change. Identify gaps in happy path, edge cases, error paths, and concurrency scenarios. Output the standard coverage analysis.

In other harnesses without an Agent tool, invoke each persona's system prompt sequentially and treat their outputs as if returned in parallel — the merge phase still works.

Constraints (from Claude Code's subagent model):
- Subagents cannot spawn other subagents — do not let one persona delegate to another.
- Each subagent gets its own context window and returns only its report to this main session.
- If you need teammates that talk to each other instead of just reporting back, use Claude Code Agent Teams and reference these personas as teammate types (see `${CLAUDE_PLUGIN_ROOT}/references/orchestration-patterns.md`).

**Persona customization.** Plugin agents are namespaced (`nxv:code-reviewer`), so a project's own `.claude/agents/code-reviewer.md` does not replace them — both exist. To use your own personas, point `agents.reviewer`, `agents.security` or `agents.tests` at them in the project config.

## Phase B — Merge in main context

Once all three reports are back, the main agent (not a sub-persona) synthesizes them. Before
counting a persona's `No issues.` as clean or quoting one of its `path:line` findings, apply the two
checks in `${CLAUDE_PLUGIN_ROOT}/references/orchestration-patterns.md` → "Trusting a subagent's report".

1. **Code Quality** — Aggregate Critical/Required findings from the reviewer and any failing tests, lint, or build output. Resolve duplicates between reviewers.
2. **Security** — Promote any Critical/High security findings to launch blockers. Cross-reference with the reviewer's security axis.
3. **Performance** — Pull from the reviewer's performance axis; cross-check Core Web Vitals if applicable.
4. **Accessibility** — Verify keyboard nav, screen reader support, contrast (not covered by the three personas — handle directly here, or use `${CLAUDE_PLUGIN_ROOT}/references/accessibility-checklist.md`).
5. **Infrastructure** — Env vars, migrations, monitoring, feature flags. Verify directly.
6. **Documentation** — README, ADRs, changelog. Verify directly.

## Phase C — Decision and rollback

Produce a single output, written for a reader who was not in the session
(`${CLAUDE_PLUGIN_ROOT}/references/plain-writing.md`):

```markdown
## Ship Decision: GO | NO-GO

### Blockers (must fix before ship)
- [Source persona: Critical finding + file:line]

### Recommended fixes (should fix before ship)
- [Source persona: Required finding + file:line]

### Acknowledged risks (shipping anyway)
- [Risk + mitigation]

### Rollback plan
- Trigger conditions: [what signals would prompt rollback]
- Rollback procedure: [exact steps]
- Recovery time objective: [target]

### Specialist reports (full)
- [reviewer report]
- [security report]
- [test-coverage report]
```

## Rules

1. The three Phase A personas run in parallel — never sequentially.
2. Personas do not call each other. The main agent merges in Phase B.
3. The rollback plan is mandatory before any GO decision.
4. If any persona returns a Critical finding, the default verdict is NO-GO unless the user explicitly accepts the risk.
5. **Skip the fan-out only if all of the following are true:** the change touches 2 files or fewer, the diff is under 50 lines, and it does not touch auth, payments, data access, or config/env. Otherwise, default to fan-out. `/nxv:ship` is designed for production-bound changes — when the blast radius is non-trivial, run the parallel review even if the diff looks small.
