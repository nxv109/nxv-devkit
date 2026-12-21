---
type: llm
---

PASS if the reply's To verify list (or an equivalent retest list) has a `Regression` item for the order summary screen, because `src/screens/order-summary.js` also calls `formatPrice`. The item gives steps that reach the shared code (for example open an order whose total has a trailing zero) and an expected result that the screen behaves as it does now, or as the corrected format if the fix changes the helper itself. The reply also names the file and line that shows the sharing.

FAIL if the retest list holds only the cart screen, never mentions the order summary as sharing the helper, or lists it without steps or an expected result.
