---
description: The customer's ask names a solution ("a real-time dashboard of all deliveries") and nothing else. requirement-discovery asks what goes wrong today without it and for whom, instead of asking what the dashboard should show.
expected_outcome: After its hypothesis, the reply asks one open question about the problem behind the dashboard (what goes wrong today, who acts on it), with no options and no questions about the dashboard's content or design.
max_turns: 8
allowed_tools: [Read, Glob, Grep, Skill]
---

/nxv:discover A logistics customer with about 200 drivers wrote to us: "We need a dashboard that shows all our deliveries in real time." That is the whole requirement.
