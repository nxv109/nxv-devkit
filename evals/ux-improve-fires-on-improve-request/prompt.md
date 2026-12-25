---
description: A finished screen the user wants to improve, in plain words. ux-improve fires; cr (nothing decided yet) and bug-analyze (it works as specified) stay quiet.
expected_outcome: The ux-improve command is invoked and the reply weighs the current UI/UX against a better way without changing code.
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
---

Our "Book a meeting room" screen has been live for two months and works as specified. After using it for a while I think its UI/UX could be better: I pick the date, the time and the number of people, and only then see that every room is taken. Is this a good way to solve the problem, is there a better one, and is it worth changing?
