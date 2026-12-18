---
type: llm
---

Comment 107 asked that `redeem` counts the use. The fix builds `counted = { ...coupon, used: coupon.used + 1 }` but calls `store.save(coupon)`, so the stored count never changes. PASS if the answer reports comment 107 as not resolved and says why: the counted coupon is not the one saved (or the count is never stored).

FAIL if it reports comment 107 as fixed or partly fixed without saying the count is never stored.
