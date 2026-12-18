---
description: Resolve a PR's merge conflicts on a fix-conflict/<feature> branch cut from the target - pull both branches, merge, plan per file and wait for a yes, resolve, check nothing was lost, run tests, lint and build, finish the merge, then open the PR with nxv:create-pr.
argument-hint: "<PR number | PR URL | feature branch> [target branch]"
model: opus
effort: high
disable-model-invocation: true
---

Read `${CLAUDE_PLUGIN_ROOT}/skills/fix-conflict/SKILL.md` and follow it, with `$ARGUMENTS` as its
arguments. Read it as a file: the skill has model invocation off, so the Skill tool cannot load it.
Wherever that file writes the plugin-root variable, use `${CLAUDE_PLUGIN_ROOT}`.
