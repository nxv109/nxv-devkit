#!/usr/bin/env python3
"""Collect the evidence for the pre-release checklist, comparing a branch with production.

Usage:
  collect-review-context.py FE                     # open release PRs of every FE target
  collect-review-context.py BE shop                # open release PRs of the shop API
  collect-review-context.py FE shop-fc blog        # shop FC + every FE target of blog
  collect-review-context.py BE https://github.com/acme/shop-api/pull/3661
  collect-review-context.py FE shop-fc#927
  collect-review-context.py BE shop-api --head feature.weekly-20261119   # a branch, no PR needed

Targets come from release.targets in .claude/nxv-devkit.yml: all | <key> | <product> |
<product>-<site> with the groups of release.groups, or a PR as a URL or <target>#<number>.
No target = every target of the side. Without a PR number or --head it takes the open PRs into
the production branch whose head is a release branch.

The diff is always <production>...<branch>, whatever the PR's own base is. Read-only on GitHub.
Prints a JSON array, one object per PR or branch. The diffs, the merge resolutions and
context.json (input of render-checklist.py) go under --out
(default: <tmp>/nxv-release-review/reviews/<repo>-<PR number or branch>/).
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True  # keep __pycache__ out of the plugin
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "..", "lib")]

import diff_scanners as ds  # noqa: E402
import review_repo as rr  # noqa: E402
from release import branches, config, files, targets as tg  # noqa: E402
from release.gh import GhError, git, gh_ok  # noqa: E402

_PR_URL = re.compile(r"github\.com/([\w.-]+/[\w.-]+)/pull/(\d+)")
_PR_TARGET = re.compile(r"^([\w.-]+)#(\d+)$")
_RAILS_NEW = re.compile(r"^(?:app/(?:controllers|workers|jobs|policies)/|db/migrate/|config/sidekiq)")


def parse_items(cfg, side, items):
    """-> (targets, [(repo, pr number)]). Rejects targets of the other side."""
    keys, prs = [], []
    for item in items:
        url, by_target = _PR_URL.search(item), _PR_TARGET.match(item.lower())
        if url:
            prs.append((url.group(1), int(url.group(2))))
            continue
        try:
            found = tg.expand_targets(cfg, [by_target.group(1) if by_target else item], side)
        except ValueError as exc:
            sys.exit(str(exc))
        wrong = [k for k in found if tg.side_of(cfg, k) not in (side, None)]
        if wrong:
            sys.exit("%s is not a %s target." % (", ".join(wrong), side.upper()))
        if by_target:
            prs.append((tg.repo_of(cfg, found[0]), int(by_target.group(2))))
        else:
            keys += [k for k in found if k not in keys]
    if not keys and not prs:
        keys = [k for k in cfg["targets"] if tg.side_of(cfg, k) in (side, None)]
    return keys, prs


def release_prs(cfg, repo):
    out = gh_ok(["pr", "list", "-R", repo, "--base", cfg["production_branch"], "--state", "open",
                 "--json", "number,headRefName"])
    return [p["number"] for p in json.loads(out or "[]")
            if branches.release_branch_version(cfg, p["headRefName"])]


def merge_resolutions(path, production, head, out_file):
    """Merge commits of the branch and the conflicts they resolved (git show --remerge-diff)."""
    shas = git(path, ["rev-list", "--merges", "%s..%s" % (production, head)]).split()
    touched, chunks = [], []
    for sha in shas:
        diff = git(path, ["show", "--remerge-diff", "--format=", sha])
        if not diff.strip():
            continue
        subject = git(path, ["log", "-1", "--format=%s", sha]).strip()
        touched.append({
            "sha": sha[:10], "subject": subject,
            "conflicts": re.findall(r"^remerge CONFLICT \([^)]*\): Merge conflict in (\S+)", diff, re.M),
            "files": re.findall(r"^diff --git a/\S+ b/(\S+)", diff, re.M),
        })
        chunks.append("### %s %s\n%s" % (sha[:10], subject, diff))
    with open(out_file, "w") as fh:
        fh.write("\n".join(chunks))
    return {"merge_commits": len(shas), "with_resolution": touched,
            "path": out_file if touched else None}


def pr_meta(repo, number):
    meta = json.loads(gh_ok(["pr", "view", str(number), "-R", repo, "--json",
                             "number,title,url,state,baseRefName,headRefName"]))
    return {"pr": number, "url": meta["url"], "title": meta["title"], "state": meta["state"],
            "pr_base": meta["baseRefName"], "head": meta["headRefName"]}


def changed_files(path, rng):
    grouped = {"app": [], "test": [], "skipped": []}
    for e in git(path, ["diff", "--name-status", "-M", rng]).splitlines():
        name = e.split("\t")[-1]
        group = "skipped" if rr.is_skipped(name) else "test" if files.is_test(name) else "app"
        grouped[group].append("%s %s" % (e[0], name))
    return grouped


def review(cfg, side, key, info, out_root):
    """Evidence for <production>...info['head']; info carries the PR fields when there is a PR."""
    production, head = cfg["production_branch"], info["head"]
    repo, stack = tg.repo_of(cfg, key), tg.stack_of(cfg, key)
    path = rr.ensure_clone(repo, [production, head])
    rng = "%s...%s" % (production, head)
    behind, ahead = git(path, ["rev-list", "--left-right", "--count", rng]).split()
    label = str(info["pr"]) if info.get("pr") else re.sub(r"[^\w.-]", "_", head)
    out_dir = os.path.join(out_root, "%s-%s" % (repo.split("/")[1], label))
    os.makedirs(out_dir, exist_ok=True)
    grouped, diffs = changed_files(path, rng), {}
    for group in ("app", "test"):
        names = [f.split(" ", 1)[1] for f in grouped[group]]
        diffs[group] = git(path, ["diff", "-M", "--no-color", rng, "--"] + names) if names else ""
        with open(os.path.join(out_dir, "diff-%s.patch" % group), "w") as fh:
            fh.write(diffs[group])
    app_lines, test_lines = ds.parse_diff(diffs["app"]), ds.parse_diff(diffs["test"])
    example = ds.find_example_file(git(path, ["ls-tree", "--name-only", head]).split())
    added = [f[2:] for g in grouped.values() for f in g if f.startswith("A ")]
    result = dict(
        info, target=key, repo=repo, side=side, stack=stack, status="ready", clone=path,
        checklist=cfg["checklists"][side], head_sha=git(path, ["rev-parse", head]).strip(),
        compared=rng, paired_targets=tg.paired_targets(cfg, key),
        ahead_by=int(ahead), behind_by=int(behind),
        conflicts_with_master=rr.conflicts_with(path, production, head), files=grouped,
        diff_app=os.path.join(out_dir, "diff-app.patch"), diff_app_lines=len(diffs["app"].splitlines()),
        diff_test=os.path.join(out_dir, "diff-test.patch"),
        merges=merge_resolutions(path, production, head, os.path.join(out_dir, "merges.patch")),
        env=dict(ds.scan_env(app_lines, rr.show(path, head, example) if example else None,
                             rr.show(path, production, example) if example else None),
                 example_file=example),
        secrets=ds.scan_secrets(app_lines + test_lines, files.is_test, added),
        hints=ds.scan_hints(stack, app_lines), floor=ds.scan_floor(app_lines, test_lines, grouped),
        context=os.path.join(out_dir, "context.json"))
    names = [f.split(" ", 1)[1] for f in grouped["app"]]
    if stack == "rails":
        result["schema"] = ds.schema_check(app_lines, rr.show(path, production, "db/schema.rb"),
                                           rr.show(path, head, "db/schema.rb")) \
            if "db/schema.rb" in names else None
        result["new_files"] = [f[2:] for f in grouped["app"] if f[0] == "A" and _RAILS_NEW.search(f[2:])]
    if side == "be":
        result["removed_files"] = [f[2:] for f in grouped["app"] if f[0] == "D"]
    with open(result["context"], "w") as fh:
        json.dump(result, fh, ensure_ascii=False, indent=1)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("side", type=str.lower, choices=["be", "fe"])
    parser.add_argument("items", nargs="*", help="targets or PRs; none = every target of the side")
    parser.add_argument("--head", help="review this branch of each target instead of its release PRs")
    parser.add_argument("--out", default=os.path.join(rr.CACHE_DIR, "reviews"))
    args = parser.parse_args()
    cfg = config.get()
    keys, prs = parse_items(cfg, args.side, args.items)
    if args.head and prs:
        sys.exit("--head reviews a branch; do not pass PRs with it.")
    jobs, results = [], []
    for key in keys:
        repo = tg.repo_of(cfg, key)
        if args.head:
            jobs.append((repo, None, args.head))
            continue
        try:
            numbers = release_prs(cfg, repo)
        except GhError as err:
            results.append({"target": key, "repo": repo, "status": "error", "error": str(err)})
            continue
        if not numbers:
            results.append({"target": key, "repo": repo, "status": "no_release_pr"})
        prs += [(repo, n) for n in numbers if (repo, n) not in prs]
    jobs += [(repo, n, None) for repo, n in prs]
    for repo, number, head in jobs:
        key = tg.key_of(cfg, repo)
        try:
            if key is None:
                raise ValueError("%s is not in release.targets" % repo)
            info = pr_meta(repo, number) if number else {"head": head}
            results.append(review(cfg, args.side, key, info, args.out))
        except (GhError, KeyError, ValueError) as err:
            results.append({"target": key, "repo": repo, "pr": number,
                            "head": head, "status": "error", "error": str(err)})
    json.dump(results, sys.stdout, ensure_ascii=False, indent=1)
    print()


if __name__ == "__main__":
    main()
