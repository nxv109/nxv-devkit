import contextlib
import importlib.util
import io
import os
import shutil
import subprocess
import tempfile
import unittest

from helpers import MULTI_REPO, PLUGIN_ROOT, config, multi_repo_settings
from devkit import yaml_loader

YAML_TEXT = """language: vi
release:
  production_branch: master
  head_prefix: feature.weekly-
  targets:
    shop-api: {repo: acme/shop-api, side: be, stack: rails, staging: [staging1, staging2]}
"""


class BuildTest(unittest.TestCase):
    def test_missing_keys_use_defaults(self):
        s = config.build({"release": {"targets": {"web": {"repo": "acme/web"}}}}, "/p")
        self.assertEqual(s["production_branch"], "main")
        self.assertEqual(s["release_branch"], "release_v")
        self.assertEqual(s["long_lived"], [])
        self.assertEqual(s["checklists"]["fe"],
                         os.path.join(PLUGIN_ROOT, "skills/review-release-pr/defaults/fe-checklist.md"))
        self.assertIsNone(s["process_notes"])

    def test_project_paths_resolve_from_the_project_root(self):
        s = multi_repo_settings("/project")
        self.assertEqual(s["checklists"]["be"], "/project/.claude/release/be-checklist.md")
        self.assertTrue(s["checklists"]["fe"].startswith(PLUGIN_ROOT))
        self.assertEqual(s["language"], "vi")

    def test_wrong_type_warns_and_keeps_default(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            s = config.build({"release": {"long_lived": "develop", "targets": MULTI_REPO["release"]["targets"]}}, "/p")
        self.assertEqual(s["long_lived"], [])
        self.assertIn("release.long_lived must be a list", err.getvalue())

    def test_unknown_key_is_reported(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            config.build({"release": {"targetz": {}, "targets": MULTI_REPO["release"]["targets"]}}, "/p")
        self.assertIn("unknown key release.targetz", err.getvalue())

    def test_target_without_valid_repo_is_an_error(self):
        with self.assertRaises(config.ConfigError):
            config.build({"release": {"targets": {"web": {"repo": "not a repo"}}}}, "/p")
        with self.assertRaises(config.ConfigError):
            config.build({"release": {"targets": {"web": {"repo": "a/b", "side": "api"}}}}, "/p")

    def test_no_targets_falls_back_to_the_project_repo(self):
        root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root)
        subprocess.run(["git", "init", "-q", root], check=True)
        subprocess.run(["git", "-C", root, "remote", "add", "origin",
                        "git@github.com:acme/solo.git"], check=True)
        s = config.build({}, root)
        self.assertEqual(s["targets"], {"solo": {"repo": "acme/solo", "side": None,
                                                 "stack": None, "staging": []}})

    def build_quietly(self, release):
        err = io.StringIO()
        release = dict(release, targets=release.get("targets", MULTI_REPO["release"]["targets"]))
        with contextlib.redirect_stderr(err):
            s = config.build({"release": release}, "/p")
        return s, err.getvalue()

    def test_empty_release_prefix_keeps_the_default(self):
        s, err = self.build_quietly({"release_branch": "", "legacy_release_branches": ["", "releases/v"]})
        self.assertEqual(s["release_branch"], "release_v")
        self.assertEqual(s["legacy_release_branches"], ["releases/v"])
        self.assertIn("release.release_branch", err)
        self.assertIn("release.legacy_release_branches", err)

    def test_list_items_must_be_strings(self):
        s, err = self.build_quietly({"long_lived": ["develop", 7, None], "major_dependencies": [{"a": 1}]})
        self.assertEqual(s["long_lived"], ["develop"])
        self.assertEqual(s["major_dependencies"], [])
        self.assertIn("release.long_lived", err)

    def test_group_values_become_lists_of_names(self):
        s, err = self.build_quietly({"groups": {"product": {"both": "shop", "bad": 3},
                                               "site": {"all": ["as", 1]}}})
        self.assertEqual(s["groups"]["product"], {"both": ["shop"]})
        self.assertEqual(s["groups"]["site"], {"all": ["as"]})
        self.assertIn("release.groups.product.bad", err)

    def test_target_stack_and_staging_types(self):
        targets = {"api": {"repo": "a/api", "stack": ["rails"], "staging": ["s1", 2]}}
        s, err = self.build_quietly({"targets": targets})
        self.assertIsNone(s["targets"]["api"]["stack"])
        self.assertEqual(s["targets"]["api"]["staging"], ["s1"])
        self.assertIn("release.targets.api", err)

    def test_unparseable_timezone_warns(self):
        s, err = self.build_quietly({"timezone": "JST"})
        self.assertEqual(s["timezone"], "")
        self.assertIn("release.timezone", err)

    def test_home_in_paths_is_expanded(self):
        s, _ = self.build_quietly({"process_notes": "~/notes.md"})
        self.assertEqual(s["process_notes"], os.path.expanduser("~/notes.md"))

    def test_release_issue_defaults(self):
        s, _ = self.build_quietly({})
        self.assertEqual(s["issue"], {"title": "[OPERATION] Release $date", "approval_label": "Client approval",
                                      "infra_repos": []})
        self.assertEqual(s["checklists"]["release_checks"],
                         os.path.join(PLUGIN_ROOT, "skills/create-release-issue/defaults/release-checks.md"))
        self.assertEqual(s["templates"]["release_issue"],
                         os.path.join(PLUGIN_ROOT, "skills/create-release-issue/defaults/release-issue-body.md"))

    def test_release_issue_title_override_keeps_the_other_default(self):
        s, err = self.build_quietly({"issue": {"title": "[OPERATION][Weekly] Release $date"},
                                     "templates": {"release_issue": ".claude/release/issue.md"}})
        self.assertEqual(err, "")
        self.assertEqual(s["issue"]["title"], "[OPERATION][Weekly] Release $date")
        self.assertEqual(s["issue"]["approval_label"], "Client approval")
        self.assertEqual(s["templates"]["release_issue"], "/p/.claude/release/issue.md")

    def test_release_issue_infra_repos_keep_owner_repo_names_only(self):
        s, err = self.build_quietly({"issue": {"infra_repos": ["acme/infra", "infra", "", "acme/tf-live"]}})
        self.assertEqual(s["issue"]["infra_repos"], ["acme/infra", "acme/tf-live"])
        self.assertIn("release.issue.infra_repos", err)

    def test_release_issue_title_without_date_warns_and_keeps_default(self):
        s, err = self.build_quietly({"issue": {"title": "Release"}})
        self.assertEqual(s["issue"]["title"], "[OPERATION] Release $date")
        self.assertIn("release.issue.title", err)

    def test_documented_example_loads_without_warnings(self):
        example = os.path.join(PLUGIN_ROOT, "templates", "nxv-devkit.example.yml")
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            s = config.build(config.read_yaml(example), "/p")
        self.assertEqual(err.getvalue(), "")
        self.assertEqual(s["targets"]["api"]["staging"], ["staging1", "staging2"])

    def test_no_targets_and_no_remote_gives_none(self):
        root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root)
        self.assertEqual(config.build({}, root)["targets"], {})


