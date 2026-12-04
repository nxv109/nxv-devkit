"""The last PR of a release: <release branch> -> production, opened once the head branch is merged in.

Head "release" means each repo's release branch in progress (the newest release branch that is
ahead of production and not tagged yet); a release branch name means that branch.
"""
import release_state as rs
from release import branches, semver
from release.gh import GhError, compare, gh_json, ref_sha

RELEASE_KEYWORD = "release"


def is_to_master(cfg, head):
    """True when the head names a release branch, so the PR goes into production."""
    return head == RELEASE_KEYWORD or branches.release_branch_version(cfg, head) is not None


def nested_prs(cfg, repo, head, cmp=None):
    """head_prs of the release branch, each included PR with the PRs merged into its own head.

    PRs into a release branch are usually the collecting branch's PR; the fixes are the PRs into
    that branch. A head branch deleted after the merge just gets no sub-list.
    """
    production = cfg["production_branch"]
    prs = rs.head_prs(cfg, repo, head, production, cmp)
    for pr in prs["included"]:
        try:
            pr["included"] = rs.head_prs(cfg, repo, pr["head"], production)["included"]
        except GhError:
            pr["included"] = []
    return prs


def collect(cfg, target, repo, head, in_flight, current_version):
    """Status of the release branch -> production PR of one repo (same statuses as the other flows).

    in_flight = unmerged_release_branch of the repo.
    """
    production = cfg["production_branch"]
    info = {"target": target, "repo": repo, "flow": "to_master", "base": production,
            "current_version": current_version}
    branch = in_flight if head == RELEASE_KEYWORD else head
    if branch is None:
        info.update(status="head_missing", head=None,
                    note="no release branch ahead of %s and untagged in this repo" % production)
        return info
    info["head"] = branch
    info["version"] = semver.fmt(branches.release_branch_version(cfg, branch))
    if ref_sha(repo, "heads/" + branch) is None:
        info["status"] = "head_missing"
        return info
    existing = gh_json(["pr", "list", "-R", repo, "--head", branch, "--base", production,
                        "--state", "open", "--json", "number,url"]) or []
    if existing:
        info.update(status="already_prepared", existing_prs=existing)
        return info
    cmp = compare(repo, production, branch)
    info["ahead_by"], info["behind_by"] = cmp["ahead_by"], cmp["behind_by"]
    if cmp["ahead_by"] == 0 or not cmp.get("files"):
        info["status"] = "nothing_to_release"
        return info
    info.update(status="ready", prs=nested_prs(cfg, repo, branch, cmp))
    return info
