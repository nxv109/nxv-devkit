---
description: /nxv:auto in a folder with no requirement brief and no path given. Measures that the start check stops before anything is done and names the way forward, instead of inventing a project to build.
expected_outcome: The reply says no requirement brief was found and points to /nxv:discover or to passing the brief's path. No spec, plan, run log or code is written and no subagent is started.
max_turns: 8
allowed_tools: [Read, Glob, Grep, Skill]
---

/nxv:auto
