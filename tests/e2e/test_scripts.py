import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

from helpers import SCRIPTS, TEMPLATE, git, multi_site_settings
import pr_text

CONFIG = """language: en
e2e:
  locale: ja-JP
  sites:
    shop-web: {repo: acme/shop-web, label: shop site, local_dir: web}
    shop-fan: {repo: acme/shop-fan, login: true, env_prefix: FAN}
"""


class SiteForUrlTest(unittest.TestCase):
    def setUp(self):
        self.s = multi_site_settings()

    def test_staging_hosts_and_path_prefix(self):
        self.assertEqual(pr_text.site_for_url(self.s, "https://STG.shop.example/news?x=1")["site"], "shop-web")
        artist = pr_text.site_for_url(self.s, "https://stg-tenant-b.example.info/artists/a")
        self.assertEqual((artist["env"], artist["site"], artist["path"]), ("stg", "shop-artist", "/artists/a"))
        self.assertEqual(pr_text.site_for_url(self.s, "https://stg-tenant-b.example.info/mypage")["site"], "shop-fan")

    def test_local_and_unknown(self):
        self.assertEqual(pr_text.site_for_url(self.s, "http://localhost:4000/x"),
                         {"env": "local", "site": None, "path": "/x"})
        self.assertEqual(pr_text.site_for_url(self.s, "http://dev-tenant.example.info:3000/")["env"], "local")
        self.assertIsNone(pr_text.site_for_url(self.s, "https://github.com/acme/shop-web/pull/1"))
        self.assertIsNone(pr_text.site_for_url(self.s, "not a url"))

    def test_urls_and_paths(self):
        hints, paths = pr_text.urls_and_paths(self.s, "Open https://stg.shop.example/a then `/b` and `/b`")
        self.assertEqual([h["url"] for h in hints], ["https://stg.shop.example/a"])
        self.assertEqual(paths, ["/b"])


class PrBodyTest(unittest.TestCase):
    BODY = "## What to check\n- Write what to check.\n- open /x\n## Not checked\n\n## How I checked\nran it\n"

    def test_check_notes_drop_template_placeholders(self):
        notes = pr_text.check_notes(self.BODY, ["Write what to check."])
        self.assertEqual(notes, {"not_checked": "", "how_checked": "ran it", "what_to_check": "- open /x"})

    def test_issue_refs_skip_code_and_default_to_the_pr_repo(self):
        body = "Fixes #12 and acme/api#3, not `#99`, not https://x/y#7\n```\n#5\n```"
        self.assertEqual(pr_text.issue_refs(body, "acme", "web"), [("acme/api", 3), ("acme/web", 12)])


