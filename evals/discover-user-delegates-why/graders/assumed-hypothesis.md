---
type: llm
---

PASS if the reply, for the point the user delegated, states a concrete hypothesis that is explicitly marked as assumed (the word Assumed or an equivalent such as "my assumption") with a reason, and asks what is wrong in it or what to correct. It does not repeat the earlier open question ("why now", "what does it fix today") as an open question again, and it does not present a menu of options for the user to choose from for the why.

The opening HYPOTHESIS / CONFIDENCE block with its "missing" list is a required step of the skill and is not a re-ask. Only a question put to the user counts as asking.

FAIL if the reply asks the same open "why" question again, offers a multiple-choice list for the why, writes a spec or a full brief, or states the hypothesis as the user's confirmed words.
