"""What is in this release: rows of the Target list, release PRs, sites. Pure functions over
data already fetched (release_issue_github), so they test without GitHub.

A row is an issue of the scope, or a PR of the scope that no issue goes with. An issue is in the
release when one of its PRs (listed with it in the scope, or cross-referencing it) is listed in
the "Included PRs" section of a release PR. Before any release PR is open (round 1), every PR
written in the scope is planned instead (planned_release).
"""
import re

import release_issue_github as gh
import scope_refs
from release import branches, targets as tg
from release.semver import fmt

MIGRATION = re.compile(r"(?:^|/)(?:db/migrate|migrations?)/|\.sql$|(?:^|/)lib/tasks/.+\.rake$")


def pick_release_prs(cfg, fetched, mentioned, open_prs):
    """{repo: release PR ref}: per repo, the release PRs the scope mentions, else the open ones;
    the highest version wins and the others are warned."""
    by_repo, warnings = {}, []
    for group in (mentioned, open_prs):
        found = {}
        for ref in dict.fromkeys(group):
            if gh.is_release_pr(cfg, fetched.get(ref)):
                found.setdefault(ref.split("#")[0], []).append(ref)
        for repo, refs in found.items():
            by_repo.setdefault(repo, refs)
    chosen = {}
    for repo, refs in by_repo.items():
        refs.sort(key=lambda r: branches.release_branch_version(cfg, fetched[r]["head"]), reverse=True)
        chosen[repo] = refs[0]
        if len(refs) > 1:
            warnings.append("%s has several release PRs (%s); using %s" % (repo, ", ".join(refs), refs[0]))
    return chosen, warnings


def release_info(cfg, ref, pr):
    repo = ref.split("#")[0]
    found = gh.sections(pr["body"])
    key = tg.key_of(cfg, repo)
    return {"pr": ref, "url": pr["url"], "state": pr["state"], "key": key,
            "side": tg.side_of(cfg, key) if key else None,
            "version": "v" + fmt(branches.release_branch_version(cfg, pr["head"])),
            "included": scope_refs.refs_in(gh.section(found, "included") or "", repo),
            "deploy": gh.section(found, "deploy") or "", "rollback": gh.section(found, "rollback") or "",
            "missing_sections": [w for w in ("included", "deploy", "rollback") if gh.section(found, w) is None]}


def planned_release(cfg, rows, fetched):
    """{repo: release info} for round 1, when no repo has a release PR yet: per repo, the PRs written
    in the scope (call it before cross-references are added to the rows), without infra repos,
    container PRs and PRs closed unmerged. Its pr, url and version are None, its state PLANNED."""
    infra, planned = set(cfg["issue"]["infra_repos"]), {}
    for row in rows:
        for ref in ([row["key"]] if row["kind"] == "pr" else []) + row["related"]:
            pr = fetched.get(ref)
            repo = ref.split("#")[0]
            if not pr or repo in infra or gh.is_container(cfg, pr) or pr["state"] == "CLOSED":
                continue
            if repo not in planned:
                key = tg.key_of(cfg, repo)
                planned[repo] = {"pr": None, "url": None, "state": "PLANNED", "key": key,
                                 "side": tg.side_of(cfg, key) if key else None, "version": None,
                                 "included": [], "deploy": "", "rollback": "", "missing_sections": []}
            if ref not in planned[repo]["included"]:
                planned[repo]["included"].append(ref)
    return planned


def build_rows(items, fetched, skip):
    """Rows in scope order; an issue in several items is one row with every PR of those items, and
    in unread the refs of those items the gh login could not read."""
    rows = {}
    for item in items:
        known = [r for r in item["refs"] if fetched.get(r) and r not in skip]
        issues = [r for r in known if fetched[r]["kind"] == "issue"]
        prs = [r for r in known if fetched[r]["kind"] == "pr"]
        for key in issues or prs:
            row = rows.setdefault(key, dict(fetched[key], key=key, related=[], unread=[]))
            row["related"] += [p for p in prs if p != key and p not in row["related"]]
            row["unread"] += [r for r in item["refs"]
                              if not fetched.get(r) and r not in skip and r not in row["unread"]]
    for row in rows.values():
        row.pop("body", None)
    return list(rows.values())


def classify(cfg, rows, release, fetched):
    """Sets prs_in_release / prs_other / prs_infra / no_pr / in_release / migrations / sides on every row.
    PRs of release.issue.infra_repos go to prs_infra only: no release PR lists them."""
    included = {p for r in release.values() for p in r["included"]}
    infra = set(cfg["issue"]["infra_repos"])
    for row in rows:
        own = [row["key"]] if row["kind"] == "pr" else []
        prs = [p for p in own + row["related"] if fetched.get(p) and not gh.is_container(cfg, fetched[p])]
        row["prs_infra"] = [{"pr": p, "state": fetched[p]["state"]} for p in prs if p.split("#")[0] in infra]
        prs = [p for p in prs if p.split("#")[0] not in infra]
        row["prs_in_release"] = [p for p in prs if p in included]
        row["prs_other"] = [p for p in prs if p not in included]
        row["prs_open_outside"] = [p for p in row["prs_other"] if fetched[p]["state"] == "OPEN"]
        row["in_release"] = bool(row["prs_in_release"])
        row["no_pr"] = not (prs or row["prs_infra"] or row.get("unread"))
        row["migrations"] = {p: [f for f in fetched[p]["files"] if MIGRATION.search(f)]
                             for p in row["prs_in_release"]}
        row["migrations"] = {p: f for p, f in row["migrations"].items() if f}
        row["files_truncated"] = [p for p in row["prs_in_release"] if fetched[p]["files_truncated"]]
        sides = {(release.get(p.split("#")[0]) or {}).get("side") for p in row["prs_in_release"]}
        row["sides"] = sorted(s or "?" for s in sides) if row["in_release"] else []
    return rows


def no_pr_warnings(rows, planned):
    """One warning naming the rows with no PR yet: planned apart in round 1, out of the release in round 2."""
    keys = [r["key"] for r in rows if r["no_pr"]]
    if not keys:
        return []
    named = ", ".join(keys[:10]) + (" and %d more" % (len(keys) - 10) if len(keys) > 10 else "")
    if planned:
        return ["%d issues have no PR yet: listed under \"Planned, no PR yet\"; round 2 counts them out unless "
                "a release PR includes their PRs by then: %s" % (len(keys), named)]
    return ["%d issues of the scope have no PR yet, so they are not in this release: move them to a later "
            "release, or wait for their PRs to be in a release PR: %s" % (len(keys), named)]


def build_sites(cfg, release):
    """[{name, fe, be: [...]}]: each FE target with its paired BE targets; a BE no FE pairs with
    is a site of its own. A repo that is not a target (or has no side) is a site of its own."""
    keyed = {r["key"]: repo for repo, r in release.items() if r["key"]}
    sites, used = [], set()
    for key, repo in keyed.items():
        if tg.side_of(cfg, key) == "fe":
            be = [keyed[k] for k in tg.paired_targets(cfg, key) if k in keyed]
            sites.append({"name": key, "fe": repo, "be": be})
            used.update(be + [repo])
    for repo, r in release.items():
        if repo not in used:
            side = r["side"] if r["key"] else None
            sites.append({"name": r["key"] or repo.split("/")[1], "fe": repo if side == "fe" else None,
                          "be": [repo] if side == "be" else [], "unknown_side": None if side else repo})
    return sites
