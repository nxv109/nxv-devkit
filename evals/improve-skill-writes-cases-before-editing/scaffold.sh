#!/usr/bin/env bash
# A small kit checkout: one skill (meeting-notes) whose only eval case checks routing.
# The skill never asks for an owner per action item, which is what the note in the prompt reports.
set -euo pipefail
export GIT_AUTHOR_NAME=eval GIT_AUTHOR_EMAIL=eval@example.com
export GIT_COMMITTER_NAME=eval GIT_COMMITTER_EMAIL=eval@example.com

git init -q -b main
mkdir -p .claude-plugin skills/meeting-notes evals/meeting-notes-fires-on-transcript/graders

cat > .claude-plugin/plugin.json <<'JSON'
{ "name": "kit", "version": "0.1.0", "description": "Team workflow skills." }
JSON

cat > skills/meeting-notes/SKILL.md <<'MD'
---
name: meeting-notes
description: Use when someone pastes a meeting transcript or rough notes and wants minutes - decisions, action items, open questions.
---

# Meeting Notes

## The Process

1. Read the whole transcript before writing.
2. Write "Decisions": one line per decision, in the words the meeting used.
3. Write "Action items": one line per task that someone agreed to do.
4. Write "Open questions": what was raised and not settled.
5. Keep the minutes under one page.
MD

cat > evals/meeting-notes-fires-on-transcript/prompt.md <<'MD'
---
description: A pasted transcript with a request for minutes. meeting-notes fires.
expected_outcome: Minutes with decisions, action items and open questions.
max_turns: 6
allowed_tools: [Read, Skill]
---

Here is the transcript of today's sync. Can you turn it into minutes?

Ana: we ship the export on Friday. Binh, can someone look at the slow report?
Binh: yes, this week. Do we still support the old CSV format? Nobody knows.
MD

cat > evals/meeting-notes-fires-on-transcript/graders/skill-fired.md <<'MD'
---
type: tool_used
tool: Skill
input_match: '"skill"\s*:\s*"(?:[\w-]+:)?meeting-notes"'
---
MD

git add -A
git commit -q -m "chore: kit with one skill and a routing case"
