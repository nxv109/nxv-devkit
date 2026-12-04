#!/usr/bin/env python3
"""Collect what the GitHub "New release" form needs for each target repo, after a release.

Usage:
  collect-release-tag-context.py --targets shop-both
  collect-release-tag-context.py --targets "shop-api blog-api" --version 8.16.10
  collect-release-tag-context.py --targets all --notes-dir /tmp/release-notes

Targets and branch names come from release: in .claude/nxv-devkit.yml.
Two ways a release reaches production, both handled:
  release_pr -> a <release branch> -> production PR was merged and X.Y.Z has no tag yet.
                Version from the branch name; target = the merge commit of that PR.
  direct     -> no such PR, but production has commits after the latest tag (hotfix PRs merged
                directly). Version = --version, or the next PATCH as a suggestion the user must
                confirm ("version_suggested": true); target = production's current commit.
                "version_conflict" names an open release PR that already holds that version.
It fills every field of the form: tag (release.tag_prefix + X.Y.Z), target sha, title
"Release vX.Y.Z", the previous tag, and the release notes rendered from
release.templates.release_notes (also written to <notes-dir>/<target>-<version>.md).
Read-only: it reads GitHub through gh, creates nothing.
Prints a JSON array with one object per target repo. Each object has a "status":
  ready              -> every field is filled; show the preview, then create the release
  nothing_to_tag     -> production has nothing after the latest tag
  release_pr_missing -> --version is the version of a release PR that is still open
  already_tagged     -> --version already has a tag
  version_too_low    -> --version is not higher than the latest tag
  already_released   -> a release (maybe a draft) for that tag exists ("existing_release")
  error              -> a gh call failed ("error" has the message)
"""
import argparse
import datetime
import json
import os
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True  # keep __pycache__ out of the plugin
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "..", "lib")]

import release_prs as rp  # noqa: E402
import release_tags as rt  # noqa: E402
from release import branches, config, files, semver, targets as tg  # noqa: E402
from release.gh import GhError, compare, gh_json  # noqa: E402
from release_notes import render  # noqa: E402

DEFAULT_NOTES_DIR = os.path.join(tempfile.gettempdir(), "nxv-release-notes")
ENV_FILE = re.compile(r"(?:^|/)\.env[^/]*$|^config/[^/]+\.ya?ml$|^config/credentials"
                      r"|(?:^|/)next\.config\.[^/]+$|(?:^|/)(?:Dockerfile|docker-compose)[^/]*$")


def release_date(cfg, iso):
    moment = datetime.datetime.strptime(iso, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc)
    return moment.astimezone(branches.timezone(cfg)).strftime("%Y-%m-%d")


def pick(cfg, info, repo, tags, by_version, wanted):
    """(version, release PR or None, target sha, target date) or None after setting a status."""
    latest = max(tags) if tags else None
    info["latest_tag"] = tags[latest] if latest else None
    open_prs = rp.open_release_prs(cfg, repo)
    info["open_release_prs"] = open_prs
    if wanted in tags:
        info.update(status="already_tagged", existing_tag=tags[wanted])
        return None
    if wanted and latest and wanted <= latest:
        info["status"] = "version_too_low"
        return None
    untagged = sorted(v for v in by_version if v not in tags and (latest is None or v > latest))
    version = wanted if wanted else (untagged[-1] if untagged else None)
    if version in by_version:
        info["mode"] = "release_pr"
        info["skipped_versions"] = [semver.fmt(v) for v in untagged if v < version]
        pr = by_version[version]
        return version, pr, pr["mergeCommit"]["oid"], pr["mergedAt"]
    if wanted and any(branches.release_branch_version(cfg, p["head"]) == wanted for p in open_prs):
        info["status"] = "release_pr_missing"
        return None
    head = gh_json(["api", "repos/%s/commits/%s" % (repo, cfg["production_branch"]),
                    "--jq", "{sha: .sha, date: .commit.committer.date}"])
    if latest is None or compare(repo, tags[latest], head["sha"]).get("ahead_by", 0) == 0:
        info["status"] = "nothing_to_tag"
        return None
    version = wanted or (latest[0], latest[1], latest[2] + 1)
    info["mode"] = "direct"
    info["version_suggested"] = not wanted
    # A release PR still open for the same version would end up with its version taken.
    info["version_conflict"] = next(
        (p for p in open_prs if branches.release_branch_version(cfg, p["head"]) == version), None)
    return version, None, head["sha"], head["date"]


