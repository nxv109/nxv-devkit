"""Handoff redaction: secrets and personal data never reach the file, and an existing file is never overwritten."""
import os
import stat
import subprocess
import sys
import tempfile
import unittest

PLUGIN_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(PLUGIN_ROOT, "lib"))
sys.dont_write_bytecode = True

from devkit import redaction  # noqa: E402

CLI = os.path.join(PLUGIN_ROOT, "lib", "devkit", "redaction.py")

# Built from parts so the repo's secret scan does not flag the fixtures.
GITHUB_TOKEN = "ghp" + "_" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6Q7r8"
JWT = "eyJ" + "hbGciOiJIUzI1NiJ9" + ".eyJ" + "zdWIiOiIxMjM0NTY3ODkwIn0" + "." + "dozjgNryP4J3jVmNHl0w5N_XgL0n3I9PlFUP0THsR8U"
AWS_KEY_ID = "AKIA" + "IOSFODNN7EXAMPLE"
SLACK_TOKEN = "xoxb" + "-1234567890-abcdefghij"
ANTHROPIC_KEY = "sk-" + "ant-" + "api03-abcdefghijklmnopqrstuvwxyz"
STRIPE_KEY = "sk" + "_live_" + "abcdefghijklmnop1234"
PRIVATE_KEY = ("-----BEGIN " + "RSA PRIVATE KEY-----\nMIIEowIBAAKCAQEA\nabc\n-----END " + "RSA PRIVATE KEY-----")
DB_PASSWORD = "hunter2" + "pass"

CLEAN_HANDOFF = """# Handoff - 2026-12-09 14:05 +07:00

Every claim was true when written; check branches, PRs and issues before acting on them.

## Current state
- Branch: feat/test-after-build
- HEAD: 4f1d299
- Working tree: clean

## Verification
- `python -m unittest discover -s tests/text` - exit 0
- Not run: e2e - no staging build

## References
- commands/test.md
- https://github.com/acme/shop/pull/12
- git@github.com:acme/shop.git
- Token refresh is not captured in this session.
"""


class RedactTest(unittest.TestCase):
    def assert_redacted(self, text, raw, category):
        out, counts = redaction.redact(text)
        self.assertNotIn(raw, out)
        self.assertIn("[REDACTED:%s]" % category, out)
        self.assertIn(category, counts)
        return out

    def test_vendor_tokens_get_their_own_category(self):
        cases = [(GITHUB_TOKEN, "github-token"), (JWT, "jwt"), (AWS_KEY_ID, "aws-key-id"),
                 (SLACK_TOKEN, "slack-token"), (ANTHROPIC_KEY, "api-key"), (STRIPE_KEY, "api-key"),
                 (PRIVATE_KEY, "private-key")]
        for raw, category in cases:
            with self.subTest(category=category):
                self.assert_redacted("value seen: %s end" % raw, raw, category)

    def test_token_in_an_assignment_keeps_the_specific_category_and_the_key(self):
        out = self.assert_redacted("GITHUB_TOKEN=%s" % GITHUB_TOKEN, GITHUB_TOKEN, "github-token")
        self.assertEqual(out, "GITHUB_TOKEN=[REDACTED:github-token]")
        self.assertEqual(redaction.redact(out)[1], {})

    def test_secret_assignments_keep_the_key_and_quotes(self):
        cases = {
            "DB_PASSWORD=%s" % DB_PASSWORD: "DB_PASSWORD=[REDACTED:secret-value]",
            'api_key: "%s"' % DB_PASSWORD: 'api_key: "[REDACTED:secret-value]"',
            "client_secret = '%s'" % DB_PASSWORD: "client_secret = '[REDACTED:secret-value]'",
        }
        for text, expected in cases.items():
            with self.subTest(text=expected):
                self.assertEqual(redaction.redact(text)[0], expected)

    def test_references_and_short_words_after_a_secret_key_stay(self):
        for text in ("GITHUB_TOKEN=$GITHUB_TOKEN", "token: ${{ secrets.GH_TOKEN }}", "password: <ask the owner>",
                     "token: no", "Token refresh is not captured in this session."):
            with self.subTest(text=text):
                self.assertEqual(redaction.redact(text), (text, {}))

    def test_credentials_in_a_url_go_but_scheme_and_host_stay(self):
        text = "postgres://app:%s@db.example.com:5432/shop" % DB_PASSWORD
        out = self.assert_redacted(text, DB_PASSWORD, "url-credentials")
        self.assertEqual(out, "postgres://[REDACTED:url-credentials]@db.example.com:5432/shop")

    def test_signed_url_parameters_go(self):
        text = "https://bucket.s3.amazonaws.com/f.pdf?X-Amz-Signature=abc123def&X-Amz-Expires=300"
        out = self.assert_redacted(text, "abc123def", "url-param")
        self.assertIn("X-Amz-Expires=300", out)

    def test_auth_headers_keep_the_scheme(self):
        self.assertEqual(redaction.redact("Authorization: Bearer abcdefgh12345678")[0],
                         "Authorization: Bearer [REDACTED:bearer]")
        self.assertEqual(redaction.redact("Authorization: Basic dXNlcjpwYXNz")[0],
                         "Authorization: Basic [REDACTED:basic-auth]")

    def test_slack_webhook_goes_whole(self):
        url = "https://hooks.slack.com/services/" + "T000/B000/XXXXXXXX"
        self.assert_redacted("post to %s" % url, url, "slack-webhook")

    def test_personal_data_goes(self):
        self.assert_redacted("ask jane.doe@acme.co.jp about it", "jane.doe@acme.co.jp", "email")
        for ip in ("10.0.12.7", "172.20.1.1", "192.168.1.20"):
            with self.subTest(ip=ip):
                self.assert_redacted("staging at http://%s:8080/" % ip, ip, "private-ip")

    def test_public_ips_versions_and_git_remotes_stay(self):
        for text in ("8.8.8.8", "172.32.0.1", "version 10.0.12.7.1", "git@github.com:acme/shop.git"):
            with self.subTest(text=text):
                self.assertEqual(redaction.redact(text), (text, {}))

    def test_clean_handoff_is_unchanged(self):
        self.assertEqual(redaction.redact(CLEAN_HANDOFF), (CLEAN_HANDOFF, {}))

    def test_counts_every_hit(self):
        text = "a %s b %s c jane@acme.io" % (GITHUB_TOKEN, GITHUB_TOKEN)
        self.assertEqual(redaction.redact(text)[1], {"github-token": 2, "email": 1})
        self.assertEqual(redaction.summary({"github-token": 2, "email": 1}),
                         "3 redactions applied (github-token 2, email 1)")
        self.assertEqual(redaction.summary({}), "0 redactions applied")


class CliTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.target = os.path.join(self.dir.name, "nested", "handoff.md")

    def run_cli(self, *args, stdin="", env=None):
        return subprocess.run([sys.executable, CLI] + list(args), input=stdin, capture_output=True, text=True,
                              env=dict(os.environ, **(env or {})))

    def read(self, path):
        with open(path, encoding="utf-8") as handle:
            return handle.read()

    def test_stdin_is_redacted_into_a_private_file(self):
        result = self.run_cli("-", "--output", self.target, stdin="token %s\n" % GITHUB_TOKEN)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "wrote %s\n1 redactions applied (github-token 1)\n" % self.target)
        self.assertEqual(self.read(self.target), "token [REDACTED:github-token]\n")
        self.assertEqual(stat.S_IMODE(os.stat(self.target).st_mode), 0o600)

    def test_existing_target_is_refused_and_left_untouched(self):
        os.makedirs(os.path.dirname(self.target))
        with open(self.target, "w", encoding="utf-8") as handle:
            handle.write("earlier handoff\n")
        result = self.run_cli("-", "--output", self.target, stdin="new\n")
        self.assertEqual(result.returncode, 1)
        self.assertIn("refused: %s already exists (modified " % self.target, result.stderr)
        self.assertIn("--force", result.stderr)
        self.assertEqual(result.stdout, "")
        self.assertEqual(self.read(self.target), "earlier handoff\n")

    def test_force_replaces_the_target(self):
        self.run_cli("-", "--output", self.target, stdin="old content that is longer\n")
        result = self.run_cli("-", "--output", self.target, "--force", stdin="new\n")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.read(self.target), "new\n")

    def test_default_target_is_in_the_system_temp_dir(self):
        result = self.run_cli("-", stdin="plain\n", env={"TMPDIR": self.dir.name, "TEMP": self.dir.name})
        self.assertEqual(result.returncode, 0, result.stderr)
        path = result.stdout.splitlines()[0][len("wrote "):]
        self.assertEqual(os.path.realpath(os.path.dirname(path)), os.path.realpath(self.dir.name))
        self.assertRegex(os.path.basename(path), r"^handoff-\d{8}-\d{6}\.md$")
        self.assertEqual(self.read(path), "plain\n")

    def test_unreadable_source_writes_nothing(self):
        result = self.run_cli(os.path.join(self.dir.name, "missing.md"), "--output", self.target)
        self.assertEqual(result.returncode, 2)
        self.assertIn("cannot read", result.stderr)
        self.assertFalse(os.path.exists(self.target))


if __name__ == "__main__":
    unittest.main()
