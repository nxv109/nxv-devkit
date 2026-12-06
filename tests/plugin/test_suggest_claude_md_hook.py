"""The SessionStart hook nudges toward a CLAUDE.md only in a git repo that has none and has not opted out."""
import os
import shutil
import subprocess
import tempfile
import unittest

PLUGIN_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRIPT = os.path.join(PLUGIN_ROOT, "hooks", "suggest-claude-md.sh")


def run_hook(project_dir):
    env = dict(os.environ, CLAUDE_PROJECT_DIR=project_dir)
    result = subprocess.run(["sh", SCRIPT], cwd=project_dir, env=env, capture_output=True, text=True, timeout=10)
    return result


def write(path, text=""):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)


@unittest.skipUnless(shutil.which("git"), "git is required")
class SuggestClaudeMdHookTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir)

    def init_repo(self):
        subprocess.run(["git", "init", "-q", self.dir], check=True)

    def test_repo_without_claude_md_gets_the_nudge(self):
        self.init_repo()
        result = run_hook(self.dir)
        self.assertEqual(result.returncode, 0)
        self.assertIn("no CLAUDE.md", result.stdout)
        self.assertIn("nxv:project-claude-md", result.stdout)

    def test_nudge_checks_the_git_toplevel_not_a_subfolder(self):
        self.init_repo()
        write(os.path.join(self.dir, "CLAUDE.md"), "# Project\n")
        sub = os.path.join(self.dir, "src")
        os.makedirs(sub)
        self.assertEqual(run_hook(sub).stdout, "")

    def test_root_claude_md_silences_it(self):
        self.init_repo()
        write(os.path.join(self.dir, "CLAUDE.md"), "# Project\n")
        self.assertEqual(run_hook(self.dir).stdout, "")

    def test_dot_claude_claude_md_silences_it(self):
        self.init_repo()
        write(os.path.join(self.dir, ".claude", "CLAUDE.md"), "# Project\n")
        self.assertEqual(run_hook(self.dir).stdout, "")

    def test_opt_out_in_project_config_silences_it(self):
        self.init_repo()
        write(os.path.join(self.dir, ".claude", "nxv-devkit.yml"), "language: en\nsuggest_claude_md: false\n")
        self.assertEqual(run_hook(self.dir).stdout, "")

    def test_other_config_keeps_the_nudge(self):
        self.init_repo()
        write(os.path.join(self.dir, ".claude", "nxv-devkit.yml"), "language: en\n")
        self.assertIn("no CLAUDE.md", run_hook(self.dir).stdout)

    def test_agents_md_only_suggests_a_claude_md_that_imports_it(self):
        self.init_repo()
        write(os.path.join(self.dir, "AGENTS.md"), "# Agents\n")
        out = run_hook(self.dir).stdout
        self.assertIn("AGENTS.md", out)
        self.assertIn("@AGENTS.md", out)
        self.assertNotIn("no CLAUDE.md (checked", out)

    def test_outside_a_git_repo_it_stays_quiet(self):
        result = run_hook(self.dir)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")


if __name__ == "__main__":
    unittest.main()
