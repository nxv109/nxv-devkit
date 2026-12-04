"""Post-text check: the tells of unfinished or machine-written text in what nxv posts to a ticket, PR or release."""
import os
import subprocess
import sys
import tempfile
import unittest

PLUGIN_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(PLUGIN_ROOT, "lib"))
sys.dont_write_bytecode = True

from devkit import post_text as pt  # noqa: E402

CLI = os.path.join(PLUGIN_ROOT, "skills", "issue-tracker", "scripts", "check-post-text.py")
TOOLING = ("Playwright", "automated", "e2e", "headless", "script", "spec", "test run", "bot", "AI")

QA_REPORT = """1. **Cause:**
- The item name was only validated on blur, so pressing Save right after typing skipped the duplicate check

2. **Solution:**
- Validate while typing; a duplicate or empty name disables the Save button

3. **Impact range:**
3.1 **Item list screen:**
- Rename an item: the error message shows while typing, without waiting for blur
3.2 **Item detail screen:**
- Shares the name input component, regression test on iPhone and macOS Safari (needs QA confirm)

4. **PR:**
- https://github.com/acme/shop-web/pull/123
"""

PR_COMMENT = """## \u2705 Check passed \u2014 shop fan site (STG)

Environment: STG (https://stg.shop.example)

1. \u2705 Settings \u2192 change the email address \u2192 "Send" is disabled while it is empty.
   Evidence: 01a_Email_change_confirmation_asks_for_the_current_password.mov
2. \u2705 The login page part: `/login?email_switched=true` shows the notice, and closing it removes the query.
   - \u2796 Not checked: the switch itself needs the API PR \u2014 it is not on STG yet.

<details><summary>Screens</summary>
See <https://stg.shop.example/login>.
</details>
"""


def failing(findings):
    return sorted({f["rule"] for f in findings if f["level"] == "FAIL"})


def warned(findings):
    return sorted({f["rule"] for f in findings if f["level"] == "WARN"})


class CleanTextTest(unittest.TestCase):
    def test_bug_report_example_passes_with_no_code(self):
        self.assertEqual(pt.check(QA_REPORT, no_code=True), [])

    def test_pr_comment_example_passes_with_tooling_ban(self):
        self.assertEqual(failing(pt.check(PR_COMMENT, banned=TOOLING)), [])

    def test_code_block_content_is_not_read_as_placeholders(self):
        text = "Fixed the parser.\n\n```java\nList<String> names = {{x}};\n// TODO later\n```\n"
        self.assertEqual(failing(pt.check(text)), [])


class PlaceholderTest(unittest.TestCase):
    def test_template_leftovers_fail(self):
        cases = {
            "1. **Cause:**\n- <root cause>\n": "placeholder",
            "- https://github.com/<owner>/<repo>/pull/123\n": "placeholder",
            "3.1 **<screen / scope 1>:**\n": "placeholder",
            "Hello [Company Name], the fix is live.\n": "placeholder",
            "Done. [NEED] confirm the date.\n": "placeholder",
            "Dear {{customer}},\n": "placeholder",
            "## What's Changed\n$changes\n": "placeholder",
            "- Env / infra changes: .env.example <!-- check what changed -->\n": "leftover-comment",
            "- Retest the export TODO: confirm with QA\n": "unfinished",
            "Lorem ipsum dolor sit amet.\n": "placeholder",
        }
        for text, rule in cases.items():
            with self.subTest(text=text):
                self.assertIn(rule, failing(pt.check(text)))

    def test_markdown_and_html_are_not_placeholders(self):
        text = ("- [x] Login checked\n- [ ] Export\nSee [the PR](https://x.example/pull/1) and <br>\n"
                "<img src=\"a.png\" alt=\"shot\"> costs $5, a < b and b > c\n")
        self.assertEqual(failing(pt.check(text)), [])


class AssistantResidueTest(unittest.TestCase):
    def test_chat_residue_fails_in_each_language(self):
        for text in ("Certainly! Here is the fix.\n", "Root cause found.\nI hope this helps!\n",
                     "Feel free to ask if anything is unclear.\n", "As an AI, I cannot run the app.\n",
                     "Hy v\u1ecdng th\u00f4ng tin n\u00e0y h\u1eefu \u00edch.\n",
                     "N\u1ebfu b\u1ea1n c\u1ea7n th\u00eam th\u00f4ng tin, h\u00e3y b\u00e1o nh\u00e9.\n",
                     "\u4fee\u6b63\u3057\u307e\u3057\u305f\u3002\u304a\u5f79\u306b\u7acb\u3066\u308c\u3070\u5e78\u3044\u3067\u3059\u3002\n"):
            with self.subTest(text=text):
                self.assertEqual(failing(pt.check(text)), ["chat-residue"])

    def test_lead_in_line_only_warns(self):
        for text in ("Here is the fix report:\n1. **Cause:**\n",
                     "D\u01b0\u1edbi \u0111\u00e2y l\u00e0 b\u00e1o c\u00e1o:\n1. **Nguy\u00ean nh\u00e2n:**\n",
                     "\u4ee5\u4e0b\u306f\u4fee\u6b63\u5185\u5bb9\u3067\u3059\u3002\n1. **\u539f\u56e0:**\n"):
            with self.subTest(text=text):
                findings = pt.check(text)
                self.assertEqual(failing(findings), [])
                self.assertEqual(warned(findings), ["lead-in"])


