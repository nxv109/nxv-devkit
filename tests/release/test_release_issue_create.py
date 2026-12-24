"""create-release-issue: creating the issue and its artifacts, with a fake gh."""
import importlib.util
import json
import os
import subprocess
import unittest
from unittest import mock

from helpers import script_dir, use_scripts

use_scripts("create-release-issue")
import issue_artifacts_api as api  # noqa: E402

spec = importlib.util.spec_from_file_location(
    "create_release_issue", os.path.join(script_dir("create-release-issue"), "create-release-issue.py"))
create = importlib.util.module_from_spec(spec)
spec.loader.exec_module(create)

MANIFEST = {"repo": "acme/ops", "title": "[OPERATION] Release 2026-12-10", "date": "2026-12-10",
            "body": "issue-body.md", "artifacts": []}
BODY = "## How to run\n- 1. Target list\n- 2.1 PR checklist - shop-api - BE\n- not an artifact\n"
ARTS = [("1. Target list", "a"), ("2.1 PR checklist - shop-api - BE", "b"), ("3. Production deploy", "c")]


class FakeGh:
    """Answers gh api calls; `fail` maps the number of a write call (1 = first write) to its stderr."""

    def __init__(self, existing=(), fail=None, open_titles=(), body=BODY, title=MANIFEST["title"], art_bodies=None):
        self.calls, self.fail, self.existing, self.art_bodies = [], fail or {}, list(existing), art_bodies or {}
        self.open_titles, self.body, self.title, self.writes_seen = list(open_titles), body, title, 0

    def __call__(self, args, stdin=None):
        self.calls.append((args, json.loads(stdin) if stdin else None))
        method, path = args[2], args[5]
        if method != "GET":
            self.writes_seen += 1
            if self.writes_seen in self.fail:
                return subprocess.CompletedProcess(args, 1, "", self.fail[self.writes_seen])
        if path.endswith("/artifacts?per_page=100"):
            out = [{"name": name, "number": i, "html_url": "a/%d" % i} for i, name in enumerate(self.existing, 1)]
        elif method == "GET" and "/artifacts/" in path:
            n = int(path.rsplit("/", 1)[1])
            found = {"number": n, "name": self.existing[n - 1], "body": self.art_bodies.get(n, "")}
            out = {"artifact": found, "has_next_page": False, "total_count": 1, "versions": [{"version": 1}]}
        elif "issues?state=open" in path:
            out = [{"number": 7 + i, "title": t} for i, t in enumerate(self.open_titles)]
        elif method == "GET":
            out = {"number": 42, "title": self.title, "body": self.body, "html_url": "https://github.com/acme/ops/issues/42"}
        elif path.endswith("/issues"):
            out = {"number": 42, "html_url": "https://github.com/acme/ops/issues/42"}
        elif path.endswith("/artifacts"):
            out = {"number": self.writes_seen, "html_url": "https://github.com/acme/ops/issues/42/artifacts/%d" % self.writes_seen}
        else:
            out = {"number": 42}
        return subprocess.CompletedProcess(args, 0, json.dumps(out), "")

    def writes(self):
        return [(a[2], a[5], p) for a, p in self.calls if a[2] != "GET"]


