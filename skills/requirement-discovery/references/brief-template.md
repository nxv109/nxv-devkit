# Requirement Brief Template

The shape of the brief `requirement-discovery` writes to `requirements.path`. Headings stay in
English so other commands can find the sections; the content is written in `language`.

Status words used in tables: `Confirmed` (the user or the customer said it, or explicitly accepted the agent's proposal), `Assumed` (filled in
by the agent, with its reason), `Open` (waiting on an answer, see Q&A). Sections without a Status
column (1, 2, 7, 9) mark an assumed line inline as `(Assumed: <reason>)`; an unmarked line is
Confirmed. Update mode removes the marker when an answer confirms the line.

```markdown
# Requirement Brief: [Project name]

| Revision | Date | Change |
|----------|------|--------|
| 1 | YYYY-MM-DD | First draft from [inputs: RFP v2, kickoff notes] |

## 1. Background and Goals
- **Domain:** [primary domain; a second one only when the project spans two, e.g. "consumer personal finance"]
- **Problem today:** [what hurts, for whom]
- **Why now:** [what changed]
- **Goals:** [outcomes, each with the signal that shows it: a number, or what a user can do that they cannot today]
- **Success looks like:** [how the customer will judge it]

## 2. Anti-goals
- [What would make this a failure even if it works, e.g. "store staff need training to use it"]

## 3. Users and Roles
| Role | Who / how many | What they may do | Status |
|------|----------------|------------------|--------|

## 4. Key Flows
1. **[Flow name]**: [role] [steps in a few lines, as a real moment]

## 5. Function List
| ID | Function | Role(s) | Priority | Done when | Status |
|----|----------|---------|----------|-----------|--------|
| F-001 | | | Must | | Confirmed |

Priority: Must / Should / Could / Won't (this release).

## 6. Non-functional Requirements
| Category | Requirement | Reason | Status |
|----------|-------------|--------|--------|

## 7. Constraints
- **Deadline / budget:**
- **Platforms:**
- **Design:** [who makes it (customer / us / not decided), brand guide or design system, Figma or mockup links]
- **Existing systems and data:**
- **Integrations:**
- **Legal / compliance:**

## 8. Out of Scope
| Item | Reason |
|------|--------|

## 9. Decisions
[Decision records from the brainstorm skill: Context / Decision / Alternatives / Consequences]

## 10. Assumptions to Validate
| Assumption | Why we assume it | How to validate | Status |
|------------|------------------|-----------------|--------|

## 11. Glossary
| Term | Meaning in this project |
|------|-------------------------|

## 12. Q&A
| ID | Section | Question | Options (recommended first) | Blocks | Ask | Status | Answer |
|----|---------|----------|-----------------------------|--------|-----|--------|--------|
| Q-001 | 5 / F-003 | | A) … (recommended) · B) … · C) … | F-003 | Customer | Open | |
```

## Rules

- **Section** names the section number, plus the function ID when the question is about one
  function (`5 / F-003`). Update mode folds the answer back into exactly that place.
- **Blocks** names what cannot be finalised until the row is answered (functions, a flow, an NFR).
- **Ask** is `Customer` or the user's role (`BA`, `PM`): who can actually decide.
- **Status** moves `Open` → `Answered` (answer recorded) → `Reflected` (answer folded into the
  section). A row is never deleted; a dropped question becomes `Reflected` with the reason.
- Q&A rows follow `customer-questions.md`.
- A small project may leave a section as one line ("No integrations"), never remove it: an absent
  section reads as forgotten.