class StyleWarningTest(unittest.TestCase):
    def test_slop_words_and_riders_warn_never_fail(self):
        text = "We made a seamless and robust flow, ensuring a smooth start. Done!\n"
        findings = pt.check(text)
        self.assertEqual(failing(findings), [])
        self.assertEqual(warned(findings), ["exclamation", "ing-rider", "slop-word"])

    def test_slop_word_reported_once_with_count(self):
        findings = pt.check("A robust parser.\nA robust cache.\n")
        slop = [f for f in findings if f["rule"] == "slop-word"]
        self.assertEqual(len(slop), 1)
        self.assertIn("2x", slop[0]["message"])


class CodeReferenceTest(unittest.TestCase):
    CODE_LINES = ("- Fixed src/pages/login.tsx\n", "- getUserName() returned null\n", "- user_name was empty\n",
                  "- The `validate` step ran late\n", "- isValidName stayed false\n", "```\nfoo()\n```\n")

    def test_code_references_fail_only_with_no_code(self):
        for text in self.CODE_LINES:
            with self.subTest(text=text):
                self.assertEqual(failing(pt.check(text, no_code=True)), ["code-ref"])
                self.assertEqual(failing(pt.check(text)), [])

    def test_urls_and_product_names_are_not_code(self):
        text = "- Download https://x.example/api/user_list.json on iPhone, iPad, macOS, eKYC, PlayStation\n"
        self.assertEqual(pt.check(text, no_code=True), [])


class BannedAndPrivateTest(unittest.TestCase):
    def test_banned_words_fail_whole_word_case_insensitive(self):
        findings = pt.check("Verified with playwright in a headless run. Said nothing about the spectrum.\n",
                            banned=TOOLING)
        hits = sorted(f["message"] for f in findings if f["rule"] == "banned-word")
        self.assertEqual(len(hits), 2)
        self.assertTrue(any("playwright" in h for h in hits) and any("headless" in h for h in hits))

    def test_local_paths_fail_and_emails_warn(self):
        findings = pt.check("Evidence in /Users/dev/checks/out.mov, account qa.user@client.example\n")
        self.assertEqual(failing(findings), ["local-path"])
        self.assertEqual(warned(findings), ["email"])

    def test_finding_carries_line_number(self):
        findings = pt.check("fine\nfine\n- <item>\n")
        self.assertEqual([f["line"] for f in findings], [3])


class CliTest(unittest.TestCase):
    def run_cli(self, text, *args):
        with tempfile.NamedTemporaryFile("w", suffix=".md", encoding="utf-8", delete=False) as handle:
            handle.write(text)
        try:
            return subprocess.run([sys.executable, CLI, handle.name] + list(args), capture_output=True, text=True)
        finally:
            os.unlink(handle.name)

    def test_exit_0_on_clean_text_with_warnings(self):
        proc = self.run_cli("A seamless fix.\n")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("WARN slop-word", proc.stdout)
        self.assertEqual(proc.stdout.strip().splitlines()[-1], "POST TEXT: PASS (1 warn)")

    def test_exit_1_on_fail_with_flags(self):
        proc = self.run_cli("- getUserName() broke on the e2e run\n", "--no-code", "--ban", "e2e,bot")
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertEqual(proc.stdout.strip().splitlines()[-1], "POST TEXT: FAIL 2 (0 warn)")
        self.assertIn("line 1", proc.stdout)

    def test_reads_stdin(self):
        proc = subprocess.run([sys.executable, CLI, "-"], input="Dear {{name}}\n", capture_output=True, text=True)
        self.assertEqual(proc.returncode, 1)

    def test_exit_2_when_file_missing(self):
        proc = subprocess.run([sys.executable, CLI, "/nonexistent/post.md"], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 2)
        self.assertNotIn("POST TEXT: PASS", proc.stdout)


if __name__ == "__main__":
    unittest.main()
