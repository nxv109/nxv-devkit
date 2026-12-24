#!/usr/bin/env python3
"""Create the release issue and its artifacts from a rendered manifest. Writes to GitHub.

Usage:
  create-release-issue.py --manifest <out>/manifest.json             # new issue + every artifact
  create-release-issue.py --manifest <out>/manifest.json --issue 42  # add the artifacts 42 lacks
  create-release-issue.py --manifest <out>/manifest.json --issue 42 --refresh  # round 2
  create-release-issue.py --manifest <out>/manifest.json --dry-run   # print what it would do

A new issue gets the title and body only (no assignee, label, type or milestone); an open issue
with the same title stops the run (use --issue N, or --new). The artifacts are created one by one
in manifest order; then the body's artifact list becomes links. With --issue, an artifact whose
name is already on the issue is left as it is (it may be ticked already), and the body gets its
links only while it is still the rendered body (nobody edited it). Prints a JSON result; on a failure halfway it says what
was created and the command that finishes the job, and exits 1.

Round 2 (--refresh, with --issue): the issue was made in round 1, before any release PR was open.
An artifact already there whose text changed is rewritten, its ticked boxes ticked again by their
text; when a ticked box has no line left in the new text, the artifact is left as it is and
reported. In the body, the "pending" release PR rows become the rendered ones and the missing
artifacts are listed after the last one there; every other line stays as people wrote it.
"""
import argparse
import json
import os
import re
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


_LISTED = re.compile(r"^- (?:\[(.+)\]\(\S*\)|(.+))$")
_BOX = re.compile(r"^(\s*[-*] )\[([ xX])\] (.*)$")
PENDING = "| pending | pending |"


def carry_ticks(old, new):
    """new with the boxes ticked in old ticked again, matched by their text, and the "  - NG:" notes
    of nxv:review-release-pr put back under their box; ValueError naming the first ticked box that
    has no line in new."""
    lines, notes, box = new.splitlines(), {}, None
    for line in old.splitlines():
        m = _BOX.match(line)
        if m:
            box = m.group(3).strip()
        elif box and line.startswith("  - NG: "):
            notes[box] = line
        if not m or m.group(2) == " ":
            continue
        text = m.group(3).strip()
        for i, candidate in enumerate(lines):
            c = _BOX.match(candidate)
            if c and c.group(2) == " " and c.group(3).strip() == text:
                lines[i] = "%s[x] %s" % (c.group(1), c.group(3))
                break
        else:
            raise ValueError(text)
    for i in range(len(lines) - 1, -1, -1):
        c = _BOX.match(lines[i])
        if c and c.group(3).strip() in notes:
            lines.insert(i + 1, notes[c.group(3).strip()])
    return "\n".join(lines) + ("\n" if new.endswith("\n") else "")


def refresh_body(current, names, release_rows):
    """The round-1 body with its pending release PR rows replaced and the missing artifacts listed
    after the last one listed; None when it has neither (it was rewritten by hand)."""
    lines = current.splitlines()
    listed = [i for i, line in enumerate(lines) if _listed(line) in names]
    pending = [i for i, line in enumerate(lines) if line.rstrip().endswith(PENDING)]
    if not listed and not pending:
        return None
    if listed:
        have = {_listed(lines[i]) for i in listed}
        lines[listed[-1] + 1:listed[-1] + 1] = ["- " + n for n in names if n not in have]
    if pending and release_rows:
        lines[pending[0]:pending[-1] + 1] = release_rows
    return "\n".join(lines) + ("\n" if current.endswith("\n") else "")


def _listed(line):
    m = _LISTED.match(line.strip())
    return (m.group(1) or m.group(2)).strip() if m else None


def _refresh_plan(repo, number, existing, arts):
    """([(name, artifact number, new text)], [{name, reason}]): what --refresh rewrites, and what it
    leaves because a ticked box would be lost."""
    todo, left = [], []
    for name, text in arts:
        if name not in existing:
            continue
        old = api.get_artifact(repo, number, existing[name]["number"]).get("body") or ""
        if old.strip() == text.strip():
            continue
        try:
            todo.append((name, existing[name]["number"], carry_ticks(old, text)))
        except ValueError as exc:
            left.append({"name": name, "reason": "a ticked box is not in the new text: %s" % exc})
    return todo, left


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


def run(manifest, body, arts, number=None, dry_run=False, allow_new=False, refresh=False):
    repo = manifest["repo"]
    existing = {a["name"]: a for a in api.list_artifacts(repo, number)} if number is not None else {}
    todo = [(n, b) for n, b in arts if n not in existing]
    rewrite, left = _refresh_plan(repo, number, existing, arts) if refresh and number is not None else ([], [])
    if dry_run:
        found = {"dry_run": True, "repo": repo, "issue": number or "new: %s" % manifest["title"],
                 "would_create": [n for n, _ in todo], "already_there": sorted(existing)}
        if refresh:
            found.update(would_refresh=[n for n, _, _ in rewrite], not_refreshed=left)
        return found
    try:
        number, current, fields = _start(manifest, body, number, allow_new)
    except _Stop as stop:
        return dict(stop.args[0], repo=repo)
    result = dict(fields, repo=repo, created=[], already_there=sorted(existing))
    rerun = "create-release-issue.py --manifest <manifest> --issue %d%s" % (number, " --refresh" if refresh else "")
    links = {n: a.get("html_url") for n, a in existing.items()}
    if refresh:
        result.update(refreshed=[], not_refreshed=left)
        for name, artifact, text in rewrite:
            try:
                api.update_artifact(repo, number, artifact, text)
            except GhError as exc:
                result.update(error=str(exc), failed_on=name, rerun=rerun)
                return result
            result["refreshed"].append(name)
    for name, text in todo:
        try:
            made = api.create_artifact(repo, number, name, text)
        except GhError as exc:
            result.update(error=str(exc), failed_on=name, rerun=rerun)
            return result
        links[name] = made.get("html_url")
        result["created"].append({"name": name, "number": made.get("number"), "url": made.get("html_url")})
    new_body = body if current == body else refresh_body(current, [n for n, _ in arts], manifest.get("release_rows")) if refresh else None
    if new_body is not None and linked_body(new_body, links) != current:
        try:
            api.update_issue_body(repo, number, linked_body(new_body, links))
        except GhError as exc:
            result.update(error="artifacts created, but the body links failed: %s" % exc, rerun=rerun)
    elif new_body is None:
        result["body"] = "left as it is: it was edited after it was created"
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--issue", type=int, help="existing issue: only add the artifacts it lacks")
    parser.add_argument("--new", action="store_true", help="create even if an open issue has the same title")
    parser.add_argument("--refresh", action="store_true",
                        help="round 2, with --issue: rewrite artifacts whose text changed, fill the pending body rows")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    if args.refresh and args.issue is None:
        parser.error("--refresh needs --issue N: the issue made in round 1")
    manifest, body, arts = load(args.manifest)
    try:
        result = run(manifest, body, arts, args.issue, args.dry_run, args.new, args.refresh)
    except GhError as exc:
        result = {"error": str(exc)}
    if "rerun" in result:
        result["rerun"] = result["rerun"].replace("<manifest>", os.path.abspath(args.manifest))
    print(json.dumps(result, ensure_ascii=False, indent=1))
    sys.exit(1 if "error" in result else 0)


if __name__ == "__main__":
    main()
