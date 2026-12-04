#!/usr/bin/env python3
"""Report the moves in the current change that lower the quality bar.

Usage: floor-guard.py [--base <ref>]

Reads the diff from the merge base of <ref> and HEAD to the working tree (staged, unstaged and
untracked files), from the top of the work tree wherever it is started. Default base: the
remote's default branch (origin/HEAD), else origin/main, origin/master, main, master.

Exit 0 clean, 1 at least one finding, 2 the guard could not run. A 2 is never a clean result.
"""
import argparse
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "lib"))

from devkit import floor_guard as fg  # noqa: E402

FALLBACK_BASES = ("origin/main", "origin/master", "main", "master")


def git(args, cwd=None):
    result = subprocess.run(["git"] + args, cwd=cwd, capture_output=True, text=True)
    return result.stdout if result.returncode == 0 else None


def bail(message):
    print("floor-guard: " + message, file=sys.stderr)
    sys.exit(2)


def default_base(top):
    head = git(["symbolic-ref", "--quiet", "--short", "refs/remotes/origin/HEAD"], top)
    candidates = ([head.strip()] if head else []) + list(FALLBACK_BASES)
    return next((ref for ref in candidates
                 if git(["rev-parse", "--verify", "--quiet", ref + "^{commit}"], top)), None)


def untracked_lines(top):
    listing = git(["ls-files", "--others", "--exclude-standard", "-z"], top)
    if listing is None:
        bail("could not list untracked files")
    lines = []
    for path in filter(None, listing.split("\0")):
        try:
            with open(os.path.join(top, path), encoding="utf-8") as handle:
                lines += [("+", path, n, text) for n, text in enumerate(handle.read().splitlines(), 1)]
        except (UnicodeDecodeError, OSError):
            continue
    return lines


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("--base", help="branch or ref the change is compared with")
    args = parser.parse_args()
    top = (git(["rev-parse", "--show-toplevel"]) or "").strip()
    if not top:
        bail("not inside a git work tree")
    base = args.base or default_base(top)
    if not base:
        bail("no base branch found; pass --base")
    merge_base = (git(["merge-base", base, "HEAD"], top) or "").strip()
    if not merge_base:
        bail("no merge base between %s and HEAD" % base)
    diff = git(["diff", "--unified=0", "--no-color", "--no-ext-diff", "-M", merge_base, "--"], top)
    if diff is None:
        bail("could not diff against " + merge_base)
    lines, deleted = fg.parse(diff)
    findings = fg.scan(lines + untracked_lines(top), deleted)
    if not findings:
        print("floor-guard: clean (base %s @ %s)" % (base, merge_base[:10]))
        return 0
    print("floor-guard: %d move(s) that lower the bar (base %s @ %s):"
          % (len(findings), base, merge_base[:10]), file=sys.stderr)
    for finding in findings:
        print("  [%s] %s" % (finding["rule"], finding["where"]), file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
