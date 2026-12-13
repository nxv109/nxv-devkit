---
description: Create the git tag and GitHub release of a project's repos after a release reached the production branch, notes from a template, with a preview before anything is created.
argument-hint: "[targets] [version]"
disable-model-invocation: true
---

Read `${CLAUDE_PLUGIN_ROOT}/skills/create-release-tag/SKILL.md` and follow it, with `$ARGUMENTS` as its
arguments. Read it as a file: the skill has model invocation off, so the Skill tool cannot load it.
Wherever that file writes the plugin-root variable, use `${CLAUDE_PLUGIN_ROOT}`.
