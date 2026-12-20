"""The SessionStart hook puts the short writing rules for replies and dialogs into every session, unless opted out."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest

PLUGIN_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRIPT = os.path.join(PLUGIN_ROOT, "hooks", "session-writing-rules.sh")
MAX_CHARS = 2000


def run_hook(project_dir):
    env = dict(os.environ, CLAUDE_PROJECT_DIR=project_dir, CLAUDE_PLUGIN_ROOT=PLUGIN_ROOT)
    return subprocess.run(["sh", SCRIPT], cwd=project_dir, env=env, capture_output=True, text=True, timeout=10)


class SessionWritingRulesHookTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir)

    def test_prints_the_rules_and_the_reference_path(self):
        result = run_hook(self.dir)
        self.assertEqual(result.returncode, 0)
        self.assertIn("AskUserQuestion", result.stdout)
        self.assertIn(os.path.join(PLUGIN_ROOT, "references", "replies-and-questions.md"), result.stdout)
        self.assertTrue(os.path.exists(os.path.join(PLUGIN_ROOT, "references", "replies-and-questions.md")))

    def test_tells_the_model_to_link_refs_instead_of_bare_numbers(self):
        out = run_hook(self.dir).stdout
        self.assertIn("never a bare #123", out)
        self.assertIn("[#123](url)", out)

    def test_tells_the_model_to_write_natively_and_keep_technical_terms_in_english(self):
        out = run_hook(self.dir).stdout
        self.assertIn("not word for word from English", out)
        self.assertIn("terms stay in English", out)
        self.assertIn("glossary", out)

    def test_stays_short_since_it_loads_every_session(self):
        self.assertLess(len(run_hook(self.dir).stdout), MAX_CHARS)

    def test_opt_out_in_project_config_silences_it(self):
        os.makedirs(os.path.join(self.dir, ".claude"))
        with open(os.path.join(self.dir, ".claude", "nxv-devkit.yml"), "w", encoding="utf-8") as handle:
            handle.write("language: vi\nwriting_rules: false\n")
        result = run_hook(self.dir)
        self.assertEqual((result.returncode, result.stdout), (0, ""))

    @unittest.skipUnless(shutil.which("git"), "git is required")
    def test_opt_out_is_read_at_the_git_toplevel_from_a_subfolder(self):
        subprocess.run(["git", "init", "-q", self.dir], check=True)
        os.makedirs(os.path.join(self.dir, ".claude"))
        with open(os.path.join(self.dir, ".claude", "nxv-devkit.yml"), "w", encoding="utf-8") as handle:
            handle.write("writing_rules: false\n")
        sub = os.path.join(self.dir, "src")
        os.makedirs(sub)
        self.assertEqual(run_hook(sub).stdout, "")

    def test_registered_for_startup_clear_and_compact(self):
        with open(os.path.join(PLUGIN_ROOT, "hooks", "hooks.json"), encoding="utf-8") as handle:
            groups = json.load(handle)["hooks"]["SessionStart"]
        matchers = [g.get("matcher", "") for g in groups
                    if any("session-writing-rules.sh" in h.get("command", "") for h in g["hooks"])]
        self.assertEqual(len(matchers), 1)
        self.assertEqual(set(matchers[0].split("|")), {"startup", "clear", "compact"})


if __name__ == "__main__":
    unittest.main()
