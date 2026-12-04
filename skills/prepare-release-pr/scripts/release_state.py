"""What a repo's release state is on GitHub: versions already taken, and the PRs a branch carries.

Everything goes through `gh`; a local checkout is never touched. Python 3.9 compatible.
"""
import re

from release import branches, semver
from release.gh import compare, gh_json, matching_refs


def taken_versions(cfg, repo):
    """({version: tag name}, {version: release branch name}) already used in the repo."""
    tags = {}
    for name in matching_refs(repo, "tags"):
        version = semver.parse_version(name[len(cfg["tag_prefix"]):]
                                       if name.startswith(cfg["tag_prefix"]) else name)
        if version:
            tags[version] = name
    found = {}
    for prefix in branches.release_prefixes(cfg):
        for name in matching_refs(repo, "heads/" + prefix):
            version = branches.release_branch_version(cfg, name)
            if version:
                found[version] = name
    return tags, found


def version_state(cfg, repo):
    """Current version and where it comes from, plus every version already taken."""
    tags, found = taken_versions(cfg, repo)
    latest_tag = max(tags) if tags else None
    latest_branch = max(found) if found else None
    current = latest_tag
    source = "tag %s" % tags[latest_tag] if latest_tag else None
    in_flight = None
    if latest_branch and (latest_tag is None or latest_branch > latest_tag):
        name = found[latest_branch]
        cmp = gh_json(["api", "repos/%s/compare/%s...%s" % (repo, cfg["production_branch"], name),
                       "--jq", "{status: .status}"])
        if cmp["status"] in ("behind", "identical"):
            current = latest_branch
            source = "branch %s (already merged into %s, not tagged yet)" % (name, cfg["production_branch"])
        else:
            in_flight = name
    state = {
        "latest_tag": tags[latest_tag] if latest_tag else None,
        "latest_release_branch": found[latest_branch] if latest_branch else None,
        "unmerged_release_branch": in_flight,
        "current_version": semver.fmt(current) if current else None,
        "current_version_source": source,
    }
    return state, current, set(tags) | set(found)


def _short(pr):
    return {"number": pr["number"], "title": pr["title"], "head": pr["headRefName"],
            "url": pr["url"]}


def head_prs(cfg, repo, head, base, cmp=None):
    """PRs into the head branch: included (merged), reverted (merged then reverted), open.

    Only PRs whose merge commit is not in base yet count, so a long-lived head such as
    develop does not list everything it ever received. Sync PRs (production -> head) and the
    revert PRs themselves are left out. Pass `cmp` when compare(base, head) was already called.
    """
    cmp = cmp if cmp is not None else compare(repo, base, head)
    unreleased = {c["sha"] for c in cmp.get("commits") or []}
    fields = "number,title,headRefName,url,mergeCommit"
    pr_list = ["pr", "list", "-R", repo, "--base", head, "--limit", "200", "--json", fields]
    merged = [pr for pr in gh_json(pr_list + ["--state", "merged"]) or []
              if (pr.get("mergeCommit") or {}).get("oid") in unreleased]
    still_open = gh_json(pr_list + ["--state", "open"]) or []
    reverted_numbers = set()
    for pr in merged:
        m = re.match(r"^revert-(\d+)-", pr["headRefName"])
        if m:
            reverted_numbers.add(int(m.group(1)))
    included, reverted = [], []
    for pr in sorted(merged, key=lambda p: p["number"]):
        pr_head = pr["headRefName"]
        if pr_head == cfg["production_branch"] or pr_head.startswith("revert-"):
            continue
        (reverted if pr["number"] in reverted_numbers else included).append(_short(pr))
    opened = [_short(p) for p in sorted(still_open, key=lambda p: p["number"])]
    return {"included": included, "reverted": reverted, "open": opened}
