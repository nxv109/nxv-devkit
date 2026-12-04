#!/usr/bin/env python3
"""Render the checklist results of one review as the PR body section (English).

Usage:
  render-checklist.py --context <out_dir>/context.json --results results.json

results.json is the reviewer's verdict, one entry per item of the side's checklist (the
"## N. Name" headings of the file named by context.json "checklist"):
  [{"item": "Schema Check", "result": "OK", "note": "-"},
   {"item": "API Compatibility", "result": "NG", "note": "Removes POST /auth/google_auth ..."}]

Checks that every item of the side is there exactly once, that result is OK or NG, and that an
NG has a note (an OK note is always "-"). Writes <out_dir>/checklist.md and prints it.
Exit 1 with the reasons when the results do not pass.
"""
import argparse
import datetime
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True  # keep __pycache__ out of the plugin
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "..", "lib")]

import review_repo as rr  # noqa: E402
from release import config  # noqa: E402

START, END = "<!-- review-release-pr:start -->", "<!-- review-release-pr:end -->"


def validate(items, results):
    errors, rows, seen = [], {}, set()
    for entry in results:
        name, result = entry.get("item"), str(entry.get("result", "")).upper()
        note = " ".join(str(entry.get("note") or "").split())
        if name not in items:
            errors.append("unknown item %r (expected one of: %s)" % (name, ", ".join(items)))
            continue
        if name in seen:
            errors.append("item %r given twice" % name)
            continue
        seen.add(name)
        if result not in ("OK", "NG"):
            errors.append("%s: result must be OK or NG, got %r" % (name, entry.get("result")))
        elif result == "NG" and note in ("", "-"):
            errors.append("%s: NG needs a note saying why" % name)
        else:
            rows[name] = (result, note if result == "NG" else "-")
    errors += ["missing item %r" % name for name in items if name not in seen]
    return errors, [(name,) + rows[name] for name in items if name in rows]


def render(ctx, rows):
    ng = sum(1 for _, result, _ in rows if result == "NG")
    checked = datetime.datetime.now().astimezone().strftime("%Y-%m-%d %H:%M %z")
    lines = [
        START,
        "## Pre-release checklist (%s)" % ctx["side"].upper(),
        "",
        "Checked `%s` @ `%s` on %s" % (ctx["compared"], ctx["head_sha"][:7], checked),
        "",
        "| Check Item | Result | Note |",
        "|---|---|---|",
    ]
    lines += ["| %s | %s | %s |" % (name, result, note.replace("|", "\\|"))
              for name, result, note in rows]
    lines += ["", "OK %d · NG %d" % (len(rows) - ng, ng), END]
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("--context", required=True, help="context.json written by collect-review-context.py")
    parser.add_argument("--results", required=True, help="JSON list of {item, result, note}")
    args = parser.parse_args()
    with open(args.context) as fh:
        ctx = json.load(fh)
    with open(args.results) as fh:
        results = json.load(fh)
    checklist = ctx.get("checklist") or config.get()["checklists"][ctx["side"]]
    items = rr.checklist_items(checklist)
    if not items:
        sys.exit("No '## N. Name' item headings in %s" % checklist)
    errors, rows = validate(items, results)
    if errors:
        sys.exit("Results not accepted:\n- " + "\n- ".join(errors))
    section = render(ctx, rows)
    out = os.path.join(os.path.dirname(os.path.abspath(args.context)), "checklist.md")
    with open(out, "w") as fh:
        fh.write(section)
    sys.stdout.write(section)


if __name__ == "__main__":
    main()
