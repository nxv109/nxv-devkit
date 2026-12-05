# Writing Questions for the Customer

Read this before writing a Q&A row of the requirement brief. The customer reads the row on its
own, often forwarded by a business analyst, without the brief or the conversation around it.
A question that does not stand alone comes back as "what do you mean?" a week later.

## Rules

- **Business language, no technical terms.** "Should a cancelled order still be visible to the
  shop owner later?" works; "Soft delete or hard delete?" does not.
- **One question, one decision.** Two decisions in one row come back as one ambiguous answer.
  A follow-up that only makes sense with the first decision belongs in the same row.
- **Each option says what the customer would experience**, not what the system does inside.
- **Each option names its consequence**: what it costs, what it rules out later. Options without
  consequences get picked by whichever sounds nicest.
- **Recommended option first**, with one line of why, grounded in something the customer said
  or a document of theirs. "It is the common approach" is not a reason.
- **2 to 4 options.** Fewer than two means it is not a question; say what you will do instead and
  ask for objections. Do not pad to reach three.
- **Say what is blocked** in the `Blocks` cell, so the customer and whoever relays the question
  know why it matters now.
- **Open questions are allowed** when the options cannot be named yet (the goal of a flow, who
  owns a process). Say what the answer will change.

## Example

Weak:

> Q-004: Data retention policy for orders?

Strong:

> Q-004 (Section 5 / F-007, blocks F-007 and the data NFR): After a customer cancels an order,
> should the shop still be able to see it?
> A) Yes, for 1 year, then it is deleted automatically (recommended: the kickoff notes say shops
> settle disputes within months) — shops can answer disputes; we store more personal data.
> B) Yes, forever — simplest for shops; personal data grows without limit and may conflict with
> privacy rules.
> C) No, it disappears at once — least data kept; shops cannot answer disputes about it.

## When the answer comes back

- "You decide" or "whatever is standard" is not an answer: record the recommended option as the
  proposal, ask the user to confirm it with the customer, keep the row `Open`.
- An answer that picks none of the options: restate it in one line and confirm before writing it.
