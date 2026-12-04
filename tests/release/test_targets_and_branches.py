import datetime
import unittest

from helpers import config, multi_repo_settings
from release import branches, targets


class ExpandTargetsTest(unittest.TestCase):
    def setUp(self):
        self.s = multi_repo_settings()

    def test_groups_and_order(self):
        self.assertEqual(targets.expand_targets(self.s, "shop-both, blog-api"),
                         ["shop-as", "shop-fc", "blog-api"])
        self.assertEqual(targets.expand_targets(self.s, "both-api"), ["shop-api", "blog-api"])
        self.assertEqual(targets.expand_targets(self.s, "shop-all shop-as"),
                         ["shop-as", "shop-fc", "shop-api"])

    def test_all_and_bare_product_follow_the_side(self):
        self.assertEqual(len(targets.expand_targets(self.s, "all")), 5)
        self.assertEqual(targets.expand_targets(self.s, ["all"], side="be"), ["shop-api", "blog-api"])
        self.assertEqual(targets.expand_targets(self.s, ["shop"], side="fe"), ["shop-as", "shop-fc"])
        self.assertEqual(targets.expand_targets(self.s, ["both"], side="fe"),
                         ["shop-as", "shop-fc", "blog-as"])

    def test_unknown_tokens_are_refused(self):
        for raw in ("blog-fc", "nope", "both-xx"):
            with self.assertRaises(ValueError):
                targets.expand_targets(self.s, raw)
        with self.assertRaises(ValueError):
            targets.expand_targets(self.s, ["blog"], side="xx")

    def test_empty_input_gives_nothing(self):
        self.assertEqual(targets.expand_targets(self.s, " , "), [])

    def test_paired_targets(self):
        self.assertEqual(targets.paired_targets(self.s, "shop-api"), ["shop-as", "shop-fc"])
        self.assertEqual(targets.paired_targets(self.s, "shop-fc"), ["shop-api"])
        self.assertEqual(targets.paired_targets(self.s, "blog-as"), ["blog-api"])

    def test_single_repo_without_side(self):
        s = config.build({"release": {"targets": {"web": {"repo": "acme/web"}}}}, "/p")
        self.assertEqual(targets.expand_targets(s, ["all"], side="fe"), ["web"])
        self.assertEqual(targets.paired_targets(s, "web"), [])
        self.assertEqual(targets.key_of(s, "acme/web"), "web")


class BranchesTest(unittest.TestCase):
    def setUp(self):
        self.s = multi_repo_settings()

    def test_release_branch_names(self):
        self.assertEqual(branches.release_branch_version(self.s, "release_v1.2.3"), (1, 2, 3))
        self.assertEqual(branches.release_branch_version(self.s, "releases/v8.16.0"), (8, 16, 0))
        self.assertEqual(branches.release_branch_version(self.s, "release/v2.0.0"), (2, 0, 0))
        self.assertIsNone(branches.release_branch_version(self.s, "release_v1.2"))
        self.assertIsNone(branches.release_branch_version(self.s, "xrelease_v1.2.3"))
        self.assertEqual(branches.release_branch(self.s, (1, 2, 3)), "release_v1.2.3")

    def test_head_shorthand_and_refusals(self):
        self.assertEqual(branches.normalize_head(self.s, " 20261119 "), "feature.weekly-20261119")
        self.assertEqual(branches.normalize_head(self.s, "hotfix/x"), "hotfix/x")
        for head in ("develop", "staging", "staging1", "staging2"):
            with self.assertRaises(ValueError):
                branches.normalize_head(self.s, head)
        plain = config.build({"release": {"targets": {"w": {"repo": "a/w"}}}}, "/p")
        self.assertEqual(branches.normalize_head(plain, "20261119"), "20261119")
        self.assertEqual(branches.normalize_head(plain, "develop"), "develop")
        for production_head in ("main",):
            with self.assertRaises(ValueError):
                branches.normalize_head(plain, production_head)
        with self.assertRaises(ValueError):
            branches.normalize_head(self.s, "master")

    def test_base_refusals(self):
        self.assertIsNone(branches.normalize_base(self.s, ""))
        self.assertIsNone(branches.normalize_base(self.s, "-"))
        self.assertEqual(branches.normalize_base(self.s, "staging", "feature.weekly-1"), "staging")
        for base in ("master", "release_v1.2.3", "releases/v1.0.0", "release/v1.0.0"):
            with self.assertRaises(ValueError):
                branches.normalize_base(self.s, base)
        with self.assertRaises(ValueError):
            branches.normalize_base(self.s, "x", "x")

    def test_staging_alias(self):
        self.assertEqual(branches.resolve_bases(self.s, "shop-api", "staging"), ["staging1", "staging2"])
        self.assertEqual(branches.resolve_bases(self.s, "shop-as", "staging"), ["staging"])
        self.assertEqual(branches.resolve_bases(self.s, "shop-api", "develop"), ["develop"])
        self.assertEqual(branches.resolve_bases(self.s, "shop-api", None), [None])

    def test_tags(self):
        self.assertEqual(branches.tag_name(self.s, (1, 2, 3)), "1.2.3")
        self.assertTrue(branches.is_new_tag(self.s, "1.2.3"))
        self.assertFalse(branches.is_new_tag(self.s, "v1.2.3"))
        prefixed = config.build({"release": {"tag_prefix": "v", "targets": {"w": {"repo": "a/w"}}}}, "/p")
        self.assertTrue(branches.is_new_tag(prefixed, "v1.2.3"))
        self.assertFalse(branches.is_new_tag(prefixed, "1.2.3"))

    def test_timezone(self):
        self.assertEqual(branches.timezone(self.s).utcoffset(None), datetime.timedelta(hours=9))
        minus = dict(self.s, timezone="-05:30")
        self.assertEqual(minus and branches.timezone(minus).utcoffset(None),
                         -datetime.timedelta(hours=5, minutes=30))
        self.assertIsNone(branches.timezone(dict(self.s, timezone="")))
        self.assertIsNone(branches.timezone(dict(self.s, timezone="JST")))

    def test_sibling_prefix(self):
        self.assertEqual(branches.sibling_prefix("feature.weekly-20261119"), "feature.weekly-")
        self.assertEqual(branches.sibling_prefix("main"), "main")


if __name__ == "__main__":
    unittest.main()
