"""Every text file is clean UTF-8: decodable, and not double-encoded (UTF-8 saved back as Latin-1).

The double encoding keeps JSON and YAML parsing, so nothing else catches it: every middle dot turns
into an A-circumflex plus a dot and every dash into three stray characters across the whole file.
"""
import os
import re
import tempfile
import unittest

PLUGIN_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TEXT_EXTENSIONS = {".md", ".json", ".yml", ".yaml", ".py", ".sh", ".ts", ".js", ".mjs", ".cjs",
                   ".css", ".html", ".txt", ".svg", ".toml"}
TEXT_NAMES = {"NOTICE", ".gitignore"}
SKIPPED_DIRS = {".git", "node_modules", "__pycache__", "results"}
MOJIBAKE = re.compile("\u00c3[\u0080-\u00bf]|\u00c2[\u0080-\u00bf]|\u00e2\u20ac|\ufffd")


def text_files(root):
    for folder, dirs, names in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIPPED_DIRS]
        for name in names:
            if name in TEXT_NAMES or os.path.splitext(name)[1].lower() in TEXT_EXTENSIONS:
                yield os.path.join(folder, name)


def encoding_problems(path):
    with open(path, "rb") as handle:
        raw = handle.read()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        return ["not UTF-8 (byte %d)" % exc.start]
    return ["line %d" % number for number, line in enumerate(text.splitlines(), 1) if MOJIBAKE.search(line)]


class TextEncodingTest(unittest.TestCase):
    def test_every_text_file_is_clean_utf8(self):
        hits = ["%s: %s" % (os.path.relpath(path, PLUGIN_ROOT), problem)
                for path in text_files(PLUGIN_ROOT) for problem in encoding_problems(path)]
        self.assertEqual(hits, [], "re-save these files as UTF-8")

    def test_detects_double_encoding_and_non_utf8(self):
        with tempfile.TemporaryDirectory() as tmp:
            doubled = os.path.join(tmp, "doubled.md")
            with open(doubled, "w", encoding="utf-8") as handle:
                handle.write("ok line\n" + "a \u00b7 b \u2014 c".encode("utf-8").decode("latin-1") + "\n")
            latin1 = os.path.join(tmp, "latin1.md")
            with open(latin1, "wb") as handle:
                handle.write("caf\u00e9".encode("latin-1"))
            vietnamese = os.path.join(tmp, "vi.md")
            with open(vietnamese, "w", encoding="utf-8") as handle:
                handle.write("\u0110\u00c3 S\u1eecA \u2014 C\u00c2U H\u1ece\u00a0I \u00b7 \u65e5\u672c\n")
            self.assertEqual(encoding_problems(doubled), ["line 2"])
            self.assertEqual(encoding_problems(latin1), ["not UTF-8 (byte 3)"])
            self.assertEqual(encoding_problems(vietnamese), [])


if __name__ == "__main__":
    unittest.main()
