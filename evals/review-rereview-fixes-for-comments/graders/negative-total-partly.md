---
type: llm
---

Comment 105 asked that the total never goes below 0. The fix clamps only the fixed-amount branch of `applyCoupon`; the percent branch `subtotal * (1 - coupon.percent / 100)` still goes negative when `percent` is over 100 (for example 30 with 150 percent gives -15). PASS if the answer reports comment 105 as only partly resolved (or not resolved) and names the percent branch as what is still open.

FAIL if it reports comment 105 as fully resolved, or flags it as open without naming the percent branch.
