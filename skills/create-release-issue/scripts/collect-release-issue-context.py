#!/usr/bin/env python3
"""Collect what goes into a release issue. Read-only on GitHub.

Usage:
  collect-release-issue-context.py --repo https://github.com/acme/ops https://github.com/acme/ops/issues/42
  collect-release-issue-context.py --repo acme/ops acme/app#12 https://github.com/acme/app/issues/15
  collect-release-issue-context.py --repo acme/ops --issue 90 acme/ops#42   # the release issue exists

One issue = a scope issue: its task-list items (`- [ ]`) say what is in the release, with the
PRs of each item written next to it. The issue of a PR is the one on the `Refs` line of its body,
else the Issue cell says "Not found"; its stories are that issue's "[Story]" sub-issues, else the
"[Story]" issues of --repo whose title names it. Several issues = the issues of the release themselves.
Release PRs (release branch -> production), per repo: --release-pr, then the table in the body of
--issue, then those the scope mentions, then the open ones of every target in release.targets.

Writes <out>/context.json (input of render-release-issue.py; default
<tmp>/nxv-release-issue/<repo>/) and prints a summary as JSON.
"""
import argparse
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True  # keep __pycache__ out of the plugin
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "..", "lib")]

import release_issue_github as gh  # noqa: E402
import release_scope as rs  # noqa: E402
import scope_refs  # noqa: E402
from release import config  # noqa: E402
from release.gh import GhError  # noqa: E402


def read_scope(inputs, fetched):
    """(scope or None, items, warnings) from the inputs."""
    refs = [scope_refs.parse_ref(text) for text in inputs]
    if len(refs) == 1:
        ref = refs[0]
        issue = fetched[ref]
        if not issue:
            sys.exit("Cannot read %s (not found, or no access with this gh login)." % ref)
        items = scope_refs.task_items(issue.get("body", ""), ref.split("#")[0])
        scope = {"ref": ref, "title": issue["title"], "url": issue["url"], "body": issue.get("body", "")}
        if items:
            return scope, items, scope_refs.item_warnings(items)
        return None, [{"section": None, "refs": [ref]}], [
            "%s has no task-list item; it is taken as the only issue of the release" % ref]
    return None, [{"section": None, "refs": [ref]} for ref in refs], []


def issue_json(ref):
    """Issue bodies are not in the GraphQL item fields; read the issue by REST."""
    repo, number = ref.split("#")
    return gh.gh_json(["api", "repos/%s/issues/%s" % (repo, number)]) or {}


def merged_warnings(cfg, issue, wanted, chosen):
    """Release PRs merged since the release issue was made, for the targets of the scope that have none."""
    ref, created = issue
    repos = {t["repo"] for t in cfg["targets"].values()} & {r.split("#")[0] for r in wanted} - set(chosen)
    found = [pr for repo in sorted(repos) for pr in gh.merged_release_prs(cfg, repo, created)]
    return ["%s has no release PR in the table of %s and none open, but %s was merged since: if it is this "
            "release, collect again with --release-pr %s" % (pr.split("#")[0], ref, pr, pr) for pr in found]


