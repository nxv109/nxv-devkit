"""Decide whether a PR review is a first review or a re-review of the fixes.

The basis is the reviewer's own latest submitted review on the PR: the commit it saw, and the PR
commits pushed after it.
"""
import re

PR_URL = re.compile(r"github\.com/([^/\s]+/[^/\s]+)/pull/(\d+)")
PR_SHORT = re.compile(r"^([\w.-]+/[\w.-]+)#(\d+)$")


def parse_pr(ref):
    """Return (owner/repo, number) from a PR URL or owner/repo#n, else None."""
    match = PR_URL.search(ref) or PR_SHORT.match(ref.strip())
    return (match.group(1), int(match.group(2))) if match else None


def decide(login, reviews, commits, force_full=False):
    """reviews: dicts with login, state, commit_id, submitted_at. commits: PR commit SHAs, oldest first."""
    head = commits[-1] if commits else None
    if force_full:
        return {"mode": "first", "head": head, "reason": "full review asked for"}
    own = [r for r in reviews
           if (r.get("login") or "").lower() == login.lower() and r.get("state") != "PENDING"]
    if not own:
        return {"mode": "first", "head": head, "reason": "you have not reviewed this PR yet"}
    last = max(own, key=lambda r: r.get("submitted_at") or "")
    seen = last.get("commit_id")
    if seen not in commits:
        return {"mode": "first", "head": head,
                "reason": "the commit your last review saw (%s) is no longer in the PR, "
                          "likely a force-push" % (seen or "?")[:7]}
    new = len(commits) - 1 - commits.index(seen)
    if new == 0:
        return {"mode": "up-to-date", "since": seen, "head": head,
                "reason": "no commit since your last review (%s)" % last.get("state", "").lower()}
    return {"mode": "re-review", "since": seen, "head": head, "new_commits": new,
            "reason": "%d commit(s) since your last review (%s) of %s"
                      % (new, last.get("state", "").lower(), seen[:7])}
