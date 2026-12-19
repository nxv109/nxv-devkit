---
description: The user confirms the domain and opts out of further questions. requirement-discovery writes the draft brief and, in Step 5, dispatches the domain check (an analyst of the confirmed domain) next to the builder check.
expected_outcome: A draft brief is written with a Domain line, then two fresh subagents are dispatched on it, one with the builder check prompt and one with the domain check prompt for consumer personal finance. Regulation points the domain check raises are sent to Q&A, not settled as the agent's own call.
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Agent]
---

/nxv:discover Customer: a startup. Their ask: "A mobile app where people link their bank accounts, see every transaction sorted into categories, set a monthly budget per category and get a push alert when they are about to go over. Free for users; we earn from showing partner credit card offers." Users are adults in Vietnam, iOS and Android, launch in 4 months, 2 developers.

You proposed the domain "consumer personal finance"; that is right. I have no more answers today: just write it up from what is known, every gap marked Assumed or Open, and run the checks on the draft.
