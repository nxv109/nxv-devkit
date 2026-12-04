"""Every file path the plugin's prose points at exists, so a moved or renamed reference cannot leave a dead pointer."""
import glob
import os
import re
import unittest

PLUGIN_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

PLUGIN_PATH = re.compile(r"\$\{CLAUDE_PLUGIN_ROOT\}/([\w./-]+)")
SKILL_LOCAL_REF = re.compile(r"(?<![\w}/.-])references/([\w-]+\.md)")


def prose_files():
    patterns = ("skills/**/*.md", "agents/*.md", "commands/*.md", "references/*.md")
    found = set()
    for pattern in patterns:
        found.update(glob.glob(os.path.join(PLUGIN_ROOT, pattern), recursive=True))
    return sorted(p for p in found if "workspace-template" not in p)


def read(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def skill_dir_of(path):
    rel = os.path.relpath(path, PLUGIN_ROOT).split(os.sep)
    return os.path.join(PLUGIN_ROOT, rel[0], rel[1]) if rel[0] == "skills" and len(rel) > 2 else None


class ReferenceLinksTest(unittest.TestCase):
    def test_plugin_root_paths_exist(self):
        for path in prose_files():
            for target in PLUGIN_PATH.findall(read(path)):
                target = target.rstrip(".")
                with self.subTest(file=os.path.relpath(path, PLUGIN_ROOT), target=target):
                    self.assertTrue(os.path.exists(os.path.join(PLUGIN_ROOT, target)), f"missing: {target}")

    def test_skill_local_references_exist(self):
        for path in prose_files():
            skill_dir = skill_dir_of(path)
            if skill_dir is None:
                continue
            for name in SKILL_LOCAL_REF.findall(read(path)):
                with self.subTest(file=os.path.relpath(path, PLUGIN_ROOT), target=name):
                    self.assertTrue(
                        os.path.exists(os.path.join(skill_dir, "references", name)),
                        f"missing: {os.path.relpath(skill_dir, PLUGIN_ROOT)}/references/{name}",
                    )


if __name__ == "__main__":
    unittest.main()
