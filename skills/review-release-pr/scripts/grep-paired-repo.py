#!/usr/bin/env python3
"""Search the other side of an API contract, e.g. whether a frontend still calls an endpoint.

Usage:
  grep-paired-repo.py shop-fc "auth/(google_auth|apple_auth)"            # on production
  grep-paired-repo.py shop-api "def schedules" --ref release_v2.1.5 -- app/controllers

Runs `git grep -n -E <pattern> <ref>` in the cached blobless clone of the target (created on
first use). Pathspecs after `--` narrow the search. Exit 0 with matches, 1 with none.
"""
import argparse
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True  # keep __pycache__ out of the plugin
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "..", "lib")]

import review_repo as rr  # noqa: E402
from release import config  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    cfg = config.get()
    production = cfg["production_branch"]
    parser.add_argument("target", choices=sorted(cfg["targets"]))
    parser.add_argument("pattern", help="extended regex (git grep -E)")
    parser.add_argument("--ref", default=production, help="branch to search (default %(default)s)")
    parser.add_argument("paths", nargs="*", help="pathspecs, after --")
    args = parser.parse_intermixed_args()  # --ref may come after the positionals
    heads = [production] if args.ref == production else [production, args.ref]
    path = rr.ensure_clone(cfg["targets"][args.target]["repo"], heads)
    cmd = ["git", "-C", path, "grep", "-n", "-I", "-E", args.pattern, args.ref, "--"] + args.paths
    sys.exit(subprocess.run(cmd).returncode)


if __name__ == "__main__":
    main()
