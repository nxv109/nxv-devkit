"""Everything shipped under skills/ and evals/ is written in English: no Vietnamese or Japanese text."""
import os
import re
import unittest

PLUGIN_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CHECKED_ROOTS = [os.path.join(PLUGIN_ROOT, name) for name in ("skills", "evals")]
SKIPPED_DIRS = {"node_modules", ".git", "__pycache__", "results"}
JAPANESE = re.compile("[　-〿぀-ヿ㐀-䶿一-鿿＀-￯]")
VIETNAMESE = re.compile("[ăđơưĂĐƠƯĩũĨŨẠ-ỹ]")


def text_files(root):
    for folder, dirs, names in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIPPED_DIRS]
        for name in names:
            path = os.path.join(folder, name)
            try:
                with open(path, encoding="utf-8") as handle:
                    yield path, handle.read().splitlines()
            except UnicodeDecodeError:
                continue


def hits(pattern):
    return ["%s:%d" % (os.path.relpath(path, PLUGIN_ROOT), number)
            for root in CHECKED_ROOTS
            for path, lines in text_files(root)
            for number, line in enumerate(lines, 1) if pattern.search(line)]


class SkillsLanguageTest(unittest.TestCase):
    def test_no_japanese(self):
        self.assertEqual(hits(JAPANESE), [])

    def test_no_vietnamese(self):
        self.assertEqual(hits(VIETNAMESE), [])

    def test_vietnamese_pattern_catches_plain_sentences(self):
        for sample in ("Sửa giúp hàm này", "tạo tag release", "Review giúp mình PR này trước khi merge"):
            self.assertRegex(sample, VIETNAMESE)
        self.assertNotRegex("café résumé naïve 24×24", VIETNAMESE)


if __name__ == "__main__":
    unittest.main()
