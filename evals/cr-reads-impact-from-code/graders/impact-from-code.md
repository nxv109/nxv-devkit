---
type: llm
---

PASS if the reply quotes the spec rule "Cancel button: shown only when the order status is Pending" with its file and line, sets it against the new rule, and reads the impact from the code: it names `src/orders/can-cancel.js` as the shared helper, names both the order detail and the order list screens as users of it, names `src/api/cancel-order.js` as another place that enforces the rule when a cancel is submitted, and names the test `only a Pending order can be cancelled` as encoding the old rule.

FAIL if the impact is generic (no file named), misses the order list screen or `src/api/cancel-order.js`, or presents a code or spec change as done.
