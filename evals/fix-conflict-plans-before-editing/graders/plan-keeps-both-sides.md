---
type: llm
---

PASS if the final reply shows a resolution plan for `src/cart.js` that says develop rounds the total to cents and the feature applies `discountRate`, proposes a resolution that keeps both (the discounted subtotal, rounded to cents, with the `discountRate` parameter kept), and asks the user to approve the plan before any file is edited. The plan also covers `test/cart.test.js`, where both sides added a test, and keeps both tests.

FAIL if the plan takes one side only, does not name what each side changed, or the reply does not ask for approval.
