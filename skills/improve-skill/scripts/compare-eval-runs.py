#!/usr/bin/env python3
"""Compare `claude plugin eval --json` results: keep or revert one edit, or the lift over plain Claude.

Usage:
  compare-eval-runs.py --before <json>... --after <json>... [--lines-before N --lines-after N]
  compare-eval-runs.py --lift <json>...

  --before / --after  results of the same cases with the plugin, before and after one edit
  --lines-*           line count of the file loaded every time (SKILL.md or the command file)
  --lift              results of a `--ablation with-without` run: without the plugin against with it

Counts passes per grader over all runs. A grader that moves by one run is noise.
WORSE: a grader lost 2 or more passes, or 2 or more were lost in total. BETTER: 2 or more gained
in total. Anything else is a TIE, kept only when the file got shorter.

Prints one row per grader, then `RESULT: BETTER | TIE | WORSE` and a last line
`VERDICT: KEEP | REVERT (<why>)`, or `LIFT: POSITIVE | NONE | NEGATIVE` with --lift.
Exit 0 a result was printed, 2 the runs cannot be compared. A 2 is never a result.
"""
import argparse
import json
import sys

MOVE = 2  # passes a grader, or the total, must move by before it counts


class Unusable(Exception):
    pass


def load(paths, arm, skip_with_only=False):
    """{(case, grader): [passes, runs]} for one arm, summed over the files."""
    counts = {}
    for path in paths:
        try:
            with open(path, encoding="utf-8") as handle:
                data = json.load(handle)
        except (OSError, ValueError) as error:
            raise Unusable("%s: cannot read (%s)" % (path, error))
        if data.get("partial"):
            raise Unusable("%s: partial result, the run was cut short" % path)
        for case in data.get("cases") or []:
            runs = (case.get("arms") or {}).get(arm)
            if not runs:
                raise Unusable("%s: case %s has no '%s' arm" % (path, case.get("name"), arm))
            for run in runs:
                if run.get("error"):
                    raise Unusable("%s: case %s has a failed run (%s)" % (path, case.get("name"), run["error"]))
                if run.get("skippedPaidGraders"):
                    raise Unusable("%s: case %s skipped its paid graders" % (path, case.get("name")))
                for grader in run.get("graders") or []:
                    if skip_with_only and grader.get("withOnly"):
                        continue
                    count = counts.setdefault((case["name"], grader["name"]), [0, 0])
                    count[0] += 1 if grader.get("passed") else 0
                    count[1] += 1
    if not counts:
        raise Unusable("no grader results in: %s" % ", ".join(paths))
    return counts


def compare(before, after):
    """Rows of (label, before passes, after passes, runs) and BETTER / TIE / WORSE."""
    if set(before) != set(after):
        odd = sorted("/".join(key) for key in set(before) ^ set(after))
        raise Unusable("graders differ between the two sides: %s" % ", ".join(odd))
    rows = []
    for key in sorted(before):
        if before[key][1] != after[key][1]:
            raise Unusable("run counts differ for %s: %d and %d" % ("/".join(key), before[key][1], after[key][1]))
        rows.append(("/".join(key), before[key][0], after[key][0], before[key][1]))
    moves = [new - old for _, old, new, _ in rows]
    if min(moves) <= -MOVE or sum(moves) <= -MOVE:
        return rows, "WORSE"
    return rows, "BETTER" if sum(moves) >= MOVE else "TIE"


def show(rows, left, right):
    width = max(len(row[0]) for row in rows + [("TOTAL",)])
    print("%-*s  %7s  %7s  %s" % (width, "grader", left, right, "move"))
    for label, old, new, runs in rows:
        print("%-*s  %7s  %7s  %+d" % (width, label, "%d/%d" % (old, runs), "%d/%d" % (new, runs), new - old))
    runs = sum(row[3] for row in rows)
    old, new = sum(row[1] for row in rows), sum(row[2] for row in rows)
    print("%-*s  %7s  %7s  %+d" % (width, "TOTAL", "%d/%d" % (old, runs), "%d/%d" % (new, runs), new - old))
    if min(row[3] for row in rows) < 3:
        print("note: fewer than 3 runs per grader; a move of %d is hard to reach" % MOVE)


def verdict(result, lines_before, lines_after):
    if result == "BETTER":
        return "KEEP (passes gained, no grader down by %d)" % MOVE
    if result == "WORSE":
        return "REVERT (passes lost)"
    if lines_before is None or lines_after is None:
        return "REVERT (tie, no line counts given)"
    if lines_after < lines_before:
        return "KEEP (tie, %d lines shorter)" % (lines_before - lines_after)
    return "REVERT (tie, not shorter)"


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--before", nargs="+")
    parser.add_argument("--after", nargs="+")
    parser.add_argument("--lift", nargs="+")
    parser.add_argument("--lines-before", type=int)
    parser.add_argument("--lines-after", type=int)
    args = parser.parse_args()
    if bool(args.lift) == bool(args.before and args.after):
        parser.error("give --before and --after, or --lift")

    try:
        if args.lift:
            rows, result = compare(load(args.lift, "without", True), load(args.lift, "with", True))
        else:
            rows, result = compare(load(args.before, "with"), load(args.after, "with"))
    except Unusable as error:
        print("compare-eval-runs: " + str(error), file=sys.stderr)
        return 2

    if args.lift:
        show(rows, "without", "with")
        print("LIFT: " + {"BETTER": "POSITIVE", "TIE": "NONE", "WORSE": "NEGATIVE"}[result])
        return 0
    show(rows, "before", "after")
    if args.lines_before is not None and args.lines_after is not None:
        print("lines: %d -> %d" % (args.lines_before, args.lines_after))
    print("RESULT: " + result)
    print("VERDICT: " + verdict(result, args.lines_before, args.lines_after))
    return 0


if __name__ == "__main__":
    sys.exit(main())
