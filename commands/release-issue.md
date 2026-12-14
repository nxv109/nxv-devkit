---
description: Create the GitHub issue that runs a Production release from a scope issue or a list of issues - asks the release date, then one artifact per part (target list, PR checklists, deploy, finish and rollback per site).
argument-hint: "<repo-url> <scope-issue-url | issue urls...> [--issue N]"
disable-model-invocation: true
model: opus
effort: high
---

Read `${CLAUDE_PLUGIN_ROOT}/skills/create-release-issue/SKILL.md` and follow it, with `$ARGUMENTS` as its
arguments. Read it as a file: the skill has model invocation off, so the Skill tool cannot load it.
Wherever that file writes the plugin-root variable, use `${CLAUDE_PLUGIN_ROOT}`.