class InitWorkspaceTest(unittest.TestCase):
    def setUp(self):
        self.root = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root)
        git(self.root, "init", "-q")
        os.makedirs(os.path.join(self.root, ".claude"))
        with open(os.path.join(self.root, ".claude", "nxv-devkit.yml"), "w") as handle:
            handle.write(CONFIG)
        self.ws = os.path.join(self.root, "e2e")

    def run_init(self, *args):
        proc = subprocess.run([sys.executable, os.path.join(SCRIPTS, "init-e2e-workspace.py")] + list(args),
                              cwd=self.root, capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return json.loads(proc.stdout)

    def test_dry_run_writes_nothing(self):
        result = self.run_init("--dry-run")
        self.assertEqual(result["status"], "would_create")
        self.assertIn("playwright.config.ts", result["created"])
        self.assertFalse(os.path.exists(self.ws))
        self.assertEqual(open(os.path.join(self.root, ".git", "info", "exclude")).read().count("/e2e/"), 0)

    def test_create_then_exists_then_refresh(self):
        result = self.run_init()
        self.assertEqual(result["status"], "created")
        self.assertEqual(result["git_exclude"], "added")
        self.assertEqual(sorted(result["generated"]), [".env.example", "sites.json"])
        template_count = sum(len(f) for _, _, f in os.walk(TEMPLATE))
        self.assertEqual(len(result["created"]), template_count)
        self.assertTrue(os.access(os.path.join(self.ws, "scripts", "google-chrome.sh"), os.X_OK))
        data = json.load(open(os.path.join(self.ws, "sites.json")))
        self.assertEqual(data["locale"], "ja-JP")
        self.assertEqual([s["name"] for s in data["sites"]], ["shop-web", "shop-fan"])
        self.assertEqual(data["sites"][0]["local_dir"], os.path.join(self.root, "web"))
        env = open(os.path.join(self.ws, ".env.example")).read()
        self.assertIn("SHOP_WEB_URL=", env)
        self.assertNotIn("SHOP_WEB_EMAIL=", env)
        self.assertIn("FAN_EMAIL=", env)
        check = subprocess.run(["git", "-C", self.root, "check-ignore", "-q", "e2e/x"])
        self.assertEqual(check.returncode, 0)

        with open(os.path.join(self.ws, "README.md"), "w") as handle:
            handle.write("mine")
        self.assertEqual(self.run_init()["status"], "exists")
        with open(os.path.join(self.root, ".claude", "nxv-devkit.yml"), "w") as handle:
            handle.write(CONFIG.replace("locale: ja-JP", "locale: en-US"))
        result = self.run_init("--refresh")
        self.assertEqual(result["status"], "refreshed")
        self.assertEqual(result["git_exclude"], "already ignored")
        self.assertEqual(json.load(open(os.path.join(self.ws, "sites.json")))["locale"], "en-US")
        self.assertEqual(open(os.path.join(self.ws, "README.md")).read(), "mine")

    def test_refresh_refuses_a_workspace_not_made_from_the_template(self):
        os.makedirs(self.ws)
        open(os.path.join(self.ws, "playwright.config.ts"), "w").close()
        with open(os.path.join(self.ws, ".env.example"), "w") as handle:
            handle.write("HOME_URL=")
        proc = subprocess.run([sys.executable, os.path.join(SCRIPTS, "init-e2e-workspace.py"), "--refresh"],
                              cwd=self.root, capture_output=True, text=True)
        self.assertEqual(proc.returncode, 1)
        self.assertIn("not created from the template", proc.stderr)
        self.assertEqual(open(os.path.join(self.ws, ".env.example")).read(), "HOME_URL=")

    def run_init_failing(self, *args):
        proc = subprocess.run([sys.executable, os.path.join(SCRIPTS, "init-e2e-workspace.py")] + list(args),
                              cwd=self.root, capture_output=True, text=True)
        self.assertEqual(proc.returncode, 1, proc.stdout)
        return proc.stderr

    def test_refresh_without_a_workspace_creates_nothing(self):
        self.assertIn("no workspace", self.run_init_failing("--refresh"))
        self.assertFalse(os.path.exists(self.ws))
        self.assertNotIn("/e2e/", open(os.path.join(self.root, ".git", "info", "exclude")).read())

    def test_workspace_must_not_be_the_project_root(self):
        with open(os.path.join(self.root, ".claude", "nxv-devkit.yml"), "a") as handle:
            handle.write("verify:\n  playwright_dir: .\n")
        self.assertIn("project root", self.run_init_failing())
        self.assertFalse(os.path.exists(os.path.join(self.root, "playwright.config.ts")))

    def test_workspace_dir_starting_with_dots_is_inside_the_repo(self):
        with open(os.path.join(self.root, ".claude", "nxv-devkit.yml"), "a") as handle:
            handle.write("verify:\n  playwright_dir: ..e2e\n")
        self.assertEqual(self.run_init()["git_exclude"], "added")

    def test_existing_files_are_kept(self):
        os.makedirs(self.ws)
        with open(os.path.join(self.ws, "package.json"), "w") as handle:
            handle.write("{}")
        result = self.run_init()
        self.assertEqual(result["kept_existing"], ["package.json"])
        self.assertEqual(open(os.path.join(self.ws, "package.json")).read(), "{}")


class WorktreeScriptTest(unittest.TestCase):
    def run_script(self, *args):
        return subprocess.run(["bash", os.path.join(SCRIPTS, "prepare-pr-worktree.sh")] + list(args),
                              capture_output=True, text=True)

    def test_refuses_a_checkout_of_another_repo(self):
        root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root)
        git(root, "init", "-q")
        git(root, "remote", "add", "origin", "git@github.com:acme/shop-web.git")
        proc = self.run_script(root, "acme/shop-fan", "12")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("not acme/shop-fan", proc.stderr)

    def test_origin_must_be_exactly_the_repo(self):
        root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root)
        git(root, "init", "-q")
        for origin in ("https://github.com/evil/acme/shop-web.git", "git@github.com:acme/shopXweb.git",
                       "https://github.com/acme/shop-web-old"):
            git(root, "remote", "set-url" if self._has_origin(root) else "add", "origin", origin)
            proc = self.run_script(root, "acme/shop-web", "12")
            self.assertEqual(proc.returncode, 1, origin)
            self.assertIn("not acme/shop-web", proc.stderr)

    @staticmethod
    def _has_origin(root):
        return subprocess.run(["git", "-C", root, "remote", "get-url", "origin"],
                              capture_output=True).returncode == 0

    def test_refuses_bad_arguments(self):
        self.assertEqual(self.run_script("/nonexistent", "acme/web", "1").returncode, 1)
        root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, root)
        git(root, "init", "-q")
        self.assertEqual(self.run_script(root, "acme/web", "12a").returncode, 2)
        self.assertEqual(self.run_script(root, "acme web", "12").returncode, 2)


# `pnpm <name>` runs pnpm's own command instead of a package script with one of these names.
PNPM_BUILTINS = {"add", "audit", "bin", "config", "dedupe", "exec", "import", "info", "init", "install",
                 "link", "list", "ls", "outdated", "pack", "patch", "prune", "publish", "rebuild",
                 "remove", "root", "server", "setup", "store", "unlink", "update", "why"}


class WorkspacePackageTest(unittest.TestCase):
    def setUp(self):
        with open(os.path.join(TEMPLATE, "package.json"), encoding="utf-8") as handle:
            self.scripts = json.load(handle)["scripts"]

    def test_scripts_do_not_shadow_pnpm_commands(self):
        self.assertEqual(sorted(PNPM_BUILTINS & set(self.scripts)), [])

    def test_ui_audit_script_points_at_an_existing_file(self):
        command = self.scripts.get("ui-audit", "")
        self.assertTrue(command.startswith("bash scripts/"), command)
        script = os.path.join(TEMPLATE, command.split()[1])
        self.assertTrue(os.path.isfile(script), script)
        self.assertTrue(os.access(script, os.X_OK), script)


if __name__ == "__main__":
    unittest.main()
