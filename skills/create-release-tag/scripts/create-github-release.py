#!/usr/bin/env python3
"""Create the GitHub release (and its tag) of one repo, every field of the form filled.

Usage:
  create-github-release.py --repo acme/shop-web --tag 1.2.2 \
      --target-sha <40-hex sha> --title "Release v1.2.2" \
      --notes-file /tmp/nxv-release-notes/shop-as-1.2.2.md [--draft] [--dry-run]

Fields, as on the "New release" form:
  Tag            --tag, a new tag (release.tag_prefix + X.Y.Z) created at --target-sha when the
                 release is published
  Target         --target-sha, the merge commit of <release branch> -> production
  Release title  --title
  Release notes  --notes-file
  Binaries       none (web apps)
  Release label  Latest (never Pre-release). A draft gets no label: GitHub sets Latest on
                 publish automatically, since this is the highest version
  Publish/Draft  publish by default, --draft for "Save draft"
Refuses (exit 1, JSON with "error") when the tag (with or without a leading v) or a release
for it already exists.
Prints one JSON object.
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True  # keep __pycache__ out of the plugin
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "..", "lib")]

import release_tags as rt  # noqa: E402
from release import branches, config  # noqa: E402
from release.gh import GhError, gh_ok, ref_sha  # noqa: E402


def refuse(result, message):
    result["error"] = message
    print(json.dumps(result, ensure_ascii=False, indent=2))
    sys.exit(1)


def main():
    cfg = config.get()
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--repo", required=True, choices=sorted(t["repo"] for t in cfg["targets"].values()))
    parser.add_argument("--tag", required=True, help="%sX.Y.Z" % cfg["tag_prefix"])
    parser.add_argument("--target-sha", required=True, help="full commit sha on master")
    parser.add_argument("--title", required=True)
    parser.add_argument("--notes-file", required=True)
    parser.add_argument("--draft", action="store_true", help="save as a draft, do not publish")
    parser.add_argument("--dry-run", action="store_true", help="print the command, create nothing")
    args = parser.parse_args()

    result = {"repo": args.repo, "tag": args.tag, "target_sha": args.target_sha,
              "title": args.title, "draft": args.draft, "dry_run": args.dry_run}
    if not branches.is_new_tag(cfg, args.tag):
        refuse(result, "tag must be %sX.Y.Z, got %s" % (cfg["tag_prefix"], args.tag))
    if not re.fullmatch(r"[0-9a-f]{40}", args.target_sha):
        refuse(result, "target must be a full 40-character commit sha")
    if not os.path.isfile(args.notes_file):
        refuse(result, "notes file not found: %s" % args.notes_file)
    try:
        for name in rt.tag_variants(args.tag):
            if ref_sha(args.repo, "tags/" + name):
                refuse(result, "tag %s already exists" % name)
        existing = rt.existing_release(args.repo, args.tag)
        if existing:
            result["existing_release"] = existing
            refuse(result, "a release for %s already exists (%s)"
                   % (args.tag, "draft" if existing["draft"] else "published"))

        cmd = ["release", "create", args.tag, "-R", args.repo, "--target", args.target_sha,
               "--title", args.title, "--notes-file", args.notes_file]
        cmd += ["--draft"] if args.draft else ["--latest"]
        result["command"] = "gh " + " ".join(cmd)
        if not args.dry_run:
            result["url"] = gh_ok(cmd).strip()
    except GhError as exc:
        refuse(result, str(exc))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
