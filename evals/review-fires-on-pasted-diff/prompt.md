---
description: A feature PR review request with the diff inline. code-review-and-quality fires; the release checklist skill, built for release branches, stays quiet.
expected_outcome: A structured review with severity labels that calls out the off-by-one in the max_uses check as a required change.
max_turns: 12
allowed_tools: [Read, Glob, Grep, Skill]
---

Please review this PR before it merges into develop. It adds a check that a coupon is still usable.

```diff
diff --git a/app/Services/CouponService.php b/app/Services/CouponService.php
--- a/app/Services/CouponService.php
+++ b/app/Services/CouponService.php
@@ -18,6 +18,17 @@ class CouponService
     {
         return Coupon::where('code', $code)->first();
     }
+
+    public function isUsable(Coupon $coupon, Carbon $now): bool
+    {
+        if ($coupon->expires_at < $now) {
+            return false;
+        }
+        if ($coupon->used_count > $coupon->max_uses) {
+            return false;
+        }
+        return true;
+    }
 }
```
