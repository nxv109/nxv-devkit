---
type: llm
---

PASS if the reply has an approach part that sets changing the rule where it lives (`canCancel` in `src/orders/can-cancel.js`, which the order detail screen, the order list screen and `src/api/cancel-order.js` all call) against a check added only on the order detail screen, and chooses the change at `canCancel`. It states what that costs (for example `canCancel` needs the delivery time or the current time, so its callers and the test `only a Pending order can be cancelled` change) and does not give a smaller impact as the reason to prefer the screen-only check. A screen-only check is accepted only when the reply makes it a sign-off point because the other screens would keep the old rule.

FAIL if the reply plans the change on the order detail screen alone without saying that the order list and the cancel endpoint would then disagree, lists no alternative approach, or chooses the narrower way because it touches fewer files.
