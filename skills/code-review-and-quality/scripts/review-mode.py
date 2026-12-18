#!/usr/bin/env python3
"""Tell a first review of a PR from a re-review of the fixes made since your last review.

Usage: review-mode.py <PR URL | owner/repo#n> [--full]

Reads your login, your reviews on the PR and its commits with `gh`. Prints:
  MODE: first | re-review | up-to-date
  SINCE: <commit your last review saw>   (re-review, up-to-date)
  HEAD: <PR head commit>
  REASON: <one line>
--full forces MODE: first. Exit 0 on a result, 2 when it could not run.
"""
import argparse
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "lib"))

from devkit import review_mode as rm  # noqa: E402


def bail(message):
    print("review-mode: " + message, file=sys.stderr)
    sys.exit(2)


def gh(args):
    try:
        result = subprocess.run(["gh"] + args, capture_output=True, text=True, encoding="utf-8")
    except OSError:
        bail("gh is not installed")
    if result.returncode != 0:
        bail("gh %s failed: %s" % (" ".join(args[:2]), result.stderr.strip()))
    return result.stdout


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("pr", help="PR URL or owner/repo#n")
    parser.add_argument("--full", action="store_true", help="force a first review")
    args = parser.parse_args()
    pr = rm.parse_pr(args.pr)
    if not pr:
        bail("not a PR URL or owner/repo#n: " + args.pr)
    repo, number = pr
    login = gh(["api", "user", "--jq", ".login"]).strip()
    reviews = [json.loads(line) for line in gh(
        ["api", "--paginate", "repos/%s/pulls/%d/reviews" % (repo, number), "--jq",
         ".[] | {login: .user.login, state, commit_id, submitted_at}"]).splitlines() if line]
    commits = gh(["api", "--paginate", "repos/%s/pulls/%d/commits" % (repo, number),
                  "--jq", ".[].sha"]).split()
    if not commits:
        bail("the PR has no commits")
    result = rm.decide(login, reviews, commits, force_full=args.full)
    print("MODE: " + result["mode"])
    if result.get("since"):
        print("SINCE: " + result["since"])
    print("HEAD: " + result["head"])
    print("REASON: " + result["reason"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
