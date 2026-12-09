#!/usr/bin/env python3
"""Redact secrets and personal data from a handoff document, then write it without overwriting an existing file.

Usage: redaction.py <file | -> [--output PATH] [--force]

  --output target file; default <system temp dir>/handoff-<YYYYMMDD-HHMMSS>.md
  --force  replace a file already at the target

Each hit becomes `[REDACTED:<category>]`; for a key = value pair the key stays. The file is written 0600.
Prints `wrote <path>` and `<n> redactions applied`. Exit 0 written, 1 the target exists and --force
was not given (nothing written), 2 the source could not be read or the target could not be written.
"""
import argparse
import datetime
import os
import re
import sys
import tempfile

MARK = "[REDACTED:%s]"
NOT_A_VALUE = r"(?!\[REDACTED:|\$|<)"
SECRET_KEYS = (r"password|passwd|secret|token|api[_-]?key|apikey|access[_-]?key|private[_-]?key"
               r"|credentials?|session[_-]?id|cookie")
PRIVATE_IP = r"(?:10\.\d{1,3}\.\d{1,3}|172\.(?:1[6-9]|2\d|3[01])\.\d{1,3}|192\.168\.\d{1,3})\.\d{1,3}"

# Most specific first: a token inside a `KEY=value` pair gets its own category, not the generic one.
RULES = [
    ("private-key", re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z0-9 ]*PRIVATE KEY-----"), None),
    ("jwt", re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}"), None),
    ("github-token", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{22,})"), None),
    ("gitlab-token", re.compile(r"\bglpat-[A-Za-z0-9_-]{20,}"), None),
    ("slack-token", re.compile(r"\bxox[abposr]-[A-Za-z0-9-]{10,}"), None),
    ("slack-webhook", re.compile(r"https://hooks\.slack\.com/services/[A-Za-z0-9/]+"), None),
    ("api-key", re.compile(r"\b(?:sk-(?:ant-|proj-)?[A-Za-z0-9_-]{20,}|[sr]k_(?:live|test)_[A-Za-z0-9]{16,}"
                           r"|AIza[0-9A-Za-z_-]{35})"), None),
    ("aws-key-id", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"), None),
    ("url-credentials", re.compile(r"\b([a-z][a-z0-9+.-]*://)[^\s:/@]+:[^\s@/]+(@)", re.I), r"\1{}\2"),
    ("url-param", re.compile(r"([?&](?:token|access_token|sig|signature|X-Amz-Signature|X-Amz-Credential"
                             r"|X-Goog-Signature|api_key|apikey|key|code)=)[^&\s#)\]]+", re.I), r"\1{}"),
    ("bearer", re.compile(r"\b(bearer\s+)" + NOT_A_VALUE + r"[A-Za-z0-9._~+/=-]{8,}", re.I), r"\1{}"),
    ("basic-auth", re.compile(r"\b(authorization:\s*basic\s+)" + NOT_A_VALUE + r"\S+", re.I), r"\1{}"),
    ("secret-value", re.compile(r"\b([A-Za-z0-9_.-]*(?:" + SECRET_KEYS + r")[A-Za-z0-9_.-]*[\"']?\s*[:=]\s*)"
                                r"([\"']?)" + NOT_A_VALUE + r"[^\s\"',;]{4,}\2", re.I), r"\1\2{}\2"),
    ("email", re.compile(r"\b(?!git@)[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}\b"), None),
    ("private-ip", re.compile(r"(?<![\d.])" + PRIVATE_IP + r"(?![\d.]*\d)"), None),
]


def redact(text):
    """Return the redacted text and {category: hits} for the categories that matched."""
    counts = {}
    for category, pattern, template in RULES:
        marker = MARK % category
        replacement = template.format(marker.replace("\\", "\\\\")) if template else marker
        text, hits = pattern.subn(replacement if template else lambda _m: marker, text)
        if hits:
            counts[category] = hits
    return text, counts


def default_target(now=None):
    stamp = (now or datetime.datetime.now()).strftime("%Y%m%d-%H%M%S")
    return os.path.join(tempfile.gettempdir(), "handoff-%s.md" % stamp)


def write_new(path, text, force):
    """Write text to path with mode 0600. Without force, refuse atomically when the path already exists."""
    parent = os.path.dirname(os.path.abspath(path))
    os.makedirs(parent, exist_ok=True)
    flags = os.O_WRONLY | os.O_CREAT | (os.O_TRUNC if force else os.O_EXCL)
    fd = os.open(path, flags, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        handle.write(text)


def summary(counts):
    total = sum(counts.values())
    detail = ", ".join("%s %d" % item for item in counts.items())
    return "%d redactions applied%s" % (total, " (%s)" % detail if detail else "")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("source", help="document to redact, or - for stdin")
    parser.add_argument("--output", help="target file (default: system temp dir)")
    parser.add_argument("--force", action="store_true", help="replace a file already at the target")
    args = parser.parse_args(argv)
    try:
        if args.source == "-":
            text = sys.stdin.read()
        else:
            with open(args.source, encoding="utf-8") as handle:
                text = handle.read()
    except (OSError, UnicodeDecodeError) as exc:
        print("cannot read %s: %s" % (args.source, exc), file=sys.stderr)
        return 2
    target = args.output or default_target()
    redacted, counts = redact(text)
    try:
        write_new(target, redacted, args.force)
    except FileExistsError:
        modified = datetime.datetime.fromtimestamp(os.path.getmtime(target)).strftime("%Y-%m-%d %H:%M")
        print("refused: %s already exists (modified %s); pass --force or choose another --output"
              % (target, modified), file=sys.stderr)
        return 1
    except OSError as exc:
        print("cannot write %s: %s" % (target, exc), file=sys.stderr)
        return 2
    print("wrote %s" % target)
    print(summary(counts))
    return 0


if __name__ == "__main__":
    sys.exit(main())
