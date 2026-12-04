"""Find the moves in a diff that lower the quality bar instead of meeting it.

Five moves, the cheap roads to a green check: a silenced checker, a test made easier (a skip or
a focus), a deleted test file, assertions removed from a test file that stayed, and unfinished
work. Removing a suppression or adding an assertion tightens the bar and is never reported.

A finding names the rule and the location, never the line's text: a suppressed line is often the
one holding a secret-like value, and findings end up in terminals and PR bodies.
Python 3.9 compatible, stdlib only.
"""
import re

TEST_FILE = re.compile(
    r"(?:^|/)(?:__tests__|__mocks__|tests?|specs?|e2e|cypress|playwright)/"
    r"|\.(?:test|spec)\.[^/]+$"
    r"|(?:^|/)test_[^/]+\.py$"
    r"|_(?:test|spec)\.(?:py|go|rb|exs?)$"
    r"|Tests?\.(?:php|java|kt|cs)$"
)
SUPPRESSION = re.compile(
    r"@ts-ignore|@ts-nocheck|@ts-expect-error|eslint-disable|biome-ignore|istanbul ignore|c8 ignore"
    r"|#\s*noqa|#\s*type:\s*ignore|#\s*pragma:\s*no cover|#\s*nosec|//\s*nolint|nosemgrep"
    r"|gitleaks:allow|Stryker disable|rubocop:disable|:nocov:|phpcs:(?:ignore|disable)"
    r"|@phpstan-ignore|@psalm-suppress|@codeCoverageIgnore|@SuppressWarnings"
)
SKIP_OR_FOCUS = re.compile(
    r"\.(?:skip|todo|only)\s*\(|\b(?:xit|xdescribe|xcontext|xtest|xspecify)\b"
    r"|\b(?:fit|fdescribe|fcontext)\s*\(|^\s*(?:skip|pending)\b\s*\(?\s*['\"]"
    r"|@pytest\.mark\.(?:skip|xfail)|\bpytest\.skip\(|\bunittest\.skip|\.skipTest\(|\bt\.Skip\("
    r"|markTest(?:Skipped|Incomplete)|@(?:Disabled|Ignore)\b"
)
UNFINISHED = re.compile(
    r"\bTODO\b|\bFIXME\b|\bcatch\s*(?:\([^)]*\))?\s*\{\s*\}|\bexcept\b[^:]*:\s*pass\b|\brescue\s+nil\b"
    r"|\bNotImplemented(?:Error|Exception)?\b|(?i:throw new \w*\(\s*['\"][^'\"]*not implemented)"
)
ASSERTION = re.compile(r"\b(?:expect|assert\w*|refute\w*|must_\w+|wont_\w+|is_expected)\b|\.should\b")


def is_test(path):
    return bool(TEST_FILE.search(path))


def parse(text):
    """Unified diff -> (lines, deleted files).

    lines are (sign, path, line, text): the new line number for '+', the old one for '-'.
    '---' and '+++' are file headers only before a file's first hunk; inside a hunk they are
    content (an added '++i', a removed '-- comment').
    """
    lines, deleted = [], []
    path, in_header, old, new = None, False, 0, 0
    for raw in text.splitlines():
        if raw.startswith("diff "):
            path, in_header = raw.rsplit(" b/", 1)[-1], True
        elif raw.startswith("@@"):
            in_header = False
            match = re.match(r"@@ -(\d+)(?:,\d+)? \+(\d+)", raw)
            if match:
                old, new = int(match.group(1)), int(match.group(2))
        elif in_header:
            if raw.startswith("deleted file mode") and path not in deleted:
                deleted.append(path)
            elif raw.startswith("+++ ") and raw[4:].strip() != "/dev/null":
                path = re.sub(r"^b/", "", raw[4:]).rstrip("\t")
        elif path is None:
            continue
        elif raw.startswith("+"):
            lines.append(("+", path, new, raw[1:]))
            new += 1
        elif raw.startswith("-"):
            lines.append(("-", path, old, raw[1:]))
            old += 1
        elif raw.startswith(" "):
            old, new = old + 1, new + 1
    return lines, deleted


def scan(lines, deleted=()):
    """[{'rule', 'where'}] for the moves that lower the bar, in diff order."""
    findings = []
    flag = lambda rule, where: findings.append({"rule": rule, "where": where})  # noqa: E731
    assertions = {}
    for sign, path, line, text in lines:
        test = is_test(path)
        if sign == "+":
            if SUPPRESSION.search(text):
                flag("silenced-checker", "%s:%d" % (path, line))
            if test and SKIP_OR_FOCUS.search(text):
                flag("test-made-easier", "%s:%d" % (path, line))
            if UNFINISHED.search(text):
                flag("unfinished-work", "%s:%d" % (path, line))
        if test and path not in deleted and ASSERTION.search(text):
            count = assertions.setdefault(path, {"+": 0, "-": 0, "first": None})
            count[sign] += 1
            if sign == "-" and count["first"] is None:
                count["first"] = line
    for path in deleted:
        if is_test(path):
            flag("test-deleted", "%s (file deleted)" % path)
    for path, count in assertions.items():
        if count["-"] > count["+"]:
            flag("assertion-removed", "%s:%d (removed %d, added %d)"
                 % (path, count["first"], count["-"], count["+"]))
    return findings
