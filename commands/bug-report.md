---
description: Write the fix report for QA — Cause · Solution · Impact range · PR. Bullets, short, no mention of code. Post it to the ticket (Redmine / GitHub issue).
argument-hint: "<PR link | branch | ticket id | fix description> [ticket:<ticket id | GitHub issue>] [screen:<code>]"
model: sonnet
effort: low
---

Write the **fix report for QA** after the bug is fixed, then post it to the ticket. The reader is
QA — they do not read code, they only need to know: **what caused the bug, how it was fixed, what must be retested.**

**Config:** load the project config per `${CLAUDE_PLUGIN_ROOT}/references/config-schema.md`
(missing file or key → defaults). Below, `language`, `glossary`, `agents.*` refer to it.

`$ARGUMENTS` is the fix to report: a PR link, branch name, ticket id, or a short description.
Empty → ask the user, do not make it up. A PR link / branch → get the diff via the
`agents.code_reader` agent, do NOT use `Read` directly. The ticket ref is identified, read and
written with the `nxv:issue-tracker` skill (`${CLAUDE_PLUGIN_ROOT}/skills/issue-tracker/SKILL.md`).

## Content
- Only note points **directly related to the bug and the fix**. Leave out refactors, formatting, renames,
  changes that do not affect behavior.
- A section with **no impact / no change** → **delete that section entirely**. Do not write
  "no change", do not leave an empty placeholder.
- Write at the level of **behavior the user sees**: which screen, which action, what result.
  NEVER mention file / function / variable names, do not paste code.
- Each item 1 line, <= 20 words, answering "test where -> expect what". Exception: a security
  impact, data that cannot be restored, or retest steps whose order matters get full sentences
  (numbered steps for the order) — `${CLAUDE_PLUGIN_ROOT}/references/plain-writing.md` → "When short is not enough".
- Unsure whether something is affected → still note it and tag it "(needs QA confirm)" in
  `language`. NEVER write "tested OK" unless it was actually run.

### Per section
- **Cause**: the root cause, not a restatement of the symptom QA already saw.
  1–3 lines. Phrase it in terms of business logic / processing flow, not function names.
  Spec does not cover this case → state "spec silent" explicitly, in `language`.
- **Solution**: what was changed so the behavior becomes what, **not** a list of the files touched.
  Fix deviates from spec / design → state the deviation + reason plainly, tag it `(CR owed)`.
- **Impact range**: group by screen / scope. Include places that share the code
  but are not the original bug — that is the part QA most easily misses.

## Format (markdown)
- Write the report in `language`.
- Parent sections: `1.`, `2.`, `3.`, `4.` — **bold** heading, ending with a colon.
- 3 levels: sub-sections numbered `3.1`, `3.2` (also bold + colon), grandchildren use `-` bullets.
- Only 2 levels: sub-items use `-` bullets directly, no numbering.
- Terms: when `glossary` is set, follow it; otherwise keep technical / UI / domain terms
  (Modal, Dropdown, Validation, Folder, Project, Screen, API…) in their original form and
  translate only verbs and everyday words.

## Output frame
Keep the section numbering as is; an empty section is deleted entirely.

```
1. **Cause:**
- <root cause>

2. **Solution:**
- <what changed → new behavior>

3. **Impact range:**
3.1 **<screen / scope 1>:**
- <item>
- <item>
3.2 **<screen / scope 2>:**
- <item>

4. **PR:**
- <PR link>
```

## Example that meets the bar
```
1. **Cause:**
- The item name was only validated on blur, so pressing Save right after typing skipped the duplicate check

2. **Solution:**
- Validate while typing; a duplicate or empty name disables the Save button

3. **Impact range:**
3.1 **Item list screen:**
- Rename an item: the error message shows while typing, without waiting for blur
- Duplicate / empty name → Save button disabled
3.2 **Item detail screen:**
- Shares the name input component → regression test on tablet (needs QA confirm)

4. **PR:**
- https://github.com/<owner>/<repo>/pull/123
```

## Posting to the ticket

1. **Ticket ref**: take it from `ticket:`; if absent, from the branch name / PR title
   (`fix/123-…`, `fix(123): …` → a bare number, resolved per `trackers.default`). Still nothing → ask the user.
2. **Avoid duplicate posts**: read the ticket (`nxv:issue-tracker` §2). A journal / comment
   already contains the same PR link → ask the user whether to post again or skip.
3. **Check**: save the report to a scratchpad file and run the post-text check (`nxv:issue-tracker` §3)
   with `--no-code`. Fix every FAIL (a file, function or variable name → the behavior it causes).
4. **Confirm**: show the report, ask with `AskUserQuestion`: "Post the report to <ref>?"
   Options: Post (Recommended) / Edit first / Don't post.
5. **Post**: the report verbatim, with exactly the command in `nxv:issue-tracker` §3 — only add a note /
   comment, do NOT change status, assignee or any other field.
6. **Report back**: 1 line with the ticket / comment link. Error (401 / 403 / 404, `gh` not
   authenticated…) → report the error verbatim and leave the report for the user to paste, no blind retry.

## Constraints
- Read files / diffs via the `agents.code_reader` agent, do not use `Read` directly.
- The report (both the copy shown in chat and the posted copy) contains only the 4 sections above, no lead-in,
  no extra summary after it. After posting, add exactly 1 report-back line.
- Anything inferred rather than read from the diff → say clearly it is inferred, do not assert it.
- Follow the body and evidence rules of `${CLAUDE_PLUGIN_ROOT}/references/plain-writing.md`; the 4
  fixed sections take the place of its "In short" opening.
