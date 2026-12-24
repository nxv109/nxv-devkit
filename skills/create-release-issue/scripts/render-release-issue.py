#!/usr/bin/env python3
"""Render the release issue: title, body and one Markdown file per artifact. Writes nothing to GitHub.

Usage:
  render-release-issue.py --context <out>/context.json --plan <out>/deploy-plan.json --date 2026-12-10
  render-release-issue.py --context <out>/context.json --date 2026-12-10   # round 1: no release PR yet

The deploy plan is written by the skill from the deploy notes of the release PRs
(references/deploy-plan.md). In round 1 (context "planned") there is none: the issue gets the
Target list only, and the release PR table says "pending". Writes <out>/issue-body.md, <out>/artifacts/NN.md and
<out>/manifest.json (input of create-release-issue.py), and prints the manifest.
Exit 1 with the reasons when the date, the plan or the rendered text does not pass its checks.
"""
import argparse
import datetime
import json
import os
import re
import sys
from string import Template

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True  # keep __pycache__ out of the plugin
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "..", "lib")]

import render_checklists  # noqa: E402
import render_links as rl  # noqa: E402
import render_operations  # noqa: E402
import render_target_list  # noqa: E402
from release import config  # noqa: E402

ARTIFACT_NAME = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9 ._-]*[A-Za-z0-9])?")


def check_date(text):
    """The release date as YYYY-MM-DD; 20261210 and 2026/12/10 are accepted too.
    ValueError unless it is a real date."""
    m = re.fullmatch(r"(\d{4})[-/]?(\d{2})[-/]?(\d{2})", (text or "").strip())
    if not m:
        raise ValueError("release date must be YYYY-MM-DD, got %r" % text)
    date = "-".join(m.groups())
    try:
        datetime.date.fromisoformat(date)
    except ValueError:
        raise ValueError("release date %r is not a real date" % text)
    return date


def artifacts(context, plan, cfg):
    target = [("1. Target list", render_target_list.render(context, cfg["issue"]["approval_label"]))]
    if context.get("planned"):
        return target
    return target + render_checklists.render(context, cfg) + render_operations.render(context, plan, cfg)


def release_rows(context):
    """The rows of the body's release PR table; "pending" in round 1, before the release PR is open."""
    return ["| %s | %s | %s | %s |" % (repo, (r["side"] or "?").upper(), r["pr"] or "pending", r["version"] or "pending")
            for repo, r in sorted(context["release"].items(), key=lambda kv: kv[1]["side"] != "be")]


def body(context, cfg, date, names):
    scope, rows = context["scope"], context["rows"]
    inside = sum(r["in_release"] for r in rows)
    waiting = sum(bool(r.get("no_pr")) for r in rows) if context.get("planned") else 0
    infra = sum(bool(r.get("infra_only")) for r in rows)
    counts = ("%d planned for this release, %d with no PR yet" % (inside, waiting) if context.get("planned")
              else "%d in this release" % inside)
    counts += ", %d infra only" % infra if infra else ""
    scope_line = "%s · %s, %d not." % (scope["ref"] if scope else "Issues given", counts, len(rows) - inside - waiting - infra)
    with open(cfg["templates"]["release_issue"], encoding="utf-8") as handle:
        template = Template(handle.read())
    return template.substitute(date=date, scope=scope_line, release_prs="\n".join(release_rows(context)),
                               tick=render_checklists.TICK, artifacts="\n".join("- " + n for n in names))


def problems(title, text_body, arts):
    found = []
    for name, text in arts:
        if not ARTIFACT_NAME.fullmatch(name):
            found.append("artifact name %r: only letters, digits, spaces, . - _" % name)
        bare = rl.bare_refs(text)
        if bare:
            found.append("%s: bare refs %s would link to the issue's own repo" % (name, bare))
    if rl.bare_refs(text_body):
        found.append("issue body: bare refs %s" % rl.bare_refs(text_body))
    if "$" in title:
        found.append("title %r still has a placeholder" % title)
    return found


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--context", required=True)
    parser.add_argument("--plan", help="deploy-plan.json; not in round 1 (no release PR yet)")
    parser.add_argument("--date", required=True, help="release date, YYYY-MM-DD")
    parser.add_argument("--out", help="output directory (default: the context's)")
    args = parser.parse_args()
    cfg = config.get()
    with open(args.context, encoding="utf-8") as handle:
        context = json.load(handle)
    plan = None
    if args.plan:
        with open(args.plan, encoding="utf-8") as handle:
            plan = json.load(handle)
    try:
        date = check_date(args.date)
        if context.get("planned"):
            errors = [] if any(r["in_release"] for r in context["rows"]) else ["no PR written in the scope is planned"]
        elif plan is None:
            errors = ["--plan is required once the release PRs are open"]
        else:
            errors = render_operations.validate(context, plan)
        if not errors:
            arts = artifacts(context, plan, cfg)
            title = Template(cfg["issue"]["title"]).safe_substitute(date=date)
            text_body = body(context, cfg, date, [n for n, _ in arts])
            errors = problems(title, text_body, arts)
    except KeyError as exc:
        errors = ["context or plan lacks the key %s: run the collector again, or fix the plan" % exc]
    except (ValueError, OSError) as exc:
        errors = [str(exc)]
    if errors:
        print(json.dumps({"errors": errors}, ensure_ascii=False, indent=1))
        sys.exit(1)
    out = args.out or os.path.dirname(os.path.abspath(args.context))
    os.makedirs(os.path.join(out, "artifacts"), exist_ok=True)
    with open(os.path.join(out, "issue-body.md"), "w", encoding="utf-8") as handle:
        handle.write(text_body)
    entries = []
    for i, (name, text) in enumerate(arts):
        path = os.path.join("artifacts", "%02d.md" % i)
        with open(os.path.join(out, path), "w", encoding="utf-8") as handle:
            handle.write(text.strip() + "\n")
        boxes = len(re.findall(r"^- \[ \]", text, re.M))
        entries.append({"name": name, "file": path, "checkboxes": boxes, "chars": len(text)})
    manifest = {"repo": context["target_repo"], "title": title, "date": date, "body": "issue-body.md",
                "release_rows": release_rows(context), "artifacts": entries}
    with open(os.path.join(out, "manifest.json"), "w", encoding="utf-8") as handle:
        json.dump(manifest, handle, ensure_ascii=False, indent=1)
    print(json.dumps(dict(manifest, out=out), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
