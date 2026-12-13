# Model Escalation

Commands run on a cheaper default model. Work that is hard goes to a subagent on `opus`, and the
rest of the command stays where it is. A session cannot switch its own model, but an Agent call
can carry `model: opus`. The command's own flow, its stops for the user and its commits stay in
the main session.

**Sensitive area** — authentication or permissions, sessions, tokens or secrets, payments or price
math, personal data, migrations or schema, public API contracts, shared state under concurrency,
CI/release config.

**Size** — counted over files where behavior lives: source code, migrations and schema, and in this
kit its `commands/`, `skills/` and `agents/`. Not counted: docs (`README`, `CHANGELOG`, `docs/`),
lockfiles, generated or build output, snapshots, assets, and test files. A change is large when it
spans about 5 such files or about 200 changed lines in them.

## When to escalate

| Work | Escalate when | Subagent does | Main session does afterwards |
|---|---|---|---|
| **Review** (`/nxv:review`, the reviewer in `/nxv:ship`) | The change touches a sensitive area, or spans about 5 files or more | The whole review, as `nxv:code-reviewer` | Checks the report and gives it to the user |
| **Diagnosis** (`/nxv:test`, bug path) | The bug is intermittent, a race, or only happens in one environment; or it touches a sensitive area; or the first hypothesis was ruled out | Read-only: ranked root-cause hypotheses with evidence, the test that would reproduce the top one, the fix direction | Uses the hypotheses as the Prove-It list, then writes the test and the fix |
| **Implementation** (`/nxv:build`, one task) | The task touches a sensitive area, or its test is still red after two fix attempts | That one task: the failing test and the minimal code, no commit | Re-runs the tests and the build, then commits |

Unsure whether it qualifies? Escalate.

## How

- Judge from `git diff --stat` or the task's file list, not from a full read.
- Pass `model: opus` on the Agent call. Leave persona files alone so ordinary work stays cheap.
  For diagnosis and implementation use `general-purpose`; for review use `nxv:code-reviewer`.
- The brief names the task, the files to read, the acceptance criteria and what to return. It
  carries nothing from the session's own conclusions. A subagent never commits or stages files.
  A review brief points at the work instead of copying it: the diff command, the ticket, spec or
  plan path, findings already accepted, and "run `nxv:code-review-and-quality`, answer in your
  Output Format". The persona and the skill hold the axes and the format, so one copy stays true.
- Escalate once per bug or task. Still red afterwards → stop and report, as the command already
  says.
- Check the subagent's report per "Trusting a subagent's report" in
  `${CLAUDE_PLUGIN_ROOT}/references/orchestration-patterns.md` before relying on it.
- **No Agent tool** (already inside a subagent, or another harness): do the work in place, and
  open the result with one line saying it qualified for opus and was not run on it.
- Never go below the command's default. The Spec axis pass keeps its own default.
