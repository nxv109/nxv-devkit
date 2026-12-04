#!/usr/bin/env python3
"""Collect what is needed to open the PR of each target repo.

Usage:
  collect-release-context.py --base staging --head feature.weekly-20261119 --targets shop-both
  collect-release-context.py --head feature.weekly-20261119 --targets "shop-both blog-as"
  collect-release-context.py --head 20261119 --targets all     # YYYYMMDD = <head_prefix>YYYYMMDD
  collect-release-context.py --targets shop-both                # only lists candidate head branches
  collect-release-context.py --targets shop-both --prefix hotfix.   # ...with another name prefix
  collect-release-context.py --head release --targets shop-both     # release branch -> production
  collect-release-context.py --head release_v1.3.3 --targets shop-fc

Targets, branch names and prefixes come from release: in .claude/nxv-devkit.yml.
With a release branch as head ("release" = each repo's release branch in progress) the PR goes
<release branch> -> production ("flow": "to_master"), opened once the head branch is merged in.
Without --base (release flow) the PR goes head -> a release branch cut from production, so it also
works out the current version and the MAJOR / MINOR / PATCH evidence against production.
With --base (direct flow, e.g. staging or develop) the PR goes head -> base and has no version;
a target with a `staging` list gets one object per branch of it for --base <staging_branch>.
Read-only: it reads the GitHub API through gh and never creates anything.
Prints a JSON array with one object per target repo and base. Each object has a "status":
  ready              -> release flow: pick a version, then create; direct flow: open the PR
  head_missing       -> the head branch is not in this repo ("similar_heads" lists look-alikes)
  base_missing       -> the --base branch is not in this repo
  nothing_to_release -> the head branch has no change that the base (production without --base) lacks
  already_prepared   -> an open PR from the head branch into a release branch (or --base) exists
  error              -> a gh call failed ("error" has the message)
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True  # keep __pycache__ out of the plugin
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "..", "lib")]

import release_state as rs  # noqa: E402
import release_to_master as rtm  # noqa: E402
from bump_signals import classify  # noqa: E402
from release import branches, config, semver, targets as tg  # noqa: E402
from release.gh import GhError, compare, gh_json, matching_refs, ref_sha  # noqa: E402

LEVELS = ("patch", "minor", "major")


def open_prs_into(cfg, repo, head, base):
    """Open PRs head -> base; without a base, head -> any release branch."""
    args = ["pr", "list", "-R", repo, "--head", head, "--state", "open",
            "--json", "number,url,baseRefName"]
    prs = gh_json(args + (["--base", base] if base else [])) or []
    return prs if base else [p for p in prs if branches.release_branch_version(cfg, p["baseRefName"])]


def collect(cfg, target, head, base):
    repo = tg.repo_of(cfg, target)
    info = {"target": target, "repo": repo, "flow": "direct" if base else "release",
            "base": base, "head": head}
    if ref_sha(repo, "heads/" + head) is None:
        info["status"] = "head_missing"
        info["similar_heads"] = sorted(matching_refs(repo, "heads/" + branches.sibling_prefix(head)))
        return info
    if base and ref_sha(repo, "heads/" + base) is None:
        info["status"] = "base_missing"
        return info

    existing = open_prs_into(cfg, repo, head, base)
    if existing:
        info["status"] = "already_prepared"
        info["existing_prs"] = existing
        return info

    against = base or cfg["production_branch"]
    cmp = compare(repo, against, head)
    info["ahead_by"], info["behind_by"] = cmp["ahead_by"], cmp["behind_by"]
    if cmp["ahead_by"] == 0 or not cmp.get("files"):
        info["status"] = "nothing_to_release"
        return info

    prs = rs.head_prs(cfg, repo, head, against, cmp)
    info.update(status="ready", prs=prs)
    if not base:
        add_version_evidence(cfg, info, repo, cmp, prs)
    return info


def add_version_evidence(cfg, info, repo, cmp, prs):
    """Release flow only: current version, bump evidence and the version options."""
    state, current, taken = rs.version_state(cfg, repo)
    info.update(state)
    changed = cmp["files"]
    subjects = [c["commit"]["message"].split("\n")[0]
                for c in cmp["commits"] if len(c["parents"]) < 2]
    level, signals, deps = classify(subjects, prs["included"], changed, cfg["major_dependencies"])
    info.update({
        "commit_subjects": subjects[:40],
        "files_total": len(changed),
        "files": ["%s %s (+%d -%d)" % (f["status"], f["filename"], f["additions"], f["deletions"])
                  for f in changed[:60]],
        "dependency_changes": deps,
        "signals": signals,
        "suggested_bump": level,
    })
    if current:
        options = {lvl: semver.bump(current, lvl) for lvl in LEVELS}
        info["version_options"] = {lvl: semver.fmt(v) for lvl, v in options.items()}
        info["suggested_version"] = semver.fmt(options[level])
        info["taken_options"] = [semver.fmt(v) for v in options.values() if v in taken]


def main():
    cfg = config.get()
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--base", help="branch the PR goes into, e.g. staging or develop; "
                        "leave out to cut a release branch from production")
    parser.add_argument("--head", help="branch to release; YYYYMMDD = <head_prefix>YYYYMMDD")
    parser.add_argument("--targets", required=True, help="e.g. 'shop-both blog-api' or 'all'")
    parser.add_argument("--prefix", default=cfg["head_prefix"],
                        help="without --head: list branches starting with this (default %(default)r)")
    args = parser.parse_args()

    try:
        head = branches.normalize_head(cfg, args.head) if args.head else None
        base = branches.normalize_base(cfg, args.base, head)
        keys = tg.expand_targets(cfg, args.targets)
    except ValueError as exc:
        sys.exit(str(exc))

    to_master = bool(head) and rtm.is_to_master(cfg, head)
    if to_master and base:
        sys.exit("head %s is a release branch: it only goes into %s, leave the base empty"
                 % (head, cfg["production_branch"]))

    results = []
    for target in keys:
        repo = tg.repo_of(cfg, target)
        for one_base in branches.resolve_bases(cfg, target, base) if head else [None]:
            try:
                if to_master:
                    state = rs.version_state(cfg, repo)[0]
                    results.append(rtm.collect(cfg, target, repo, head, state["unmerged_release_branch"],
                                               state["current_version"]))
                elif not head:
                    heads = sorted(matching_refs(repo, "heads/" + args.prefix))
                    results.append({"target": target, "repo": repo, "candidate_heads": heads})
                else:
                    results.append(collect(cfg, target, head, one_base))
            except GhError as exc:
                results.append({"target": target, "repo": repo, "base": one_base,
                                "status": "error", "error": str(exc)})
    print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
