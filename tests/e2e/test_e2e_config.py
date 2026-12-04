import contextlib
import io
import os
import shutil
import tempfile
import unittest

from helpers import config, git, multi_site_settings
from devkit import project


def quiet_build(data, root="/p"):
    err = io.StringIO()
    with contextlib.redirect_stderr(err):
        return config.build(data, root), err.getvalue()


class BuildTest(unittest.TestCase):
    def test_sites_take_defaults_and_overrides(self):
        s = multi_site_settings("/project")
        self.assertEqual(s["workspace"], "/project/qa/e2e")
        web, fan = s["sites"]["shop-web"], s["sites"]["shop-fan"]
        self.assertEqual(web["label"], "shop site")
        self.assertEqual(web["env_prefix"], "SHOP_WEB")
        self.assertEqual(web["local_dir"], "/project/apps/web")
        self.assertFalse(web["login"])
        self.assertEqual(fan["env_prefix"], "FAN")
        self.assertEqual(fan["label"], "shop-fan")
        self.assertIsNone(fan["local_dir"])
        self.assertEqual(fan["login_form"]["path"], "/signin")
        self.assertEqual(fan["login_form"]["email"], 'input[name="email"]')
        self.assertEqual(fan["dev_env"], {"NEXTAUTH_URL": "{origin}", "N": "1"})
        self.assertEqual(s["local_port"], 3000)
        self.assertEqual(s["pr_template_placeholders"], ["Write what to check."])
        self.assertEqual(s["process_notes"], "/project/docs/e2e-notes.md")

    def test_workspace_defaults_to_e2e(self):
        s, _ = quiet_build({"e2e": {"sites": {"web": {"repo": "a/web"}}}}, "/p")
        self.assertEqual(s["workspace"], "/p/e2e")
        self.assertIsNone(s["process_notes"])

    def test_wrong_types_warn_and_keep_defaults(self):
        s, err = quiet_build({"e2e": {"local_port": "3000", "sites": {"web": {"repo": "a/web", "login": "yes"}}}})
        self.assertEqual(s["local_port"], 3000)
        self.assertFalse(s["sites"]["web"]["login"])
        self.assertIn("e2e.local_port must be a int", err)
        self.assertIn("e2e.sites.web.login must be a bool", err)

    def test_invalid_sites_are_errors(self):
        for sites in ({"web": {"repo": "nope"}}, {"Web Site": {"repo": "a/b"}}, {"web": "a/b"},
                      {"web": {"repo": "a/web"}, "shop": {"repo": "a/shop", "env_prefix": "web"}}):
            with self.assertRaises(config.ConfigError):
                config.build({"e2e": {"sites": sites}}, "/p")

    def test_empty_dev_command_keeps_the_default(self):
        s, err = quiet_build({"e2e": {"sites": {"web": {"repo": "a/web", "dev_command": " "}}}})
        self.assertEqual(s["sites"]["web"]["dev_command"], "pnpm dev -p {port}")
        self.assertIn("e2e.sites.web.dev_command", err)

    def test_without_sites_the_project_repo_is_the_site(self):
        root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root)
        git(root, "init", "-q")
        git(root, "remote", "add", "origin", "https://github.com/acme/Shop_Front.git")
        s, _ = quiet_build({}, root)
        self.assertEqual(list(s["sites"]), ["shop-front"])
        self.assertEqual(s["sites"]["shop-front"]["local_dir"], os.path.normpath(root))
        self.assertEqual(s["sites"]["shop-front"]["repo"], "acme/Shop_Front")

    def test_documented_example_loads_without_warnings(self):
        from helpers import PLUGIN_ROOT
        from devkit.yaml_loader import read_yaml
        s, err = quiet_build(read_yaml(os.path.join(PLUGIN_ROOT, "templates", "nxv-devkit.example.yml")))
        self.assertEqual(err, "")
        self.assertEqual(list(s["sites"]), ["shop-web", "shop-fan"])
        self.assertEqual(s["sites"]["shop-fan"]["login_form"]["path"], "/signin")

    def test_site_of_repo(self):
        s = multi_site_settings()
        self.assertEqual(config.site_of_repo(s, "ACME/shop-fan")[0], "shop-fan")
        self.assertEqual(config.site_of_repo(s, "acme/other"), (None, None))


class ProjectRootTest(unittest.TestCase):
    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.child = os.path.join(self.tmp, "child")
        self.parent = os.path.join(self.tmp, "parent")
        for repo in (self.child, self.parent):
            os.makedirs(repo)
            git(repo, "init", "-q")
        open(os.path.join(self.child, "f"), "w").close()
        git(self.child, "add", "f")
        git(self.child, "commit", "-qm", "c")
        git(self.parent, "submodule", "add", "-q", self.child, "sub")
        self.sub = os.path.join(self.parent, "sub")

    def test_submodule_without_config_uses_the_superproject(self):
        self.assertEqual(project.project_root(self.sub), self.parent)

    def test_submodule_with_its_own_config_stays(self):
        os.makedirs(os.path.join(self.sub, ".claude"))
        open(os.path.join(self.sub, project.CONFIG_FILE), "w").close()
        self.assertEqual(project.project_root(self.sub), self.sub)

    def test_outside_git_is_the_directory(self):
        plain = os.path.join(self.tmp, "plain")
        os.makedirs(plain)
        self.assertEqual(project.project_root(plain), plain)


if __name__ == "__main__":
    unittest.main()
