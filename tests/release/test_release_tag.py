import importlib.util
import os
import unittest

from helpers import multi_repo_settings, script_dir, use_scripts

use_scripts("create-release-tag")
import release_notes  # noqa: E402
import release_prs as rp  # noqa: E402
import release_tags as rt  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "collect_tag", os.path.join(script_dir("create-release-tag"), "collect-release-tag-context.py"))
collect = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(collect)


def pr(number, head, base, oid=None, merged="2026-11-20T01:00:00Z", title="t", labels=()):
    return {"number": number, "title": title, "headRefName": head, "baseRefName": base,
            "url": "https://github.com/acme/shop-web/pull/%d" % number, "mergedAt": merged,
            "mergeCommit": {"oid": oid}, "author": {"login": "dev"},
            "labels": [{"name": n} for n in labels]}


class IncludedPrsTest(unittest.TestCase):
    def setUp(self):
        self.cfg = multi_repo_settings()

    def test_containers_are_left_out_and_feeders_count(self):
        prs = [pr(1, "release_v1.2.3", "master", oid="m1"),
               pr(2, "feature.weekly-20261119", "release_v1.2.3", merged="2026-11-19T00:00:00Z"),
               pr(3, "fix/login", "feature.weekly-20261119", merged="2026-11-18T00:00:00Z"),
               pr(4, "fix/late", "feature.weekly-20261119", merged="2026-11-21T00:00:00Z"),
               pr(5, "master", "staging1", oid="in"),
               pr(6, "revert-3-fix/login", "feature.weekly-20261119", merged="2026-11-18T01:00:00Z")]
        result, sources = rp.included_prs(self.cfg, prs, {"in"}, "release_v1.2.3")
        self.assertEqual([p["number"] for p in result["reverted"]], [3])
        self.assertEqual(result["included"], [])
        self.assertEqual(sources, ["feature.weekly-20261119"])

    def test_long_lived_include_production_and_staging_lists(self):
        self.assertEqual(rp.long_lived(self.cfg),
                         ("master", "develop", "staging", "staging1", "staging2"))
        self.assertTrue(rp.is_container(self.cfg, "staging2"))
        self.assertFalse(rp.is_container(self.cfg, "fix/x"))

    def test_release_prs_by_version(self):
        prs = [pr(1, "release_v1.2.3", "master"), pr(2, "release_v1.2.4", "develop")]
        self.assertEqual(list(rp.release_prs(self.cfg, prs)), [(1, 2, 3)])


class KindAndDateTest(unittest.TestCase):
    def test_kind_follows_head_prefix(self):
        cfg = multi_repo_settings()
        self.assertEqual(collect.release_kind(cfg, None, ["feature.weekly-1"]), "scheduled")
        self.assertEqual(collect.release_kind(cfg, {"x": 1}, ["hotfix/y"]), "hotfix")
        plain = dict(cfg, head_prefix="")
        self.assertEqual(collect.release_kind(plain, {"x": 1}, []), "scheduled")
        self.assertEqual(collect.release_kind(plain, None, []), "hotfix")

    def test_release_date_uses_the_timezone(self):
        cfg = multi_repo_settings()
        self.assertEqual(collect.release_date(cfg, "2026-11-19T16:30:00Z"), "2026-11-20")
        self.assertEqual(collect.release_date(dict(cfg, timezone="+00:00"), "2026-11-19T16:30:00Z"),
                         "2026-11-19")


class NotesTest(unittest.TestCase):
    def test_render_groups_and_labels(self):
        cfg = dict(multi_repo_settings(), release_label="Weekly release")
        info = {"release_pr": {"number": 9, "head": "release_v1.2.3", "approvers": []},
                "kind": "scheduled", "release_date": "2026-11-20", "source_branch": "feature.weekly-1",
                "level": "PATCH", "previous_version": "1.2.2", "version": "1.2.3",
                "prs": {"included": [rp.short(pr(3, "fix/a", "x", title="[Security] Bump next")),
                                     rp.short(pr(4, "fix/b", "x", title="Fix login"))]},
                "migrations": [], "env_files": ["config/settings.yml"],
                "compare_url": "https://github.com/acme/shop-web/compare/1.2.2...1.2.3"}
        notes = release_notes.render(cfg, info)
        self.assertIn("Weekly release — 2026-11-20 (`feature.weekly-1`)", notes)
        self.assertIn("### 🔒 Security\n* [Security] Bump next", notes)
        self.assertIn("### 🐛 Bug fixes\n* Fix login", notes)
        self.assertIn("#9 (`release_v1.2.3 → master`), approved by no approval recorded", notes)
        self.assertIn("<!-- check what changed -->", notes)
        self.assertNotIn("$", notes)

    def test_tag_variants(self):
        self.assertEqual(rt.tag_variants("1.2.2"), ["1.2.2", "v1.2.2"])
        self.assertEqual(rt.tag_variants("v1.2.2"), ["v1.2.2", "1.2.2"])


if __name__ == "__main__":
    unittest.main()
