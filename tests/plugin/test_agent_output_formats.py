"""The compact output contracts the agents promise are what their own templates show.

Callers grep these reports (`path:line`, finding IDs, the totals line), so a template that drifts
from the stated format teaches the agent the wrong shape.
"""
import os
import re
import unittest
from collections import Counter

PLUGIN_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

SEVERITIES = ("Critical", "Required", "Optional", "Nit")
FINDING = re.compile(
    r"^(?P<id>[CRON])\d+ "
    r'(?:[\w./-]+:\d+(?:-\d+)?|spec "[^"]+")'
    r": (?P<sev>Critical|Required|Optional|Nit) (?:Confirmed|Plausible): .+\. .+\.$"
)
TOTALS = re.compile(r"^totals: (\d+) Critical · (\d+) Required · (\d+) Optional · (\d+) Nit$")
LOCATE_ROW = re.compile(r"^- [\w./-]+:\d+(?:,\d+)* — `[^`]+`(?: — .+)?$")
LOCATE_HEADER = re.compile(r"^(Defs|Callers|Refs|Imports|Tests|Sites):$")
AXIS_SEARCHED = re.compile(
    r"^Searched: (?:Correctness|Readability|Architecture|Security|Performance) — .+"
    r"(?:; (?:Correctness|Readability|Architecture|Security|Performance) — .+)*$"
)
SEARCHED = re.compile(r"^Searched: `[^`]+` in .+\.(?: \d+ \w+(?:, \d+ \w+)*\.)?$")


def fenced_block_after(path, heading):
    with open(path, encoding="utf-8") as handle:
        text = handle.read()
    start = text.index(heading)
    open_fence = text.index("```", start)
    body_start = text.index("\n", open_fence) + 1
    return text[body_start:text.index("\n```", body_start)].splitlines()


class ReviewerOutputTest(unittest.TestCase):
    def setUp(self):
        self.lines = fenced_block_after(os.path.join(PLUGIN_ROOT, "agents", "code-reviewer.md"),
                                        "## Review Output Template")

    def finding_lines(self):
        return [line for line in self.lines if re.match(r"^[CRON]\d+ ", line)]

    def test_every_finding_line_matches_the_contract(self):
        findings = self.finding_lines()
        self.assertTrue(findings, "template shows no finding line")
        for line in findings:
            with self.subTest(line=line):
                match = FINDING.match(line)
                self.assertIsNotNone(match, "finding does not match `<ID> path:line: <Severity> <verdict>: <problem>. <fix>.`")
                self.assertEqual(match.group("id"), match.group("sev")[0], "ID letter must match the severity")

    def test_totals_line_counts_the_findings(self):
        totals = [TOTALS.match(line) for line in self.lines if line.startswith("totals:")]
        self.assertEqual(len(totals), 1, "template needs exactly one totals line")
        self.assertIsNotNone(totals[0], "totals line does not match `totals: N Critical · N Required · N Optional · N Nit`")
        counted = Counter(FINDING.match(line).group("sev") for line in self.finding_lines())
        self.assertEqual([int(n) for n in totals[0].groups()], [counted[s] for s in SEVERITIES])

    def test_empty_result_is_spelled_out(self):
        self.assertTrue(any("`No issues.`" in line for line in self.lines))

    def test_axes_without_findings_name_what_was_searched(self):
        searched = [line for line in self.lines if line.startswith("Searched:")]
        self.assertEqual(len(searched), 1, "template needs one `Searched:` line for the axes with no finding")
        self.assertRegex(searched[0], AXIS_SEARCHED)


class LocateOutputTest(unittest.TestCase):
    def setUp(self):
        self.lines = fenced_block_after(os.path.join(PLUGIN_ROOT, "agents", "code-context-reader.md"),
                                        "## Mode: `locate`")

    def test_every_line_is_a_row_a_header_or_the_searched_line(self):
        for line in self.lines:
            with self.subTest(line=line):
                self.assertTrue(LOCATE_ROW.match(line) or LOCATE_HEADER.match(line) or SEARCHED.match(line))

    def test_searched_line_is_last(self):
        self.assertRegex(self.lines[-1], SEARCHED)


if __name__ == "__main__":
    unittest.main()
