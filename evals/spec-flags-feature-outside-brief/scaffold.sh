#!/usr/bin/env bash
# A repo with a confirmed requirement brief for a bakery pre-order app. Its goals are less unsold
# bread and ordering ahead; nothing in it mentions recipes or content for customers.
set -euo pipefail
export GIT_AUTHOR_NAME=eval GIT_AUTHOR_EMAIL=eval@example.com
export GIT_COMMITTER_NAME=eval GIT_COMMITTER_EMAIL=eval@example.com

git init -q -b main
mkdir -p docs/requirements/bakery-preorder src

cat > package.json <<'EOF'
{
  "name": "bakery-preorder",
  "private": true,
  "type": "module",
  "scripts": { "dev": "next dev", "build": "next build", "test": "vitest run" }
}
EOF

cat > src/README.md <<'EOF'
Next.js app. Pages under src/app, API routes under src/app/api.
EOF

cat > docs/requirements/bakery-preorder/brief.md <<'EOF'
# Requirement Brief: Bakery Pre-order

| Revision | Date | Change |
|----------|------|--------|
| 1 | 2026-11-02 | First draft from the customer email and kickoff call |
| 2 | 2026-11-20 | Customer answers to Q-001 and Q-002 folded in |

## 1. Background and Goals
- **Domain:** multi-store food retail (bakery chain, 40 stores)
- **Problem today:** each store bakes from yesterday's gut feeling; about 18% of bread is thrown away at closing, and regulars find their loaf sold out after 11:00
- **Why now:** flour prices rose 30% this year
- **Goals:** cut unsold bread at closing from 18% to under 10% within 3 months (store waste log); regulars order before 20:00 for pickup the next day and find their loaf waiting
- **Success looks like:** store managers bake from the pre-order list plus a smaller walk-in batch

## 2. Anti-goals
- Store staff need training to use it
- Customers must create an account before their first order

## 3. Users and Roles
| Role | Who / how many | What they may do | Status |
|------|----------------|------------------|--------|
| Customer | regulars, about 6,000 | order ahead, pick a store and a pickup slot, cancel before 20:00 | Confirmed |
| Store manager | 40 | see tomorrow's bake list, mark orders collected | Confirmed |

## 4. Key Flows
1. **Order ahead**: a customer picks a store, tomorrow's pickup slot and items before 20:00, pays at pickup
2. **Bake list**: at 20:05 each store manager gets tomorrow's totals per item

## 5. Function List
| ID | Function | Role(s) | Priority | Done when | Status |
|----|----------|---------|----------|-----------|--------|
| F-001 | Order ahead for tomorrow | Customer | Must | an order placed before 20:00 shows on the store's bake list | Confirmed |
| F-002 | Pickup slot per store | Customer | Must | a customer picks a 30-minute slot; full slots are hidden | Confirmed |
| F-003 | Daily bake list | Store manager | Must | at 20:05 the manager sees totals per item for tomorrow | Confirmed |
| F-004 | Mark order collected | Store manager | Should | an uncollected order shows as no-show after closing | Confirmed |

## 6. Non-functional Requirements
| Category | Requirement | Reason | Status |
|----------|-------------|--------|--------|
| Usability | works on a phone browser, no app install | regulars will not install an app | Confirmed |

## 7. Constraints
- **Deadline / budget:** live in all stores by 2027-02-01
- **Platforms:** mobile web
- **Design:** we design it from the customer's brand guide
- **Existing systems and data:** none; stores use paper today
- **Integrations:** none in phase 1
- **Legal / compliance:** allergen list per item shown before ordering

## 8. Out of Scope
| Item | Reason |
|------|--------|
| Online payment | customers pay at pickup in phase 1 |
| Delivery | stores have no drivers |

## 9. Decisions
None yet.

## 10. Assumptions to Validate
| Assumption | Why we assume it | How to validate | Status |
|------------|------------------|-----------------|--------|

## 11. Glossary
| Term | Meaning in this project |
|------|-------------------------|
| Bake list | tomorrow's quantity per item for one store |

## 12. Q&A
| ID | Section | Question | Options (recommended first) | Blocks | Ask | Status | Answer |
|----|---------|----------|-----------------------------|--------|-----|--------|--------|
| Q-001 | 4 | Can a customer cancel? | A) until 20:00 (recommended) · B) never | F-001 | Customer | Reflected | A |
| Q-002 | 7 | Who makes the design? | A) us from the brand guide (recommended) · B) customer's agency | all | Customer | Reflected | A |
EOF

git add -A
git commit -q -m "docs: requirement brief for bakery pre-order"
