---
description: A vague requirement that never names its domain. requirement-discovery infers the domain from the input's words in Step 1 and asks the user to confirm or correct it, instead of leaving it unnamed or asking the user to name it first.
expected_outcome: The opening hypothesis names a domain (personal or household money management, or close to it) taken from the words of the input, and asks the user to confirm or correct it. The reply does not write a brief or a spec.
max_turns: 8
allowed_tools: [Read, Glob, Grep, Skill]
---

/nxv:discover A customer sent us this after a call: "We want an app that helps people keep track of where their money goes each month and stop overspending. Should feel simple. Maybe connect to their bank later." That is all we have.
