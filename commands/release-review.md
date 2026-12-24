---
description: Run the FE or BE pre-release checklist on a project's release PRs (or a branch) against the production branch, then ask where to write the result - the release issue's PR checklist artifact, the PR body, or nowhere.
argument-hint: "FE|BE [targets | PR links] [--head branch]"
disable-model-invocation: true
effort: high
---

Read `${CLAUDE_PLUGIN_ROOT}/skills/review-release-pr/SKILL.md` and follow it, with `$ARGUMENTS` as its
arguments. Read it as a file: the skill has model invocation off, so the Skill tool cannot load it.
Wherever that file writes the plugin-root variable, use `${CLAUDE_PLUGIN_ROOT}`.

After the review, ask where to write the result (Step 4 of that file) before writing anything to GitHub.
