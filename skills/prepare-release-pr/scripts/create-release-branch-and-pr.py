#!/usr/bin/env python3
"""Open the PR of one repo: <head> -> a release branch cut from production, <head> -> --base,
or <release branch> -> production.

Usage:
  create-release-branch-and-pr.py --repo acme/shop-web \
      --head feature.weekly-20261119 --version 1.2.2 --checklist <checklist.md> [--dry-run]
  create-release-branch-and-pr.py --repo acme/shop-web \
      --base staging --head feature.weekly-20261119 --checklist <checklist.md> [--dry-run]
  create-release-branch-and-pr.py --repo acme/shop-api \
      --base staging1 --head feature.weekly-20261119 --checklist ...  # then --base staging2
  create-release-branch-and-pr.py --repo acme/shop-web \
      --head release_v1.2.2 --checklist <checklist.md>                # release branch -> production

Branch names come from release: in .claude/nxv-devkit.yml (production_branch, release_branch).
Release flow (no --base, --version required): cuts <release_branch>X.Y.Z from production's
current commit and opens the PR into it. Direct flow (--base, e.g. staging or develop): opens
head -> base. To-master flow (head is a release branch, no --base, no --version): opens it into
production.
--checklist is the section rendered by review-release-pr (render-checklist.py); it goes into the
PR body template (release.templates.pr_body). Required unless --dry-run.
Safe to re-run: a release branch that already exists and still equals production is reused,
and an open PR from the head branch into the same base is reported instead of opening a second one.
Refuses (exit 1, JSON with "error") when a branch is missing, when the version already has a tag,
or when the release branch exists with a different commit than production (someone else's release
in progress).
Prints one JSON object.
"""
import argparse
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True  # keep __pycache__ out of the plugin
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "..", "lib")]

import release_pr_body  # noqa: E402
import release_state as rs  # noqa: E402
import release_to_master as rtm  # noqa: E402
from release import branches, config, semver, targets as tg  # noqa: E402
from release.gh import GhError, gh_json, gh_ok, ref_sha  # noqa: E402


class Refused(Exception):
    pass


def pr_title(cfg, head, flow, base=None, version=None):
    """The title names where the release goes:
    to_master -> Release v1.2.2 (production), release -> Release v1.2.2 from <head>,
    direct -> Release <head> to <base> (staging, develop)."""
    if flow == "to_master":
        return "Release v%s" % semver.fmt(branches.release_branch_version(cfg, head))
    if flow == "release":
        return "Release v%s from %s" % (version, head)
    return "Release %s to %s" % (head, base)


def cut_release_branch(cfg, repo, version, dry_run, result):
    """Release flow: create the release branch at production's commit, or reuse it. Returns its name."""
    production = cfg["production_branch"]
    branch = branches.release_branch(cfg, version)
    result.update(version=semver.fmt(version), release_branch=branch)
    tags, _ = rs.taken_versions(cfg, repo)
    if version in tags:
        raise Refused("version %s is already released (tag %s)" % (semver.fmt(version), tags[version]))
    master_sha = ref_sha(repo, "heads/" + production)
    if master_sha is None:
        raise Refused("%s has no %s branch" % (repo, production))

    branch_sha = ref_sha(repo, "heads/" + branch)
    if branch_sha is None:
        if not dry_run:
            gh_ok(["api", "-X", "POST", "repos/%s/git/refs" % repo,
                      "-f", "ref=refs/heads/" + branch, "-f", "sha=" + master_sha])
        result["branch_action"] = "would_create" if dry_run else "created"
    elif branch_sha == master_sha:
        result["branch_action"] = "reused (already equal to master)"
    else:
        raise Refused("%s already exists and differs from %s; check it by hand" % (branch, production))
    result["master_sha"] = master_sha[:7]
    return branch