class ReadYamlTest(unittest.TestCase):
    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".yml")
        with os.fdopen(fd, "w") as handle:
            handle.write(YAML_TEXT)
        self.addCleanup(os.unlink, self.path)

    def check(self, data):
        self.assertEqual(data["release"]["targets"]["shop-api"]["staging"], ["staging1", "staging2"])
        self.assertEqual(data["release"]["head_prefix"], "feature.weekly-")

    @unittest.skipIf(importlib.util.find_spec("yaml") is None, "PyYAML not installed")
    def test_pyyaml(self):
        self.check(yaml_loader.load_with_pyyaml(self.path))

    @unittest.skipIf(importlib.util.find_spec("yaml") is None, "PyYAML not installed")
    def test_pyyaml_reports_invalid_yaml(self):
        with open(self.path, "w") as handle:
            handle.write("release: [unclosed\n")
        with self.assertRaises(config.ConfigError):
            yaml_loader.load_with_pyyaml(self.path)

    @unittest.skipIf(shutil.which("ruby") is None, "ruby not installed")
    def test_ruby_fallback(self):
        self.check(yaml_loader.load_with_ruby(self.path))

    @unittest.skipIf(shutil.which("ruby") is None, "ruby not installed")
    def test_ruby_reports_invalid_yaml(self):
        with open(self.path, "w") as handle:
            handle.write("release: [unclosed\n")
        with self.assertRaises(config.ConfigError):
            yaml_loader.load_with_ruby(self.path)

    def test_no_loader_is_an_error(self):
        saved = list(yaml_loader.LOADERS)
        yaml_loader.LOADERS[:] = [lambda path: None, lambda path: None]
        try:
            with self.assertRaises(config.ConfigError) as ctx:
                config.read_yaml(self.path)
            self.assertIn("pip3 install --user pyyaml", str(ctx.exception))
        finally:
            yaml_loader.LOADERS[:] = saved


if __name__ == "__main__":
    unittest.main()
