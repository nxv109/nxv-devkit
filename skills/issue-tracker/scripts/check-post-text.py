#!/usr/bin/env python3
"""Check a text before it is posted to a ticket, PR or release: template leftovers, chat residue, code refs.

Usage: check-post-text.py <file | -> [--no-code] [--ban "word,word phrase,..."]

  --no-code  the reader does not read code: any file path, identifier, call or code block fails
  --ban      comma-separated words or phrases that must not appear (whole word, any case)

Prints one line per finding (FAIL / WARN, rule, line, excerpt), then the last line
`POST TEXT: PASS (<n> warn)` or `POST TEXT: FAIL <n> (<m> warn)`.
Exit 0 no FAIL, 1 at least one FAIL, 2 the text could not be read. A 2 is never a clean result.
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "lib"))

from devkit import post_text  # noqa: E402


def read_text(source):
    if source == "-":
        return sys.stdin.read()
    with open(source, encoding="utf-8") as handle:
        return handle.read()


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("source", help="file to check, or - for stdin")
    parser.add_argument("--no-code", action="store_true", help="fail on any reference to code")
    parser.add_argument("--ban", default="", help="comma-separated words or phrases that must not appear")
    args = parser.parse_args()
    try:
        text = read_text(args.source)
    except (OSError, UnicodeDecodeError) as exc:
        print("cannot read %s: %s" % (args.source, exc), file=sys.stderr)
        return 2
    findings = post_text.check(text, no_code=args.no_code, banned=args.ban.split(","))
    for f in findings:
        print('%s %s line %d: "%s" - %s' % (f["level"], f["rule"], f["line"], f["excerpt"], f["message"]))
    fails = sum(1 for f in findings if f["level"] == "FAIL")
    warns = len(findings) - fails
    print("POST TEXT: FAIL %d (%d warn)" % (fails, warns) if fails else "POST TEXT: PASS (%d warn)" % warns)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
