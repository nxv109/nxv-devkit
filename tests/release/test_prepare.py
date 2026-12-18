import argparse
import importlib.util
import os
import unittest

from helpers import multi_repo_settings, script_dir, use_scripts

use_scripts("prepare-release-pr")
import bump_signals  # noqa: E402
import release_pr_body  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "create_release", os.path.join(script_dir("prepare-release-pr"), "create-release-branch-and-pr.py"))
create = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(create)

GEMFILE_PATCH = "-    rails (7.2.1)\n+    rails (8.1.0)\n-    puma (5.6.0)\n+    puma (6.0.0)\n"


def gem_file():
    return [{"filename": "Gemfile.lock", "status": "modified", "patch": GEMFILE_PATCH}]


class ClassifyTest(unittest.TestCase):
    def test_major_dependencies_decide_major_vs_minor(self):
        level, signals, deps = bump_signals.classify([], [], gem_file(), ["rails"])
        self.assertEqual(level, "major")
        self.assertEqual([d["name"] for d in deps], ["puma", "rails"])
        self.assertTrue(any("rails" in s for s in signals["major"]))
        self.assertTrue(any("puma" in s for s in signals["minor"]))

    def test_without_major_dependencies_a_framework_upgrade_is_minor(self):
        level, signals, _ = bump_signals.classify([], [], gem_file())
        self.assertEqual(level, "minor")
        self.assertEqual(signals["major"], [])

    def test_test_files_never_count_as_new_pages(self):
        files = [{"filename": "__tests__/pages/new.tsx", "status": "added"},
                 {"filename": "db/migrate/20261201_create_orders.rb", "status": "added"}]
        level, signals, _ = bump_signals.classify(["fix: x"], [], files)
        self.assertEqual(level, "minor")
        self.assertEqual(signals["minor"], ["new table: db/migrate/20261201_create_orders.rb"])
        self.assertEqual(len(signals["rollback_risk"]), 1)

    def test_breaking_marker_is_major(self):
        self.assertEqual(bump_signals.classify(["feat!: drop v1 API"], [], [])[0], "major")


class PrBodyTest(unittest.TestCase):
    def setUp(self):
        self.cfg = multi_repo_settings()
        self.prs = {"included": [{"number": 7, "title": "Weekly", "head": "feature.weekly-1",
                                  "included": [{"number": 3, "title": "Fix login"}]}],
                    "reverted": [{"number": 5, "title": "Bad"}], "open": []}

    def test_release_flow_values(self):
        vals = release_pr_body.values(self.cfg, "acme/shop-api", "feature.weekly-1", "release_v1.2.3",
                                      "release", self.prs, ["`db/migrate/1_x.rb` (added)"],
                                      version="1.2.3", master_sha="abc1234", checklist="TABLE\n")
        self.assertEqual(vals["facts"], "- Repo: `acme/shop-api`\n- Version: v1.2.3\n"
                         "- Branch: `feature.weekly-1` → `release_v1.2.3` (cut from `master` @ `abc1234`)")
        self.assertEqual(vals["included"], "- #7 Weekly\n  - #3 Fix login")
        self.assertEqual(vals["not_included"], "- Reverted on `feature.weekly-1`: #5 Bad")
        self.assertEqual(vals["checklist"], "TABLE")
        self.assertEqual(vals["migrations"], "`db/migrate/1_x.rb` (added)")

    def test_empty_lists_and_dry_run(self):
        empty = {"included": [], "reverted": [], "open": []}
        vals = release_pr_body.values(self.cfg, "acme/shop-web", "hotfix", "staging", "direct", empty, [])
        self.assertEqual(vals["included"], "- None (commits pushed directly to `hotfix`)")
        self.assertEqual(vals["not_included"], "- None")
        self.assertEqual(vals["migrations"], "None")
        self.assertEqual(vals["checklist"], release_pr_body.NO_CHECKLIST)
        self.assertNotIn("Version", vals["facts"])

    def test_default_template_uses_every_value(self):
        empty = {"included": [], "reverted": [], "open": []}
        vals = release_pr_body.values(self.cfg, "acme/shop-web", "h", "staging", "direct", empty, [])
        body = release_pr_body.render(self.cfg["templates"]["pr_body"], vals)
        self.assertNotIn("$", body)
        self.assertIn(release_pr_body.NO_CHECKLIST, body)


class CheckArgsTest(unittest.TestCase):
    def setUp(self):
        self.cfg = multi_repo_settings()

    def args(self, head, base=None, version=None, checklist=None, dry_run=True):
        return argparse.Namespace(head=head, base=base, version=version, checklist=checklist,
                                  dry_run=dry_run)

    def test_release_flow_needs_a_valid_version(self):
        with self.assertRaises(create.Refused):
            create.check_args(self.cfg, self.args("20261119"))
        with self.assertRaises(create.Refused):
            create.check_args(self.cfg, self.args("20261119", version="1.2"))
        head, base, version, _ = create.check_args(self.cfg, self.args("20261119", version="v1.2.3"))
        self.assertEqual((head, base, version), ("feature.weekly-20261119", None, (1, 2, 3)))

    def test_refusals(self):
        cases = [self.args("release"), self.args("release_v1.2.3", base="staging"),
                 self.args("release_v1.2.3", version="1.2.3"), self.args("x", base="staging", version="1.0.0"),
                 self.args("x", version="1.0.0", dry_run=False)]
        for case in cases:
            with self.assertRaises(create.Refused):
                create.check_args(self.cfg, case)

    def test_to_master_title(self):
        self.assertEqual(create.pr_title(self.cfg, "release_v1.2.3", "to_master"), "Release v1.2.3")

    def test_direct_title_names_the_target_branch(self):
        for base in ("staging", "develop", "staging2"):
            self.assertEqual(
                create.pr_title(self.cfg, "feature.weekly-20261119", "direct", base=base),
                "Release feature.weekly-20261119 to %s" % base)

    def test_release_title_names_version_and_head(self):
        self.assertEqual(
            create.pr_title(self.cfg, "feature.weekly-20261119", "release", version="1.2.3"),
            "Release v1.2.3 from feature.weekly-20261119")


if __name__ == "__main__":
    unittest.main()
