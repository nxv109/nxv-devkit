"""Review mode: first review or re-review of the fixes, from the PR's reviews and commits."""
import os
import subprocess
import sys
import unittest

PLUGIN_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(PLUGIN_ROOT, "lib"))
sys.dont_write_bytecode = True

from devkit import review_mode as rm  # noqa: E402

CLI = os.path.join(PLUGIN_ROOT, "skills", "code-review-and-quality", "scripts", "review-mode.py")
COMMITS = ["a1", "b2", "c3", "d4"]


def review(login, commit, state="CHANGES_REQUESTED", at="2026-12-10T09:00:00Z"):
    return {"login": login, "state": state, "commit_id": commit, "submitted_at": at}


class DecideTest(unittest.TestCase):
    def test_no_review_of_yours_is_a_first_review(self):
        result = rm.decide("me", [review("lan", "b2")], COMMITS)
        self.assertEqual(result["mode"], "first")

    def test_commits_after_your_review_are_a_re_review_of_that_range(self):
        result = rm.decide("me", [review("me", "b2")], COMMITS)
        self.assertEqual((result["mode"], result["since"], result["head"], result["new_commits"]),
                         ("re-review", "b2", "d4", 2))

    def test_your_review_at_head_means_nothing_new(self):
        result = rm.decide("me", [review("me", "d4")], COMMITS)
        self.assertEqual(result["mode"], "up-to-date")

    def test_a_reviewed_commit_gone_from_the_pr_falls_back_to_a_first_review(self):
        result = rm.decide("me", [review("me", "zz")], COMMITS)
        self.assertEqual(result["mode"], "first")
        self.assertIn("force-push", result["reason"])

    def test_your_latest_submitted_review_counts_and_a_pending_one_does_not(self):
        reviews = [review("me", "a1", at="2026-12-10T09:00:00Z"),
                   review("me", "c3", state="COMMENTED", at="2026-12-12T09:00:00Z"),
                   review("me", "d4", state="PENDING", at="")]
        result = rm.decide("me", reviews, COMMITS)
        self.assertEqual((result["mode"], result["since"]), ("re-review", "c3"))

    def test_login_matches_without_case(self):
        self.assertEqual(rm.decide("Me", [review("me", "b2")], COMMITS)["mode"], "re-review")

    def test_full_forces_a_first_review(self):
        result = rm.decide("me", [review("me", "b2")], COMMITS, force_full=True)
        self.assertEqual(result["mode"], "first")


class ParsePrTest(unittest.TestCase):
    def test_reads_owner_repo_and_number_from_a_pr_url(self):
        self.assertEqual(rm.parse_pr("https://github.com/acme/shop/pull/42/files"), ("acme/shop", 42))

    def test_reads_the_short_form(self):
        self.assertEqual(rm.parse_pr("acme/shop#42"), ("acme/shop", 42))

    def test_rejects_anything_else(self):
        self.assertIsNone(rm.parse_pr("feature/coupon"))


class CliTest(unittest.TestCase):
    def test_a_ref_that_is_not_a_pr_exits_2(self):
        result = subprocess.run([sys.executable, CLI, "feature/coupon"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)


if __name__ == "__main__":
    unittest.main()
