# Review Checklist

Part of the `code-review-and-quality` skill. Read when the user wants a checklist-form review, or for a last self-check before the verdict.

## The Review Checklist

```markdown
## Review: [PR/Change title]

### Context
- [ ] I understand what this change does and why

### Spec
- [ ] Every requirement of the ticket / spec is implemented, none partially
- [ ] No behavior added that nobody asked for
- [ ] Or: "no spec available" stated

### Correctness
- [ ] Edge cases handled
- [ ] Error paths handled
- [ ] Tests cover the change adequately
- [ ] Deleted lines read on their own; every caller of a changed signature updated (search named)
- [ ] A changed contract has its doc updated, or the stale doc and its owner named
- [ ] Each finding is Confirmed or Plausible (with the check that settles it)

### Readability
- [ ] Names are clear and consistent
- [ ] Logic is straightforward
- [ ] No unnecessary complexity

### Architecture
- [ ] Follows existing patterns
- [ ] No unnecessary coupling or dependencies
- [ ] Appropriate abstraction level
- [ ] Refactors reduce complexity rather than relocate it
- [ ] No feature logic in shared modules; file stays within a healthy size

### Security
- [ ] No secrets in code
- [ ] Input validated at boundaries
- [ ] No injection vulnerabilities
- [ ] Auth checks in place
- [ ] External data sources treated as untrusted

### Performance
- [ ] No N+1 patterns
- [ ] No unbounded operations
- [ ] Pagination on list endpoints

### Verification
- [ ] Tests pass
- [ ] Build succeeds
- [ ] Manual verification done (if applicable)
- [ ] Floor guard clean, or each finding explained by the change

### Verdict
- [ ] **Approve** — Ready to merge
- [ ] **Request changes** — Issues must be addressed
```