def prepare(cfg, repo, head, base, version, checklist, dry_run):
    flow = "to_master" if rtm.is_to_master(cfg, head) else "direct" if base else "release"
    result = {"repo": repo, "head": head, "flow": flow, "dry_run": dry_run}
    key = tg.key_of(cfg, repo)
    if ref_sha(repo, "heads/" + head) is None:
        raise Refused("head branch %s does not exist in %s" % (head, repo))
    if flow == "to_master":
        base = cfg["production_branch"]
        result["version"] = semver.fmt(branches.release_branch_version(cfg, head))
    elif flow == "release":
        base = cut_release_branch(cfg, repo, version, dry_run, result)
    elif branches.resolve_bases(cfg, key, base) != [base]:
        raise Refused("%s has no %s branch; run once per staging branch: --base %s"
                      % (repo, base, " / --base ".join(branches.resolve_bases(cfg, key, base))))
    elif ref_sha(repo, "heads/" + base) is None:
        raise Refused("base branch %s does not exist in %s" % (base, repo))
    result["base"] = base

    existing = gh_json(["pr", "list", "-R", repo, "--head", head, "--base", base,
                           "--state", "open", "--json", "number,url"]) or []
    if existing:
        result.update(pr_action="existing", pr_number=existing[0]["number"], pr_url=existing[0]["url"])
        return result

    title = pr_title(cfg, head, flow, base, result.get("version"))
    body = release_pr_body.build(cfg, repo, head, base, flow, result.get("version"),
                                 result.get("master_sha"), checklist)
    result["pr_title"] = title
    if dry_run:
        result.update(pr_action="would_create", pr_body=body)
        return result
    with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as fh:
        fh.write(body)
    try:
        out = gh_ok(["pr", "create", "-R", repo, "--base", base, "--head", head,
                        "--title", title, "--body-file", fh.name])
    finally:
        os.unlink(fh.name)
    url = out.strip().splitlines()[-1]
    result.update(pr_action="created", pr_url=url, pr_number=int(url.rstrip("/").split("/")[-1]))
    return result


def check_args(cfg, args):
    """-> (head, base, version, checklist text). Raises Refused / ValueError with the reason."""
    head = branches.normalize_head(cfg, args.head)
    base = branches.normalize_base(cfg, args.base, head)
    if head == rtm.RELEASE_KEYWORD:
        raise Refused("pass the release branch itself (%sX.Y.Z), as the collect script found it"
                      % cfg["release_branch"])
    if rtm.is_to_master(cfg, head) and (base or args.version):
        raise Refused("head %s is a release branch: it only goes into %s, without --base or --version"
                      % (head, cfg["production_branch"]))
    version = None
    if base and args.version:
        raise Refused("--version only applies to the release flow (no --base)")
    if not base and not rtm.is_to_master(cfg, head):
        if not args.version:
            raise Refused("--version X.Y.Z is required without --base (release flow)")
        version = semver.parse_version(args.version)
        if version is None:
            raise Refused("version must look like X.Y.Z, got %r" % args.version)
    if not args.checklist and not args.dry_run:
        raise Refused("--checklist is required: run review-release-pr on the head branch first")
    checklist = None
    if args.checklist:
        with open(args.checklist) as fh:
            checklist = fh.read()
    return head, base, version, checklist


def main():
    cfg = config.get()
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--repo", required=True, choices=sorted(t["repo"] for t in cfg["targets"].values()))
    parser.add_argument("--base", help="branch the PR goes into, e.g. staging or develop; "
                        "leave out to cut a release branch from production, or for a release branch head")
    parser.add_argument("--head", required=True, help="branch to release; YYYYMMDD = <head_prefix>YYYYMMDD")
    parser.add_argument("--version", help="X.Y.Z (a leading v is fine); required in the release flow")
    parser.add_argument("--checklist", help="checklist.md rendered by review-release-pr")
    parser.add_argument("--dry-run", action="store_true", help="show what would happen, create nothing")
    args = parser.parse_args()

    try:
        head, base, version, checklist = check_args(cfg, args)
        result = prepare(cfg, args.repo, head, base, version, checklist, args.dry_run)
    except (Refused, ValueError, OSError, GhError) as exc:
        print(json.dumps({"repo": args.repo, "error": str(exc)}, ensure_ascii=False, indent=2))
        sys.exit(1)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