def collect(cfg, target_repo, inputs, issue=None, release_prs=()):
    warnings = []
    first = [scope_refs.parse_ref(text) for text in inputs]
    fetched = gh.fetch_refs(first)
    if len(first) == 1 and fetched.get(first[0]):
        fetched[first[0]]["body"] = issue_json(first[0]).get("body") or ""
    scope, items, more = read_scope(inputs, fetched)
    warnings += more
    mentioned = scope_refs.scope_mentions(scope["body"], scope["ref"].split("#")[0]) if scope else []
    wanted = [r for item in items for r in item["refs"]] + mentioned
    open_release = [r for t in cfg["targets"].values() for r in gh.open_release_prs(cfg, t["repo"])]
    given = [scope_refs.parse_ref(text) for text in release_prs]
    made = issue_json("%s#%d" % (target_repo, issue)) if issue else {}
    table = scope_refs.release_table_refs(made.get("body") or "")
    fetched.update(gh.fetch_refs([r for r in dict.fromkeys(wanted + open_release + given + table) if r not in fetched]))
    wrong = [r for r in given if not gh.is_release_pr(cfg, fetched.get(r))]
    if wrong:
        raise ValueError("not a release PR (release branch into %s): %s" % (cfg["production_branch"], ", ".join(wrong)))
    warnings += ["%s: not found, or no access with this gh login" % r for r in wanted if fetched.get(r) is None]
    own = {target_repo} | ({scope["ref"].split("#")[0]} if scope else set())
    asked = rs.undeclared_warnings(cfg, [r for item in items for r in item["refs"]], fetched, own)
    warnings += asked

    table = [r for r in table if (fetched.get(r) or {}).get("state") != "CLOSED"]  # replaced by another PR since
    chosen, more = rs.pick_release_prs(cfg, fetched, given, table, mentioned, open_release)
    warnings += more
    merged = merged_warnings(cfg, ("%s#%d" % (target_repo, issue), made["created_at"]), wanted, chosen) if issue else []
    warnings += merged
    release = {repo: rs.release_info(cfg, ref, fetched[ref]) for repo, ref in chosen.items()}
    for repo, r in release.items():
        if r["missing_sections"]:
            warnings.append("%s: no %s section in the PR body" % (r["pr"], " / ".join(r["missing_sections"])))
        if not r["key"]:
            warnings.append("%s is not in release.targets: its side (fe / be) is unknown" % repo)

    closed = ["%s %s (%s)" % (r["pr"], r["version"], r["state"].lower()) for r in release.values() if r["state"] != "OPEN"]
    if closed:
        warnings.append("release PRs not open, check they are this release: " + ", ".join(closed))
    empty = [i for i in items if not i["refs"]]
    if empty:
        warnings.append("%d task items have no issue or PR reference and are left out: %s"
                        % (len(empty), "; ".join(i.get("text", "")[:40] for i in empty[:5])))
    skip = set(chosen.values())
    pr_refs = rs.body_refs(cfg, items, fetched, skip)
    named = list(dict.fromkeys(r for refs in pr_refs.values() for r in refs))
    fetched.update(gh.fetch_refs([r for r in named if r not in fetched]))
    warnings += ["%s (on a PR's Refs line): not found, or no access with this gh login" % r
                 for r in named if fetched.get(r) is None and r not in wanted]
    rows = rs.build_rows(items, fetched, skip, pr_refs)
    warnings += rs.replaced_warnings(items, fetched, rows)
    planned = not release
    if planned:
        release = rs.planned_release(cfg, rows, fetched)
    if planned and not merged:
        warnings.append("no release PR is open yet: round 1 creates the issue with the Target list only, every "
                        "PR written in the scope planned; once the release PRs are open, collect again and "
                        "create with --issue N --refresh")
    issues = [row["key"] for row in rows if row["kind"] == "issue"]
    stories = gh.stories_of(issues)
    without = [r for r in issues if not stories.get(r)]
    if without:
        by_title, cut = gh.stories_by_title(target_repo, without)
        stories.update(by_title)
        if cut:
            warnings.append("%s has more [Story] issues than one search returns: a Story cell may miss some" % target_repo)
    for row in rows:
        row["stories"] = stories.get(row["key"], [])
    xrefs, many = gh.cross_referencing_prs(issues)
    warnings += ["%s has more than 100 cross-references: only the first 100 were read" % r for r in many]
    new = [p for prs in xrefs.values() for p in prs if p not in fetched]
    fetched.update(gh.fetch_refs(list(dict.fromkeys(new))))
    for row in rows:
        row["related"] += [p for p in xrefs.get(row["key"], [])
                           if p not in row["related"] and fetched.get(p) and p not in chosen.values()]
    rs.classify(cfg, rows, release, fetched)
    rs.mark_issue_found(rows, fetched, given=scope is None)
    warnings += rs.no_refs_warnings(rows)
    warnings += rs.no_pr_warnings(rows, planned)
    warnings += ["%s is in the release but %s still open outside it" % (row["key"], ", ".join(row["prs_open_outside"]))
                 for row in rows if row["in_release"] and row["prs_open_outside"]]
    warnings += ["%s: its infra PR %s is not merged" % (row["key"], ", ".join(
                 p["pr"] for p in row["prs_infra"] if p["state"] != "MERGED"))
                 for row in rows if (row["in_release"] or row["infra_only"]) and any(p["state"] != "MERGED" for p in row["prs_infra"])]
    sources = {r.split("#")[0] for r in fetched if fetched[r]} | set(release)
    sources |= {s["ref"].split("#")[0] for row in rows for s in row["stories"]}
    private = gh.private_repos([target_repo] + sorted(sources - {target_repo}))
    if private.get(target_repo) is False and any(private.get(r) for r in sources):
        warnings.append("%s is public and the issue copies titles and deploy notes from private repos" % target_repo)
    no_release = sorted({p.split("#")[0] for row in rows for p in row["prs_other"]} - set(release)
                        - {w.split(" ")[0] for w in asked})
    warnings += ["%s has PRs in scope but no release PR: they count as not in this release" % repo
                 for repo in no_release]

    texts = [scope["title"]] if scope else []
    texts += [row.get("milestone") or "" for row in rows] + ([scope["body"]] if scope else [])
    if scope:
        scope.pop("body")
    return {"target_repo": target_repo, "scope": scope, "rows": rows, "release": release, "planned": planned,
            "sites": rs.build_sites(cfg, release), "date_candidates": scope_refs.date_candidates(texts),
            "warnings": warnings}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--repo", required=True, help="repo the release issue is created in")
    parser.add_argument("inputs", nargs="+", help="one scope issue, or the issues of the release")
    parser.add_argument("--issue", type=int, help="the release issue already made in --repo: its table names the release PRs")
    parser.add_argument("--release-pr", action="append", default=[], metavar="REF",
                        help="release PR to use, in any state (URL or owner/repo#n; repeat per repo)")
    parser.add_argument("--out", help="output directory")
    args = parser.parse_args()
    cfg = config.get()
    try:
        target_repo = scope_refs.parse_repo(args.repo)
        context = collect(cfg, target_repo, args.inputs, args.issue, args.release_pr)
    except (ValueError, GhError) as exc:
        sys.exit(str(exc))
    out = args.out or os.path.join(tempfile.gettempdir(), "nxv-release-issue", target_repo.replace("/", "__"))
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, "context.json")
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(context, handle, ensure_ascii=False, indent=1)
    rows = context["rows"]
    print(json.dumps({
        "context": path, "out": out, "target_repo": target_repo,
        "scope": (context["scope"] or {}).get("ref"),
        "in_release": sum(r["in_release"] for r in rows), "infra_only": sum(r["infra_only"] for r in rows),
        "not_in_release": sum(not (r["in_release"] or r["infra_only"]) for r in rows),
        "planned": context["planned"],
        "release_prs": {repo: "%s %s (%s)" % (r["pr"], r["version"], r["state"].lower()) if r["pr"]
                        else "none yet (planned)" for repo, r in context["release"].items()},
        "sites": context["sites"], "date_candidates": context["date_candidates"],
        "warnings": context["warnings"]}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
