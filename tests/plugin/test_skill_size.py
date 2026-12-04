"""SKILL.md stays small: the whole file loads every time the skill fires, so detail belongs in references/."""
import glob
import os
import unittest

PLUGIN_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

DEFAULT_MAX_LINES = 200
SLACK = 15

# Skills already over the default. A cap may only go down: shrink the skill, then lower its number.
CAPS = {
    "code-review-and-quality": 315,
    "test-driven-development": 279,
    "debugging-and-error-recovery": 289,
    "code-simplification": 226,
    "shipping-and-launch": 223,
    "planning-and-task-breakdown": 258,
    "prepare-release-pr": 220,
    "incremental-implementation": 250,
    "test-pr-e2e": 248,
    "doubt-driven-development": 243,
    "spec-driven-development": 202,
}


def line_count(path):
    with open(path, encoding="utf-8") as handle:
        return sum(1 for _ in handle)


def skill_files():
    return {
        os.path.basename(os.path.dirname(path)): path
        for path in sorted(glob.glob(os.path.join(PLUGIN_ROOT, "skills", "*", "SKILL.md")))
    }


class SkillSizeTest(unittest.TestCase):
    def test_every_skill_fits_its_cap(self):
        for name, path in skill_files().items():
            cap = CAPS.get(name, DEFAULT_MAX_LINES)
            with self.subTest(skill=name):
                lines = line_count(path)
                self.assertLessEqual(
                    lines, cap,
                    f"{name}/SKILL.md has {lines} lines (cap {cap}); move detail into {name}/references/",
                )

    def test_caps_track_the_real_size(self):
        files = skill_files()
        for name, cap in CAPS.items():
            with self.subTest(skill=name):
                self.assertIn(name, files, f"CAPS names a skill that does not exist: {name}")
                lines = line_count(files[name])
                self.assertGreater(
                    lines, DEFAULT_MAX_LINES,
                    f"{name} is back under {DEFAULT_MAX_LINES} lines; remove it from CAPS",
                )
                self.assertGreaterEqual(
                    lines, cap - SLACK,
                    f"{name} shrank to {lines} lines; lower its cap from {cap} to {lines}",
                )


if __name__ == "__main__":
    unittest.main()
