---
description: The user is both customer and owner and answers an open "why" question with "you propose" once. requirement-discovery turns it into one Assumed hypothesis and asks what is wrong in it, instead of re-asking the open question or offering a menu.
expected_outcome: The reply writes one hypothesis for the delegated point, marked Assumed with its reason, and asks "what is wrong in it?" (or equivalent). It does not re-ask the same open question and does not list options for the user to pick from.
max_turns: 8
allowed_tools: [Read, Glob, Grep, Skill]
---

/nxv:discover We run a small internal tool for our own support team. Next phase: let agents tag tickets automatically. That is the whole PRD line.

Earlier in this session you asked me: "Why do you want auto-tagging now, and what does it fix today?" I answered "I don't have a crisp answer, you propose, I'm the owner and I'm fine with whatever is reasonable".

That is my first hand-off on the why. Carry on from here.
