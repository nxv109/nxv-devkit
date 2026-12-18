# Re-review of a PR after your review

Part of the `code-review-and-quality` skill. Read when `scripts/review-mode.py` prints
`MODE: re-review`: you reviewed this PR on GitHub and commits came after your review.

## Scope

- The range is `SINCE..HEAD` from the script. When the commits are not local, fetch the PR head
  (`git fetch origin pull/<n>/head`), then read `git log SINCE..HEAD` and `git diff SINCE..HEAD`.
- Read the files the range touches and their callers. Do not run the five axes over the whole PR
  again: what your first review passed stays passed.
- Reuse what the first review ran (floor guard, mutations) instead of running it again.

## Your comments

1. List your review comments and the replies to them:
   `gh api --paginate repos/<owner>/<repo>/pulls/<n>/comments`, keep the ones whose `user.login`
   is yours, and match replies by `in_reply_to_id`. Add the body of your last review when it asked
   for something outside a line comment.
2. Give each comment one status:
   - `Fixed as asked`
   - `Fixed differently, equivalent`: say why it is equivalent
   - `Partly`: say what is left
   - `Not fixed`
   A reply that says "Fixed" is a claim, not evidence.
3. Back each status with the line at HEAD (`file:line`) and the test that would fail if the fix
   were reverted. Read the test; when in doubt, invert the fixed condition and run the suite. When
   a comment asked for a test, say whether that test exists and whether it checks the behavior
   asked for.

## New problems

A bug in the code the range added goes under `New`, with an ID, severity and verdict as in a first
review. A problem outside the range is not reported here unless the range made it reachable.

## Output

Open with `Mode: re-review, <REASON from the script>`, then one line per comment:

```
src/coupons.js:10 (your comment on redeem): Not fixed. store.save(coupon) saves the old object; the new test only checks { ok: true }.
```

Then `New`, then `Not verified: <what did not run>`. Open threads of other reviewers get one
`Threads:` line and no status.
