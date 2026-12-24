"""What is in this release: rows of the Target list, release PRs, sites. Pure functions over
data already fetched (release_issue_github), so they test without GitHub.

A row is the issue a scope PR names on the `Refs` line of its body, else the issue written with it in
the scope, else the PR itself. An issue is in the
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


def pick_release_prs(cfg, fetched, *groups):
    """{repo: release PR ref}: per repo, the release PRs of the first group that has one;
    the highest version wins and the others are warned."""
    by_repo, warnings = {}, []
    for group in groups:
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


def body_refs(cfg, items, fetched, skip):
    """{PR of the scope: refs on the `Refs` lines of its body}; container PRs left out."""
    prs = [r for item in items for r in item["refs"]
           if r not in skip and (fetched.get(r) or {}).get("kind") == "pr" and not gh.is_container(cfg, fetched[r])]
    return {p: refs for p in dict.fromkeys(prs) for refs in [gh.refs_lines(p, fetched[p])] if refs}


def replaced_warnings(items, fetched, rows):
    """Issues of the scope that are no row, because the Refs of their PRs name other issues."""
    keys = {row["key"] for row in rows}
    return ["%s is written in the scope, but its PRs name another issue on their Refs line: the Target list "
            "shows that issue instead" % r
            for r in dict.fromkeys(r for item in items for r in item["refs"])
            if (fetched.get(r) or {}).get("kind") == "issue" and r not in keys]


def mark_issue_found(rows, fetched, given):
    """Sets issue_found on every row: a PR of the row names the issue on its Refs line, or the user gave
    the issue itself (given). Call it once the cross-referencing PRs are in the rows."""
    for row in rows:
        row["issue_found"] = row["kind"] == "issue" and (
            given or any(row["key"] in gh.refs_lines(p, fetched[p]) for p in row["related"]))


def no_refs_warnings(rows):
    """One warning naming the rows of the release whose Issue cell is "Not found"."""
    keys = [r["key"] for r in rows if r["in_release"] and not r["issue_found"]]
    return ["%d rows have no PR with a readable issue on a Refs line: Issue and Story say \"Not found\": %s"
            % (len(keys), ", ".join(keys))] if keys else []


def build_rows(items, fetched, skip, pr_refs=None):
    """Rows in scope order; an issue in several items is one row with every PR of those items, and
    in unread the refs of those items the gh login could not read. A PR goes to the issues its body
    names (pr_refs, see body_refs); one that names none goes to the issues of its item."""
    rows = {}
    for item in items:
        known = [r for r in item["refs"] if fetched.get(r) and r not in skip]
        issues = [r for r in known if fetched[r]["kind"] == "issue"]
        prs = [r for r in known if fetched[r]["kind"] == "pr"]
        named = {p: [r for r in (pr_refs or {}).get(p, [])
                     if r not in skip and (fetched.get(r) or {}).get("kind") == "issue"] for p in prs}
        targets = list(dict.fromkeys(r for refs in named.values() for r in refs))
        if not targets or issues and not all(named.values()):
            targets = list(dict.fromkeys((issues or prs) + targets))
        for key in targets:
            row = rows.setdefault(key, dict(fetched[key], key=key, related=[], unread=[]))
            row["related"] += [p for p in prs if p != key and p not in row["related"]
                               and (key in named[p] or not named[p] and (key in issues or not issues))]
            row["unread"] += [r for r in item["refs"]
                              if not fetched.get(r) and r not in skip and r not in row["unread"]]
    for row in rows.values():
        row.pop("body", None)
    return list(rows.values())


def classify(cfg, rows, release, fetched):
    """Sets prs_in_release / prs_other / prs_infra / infra_only / no_pr / in_release / migrations / sides on
    every row. PRs of release.issue.infra_repos go to prs_infra only: no release PR lists them."""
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
        row["infra_only"] = not (prs or row.get("unread")) and any(p["state"] != "CLOSED" for p in row["prs_infra"])
        row["no_pr"] = not (prs or row["prs_infra"] or row.get("unread"))
        row["migrations"] = {p: [f for f in fetched[p]["files"] if MIGRATION.search(f)]
                             for p in row["prs_in_release"]}
        row["migrations"] = {p: f for p, f in row["migrations"].items() if f}
        row["files_truncated"] = [p for p in row["prs_in_release"] if fetched[p]["files_truncated"]]
        sides = {(release.get(p.split("#")[0]) or {}).get("side") for p in row["prs_in_release"]}
        row["sides"] = sorted(s or "?" for s in sides) if row["in_release"] else []
    return rows


def undeclared_warnings(cfg, refs, fetched, own):
    """One warning per repo with PRs in the scope that is neither a target nor an infra repo, or whose
    refs the gh login cannot read; own are the repos of the scope and of the release issue."""
    known = set(cfg["issue"]["infra_repos"]) | {t["repo"] for t in cfg["targets"].values()}
    by_repo = {}
    for ref in dict.fromkeys(refs):
        repo, item = ref.split("#")[0], fetched.get(ref)
        if repo not in known and (item["kind"] == "pr" and not gh.is_container(cfg, item) if item else repo not in own):
            by_repo.setdefault(repo, []).append(ref)
    return ["%s is neither in release.targets nor in release.issue.infra_repos (%s%s): ask whether it is an infra "
            "repo and whether to list its PRs" % (
                repo, ", ".join(found), "" if any(fetched.get(r) for r in found) else ", not readable")
            for repo, found in by_repo.items()]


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
