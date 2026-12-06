#!/usr/bin/env python3
"""List what changed in the upstream repos nxv-devkit adapts from, since each reviewed baseline.

Reads sources.yml next to this file, calls the GitHub API through `gh`, prints markdown
(or JSON with --json). Read-only: it never edits sources.yml.
"""
import argparse
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "lib"))
from devkit.yaml_loader import read_yaml  # noqa: E402

COMPARE_FILE_CAP = 300
COMMIT_DETAIL_CAP = 100
PATCH_LINE_CAP = 400
LICENSE = re.compile(r"^LICEN[CS]E(\.\w+)?$", re.IGNORECASE)


class NotFound(Exception):
    pass


def gh_api(path):
    proc = subprocess.run(["gh", "api", path], capture_output=True, text=True)
    if proc.returncode != 0:
        if "404" in proc.stderr or "Not Found" in proc.stderr:
            raise NotFound(path)
        raise RuntimeError("gh api %s failed: %s" % (path, proc.stderr.strip()))
    return json.loads(proc.stdout)


def load_sources(path):
    return read_yaml(path).get("sources") or []


def match(path, watch):
    hits = [p for p in watch if path == p or (p.endswith("/") and path.startswith(p))]
    return max(hits, key=len) if hits else None


def is_license(path):
    return bool(LICENSE.match(path))


def folder_names(api, repo, folder, ref):
    try:
        entries = api("repos/%s/contents/%s?ref=%s" % (repo, folder.rstrip("/"), ref))
    except NotFound:
        return set()
    return {e["name"] for e in entries if e.get("type") == "dir"}


def cut_patch(patch):
    lines = patch.splitlines()
    if len(lines) <= PATCH_LINE_CAP:
        return patch
    return "\n".join(lines[:PATCH_LINE_CAP] + ["... %d more line(s) cut" % (len(lines) - PATCH_LINE_CAP)])


def relevant(path, watch):
    return is_license(path) or match(path, watch) is not None


def scan_source(source, api):
    repo, base, watch = source["repo"], str(source["baseline"]), source.get("watch") or {}
    result = {"repo": repo, "baseline": base, "head": base, "commits": [], "files": [],
              "license": [], "new_items": [], "other_files": 0, "truncated": False}
    branch = api("repos/" + repo)["default_branch"]
    try:
        cmp = api("repos/%s/compare/%s...%s" % (repo, base, branch))
    except NotFound:
        result["error"] = "baseline %s not found upstream (force-push or rename?)" % base
        return result
    commits = cmp.get("commits") or []
    if commits:
        result["head"] = commits[-1]["sha"][:7]
    for f in cmp.get("files") or []:
        path, prefix = f["filename"], match(f["filename"], watch)
        if is_license(path):
            result["license"].append(path)
        elif prefix is None:
            result["other_files"] += 1
        else:
            entry = {"path": path, "status": f.get("status", ""), "prefix": prefix, "locals": watch[prefix]}
            if watch[prefix] and f.get("patch"):
                entry["patch"] = cut_patch(f["patch"])
            result["files"].append(entry)
    result["truncated"] = (cmp.get("total_commits", 0) > len(commits)
                           or len(cmp.get("files") or []) >= COMPARE_FILE_CAP)
    if result["files"] or result["license"]:
        for c in commits[-COMMIT_DETAIL_CAP:]:
            detail = api("repos/%s/commits/%s" % (repo, c["sha"]))
            touched = [f["filename"] for f in detail.get("files") or [] if relevant(f["filename"], watch)]
            if touched:
                result["commits"].append({"sha": c["sha"][:7], "title": c["commit"]["message"].splitlines()[0],
                                          "files": touched})
    if commits:
        for folder in source.get("new_items") or []:
            added = folder_names(api, repo, folder, branch) - folder_names(api, repo, folder, base)
            result["new_items"] += ["%s%s/" % (folder, name) for name in sorted(added)]
    return result


def has_changes(result):
    return bool(result.get("error") or result["commits"] or result["license"] or result["new_items"])


def describe_locals(locals_):
    return ", ".join(locals_) if locals_ else "(not adapted, ideas only)"


def render_source(r):
    lines = ["## %s: %d relevant commit(s) since %s (head %s)" % (r["repo"], len(r["commits"]), r["baseline"], r["head"])]
    if r.get("error"):
        lines.append("- ⚠️ " + r["error"])
    for path in r["license"]:
        lines.append("- 🔴 License file changed: `%s`, check NOTICE" % path)
    for item in r["new_items"]:
        lines.append("- 🆕 New upstream item: `%s`" % item)
    locals_by_path = {f["path"]: f["locals"] for f in r["files"]}
    for c in r["commits"]:
        lines.append("- %s %s" % (c["sha"], c["title"]))
        for path in c["files"]:
            target = "check NOTICE" if is_license(path) else describe_locals(locals_by_path.get(path, []))
            lines.append("  - %s → %s" % (path, target))
    if r["truncated"]:
        lines.append("- ⚠️ Compare result truncated by the API; review the rest on GitHub")
    if r["other_files"]:
        lines.append("- %d other changed file(s), not watched" % r["other_files"])
    return "\n".join(lines)


def render(results):
    changed = [r for r in results if has_changes(r)]
    quiet = [r["repo"] for r in results if not has_changes(r)]
    if not changed:
        return "No upstream changes since the reviewed baselines."
    parts = [render_source(r) for r in changed]
    if quiet:
        parts.append("No changes: " + ", ".join(quiet))
    return "\n\n".join(parts) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", default=os.path.join(HERE, "sources.yml"))
    parser.add_argument("--only", help="scan one repo (owner/name)")
    parser.add_argument("--json", action="store_true", help="print JSON instead of markdown")
    parser.add_argument("--render", metavar="FILE", help="print markdown from saved --json output, no API calls")
    args = parser.parse_args(argv)
    if args.render:
        with open(args.render, encoding="utf-8") as handle:
            print(render(json.load(handle)["sources"]))
        return 0
    sources = [s for s in load_sources(args.config) if not args.only or s["repo"] == args.only]
    if not sources:
        parser.error("no source matches %s" % args.only)
    results = [scan_source(s, gh_api) for s in sources]
    if args.json:
        print(json.dumps({"has_changes": any(map(has_changes, results)), "sources": results}, indent=2))
    else:
        print(render(results))
    return 0


if __name__ == "__main__":
    sys.exit(main())
