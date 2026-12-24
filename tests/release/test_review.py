import importlib.util
import os
import tempfile
import unittest
from unittest import mock

from helpers import PLUGIN_ROOT, script_dir, use_scripts

use_scripts("review-release-pr")
import diff_scanners as ds  # noqa: E402
import review_repo as rr  # noqa: E402


def load_script(name):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"),
                                                  os.path.join(script_dir("review-release-pr"), name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


render = load_script("render-checklist")
update = load_script("update-pr-checklist")
issue = load_script("update-issue-checklist")
DEFAULTS = os.path.join(PLUGIN_ROOT, "skills", "review-release-pr", "defaults")
# The item lists the scripts used before the checklists became files; a heading edit must not drift.
FE_ITEMS = ["Merge Commit Review", "Environment & Config", "Sensitive Data", "API & Integration",
            "Error Handling", "Backward Compat", "Quality Floor"]
BE_ITEMS = ["Schema Check", "Merge Commit Review", "Caching", "Race condition",
            "3rd service integration", "API Compatibility", "Safe Migrations", "Table Locking",
            "Backward Compatibility", "Queue Config", "ENV Variables", "Sensitive Data", "Policies",
            "Public Endpoints", "Quality Floor"]


class ChecklistItemsTest(unittest.TestCase):
    def test_default_checklists_keep_the_item_names(self):
        self.assertEqual(rr.checklist_items(os.path.join(DEFAULTS, "fe-checklist.md")), FE_ITEMS)
        self.assertEqual(rr.checklist_items(os.path.join(DEFAULTS, "be-checklist.md")), BE_ITEMS)

    def test_only_numbered_level_two_headings_count(self):
        fd, path = tempfile.mkstemp(suffix=".md")
        with os.fdopen(fd, "w") as handle:
            handle.write("# Title\n## Background\n### 1. Not an item\n## 1. First  \ntext\n## 2. Second\n")
        self.addCleanup(os.unlink, path)
        self.assertEqual(rr.checklist_items(path), ["First", "Second"])


class ValidateTest(unittest.TestCase):
    def test_complete_results_pass_and_keep_checklist_order(self):
        results = [{"item": "B", "result": "ng", "note": "broken  at\nx.rb:1"},
                   {"item": "A", "result": "OK", "note": "ignored"}]
        errors, rows = render.validate(["A", "B"], results)
        self.assertEqual(errors, [])
        self.assertEqual(rows, [("A", "OK", "-"), ("B", "NG", "broken at x.rb:1")])

    def test_refusals(self):
        errors, _ = render.validate(["A", "B", "C"], [
            {"item": "A", "result": "NG", "note": "-"},
            {"item": "B", "result": "maybe"},
            {"item": "B", "result": "OK"},
            {"item": "Z", "result": "OK"}])
        joined = "\n".join(errors)
        for expected in ("A: NG needs a note", "B: result must be OK or NG", "item 'B' given twice",
                         "unknown item 'Z'", "missing item 'C'"):
            self.assertIn(expected, joined)

    def test_render_escapes_pipes_and_counts(self):
        ctx = {"side": "be", "compared": "master...release_v1.0.0", "head_sha": "abcdef1234"}
        out = render.render(ctx, [("A", "OK", "-"), ("B", "NG", "a|b")])
        self.assertTrue(out.startswith("<!-- review-release-pr:start -->"))
        self.assertIn("| B | NG | a\\|b |", out)
        self.assertIn("OK 1 · NG 1", out)
        self.assertTrue(out.rstrip().endswith("<!-- review-release-pr:end -->"))


class MergeBodyTest(unittest.TestCase):
    SECTION = "<!-- review-release-pr:start -->\nnew\n<!-- review-release-pr:end -->\n"

    def test_replaces_an_existing_section_only(self):
        body = "intro\n<!-- review-release-pr:start -->\nold\n<!-- review-release-pr:end -->\ntail"
        merged, action = update.merge_body(body, self.SECTION)
        self.assertEqual(action, "replaced")
        self.assertEqual(merged, "intro\n" + self.SECTION + "tail")

    def test_appends_when_missing_or_empty(self):
        self.assertEqual(update.merge_body("intro\n", self.SECTION), ("intro\n\n" + self.SECTION, "appended"))
        self.assertEqual(update.merge_body("", self.SECTION), (self.SECTION, "appended"))


class IssueChecklistTest(unittest.TestCase):
    CTX = {"side": "be", "compared": "master...release_v1.0.0", "head_sha": "abcdef1234"}
    ARTIFACT = ("Release PR: acme/shop-api#96 (v1.0.0) · Tick = OK\n\n### Pre-release checklist (BE)\n"
                "- [ ] **A** — OK when: fine\n- [x] **B** — OK when: fine\n  - NG: old note\n"
                "- [ ] **Extra** — OK when: fine\n\n### Release checks\n- [ ] **A** — OK when: other\n")

    def write(self, pr, rows, body=ARTIFACT):
        artifacts = [{"name": "1. Target list", "number": 1},
                     {"name": "2.1 PR checklist - shop-api - BE", "number": 2, "html_url": "a/2"}]
        with mock.patch.object(issue.api, "list_artifacts", return_value=artifacts), \
                mock.patch.object(issue.api, "get_artifact", return_value={"body": body}), \
                mock.patch.object(issue.api, "update_artifact") as patch:
            result = issue.run("acme/ops", 42, "acme/shop-api", pr, render.render(self.CTX, rows))
        return result, patch

    def test_ok_is_ticked_and_ng_is_unticked_with_its_note(self):
        result, patch = self.write(96, [("A", "OK", "-"), ("B", "NG", "a|b at x.rb:1"), ("Z", "OK", "-")])
        expected = self.ARTIFACT.replace("- [ ] **A** — OK when: fine", "- [x] **A** — OK when: fine")
        expected = expected.replace("- [x] **B**", "- [ ] **B**").replace("old note", "a|b at x.rb:1")
        patch.assert_called_once_with("acme/ops", 42, 2, expected)
        self.assertEqual((result["ticked"], result["ng"], result["not_in_artifact"]), (["A"], ["B"], ["Z"]))

    def test_a_fixed_item_loses_its_note(self):
        _, patch = self.write(96, [("B", "OK", "-")])
        self.assertEqual(patch.call_args[0][3], self.ARTIFACT.replace("  - NG: old note\n", ""))

    def test_the_artifact_is_found_in_a_nested_get_response(self):
        listed = [{"name": "2.1 PR checklist - shop-api - BE", "number": 2}]
        nested = {"artifact": dict(listed[0], body=self.ARTIFACT), "versions": []}
        with mock.patch.object(issue.api, "_call", side_effect=[listed, nested]):
            self.assertEqual(issue.find_artifact("acme/ops", 42, "acme/shop-api", 96), (listed[0], self.ARTIFACT))

    def test_another_pr_or_no_matching_box_writes_nothing(self):
        for pr, rows in ((9, [("A", "OK", "-")]), (96, [("Z", "OK", "-")])):
            result, patch = self.write(pr, rows)
            self.assertIn("error", result)
            patch.assert_not_called()


class HintsByStackTest(unittest.TestCase):
    LINES = [("+", "app/controllers/a_controller.rb", 3, "skip_before_action :authenticate_user!"),
             ("+", "src/services/api.ts", 9, "await axiosApp.get('/x')"),
             ("+", "src/services/api.ts", 10, "// axiosApp.get('/commented')")]

    def test_rails_and_node_hints(self):
        self.assertEqual(list(ds.scan_hints("rails", self.LINES)), ["auth_skip"])
        node = ds.scan_hints("node", self.LINES)
        self.assertEqual([h["line"] for h in node["api_calls"]], [9])

    def test_unknown_or_missing_stack_gives_no_hints(self):
        self.assertEqual(ds.scan_hints("go", self.LINES), {})
        self.assertEqual(ds.scan_hints(None, self.LINES), {})


class FloorTest(unittest.TestCase):
    RELEASE_DIFF = "\n".join([
        "diff --git a/spec/models/order_spec.rb b/spec/models/order_spec.rb",
        "--- a/spec/models/order_spec.rb",
        "+++ b/spec/models/order_spec.rb",
        "@@ -3,4 +3,4 @@ describe Order do",
        "   it 'totals' do",
        "-    expect(order.total).to eq(10)",
        "+    pending 'rounding'",
        "   end",
    ])

    def test_release_diff_lines_and_deleted_files_feed_the_floor_scan(self):
        grouped = {"app": ["M app/models/order.rb", "D app/models/legacy.rb"],
                   "test": ["M spec/models/order_spec.rb", "D spec/models/legacy_spec.rb"], "skipped": []}
        found = ds.scan_floor([], ds.parse_diff(self.RELEASE_DIFF), grouped)
        self.assertEqual([(f["rule"], f["where"]) for f in found], [
            ("test-made-easier", "spec/models/order_spec.rb:4"),
            ("test-deleted", "spec/models/legacy_spec.rb (file deleted)"),
            ("assertion-removed", "spec/models/order_spec.rb:4 (removed 1, added 0)")])


if __name__ == "__main__":
    unittest.main()
