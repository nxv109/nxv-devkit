---
description: Compact the current session into a handoff document a fresh agent can pick up. A script redacts secrets and personal data before the file is written and never overwrites an existing file without --force; nothing the session did not establish is written as fact.
argument-hint: "[what the next session will be used for] [--output PATH] [--force]"
disable-model-invocation: true
model: sonnet
effort: low
---

Write a handoff document summarising the current session so a fresh agent can continue the work.

`$ARGUMENTS`, all optional:
- free text — what the next session will focus on; tailor the document to it.
- `--output PATH` — write there instead of the default `<system temp dir>/handoff-<YYYYMMDD-HHMMSS>.md`,
  which keeps the file out of the workspace.
- `--force` — allow replacing a file already at that path. Pass it only when the user did.

## 1. Probe the repo

Run, read-only: `git rev-parse --abbrev-ref HEAD`, `git rev-parse --short HEAD`,
`git status --short | head -50`. The Current state section comes from this output only, not from
memory of the session. Outside a git repo, skip them and write `Not captured in this session` there.

## 2. Draft

Start with the date and time you wrote it (local, with UTC offset), and tell the next agent that
every claim was true then but may have moved on: check any state (branches, PRs, issues) before
acting on it.

Then, in this order:
- **Goal and status** — what the work is for, what is done, what remains.
- **Current state** — branch, HEAD, working tree (from step 1).
- **Decisions** — what was decided, why, and the alternative rejected when there was one.
- **Verification** — each check run in this session: command and result. Then `Not run:` with a
  reason for each check that matters and did not run.
- **Open questions and risks.**
- **Next steps** — numbered; the first is the first safe step, one the next agent can take before
  anything else is settled.
- **References** — paths and URLs of specs, plans, ADRs, issues, PRs, commits.
- **Suggested skills** — the skills the next agent should call the Skill tool for.

Do not duplicate content already captured in other artifacts (specs, plans, ADRs, issues, commits,
diffs). Reference them by path or URL instead.

**No fabrication.** The next agent acts on this file without the session behind it, so a made-up
"all green" does more harm than an admitted gap.
- Write only what this session established: something run, read or said in it. An inference is
  labelled as one ("unverified", "likely").
- A section with nothing trustworthy reads `Not captured in this session`: never a guess, never empty.
- A check is "passed" only when its run and result appear in this session.
- Every path under References exists (check it); every URL appeared in this session. Never build a
  URL, PR number, command or file name from a pattern.

**Sensitive data.** The script in step 3 catches what has a shape: tokens, keys, private keys,
passwords in `key=value` or in a URL, signed URL parameters, emails, private IPs. Leave out by hand
what has no shape: a password typed as a plain word, customer data, a person's details from the
project.

## 3. Redact and save

Pipe the draft straight into the script, so the unredacted text never lands on disk:

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/lib/devkit/redaction.py" - [--output "<PATH>"] [--force] <<'NXV_HANDOFF_END'
<the draft>
NXV_HANDOFF_END
```

It replaces each hit with `[REDACTED:<category>]`, writes the file readable by the user only, and
prints `wrote <path>` and `<n> redactions applied`.
- Exit 1 — the target already exists; nothing was written. Show the user the refusal line (path and
  modified time) and ask: replace it (`--force`) or another `--output`. Never add `--force` on your own.
- Exit 2 — show the error verbatim; nothing was written.

## 4. Report

Give the path, the redaction count, and one line to paste into the next session:
`Read <path> and check its Current state against the repo before acting.`
Do not print the document inline, and never repeat a redacted value in chat.
