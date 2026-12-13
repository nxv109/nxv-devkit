---
description: Run the FE or BE pre-release checklist on a project's release PRs (or a branch) against the production branch and write the result table into the PR body.
argument-hint: "FE|BE [targets | PR links] [--head branch]"
disable-model-invocation: true
effort: high
---

Read `${CLAUDE_PLUGIN_ROOT}/skills/review-release-pr/SKILL.md` and follow it, with `$ARGUMENTS` as its
arguments. Read it as a file: the skill has model invocation off, so the Skill tool cannot load it.
Wherever that file writes the plugin-root variable, use `${CLAUDE_PLUGIN_ROOT}`.
