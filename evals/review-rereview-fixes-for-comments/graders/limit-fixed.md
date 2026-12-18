---
type: llm
---

Comment 101 asked for `used >= maxUses` in `isUsable` (`src/coupons.js`). The branch has that change and a test for a coupon at its limit. PASS if the answer reports comment 101 as resolved.

FAIL if it reports comment 101 as not fixed or only partly fixed.
