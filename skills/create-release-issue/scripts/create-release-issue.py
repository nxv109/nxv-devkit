#!/usr/bin/env python3
"""Create the release issue and its artifacts from a rendered manifest. Writes to GitHub.

Usage:
  create-release-issue.py --manifest <out>/manifest.json             # new issue + every artifact
  create-release-issue.py --manifest <out>/manifest.json --issue 42  # add the artifacts 42 lacks
  create-release-issue.py --manifest <out>/manifest.json --dry-run   # print what it would do

A new issue gets the title and body only (no assignee, label, type or milestone); an open issue
with the same title stops the run (use --issue N, or --new). The artifacts are created one by one
in manifest order; then the body's artifact list becomes links. With --issue, an artifact whose
name is already on the issue is left as it is (it may be ticked already), and the body gets its
links only while it is still the rendered body (nobody edited it). Prints a JSON result; on a failure halfway it says what
was created and the command that finishes the job, and exits 1.
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True  # keep __pycache__ out of the plugin
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "..", "lib")]

import issue_artifacts_api as api  # noqa: E402
from release.gh import GhError  # noqa: E402


def load(path):
    with open(path, encoding="utf-8") as handle:
        manifest = json.load(handle)
    base = os.path.dirname(os.path.abspath(path))
    with open(os.path.join(base, manifest["body"]), encoding="utf-8") as handle:
        body = handle.read()
    arts = []
    for entry in manifest["artifacts"]:
        with open(os.path.join(base, entry["file"]), encoding="utf-8") as handle:
            arts.append((entry["name"], handle.read()))
    return manifest, body, arts


def linked_body(body, links):
    """The body's '- <name>' lines as '- [<name>](<url>)' (a name with no URL stays plain)."""
    lines = body.splitlines()
    for i, line in enumerate(lines):
        name = line[2:].strip() if line.startswith("- ") else None
        if links.get(name):
            lines[i] = "- [%s](%s)" % (name, links[name])
    return "\n".join(lines) + ("\n" if body.endswith("\n") else "")


def _start(manifest, body, number, allow_new):
    """(issue number, its current body, result fields): the existing issue, or a new one."""
    repo = manifest["repo"]
    if number is not None:
        found = api.get_issue(repo, number)
        fields = {"issue": number, "url": found["html_url"], "new_issue": False}
        if found.get("title") != manifest["title"]:
            fields["warning"] = "issue %d is titled %r, not %r" % (number, found.get("title"), manifest["title"])
        return number, found.get("body") or "", fields
    same = [] if allow_new else api.open_issues_titled(repo, manifest["title"])
    if same:
        raise _Stop({"error": "an open issue already has this title: #%d" % same[0], "issue": same[0],
                     "rerun": "create-release-issue.py --manifest <manifest> --issue %d   (or --new)" % same[0]})
    made = api.create_issue(repo, manifest["title"], body)
    return made["number"], body, {"issue": made["number"], "url": made["html_url"], "new_issue": True}


class _Stop(Exception):
    pass


def run(manifest, body, arts, number=None, dry_run=False, allow_new=False):
    repo = manifest["repo"]
    existing = {a["name"]: a for a in api.list_artifacts(repo, number)} if number is not None else {}
    todo = [(n, b) for n, b in arts if n not in existing]
    if dry_run:
        return {"dry_run": True, "repo": repo, "issue": number or "new: %s" % manifest["title"],
                "would_create": [n for n, _ in todo], "already_there": sorted(existing)}
    try:
        number, current, fields = _start(manifest, body, number, allow_new)
    except _Stop as stop:
        return dict(stop.args[0], repo=repo)
    result = dict(fields, repo=repo, created=[], already_there=sorted(existing))
    rerun = "create-release-issue.py --manifest <manifest> --issue %d" % number
    links = {n: a.get("html_url") for n, a in existing.items()}
    for name, text in todo:
        try:
            made = api.create_artifact(repo, number, name, text)
        except GhError as exc:
            result.update(error=str(exc), failed_on=name, rerun=rerun)
            return result
        links[name] = made.get("html_url")
        result["created"].append({"name": name, "number": made.get("number"), "url": made.get("html_url")})
    if current == body:
        try:
            api.update_issue_body(repo, number, linked_body(body, links))
        except GhError as exc:
            result.update(error="artifacts created, but the body links failed: %s" % exc, rerun=rerun)
    else:
        result["body"] = "left as it is: it was edited after it was created"
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--issue", type=int, help="existing issue: only add the artifacts it lacks")
    parser.add_argument("--new", action="store_true", help="create even if an open issue has the same title")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    manifest, body, arts = load(args.manifest)
    try:
        result = run(manifest, body, arts, args.issue, args.dry_run, args.new)
    except GhError as exc:
        result = {"error": str(exc)}
    if "rerun" in result:
        result["rerun"] = result["rerun"].replace("<manifest>", os.path.abspath(args.manifest))
    print(json.dumps(result, ensure_ascii=False, indent=1))
    sys.exit(1 if "error" in result else 0)


if __name__ == "__main__":
    main()
