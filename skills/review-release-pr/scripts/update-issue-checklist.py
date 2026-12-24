#!/usr/bin/env python3
"""Write a rendered checklist into the "PR checklist" artifact of a release issue.

Usage:
  update-issue-checklist.py --issue https://github.com/acme/ops/issues/42 \\
    --repo acme/shop-api --pr 964 --checklist <out_dir>/checklist.md

Finds the artifact of nxv:create-release-issue whose "Release PR:" line names the PR. In its
"### Pre-release checklist" part an OK item is ticked; an NG item is unticked, with its note on a
"  - NG: ..." line below (a re-check replaces that line). The rest of the artifact is kept.
Prints one JSON object: "ticked" and "ng" (item names), "not_in_artifact" (items with no box
there, not written). Exit 1 with "error" when nothing was written.
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True  # keep __pycache__ out of the plugin
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "create-release-issue", "scripts"),
                os.path.join(HERE, "..", "..", "..", "lib")]

import issue_artifacts_api as api  # noqa: E402
from release.gh import GhError  # noqa: E402

_ISSUE = re.compile(r"https://github\.com/([\w.-]+/[\w.-]+)/issues/(\d+)")
_ROW = re.compile(r"^\| (.+?) \| (OK|NG) \| (.*) \|$")
_BOX = re.compile(r"^([-*] )\[[ xX]\] (\*\*(.+?)\*\*.*)$")
NOTE = "  - NG: "


def table_rows(section):
    """{item: (result, note)} from the table of checklist.md."""
    rows = (_ROW.match(line) for line in section.splitlines())
    return {m.group(1): (m.group(2), m.group(3).replace("\\|", "|")) for m in rows if m}


def apply_results(body, rows):
    """(new body, names of the items written)."""
    out, written, inside, current = [], [], False, None
    for line in body.splitlines():
        if line.startswith("#"):
            inside, current = line.startswith("### Pre-release checklist"), None
        box = _BOX.match(line) if inside else None
        if box:
            current = box.group(3) if box.group(3) in rows else None
        if current and line.startswith(NOTE):
            continue
        if box and current:
            result, note = rows[current]
            out.append("%s[%s] %s" % (box.group(1), "x" if result == "OK" else " ", box.group(2)))
            if result == "NG":
                out.append(NOTE + note)
            written.append(current)
        else:
            out.append(line)
    return "\n".join(out) + ("\n" if body.endswith("\n") else ""), written


def find_artifact(issue_repo, number, repo, pr):
    """(artifact, its body) of the release PR, or None."""
    names_pr = re.compile(r"^Release PR: .*\b%s(?:#|/pull/)%d\b" % (re.escape(repo), pr), re.M)
    for entry in api.list_artifacts(issue_repo, number):
        if "PR checklist" in entry["name"]:
            body = api.get_artifact(issue_repo, number, entry["number"]).get("body") or ""
            if names_pr.search(body):
                return entry, body
    return None


def run(issue_repo, number, repo, pr, section):
    rows = table_rows(section)
    found = find_artifact(issue_repo, number, repo, pr)
    if not found:
        return {"error": "no PR checklist artifact for %s#%d on %s#%d" % (repo, pr, issue_repo, number)}
    entry, body = found
    new_body, written = apply_results(body, rows)
    if not written:
        return {"error": "no item of the checklist has a box in artifact %r" % entry["name"]}
    if new_body != body:
        api.update_artifact(issue_repo, number, entry["number"], new_body)
    return {"artifact": entry["name"], "url": entry.get("html_url"),
            "ticked": [n for n in written if rows[n][0] == "OK"],
            "ng": [n for n in written if rows[n][0] == "NG"],
            "not_in_artifact": [n for n in rows if n not in written]}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("--issue", required=True, help="URL of the release issue")
    parser.add_argument("--repo", required=True, help="repo of the release PR, owner/repo")
    parser.add_argument("--pr", required=True, type=int)
    parser.add_argument("--checklist", required=True, help="checklist.md from render-checklist.py")
    args = parser.parse_args()
    issue = _ISSUE.match(args.issue)
    if not issue:
        parser.error("--issue must be https://github.com/<owner>/<repo>/issues/<n>")
    with open(args.checklist) as fh:
        section = fh.read()
    try:
        result = run(issue.group(1), int(issue.group(2)), args.repo, args.pr, section)
    except GhError as err:
        result = {"error": str(err)}
    print(json.dumps(dict(result, repo=args.repo, pr=args.pr), ensure_ascii=False))
    sys.exit(1 if "error" in result else 0)


if __name__ == "__main__":
    main()
