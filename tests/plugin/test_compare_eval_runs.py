"""compare-eval-runs.py: the keep / revert verdict of improve-skill, from saved eval results."""
import json
import os
import subprocess
import sys
import tempfile
import unittest

PLUGIN_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CLI = os.path.join(PLUGIN_ROOT, "skills", "improve-skill", "scripts", "compare-eval-runs.py")


def run(passes, error=None, with_only=()):
    """One run: {grader name: passed}."""
    return {"error": error, "graders": [
        {"name": name, "passed": passed, "withOnly": name in with_only} for name, passed in passes.items()]}


def result(arms, case="demo", partial=False):
    return {"partial": partial, "cases": [{"name": case, "arms": arms}]}


def runs_of(with_only=(), **graders):
    """graders: name -> passes out of 3 runs."""
    return [run({name: index < passes for name, passes in graders.items()}, with_only=with_only)
            for index in range(3)]


class CompareEvalRunsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.count = 0

    def save(self, data):
        self.count += 1
        path = os.path.join(self.tmp.name, "%d.json" % self.count)
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(data, handle)
        return path

    def cli(self, *args):
        return subprocess.run([sys.executable, CLI] + list(args), capture_output=True, text=True)

    def verdict(self, before, after, *extra):
        out = self.cli("--before", self.save(result({"with": before})),
                       "--after", self.save(result({"with": after})), *extra)
        self.assertEqual(out.returncode, 0, out.stderr)
        return out.stdout.strip().splitlines()[-1]

    def test_two_passes_gained_is_kept(self):
        self.assertTrue(self.verdict(runs_of(a=1, b=3), runs_of(a=3, b=3)).startswith("VERDICT: KEEP (passes gained"))

    def test_a_grader_down_by_two_is_reverted_even_when_the_total_rises(self):
        self.assertEqual(self.verdict(runs_of(a=0, b=3), runs_of(a=3, b=1)), "VERDICT: REVERT (passes lost)")

    def test_two_graders_down_by_one_each_is_reverted(self):
        self.assertEqual(self.verdict(runs_of(a=3, b=3), runs_of(a=2, b=2)), "VERDICT: REVERT (passes lost)")

    def test_a_move_of_one_run_is_a_tie(self):
        self.assertEqual(self.verdict(runs_of(a=2), runs_of(a=3), "--lines-before", "90", "--lines-after", "90"),
                         "VERDICT: REVERT (tie, not shorter)")

    def test_a_tie_is_kept_only_when_shorter(self):
        self.assertEqual(self.verdict(runs_of(a=3), runs_of(a=2), "--lines-before", "90", "--lines-after", "84"),
                         "VERDICT: KEEP (tie, 6 lines shorter)")
        self.assertEqual(self.verdict(runs_of(a=3), runs_of(a=3)), "VERDICT: REVERT (tie, no line counts given)")

    def test_result_line_precedes_the_verdict(self):
        out = self.cli("--before", self.save(result({"with": runs_of(a=3)})),
                       "--after", self.save(result({"with": runs_of(a=3)})))
        self.assertIn("RESULT: TIE", out.stdout.splitlines())

    def test_several_files_per_side_are_summed_by_case(self):
        before = [self.save(result({"with": runs_of(a=1)}, case="one")), self.save(result({"with": runs_of(a=3)}, case="two"))]
        after = [self.save(result({"with": runs_of(a=2)}, case="one")), self.save(result({"with": runs_of(a=3)}, case="two"))]
        out = self.cli("--before", *before, "--after", *after)
        self.assertIn("one/a", out.stdout)
        self.assertIn("two/a", out.stdout)
        self.assertIn("RESULT: TIE", out.stdout)

    def test_unusable_results_exit_2_without_a_verdict(self):
        good = result({"with": runs_of(a=3)})
        failed = result({"with": [run({"a": True}, error="timeout")] * 3})
        other_graders = result({"with": runs_of(b=3)})
        fewer_runs = result({"with": runs_of(a=3)[:1]})
        for bad in (failed, other_graders, fewer_runs, result({}), result({"with": runs_of(a=3)}, partial=True)):
            out = self.cli("--before", self.save(good), "--after", self.save(bad))
            self.assertEqual(out.returncode, 2, out.stdout)
            self.assertNotIn("VERDICT", out.stdout)
            self.assertTrue(out.stderr.startswith("compare-eval-runs: "))

    def test_lift_compares_the_two_arms_and_skips_with_only_graders(self):
        def lift(without, with_plugin):
            arms = {"without": runs_of(a=without, fired=0, with_only=("fired",)),
                    "with": runs_of(a=with_plugin, fired=3, with_only=("fired",))}
            out = self.cli("--lift", self.save(result(arms)))
            self.assertEqual(out.returncode, 0, out.stderr)
            self.assertNotIn("fired", out.stdout)
            return out.stdout.strip().splitlines()[-1]

        self.assertEqual(lift(0, 3), "LIFT: POSITIVE")
        self.assertEqual(lift(3, 2), "LIFT: NONE")
        self.assertEqual(lift(3, 0), "LIFT: NEGATIVE")

    def test_lift_needs_both_arms(self):
        out = self.cli("--lift", self.save(result({"with": runs_of(a=3)})))
        self.assertEqual(out.returncode, 2)


if __name__ == "__main__":
    unittest.main()
