"""A fork (branch pushed to `origin`, PRs received by `upstream`) must read the same everywhere.

The base-branch default and the PR target are prose rules in several files; one file still
saying `origin/HEAD` sends the diff scope or the PR to the fork.
"""
import os
import unittest

PLUGIN_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def read(*parts):
    with open(os.path.join(PLUGIN_ROOT, *parts), encoding="utf-8") as handle:
        return handle.read()


class ForkSupportTest(unittest.TestCase):
    def test_config_schema_defines_pr_repo_and_upstream_base(self):
        schema = read("references", "config-schema.md")
        rows = {line.split("|")[1].strip(): line for line in schema.splitlines() if line.startswith("| `")}
        self.assertIn("`pr.repo`", rows)
        self.assertIn("upstream/HEAD", rows["`base_branch`"])

    def test_every_base_branch_default_knows_upstream(self):
        for parts in (("skills", "create-pr", "SKILL.md"), ("agents", "code-context-reader.md"),
                      ("docs", "aidd-flow.md")):
            with self.subTest(file="/".join(parts)):
                self.assertIn("upstream", read(*parts))

    def test_create_pr_names_both_sides_for_a_fork(self):
        skill = read("skills", "create-pr", "SKILL.md")
        self.assertIn("gh pr create --repo <pr.repo> --head <push-owner>:<branch>", skill)

    def test_example_config_shows_pr_repo(self):
        self.assertIn("repo: owner/name", read("templates", "nxv-devkit.example.yml"))


if __name__ == "__main__":
    unittest.main()
