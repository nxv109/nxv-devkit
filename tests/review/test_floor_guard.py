"""Floor guard: diff-scoped detection of moves that lower the quality bar."""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

PLUGIN_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(PLUGIN_ROOT, "lib"))
sys.dont_write_bytecode = True

from devkit import floor_guard as fg  # noqa: E402

CLI = os.path.join(PLUGIN_ROOT, "skills", "code-review-and-quality", "scripts", "floor-guard.py")


def added(path, text, line=1):
    return ("+", path, line, text)


def removed(path, text, line=1):
    return ("-", path, line, text)


def rules(findings):
    return [(f["rule"], f["where"]) for f in findings]


class ScanTest(unittest.TestCase):
    def test_new_suppressions_are_flagged_in_any_file(self):
        found = fg.scan([added("src/a.ts", "  // @ts-ignore", 4),
                         added("app/models/user.rb", "  # rubocop:disable Metrics/AbcSize", 9),
                         added("app/Http/Foo.php", "// phpcs:ignore", 2),
                         added("lib/x.py", "import os  # noqa", 1)])
        self.assertEqual(rules(found), [("silenced-checker", "src/a.ts:4"),
                                        ("silenced-checker", "app/models/user.rb:9"),
                                        ("silenced-checker", "app/Http/Foo.php:2"),
                                        ("silenced-checker", "lib/x.py:1")])

    def test_removing_a_suppression_tightens_and_stays_silent(self):
        self.assertEqual(fg.scan([removed("src/a.ts", "// eslint-disable-next-line")]), [])

    def test_skips_and_focus_count_only_in_test_files(self):
        found = fg.scan([added("src/user.test.ts", "it.skip('saves', () => {", 3),
                         added("spec/models/user_spec.rb", "  xit 'saves' do", 5),
                         added("tests/test_user.py", "@pytest.mark.skip(reason='flaky')", 7),
                         added("tests/Feature/UserTest.php", "$this->markTestSkipped('later');", 8),
                         added("src/user.test.ts", "describe.only('user', () => {", 1),
                         added("src/repo.ts", "return query.skip(10).limit(5);", 2)])
        self.assertEqual(rules(found), [("test-made-easier", "src/user.test.ts:3"),
                                        ("test-made-easier", "spec/models/user_spec.rb:5"),
                                        ("test-made-easier", "tests/test_user.py:7"),
                                        ("test-made-easier", "tests/Feature/UserTest.php:8"),
                                        ("test-made-easier", "src/user.test.ts:1")])

    def test_skip_words_inside_titles_and_properties_are_not_skips(self):
        found = fg.scan([added("src/a.test.ts", "it('does not skip \"draft\" rows', () => {", 1),
                         added("src/a.test.ts", "expect(item.todo).toBe(false);", 2),
                         added("spec/a_spec.rb", "  skip 'until the API ships' do", 3)])
        self.assertEqual(rules(found), [("test-made-easier", "spec/a_spec.rb:3")])

    def test_a_new_test_title_does_not_hide_a_removed_assertion(self):
        lines = [removed("src/a.test.ts", "  expect(total).toBe(10);", 5),
                 added("src/a.test.ts", "it('should keep the total', () => {", 9)]
        self.assertEqual(rules(fg.scan(lines)),
                         [("assertion-removed", "src/a.test.ts:5 (removed 1, added 0)")])

    def test_deleted_test_files_are_flagged_and_deleted_app_files_are_not(self):
        found = fg.scan([], deleted=["src/__tests__/cart.test.tsx", "src/cart.tsx", "pkg/cart_test.go"])
        self.assertEqual(rules(found), [("test-deleted", "src/__tests__/cart.test.tsx (file deleted)"),
                                        ("test-deleted", "pkg/cart_test.go (file deleted)")])

    def test_an_edited_assertion_is_not_a_removed_one(self):
        lines = [removed("src/a.test.ts", "expect(total).toBe(10);", 12),
                 added("src/a.test.ts", "expect(total).toBe(12);", 12)]
        self.assertEqual(fg.scan(lines), [])

    def test_a_net_loss_of_assertions_is_flagged_once_per_file(self):
        lines = [removed("tests/Unit/CartTest.php", "$this->assertEquals(10, $total);", 20),
                 removed("tests/Unit/CartTest.php", "$this->assertCount(2, $items);", 21),
                 added("tests/Unit/CartTest.php", "$this->assertEquals(12, $total);", 20)]
        self.assertEqual(rules(fg.scan(lines)),
                         [("assertion-removed", "tests/Unit/CartTest.php:20 (removed 2, added 1)")])

    def test_assertions_of_a_deleted_test_file_only_count_as_the_deletion(self):
        found = fg.scan([removed("src/a.test.ts", "expect(x).toBe(1);")], deleted=["src/a.test.ts"])
        self.assertEqual(rules(found), [("test-deleted", "src/a.test.ts (file deleted)")])

    def test_unfinished_work(self):
        found = fg.scan([added("src/a.ts", "} catch (err) {}", 3),
                         added("src/b.ts", "// TODO handle the refund", 4),
                         added("app/c.py", "    except Exception: pass", 5),
                         added("src/d.ts", "throw new Error('Not implemented');", 6),
                         added("src/e.ts", "const total = sum(items);", 7)])
        self.assertEqual(rules(found), [("unfinished-work", "src/a.ts:3"),
                                        ("unfinished-work", "src/b.ts:4"),
                                        ("unfinished-work", "app/c.py:5"),
                                        ("unfinished-work", "src/d.ts:6")])

    def test_a_finding_never_carries_the_line_text(self):
        found = fg.scan([added("app/conf.py", "TOTAL_LIMIT = legacy_limit(user)  # noqa: E501", 3)])
        self.assertEqual(found, [{"rule": "silenced-checker", "where": "app/conf.py:3"}])