class CreateTest(unittest.TestCase):
    def run_with(self, gh, **kwargs):
        with mock.patch.object(api, "run_gh", gh), mock.patch.object(api.time, "sleep") as sleep:
            result = create.run(MANIFEST, BODY, ARTS, **kwargs)
        return result, sleep

    def test_new_issue_then_artifacts_in_order_then_body_with_links(self):
        gh = FakeGh()
        result, _ = self.run_with(gh)
        writes = gh.writes()
        self.assertEqual(writes[0][:2], ("POST", "repos/acme/ops/issues"))
        self.assertEqual(writes[0][2], {"title": MANIFEST["title"], "body": BODY})
        self.assertEqual([w[2]["name"] for w in writes[1:4]], [n for n, _ in ARTS])
        self.assertEqual(writes[4][:2], ("PATCH", "repos/acme/ops/issues/42"))
        patched = writes[4][2]["body"]
        self.assertIn("- [1. Target list](https://github.com/acme/ops/issues/42/artifacts/2)", patched)
        self.assertIn("- not an artifact", patched)
        self.assertEqual([c["name"] for c in result["created"]], [n for n, _ in ARTS])
        self.assertNotIn("error", result)
        for args, _ in gh.calls:
            self.assertIn("X-GitHub-Api-Version: " + api.API_VERSION, args)

    def test_open_issue_with_the_same_title_stops_before_any_write(self):
        gh = FakeGh(open_titles=["other", MANIFEST["title"]])
        result, _ = self.run_with(gh)
        self.assertEqual(gh.writes(), [])
        self.assertEqual(result["issue"], 8)
        self.assertIn("--issue 8", result["rerun"])
        result, _ = self.run_with(FakeGh(open_titles=[MANIFEST["title"]]), allow_new=True)
        self.assertEqual(result["issue"], 42)

    def test_rate_limit_is_retried_after_a_pause(self):
        gh = FakeGh(fail={2: "HTTP 429: Too Many Requests"})
        result, sleep = self.run_with(gh)
        self.assertEqual(len(result["created"]), 3)
        sleep.assert_called_once_with(api.RETRIES[0])

    def test_other_errors_stop_with_what_was_made_and_the_rerun(self):
        gh = FakeGh(fail={3: "HTTP 422: name is invalid"})
        result, sleep = self.run_with(gh)
        self.assertEqual([c["name"] for c in result["created"]], ["1. Target list"])
        self.assertEqual(result["failed_on"], "2.1 PR checklist - shop-api - BE")
        self.assertIn("--issue 42", result["rerun"])
        sleep.assert_not_called()
        self.assertFalse([w for w in gh.writes() if w[0] == "PATCH"])

    def test_failed_body_links_still_report_the_issue_and_its_artifacts(self):
        gh = FakeGh(fail={5: "HTTP 502"})
        result, _ = self.run_with(gh)
        self.assertEqual((result["issue"], len(result["created"])), (42, 3))
        self.assertIn("body links failed", result["error"])
        self.assertIn("--issue 42", result["rerun"])

    def test_rate_limit_that_never_clears_gives_up(self):
        gh = FakeGh(fail={n: "HTTP 429" for n in range(2, 10)})
        result, sleep = self.run_with(gh)
        self.assertEqual(sleep.call_count, len(api.RETRIES))
        self.assertIn("error", result)

    def test_existing_issue_gets_only_the_missing_artifacts_and_its_body_links(self):
        gh = FakeGh(existing=["1. Target list", "3. Production deploy"])
        result, _ = self.run_with(gh, number=42)
        posts = [w for w in gh.writes() if w[0] == "POST"]
        self.assertEqual(posts, [("POST", "repos/acme/ops/issues/42/artifacts",
                                  {"name": "2.1 PR checklist - shop-api - BE", "body": "b"})])
        patched = [w for w in gh.writes() if w[0] == "PATCH"][0][2]["body"]
        self.assertIn("- [1. Target list](a/1)", patched)
        self.assertIn("- [2.1 PR checklist - shop-api - BE](https://github.com/acme/ops/issues/42/artifacts/1)", patched)
        self.assertEqual(result["already_there"], ["1. Target list", "3. Production deploy"])

    def test_existing_issue_with_an_edited_body_keeps_it_and_warns_on_another_title(self):
        gh = FakeGh(existing=[n for n, _ in ARTS], body="edited by hand", title="Release next week")
        result, _ = self.run_with(gh, number=42)
        self.assertEqual(gh.writes(), [])
        self.assertIn("left as it is", result["body"])
        self.assertIn("Release next week", result["warning"])

    def test_refresh_rewrites_an_unticked_artifact_and_fills_the_round_one_body(self):
        round_one = ("| Repo | Side | Release PR | Version |\n|---|---|---|---|\n"
                     "| acme/shop-api | BE | pending | pending |\n\nOwner: Ann\n- [1. Target list](a/1)\n")
        manifest = dict(MANIFEST, release_rows=["| acme/shop-api | BE | acme/shop-api#50 | v8.17.4 |"])
        gh = FakeGh(existing=["1. Target list"], body=round_one, art_bodies={1: "- [ ] planned"})
        with mock.patch.object(api, "run_gh", gh):
            result = create.run(manifest, BODY, ARTS, number=42, refresh=True)
        writes = gh.writes()
        self.assertEqual(writes[0], ("PATCH", "repos/acme/ops/issues/42/artifacts/1", {"body": "a"}))
        self.assertEqual([w[2]["name"] for w in writes if w[0] == "POST"], [n for n, _ in ARTS[1:]])
        body = writes[-1][2]["body"]
        self.assertIn("| acme/shop-api | BE | acme/shop-api#50 | v8.17.4 |", body)
        self.assertNotIn("pending", body)
        self.assertIn("Owner: Ann", body)
        self.assertLess(body.index("- [1. Target list](a/1)"), body.index("- [2.1 PR checklist - shop-api - BE]("))
        self.assertLess(body.index("- [2.1 PR checklist"), body.index("- [3. Production deploy]("))
        self.assertEqual(result["refreshed"], ["1. Target list"])

    def test_refresh_leaves_a_ticked_or_unchanged_artifact(self):
        gh = FakeGh(existing=["1. Target list", "2.1 PR checklist - shop-api - BE"],
                    art_bodies={1: "- [x] migration run", 2: "b\n"})
        with mock.patch.object(api, "run_gh", gh):
            result = create.run(MANIFEST, BODY, ARTS, number=42, refresh=True)
        self.assertFalse([w for w in gh.writes() if "/artifacts/" in w[1]])
        self.assertEqual(result["not_refreshed"], [
            {"name": "1. Target list", "reason": "a ticked box is not in the new text: migration run"}])
        self.assertEqual(result["refreshed"], [])

    def test_refresh_keeps_a_ticked_box_whose_line_is_unchanged(self):
        arts = [("1. Target list", "- [ ] **1.** acme/ops#1 — none\n- [ ] **2.** acme/ops#5 — none\n")]
        gh = FakeGh(existing=["1. Target list"], art_bodies={1: "- [x] **1.** acme/ops#1 — none\n"})
        with mock.patch.object(api, "run_gh", gh):
            result = create.run(MANIFEST, BODY, arts, number=42, refresh=True)
        patch = [w for w in gh.writes() if "/artifacts/" in w[1]][0][2]["body"]
        self.assertEqual(patch, "- [x] **1.** acme/ops#1 — none\n- [ ] **2.** acme/ops#5 — none\n")
        self.assertEqual(result["refreshed"], ["1. Target list"])

    def test_carry_ticks_keeps_the_review_notes_under_their_box(self):
        old = "- [x] **A** ok\n- [ ] **B** ok\n  - NG: broken at x.rb:1\n"
        self.assertEqual(create.carry_ticks(old, "- [ ] **A** ok\n- [ ] **B** ok\n- [ ] **C** new\n"),
                         old + "- [ ] **C** new\n")

    def test_get_artifact_reads_the_nested_and_the_flat_response(self):
        flat = {"number": 1, "name": "A", "body": "text"}
        for response in (flat, {"artifact": flat, "versions": []}):
            with mock.patch.object(api, "_call", return_value=response):
                self.assertEqual(api.get_artifact("acme/ops", 42, 1), flat)

    def test_an_artifact_without_a_body_stops_the_refresh_before_any_write(self):
        for response in ({"artifact": {"number": 1, "name": "1. Target list"}}, {"number": 1}, None):
            gh = FakeGh(existing=["1. Target list"])
            real = api._call
            call = lambda method, path, payload=None: response if path.endswith("/artifacts/1") else real(method, path, payload)
            with mock.patch.object(api, "run_gh", gh), mock.patch.object(api, "_call", call):
                with self.assertRaises(create.GhError):
                    create.run(MANIFEST, BODY, ARTS, number=42, refresh=True)
            self.assertEqual(gh.writes(), [])

    def test_refresh_dry_run_says_what_it_would_rewrite(self):
        gh = FakeGh(existing=["1. Target list"], art_bodies={1: "- [ ] planned"})
        with mock.patch.object(api, "run_gh", gh):
            result = create.run(MANIFEST, BODY, ARTS, number=42, dry_run=True, refresh=True)
        self.assertEqual(gh.writes(), [])
        self.assertEqual(result["would_refresh"], ["1. Target list"])

    def test_dry_run_writes_nothing(self):
        gh = FakeGh(existing=["1. Target list"])
        result, _ = self.run_with(gh, number=42, dry_run=True)
        self.assertEqual(gh.writes(), [])
        self.assertEqual(result["would_create"], ["2.1 PR checklist - shop-api - BE", "3. Production deploy"])


if __name__ == "__main__":
    unittest.main()
