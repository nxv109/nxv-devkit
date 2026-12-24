# PR Body Template

The body of a pull request opened by `/nxv:test` (generic flow, no `pr.skill`). When the repo has
its own template (`.github/pull_request_template.md` or similar), fill that one and fit these
sections into it. Write it in English, whatever `language` says. Skip preambles, keep prose
short, and use the project's `glossary` terms.

```markdown
## Summary

<the smallest visual that makes the change clear>

## Evidence

- **Before:** <screenshot / failing test run / wrong output>
- **After:** <screenshot / passing test run / correct output>

## Merge Danger

**Door:** <one-way | two-way> (<why, one line>)
**Blast radius:** <one or two words> (<what else could be hit>)
**Docs:** <updated in this PR | stale: <doc>, updated by <who>>   (only when a contract changed)

Ticket: <link>
Refs: <parent issue link>   (GitHub ticket only; the ticket itself when it has no parent)
```

## Summary

Pick the one view that shows the point; use two only when one cannot:

- **Pseudocode** for logic or an algorithm.
- **Call tree** for runtime control flow.
- **Component tree** for UI structure, with the state and module boundaries that matter.
- **Shallow file tree** for a refactor or a change of file responsibility.
- **Mermaid** sequence or flow for interaction between components or services.
- **A `diff`-fenced sketch** of any of the above when the shape already exists and the point is
  what changes:

```diff
 on(save)
-  write content
+  if content is unchanged
+    return cached result
+  write new content
```

Keep only the calls, files, props and states the reader needs; one sentence beside the visual says
why the change was made.

## Evidence

Show the change working, as a before and after:

- **Screenshot or video** — best, for anything visual. Use the files from the verify step. The
  agent cannot upload them: keep the Evidence line as text and add `Screenshot: attach <file name>
  here`; the user attaches the file on GitHub and deletes that line. Never write a local path or
  an image link to a local file.
- **Test run** — next best: the Prove-It test failing before the fix and passing after, named as
  it is in the code, with the command that ran it.
- **Output** — console or API output before and after.

Verification skipped or not possible → write "Not verified on <platform>" with the reason. Never
claim a check that did not run.

## Merge Danger

- **Door:** a two-way door is cheap to walk back (revert and redeploy); a one-way door is not
  (data migration or deletion, a public API or contract change, an external side effect such as
  emails sent or payments made). Name the step that makes it one-way.
- **Blast radius:** who or what is hit if it is wrong — one screen, shared component, every API
  consumer, layout shift, mobile breakpoints, other repos. List the screens that share the
  changed code.
- **Docs:** a changed endpoint, response field, error code, enum or column updates its spec or
  reference doc in this PR. When it cannot, name the doc that is now stale and who updates it.

## Ticket and Refs

- **Ticket:** the ticket this PR solves.
- **Refs:** the parent issue of that ticket, or the ticket itself when it has no parent. Write a full
  URL or `<owner>/<repo>#<n>`, on its own line. `/nxv:release-issue` fills the Issue and Story
  columns from this line and does not read `Ticket:`. A Redmine ticket or no ticket → leave the
  line out.
