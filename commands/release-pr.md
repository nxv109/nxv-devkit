---
description: Open the release PRs of a project's repos - head → staging / develop, head → a new release_vX.Y.Z cut from production (version proposed from the diff), release branch → production - each with the pre-release checklist.
argument-hint: "[base_branch] [head_branch | release] [targets]"
disable-model-invocation: true
---

Read `${CLAUDE_PLUGIN_ROOT}/skills/prepare-release-pr/SKILL.md` and follow it, with `$ARGUMENTS` as its
arguments. Read it as a file: the skill has model invocation off, so the Skill tool cannot load it.
Wherever that file writes the plugin-root variable, use `${CLAUDE_PLUGIN_ROOT}`.
