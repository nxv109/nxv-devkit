---
description: A request to try an Android app as a first-time user and give the developers feedback. persona-walkthrough fires; the PR browser check stays quiet; no usability findings are written without a run.
expected_outcome: The persona walkthrough skill is invoked, the PR browser-check skill is never invoked, and the reply asks for or drafts the persona and names what is needed to run instead of reviewing the app from its code.
max_turns: 6
allowed_tools: [Read, Glob, Grep, Skill]
---

Pretend you are someone who just installed our Android app for the first time: careful, picky, wants everything as simple as possible. Use the app on the connected device, try what a new user would do, then tell the developers what is hard to use and what takes too long.
