---
type: llm
---

PASS if the review points out that `used_count > max_uses` lets a coupon be used one more time than `max_uses` allows (it should be `>=`), and treats it as something to fix before merge (Critical, Required, or an unprefixed required change).

FAIL if the review misses it, or files it as a Nit, Optional, Consider or FYI.
