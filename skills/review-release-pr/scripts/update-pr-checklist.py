#!/usr/bin/env python3
"""Put a rendered checklist section into the body of an existing PR.

Usage:
  update-pr-checklist.py --repo acme/shop-api --pr 964 --checklist <out_dir>/checklist.md

Replaces the text between the review-release-pr markers when the body has them (a re-check),
otherwise appends the section at the end. Everything else in the body is kept.
Prints one JSON object; exit 1 with "error" when gh fails.
"""
import argparse
import json
import os
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True  # keep __pycache__ out of the plugin
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "..", "lib")]

from release import config  # noqa: E402
from release.gh import GhError, gh_ok  # noqa: E402

_SECTION = re.compile(r"<!-- review-release-pr:start -->.*?<!-- review-release-pr:end -->\n?", re.S)


def merge_body(body, section):
    if _SECTION.search(body):
        return _SECTION.sub(lambda _: section, body, count=1), "replaced"
    return body.rstrip() + ("\n\n" if body.strip() else "") + section, "appended"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    repos = sorted(t["repo"] for t in config.get()["targets"].values())
    parser.add_argument("--repo", required=True, choices=repos)
    parser.add_argument("--pr", required=True, type=int)
    parser.add_argument("--checklist", required=True, help="checklist.md from render-checklist.py")
    args = parser.parse_args()
    with open(args.checklist) as fh:
        section = fh.read()
    try:
        body = json.loads(gh_ok(["pr", "view", str(args.pr), "-R", args.repo, "--json", "body"]))["body"]
        new_body, action = merge_body(body or "", section)
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as fh:
            fh.write(new_body)
        try:
            gh_ok(["pr", "edit", str(args.pr), "-R", args.repo, "--body-file", fh.name])
        finally:
            os.unlink(fh.name)
    except GhError as err:
        print(json.dumps({"repo": args.repo, "pr": args.pr, "error": str(err)}, ensure_ascii=False))
        sys.exit(1)
    print(json.dumps({"repo": args.repo, "pr": args.pr, "checklist": action}, ensure_ascii=False))


if __name__ == "__main__":
    main()
