"""Frontmatter of every skill, agent and command parses to the text it shows, within the Agent Skills limits."""
import glob
import os
import sys
import tempfile
import unittest

PLUGIN_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(PLUGIN_ROOT, "lib"))
sys.dont_write_bytecode = True

from devkit.yaml_loader import read_yaml  # noqa: E402

SKILL_DESCRIPTION_MAX = 1024
BLOCK_OR_QUOTED = ("'", '"', "|", ">")


def frontmatter_text(path):
    with open(path, encoding="utf-8") as handle:
        text = handle.read()
    if not text.startswith("---\n"):
        return None
    end = text.find("\n---", 4)
    return text[4:end] if end != -1 else None


def parse(fm_text):
    with tempfile.NamedTemporaryFile("w", suffix=".yml", encoding="utf-8", delete=False) as handle:
        handle.write(fm_text)
    try:
        return read_yaml(handle.name)
    finally:
        os.unlink(handle.name)


def raw_description(fm_text):
    for line in fm_text.splitlines():
        if line.startswith("description:"):
            return line[len("description:"):].strip()
    return None


def files(pattern):
    return sorted(glob.glob(os.path.join(PLUGIN_ROOT, pattern)))


class FrontmatterTest(unittest.TestCase):
    def test_plain_descriptions_parse_to_the_whole_line(self):
        for path in files("skills/*/SKILL.md") + files("agents/*.md") + files("commands/*.md"):
            fm = frontmatter_text(path)
            if fm is None:
                continue
            raw = raw_description(fm)
            if not raw or raw.startswith(BLOCK_OR_QUOTED):
                continue
            with self.subTest(path=os.path.relpath(path, PLUGIN_ROOT)):
                self.assertEqual(parse(fm).get("description"), raw)

    def test_skill_descriptions_fit_the_agent_skills_limits(self):
        for path in files("skills/*/SKILL.md"):
            with self.subTest(path=os.path.relpath(path, PLUGIN_ROOT)):
                data = parse(frontmatter_text(path))
                description = (data.get("description") or "").strip()
                self.assertTrue(description)
                self.assertLessEqual(len(description), SKILL_DESCRIPTION_MAX)
                self.assertNotRegex(description, "[<>]")
                self.assertEqual(data.get("name"), os.path.basename(os.path.dirname(path)))


if __name__ == "__main__":
    unittest.main()
