"""Which PRs went out with a release: the release PR itself and the changes it carried."""
import re

from release import branches
from release.gh import gh_json

PR_FIELDS = "number,title,headRefName,baseRefName,url,mergeCommit,author,labels,mergedAt"


def merged_prs(repo):
    return gh_json(["pr", "list", "-R", repo, "--state", "merged", "--limit", "300",
                    "--json", PR_FIELDS]) or []


def open_release_prs(cfg, repo):
    """Open release branch -> production PRs (a release still in progress)."""
    prs = gh_json(["pr", "list", "-R", repo, "--base", cfg["production_branch"], "--state", "open",
                   "--json", "number,headRefName,url"]) or []
    return [{"number": p["number"], "head": p["headRefName"], "url": p["url"]}
            for p in prs if branches.release_branch_version(cfg, p["headRefName"])]


def release_prs(cfg, prs):
    """{version: PR} of the merged release branch -> production PRs."""
    found = {}
    for pr in prs:
        version = branches.release_branch_version(cfg, pr["headRefName"])
        if pr["baseRefName"] == cfg["production_branch"] and version:
            found[version] = pr
    return found


def long_lived(cfg):
    """Branches that only carry other PRs and never are a change of their own."""
    return (cfg["production_branch"],) + branches.receive_only(cfg)


def is_container(cfg, head):
    """PRs that only carry other PRs: release branches, collecting branches, long-lived branches."""
    return (branches.release_branch_version(cfg, head) is not None
            or bool(cfg["head_prefix"]) and head.startswith(cfg["head_prefix"])
            or head in long_lived(cfg))


def short(pr):
    return {"number": pr["number"], "title": pr["title"], "head": pr["headRefName"],
            "url": pr["url"], "author": (pr.get("author") or {}).get("login", "ghost"),
            "labels": [label["name"] for label in pr.get("labels") or []]}


def included_prs(cfg, prs, in_range, release_head=None):
    """PRs that went out, without the container PRs; reverted ones split out.

    A PR counts when its merge commit is between the previous tag and the release target, or
    when it went into a branch merged into the release branch before that merge (this covers
    squash merges, whose original commits never reach production).
    Returns ({"included": [...], "reverted": [...]}, [branches merged into the release branch]).
    """
    feeders = [p for p in prs if release_head and p["baseRefName"] == release_head]
    fed_by = {p["headRefName"]: p["mergedAt"] for p in feeders}
    picked = {}
    for pr in prs:
        oid = (pr.get("mergeCommit") or {}).get("oid")
        base = pr["baseRefName"]
        fed = base in fed_by and pr["mergedAt"] <= fed_by[base]
        if (oid in in_range or fed or pr in feeders) and not is_container(cfg, pr["headRefName"]):
            picked[pr["number"]] = pr
    reverted_numbers = set()
    for pr in picked.values():
        m = re.match(r"^revert-(\d+)-", pr["headRefName"])
        if m:
            reverted_numbers.add(int(m.group(1)))
    included, reverted = [], []
    for number in sorted(picked):
        pr = picked[number]
        if pr["headRefName"].startswith("revert-"):
            continue
        (reverted if number in reverted_numbers else included).append(short(pr))
    sources = sorted(h for h in fed_by if h not in long_lived(cfg))
    return {"included": included, "reverted": reverted}, sources


def approvers(repo, number):
    return gh_json(["pr", "view", str(number), "-R", repo, "--json", "reviews", "--jq",
                    '[.reviews[] | select(.state == "APPROVED") | .author.login] | unique']) or []