class ParseTest(unittest.TestCase):
    DIFF = "\n".join([
        "diff --git a/src/a.ts b/src/a.ts",
        "index 111..222 100644",
        "--- a/src/a.ts",
        "+++ b/src/a.ts",
        "@@ -10,0 +11,2 @@ function f() {",
        "+++i;",
        "+// @ts-ignore",
        "@@ -20 +22 @@",
        "--- old comment",
        "+new",
        "diff --git a/src/a.test.ts b/src/a.test.ts",
        "deleted file mode 100644",
        "index 333..000",
        "--- a/src/a.test.ts",
        "+++ /dev/null",
        "@@ -1,2 +0,0 @@",
        "-expect(1).toBe(1);",
        "-expect(2).toBe(2);",
    ])

    def test_hunk_lines_are_content_and_numbered_from_the_header(self):
        lines, deleted = fg.parse(self.DIFF)
        self.assertEqual(lines[:4], [("+", "src/a.ts", 11, "++i;"), ("+", "src/a.ts", 12, "// @ts-ignore"),
                                     ("-", "src/a.ts", 20, "-- old comment"), ("+", "src/a.ts", 22, "new")])
        self.assertEqual(lines[4], ("-", "src/a.test.ts", 1, "expect(1).toBe(1);"))
        self.assertEqual(deleted, ["src/a.test.ts"])


def git(cwd, *args):
    env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.com",
               GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.com")
    subprocess.run(["git"] + list(args), cwd=cwd, env=env, check=True, capture_output=True)


def write(root, path, text):
    full = os.path.join(root, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w") as handle:
        handle.write(text)


class CliTest(unittest.TestCase):
    def setUp(self):
        self.repo = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.repo)
        git(self.repo, "init", "-q", "-b", "main")
        write(self.repo, "src/cart.ts", "export const total = 1;\n")
        write(self.repo, "src/cart.test.ts", "it('adds', () => {\n  expect(total).toBe(1);\n});\n")
        git(self.repo, "add", ".")
        git(self.repo, "commit", "-q", "-m", "base")
        git(self.repo, "checkout", "-q", "-b", "feature")

    def run_cli(self, *args, cwd=None):
        return subprocess.run([sys.executable, CLI] + list(args), cwd=cwd or self.repo,
                              capture_output=True, text=True)

    def test_clean_change_exits_0(self):
        write(self.repo, "src/cart.ts", "export const total = 2;\n")
        result = self.run_cli("--base", "main")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("clean", result.stdout)

    def test_committed_staged_and_untracked_moves_exit_1(self):
        write(self.repo, "src/cart.test.ts", "it.skip('adds', () => {\n  expect(total).toBe(1);\n});\n")
        git(self.repo, "commit", "-qam", "skip")
        write(self.repo, "src/new.ts", "// @ts-ignore\nexport const x = 1;\n")
        os.makedirs(os.path.join(self.repo, "src", "deep"))
        result = self.run_cli("--base", "main", cwd=os.path.join(self.repo, "src", "deep"))
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("[test-made-easier] src/cart.test.ts:1", result.stderr)
        self.assertIn("[silenced-checker] src/new.ts:1", result.stderr)

    def test_unknown_base_exits_2(self):
        self.assertEqual(self.run_cli("--base", "no-such-branch").returncode, 2)

    def test_outside_a_git_repo_exits_2(self):
        outside = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, outside)
        self.assertEqual(self.run_cli("--base", "main", cwd=outside).returncode, 2)

    def test_default_base_falls_back_to_a_local_main(self):
        write(self.repo, "src/cart.ts", "} catch (e) {}\n")
        result = self.run_cli()
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("[unfinished-work] src/cart.ts:1", result.stderr)


if __name__ == "__main__":
    unittest.main()
