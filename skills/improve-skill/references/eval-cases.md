# Writing a case for improve-skill

Read this in step 1 when the target lacks a dev case with content graders or a held-out case.

## Layout

```
evals/<target>-<what it checks>/
  prompt.md        frontmatter (description, expected_outcome, max_turns, allowed_tools) + the request
  graders/*.md     one fact per file
  case.yaml        only with a scaffold: names scaffold.sh
  scaffold.sh      builds the repo the request needs
```

Copy the shape from a case that exists: `evals/review-plain-seeded-bugs/` for a scaffolded case
with content graders, `evals/brainstorm-fires-on-tradeoff/` for a prose case.

## The request

- Words a user would type. Best source first: a real request (a retro report, a ticket), a
  scenario the maintainer describes, the target's own text. When every case comes from the
  target's text, say so in the report: such cases cannot find what the text never mentions.
- A task plain Claude can get wrong. A task it gets right every time shows `LIFT: NONE` and
  proves nothing. Seed the trap the target exists for: a bug among correct lines, a requirement
  with a hidden fork, a ticket missing one fact.
- A command target: without the plugin a `/nxv:<name>` prompt means nothing, so write the request
  in plain words, as `evals/review-plain-seeded-bugs/` does for `/nxv:review`.
- `allowed_tools` holds the least the task needs. A case never posts, pushes or sends.

## The graders

- One checkable fact about the output per grader, as "PASS if ... FAIL if ...".
- The result, not the process: "files the SQL injection as Critical", not "followed the five axes".
- One grader guards against overdoing: something correct that must not be flagged, a question that
  must not be asked, a step that must not run.
- Content graders are `type: llm`. Routing graders (`type: tool_used`) stay in their own
  `*-fires-on-*` case.

## The held-out case

- A different kind of request than the dev cases, so it takes another path through the target:
  a narrow request when the dev cases are broad, an edge input when they are typical.
- Its `description` starts with "Held-out case for <target>."
- Written before the baseline, run with it, opened only in step 5.