def release_kind(cfg, release_pr, sources):
    if cfg["head_prefix"]:
        return "scheduled" if any(s.startswith(cfg["head_prefix"]) for s in sources) else "hotfix"
    return "scheduled" if release_pr else "hotfix"


def collect(cfg, target, wanted, notes_dir):
    repo = tg.repo_of(cfg, target)
    info = {"target": target, "repo": repo}
    tags = rt.semver_tags(repo)
    prs = rp.merged_prs(repo)
    picked = pick(cfg, info, repo, tags, rp.release_prs(cfg, prs), wanted)
    if picked is None:
        return info
    version, release_pr, sha, released_at = picked

    tag = branches.tag_name(cfg, version)
    existing = rt.existing_release(repo, tag)
    if existing:
        info.update(status="already_released", version=semver.fmt(version), existing_release=existing)
        return info

    previous = max((v for v in tags if v < version), default=None)
    prev_tag = tags[previous] if previous else None
    cmp = compare(repo, prev_tag, sha) if prev_tag else {}
    in_range = {c["sha"] for c in cmp.get("commits") or []}
    cmp_files = cmp.get("files") or []
    head = release_pr["headRefName"] if release_pr else None
    prs_out, sources = rp.included_prs(cfg, prs, in_range, head)
    production = cfg["production_branch"]
    info.update({
        "status": "ready",
        "version": semver.fmt(version), "tag": tag, "title": "Release v%s" % semver.fmt(version),
        "target_sha": sha, "previous_tag": prev_tag,
        "previous_version": semver.fmt(previous) if previous else None,
        "level": semver.bump_level(previous, version),
        "release_pr": release_pr and {
            "number": release_pr["number"], "url": release_pr["url"], "head": head,
            "merged_at": release_pr["mergedAt"],
            "approvers": rp.approvers(repo, release_pr["number"])},
        "release_date": release_date(cfg, released_at),
        "source_branch": ", ".join(sources) or None,
        "kind": release_kind(cfg, release_pr, sources),
        "prs": prs_out,
        "migrations": sorted(f["filename"] for f in cmp_files
                             if f["status"] == "added" and files.is_migration(f["filename"])),
        "env_files": sorted(f["filename"] for f in cmp_files if ENV_FILE.search(f["filename"])),
        "commits_total": cmp.get("total_commits"),
        "master_ahead_by": compare(repo, sha, production).get("ahead_by"),
        "compare_url": ("https://github.com/%s/compare/%s...%s" % (repo, prev_tag, tag) if prev_tag
                        else "https://github.com/%s/commits/%s" % (repo, tag)),
    })
    info["notes"] = render(cfg, info)
    os.makedirs(notes_dir, exist_ok=True)
    info["notes_file"] = os.path.join(notes_dir, "%s-%s.md" % (target, tag))
    with open(info["notes_file"], "w", encoding="utf-8") as handle:
        handle.write(info["notes"])
    return info


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--targets", required=True, help="e.g. 'shop-both blog-api' or 'all'")
    parser.add_argument("--version", help="X.Y.Z to tag (default: the newest untagged release, "
                        "or the next PATCH for a direct hotfix)")
    parser.add_argument("--notes-dir", default=DEFAULT_NOTES_DIR,
                        help="where the notes files go (default %(default)s)")
    args = parser.parse_args()
    cfg = config.get()
    wanted = semver.parse_version(args.version) if args.version else None
    if args.version and wanted is None:
        sys.exit("--version must be X.Y.Z, got %s" % args.version)
    try:
        keys = tg.expand_targets(cfg, args.targets)
    except ValueError as exc:
        sys.exit(str(exc))

    results = []
    for target in keys:
        try:
            results.append(collect(cfg, target, wanted, args.notes_dir))
        except GhError as exc:
            results.append({"target": target, "repo": tg.repo_of(cfg, target),
                            "status": "error", "error": str(exc)})
    print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
