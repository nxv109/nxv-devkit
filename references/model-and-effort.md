# Model and Effort

How to pick `model:` and `effort:` for a command, a skill or an agent. Hard work inside a command
that runs on a cheaper model escalates per `references/model-escalation.md`.

## How the fields behave

| Where | Behavior |
|---|---|
| Command or skill, run by the user as `/name` | `model:` and `effort:` hold for that turn; the next prompt runs on the session's settings again. |
| Skill that Claude invokes itself (Skill tool) | The session keeps its model; `model:` has no effect. Changing the model there takes a subagent. |
| Agent | `model:` and `effort:` in the agent file hold while it runs. `model` / `effort` passed on the Agent call win over them. |
| Effort levels | `low`, `medium`, `high`, `xhigh`, `max`. A level the model lacks falls back to the highest one it has. |
| Default effort | `medium` on Opus 5.5, Sonnet 5.5 and Haiku 5.5. |
| `CLAUDE_CODE_EFFORT_LEVEL` | Overrides every `effort:`. |
| The session model | Only the user changes it, with `/model`. A command cannot. |
| Checking | `claude -p "/name" --model <another> --output-format stream-json --verbose` shows the `model` of each assistant message. Nothing shows the applied effort. |

## Rules

- **Model follows difficulty**: ambiguity, novelty and judgement call for the stronger model.
- **Effort follows the cost of a mistake nobody catches**: where tests catch errors, keep the
  default; where a miss slips through (a plan, a review, a security pass), raise it.
- **Write `effort:` only when it differs from `medium`.**
- **Do not pin a cheaper model on work whose difficulty changes from call to call** unless the
  command has an escalation path to opus.
- **`max` only for a decision that is hard to undo**; `xhigh` is the ceiling for routine work.

## By kind of work

| Kind of work | Model | Effort |
|---|---|---|
| Analysis or a decision in one turn that steers every later step (plan, CR, bug analysis, ship) | opus | `high`, `xhigh` for a plan |
| Dialogue over many turns (spec, requirement discovery) | opus | default |
| Long build or test loop where tests catch mistakes | sonnet | default, plus an escalation path |
| Review or audit, where a miss slips through | sonnet, escalating on risk | `high` |
| Security audit | opus | `xhigh` |
| Writing to a fixed template (fix report, handoff, generated doc) | sonnet | `low` |
| Reading and summarizing for the main session | haiku | `low` |
