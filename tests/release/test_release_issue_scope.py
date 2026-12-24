"""create-release-issue: reading the scope and deciding what is in the release."""
import importlib.util
import os
import unittest
from unittest import mock

from helpers import multi_repo_settings, script_dir, use_scripts

use_scripts("create-release-issue")
import release_issue_github as gh  # noqa: E402
import release_scope as rs  # noqa: E402
import scope_refs  # noqa: E402

spec = importlib.util.spec_from_file_location(
    "collect_release_issue", os.path.join(script_dir("create-release-issue"), "collect-release-issue-context.py"))
collector = importlib.util.module_from_spec(spec)
spec.loader.exec_module(collector)
CFG = multi_repo_settings()
SCOPE = """Release day: 2026-12-10.

### Schedule

- 12/4: open the PRs
  - #900 is not part of the release
- release PRs: acme/shop-api#50, acme/shop-web#60

### shop-api

- [ ] acme/shop-api#11 -> acme/shop-api#12 (migration)
  - #1
  - #2
- [x] acme/shop-api#13
  - #1
- [ ] acme/shop-api#14 (bump a gem, no issue)

### Deferred to 12/17

- #3 waits
"""


def issue(title="Fix", milestone=None):
    return {"kind": "issue", "title": title, "state": "OPEN", "url": "u", "milestone": milestone}


def pr(head="feat", base="develop", files=(), body="", truncated=False):
    return {"kind": "pr", "title": "PR " + head, "state": "MERGED", "url": "u", "merged": True, "draft": False,
            "base": base, "head": head, "body": body, "files": list(files), "files_truncated": truncated}


class RefsTest(unittest.TestCase):
    def test_bare_qualified_and_url_refs_in_order_without_duplicates(self):
        text = "see #4, acme/shop-api#5 and https://github.com/acme/blog-api/pull/6 then #4 again"
        self.assertEqual(scope_refs.refs_in(text, "acme/ops"),
                         ["acme/ops#4", "acme/shop-api#5", "acme/blog-api#6"])

    def test_ref_right_after_non_ascii_text_keeps_its_repo_name(self):
        text = "公式サイトのacme/shop-web#7と一緒"
        self.assertEqual(scope_refs.refs_in(text, "acme/ops"), ["acme/shop-web#7"])

    def test_link_label_is_not_a_ref_of_the_scope_repo(self):
        self.assertEqual(scope_refs.refs_in("- [ ] [#12](https://github.com/other/repo/issues/12)", "acme/ops"),
                         ["other/repo#12"])

    def test_anchor_and_heading_hashes_are_not_refs(self):
        self.assertEqual(scope_refs.refs_in("## 2. Item, color #fff, page#top, x##9", "acme/ops"), [])

    def test_repo_and_issue_inputs(self):
        self.assertEqual(scope_refs.parse_repo("https://github.com/acme/ops/"), "acme/ops")
        self.assertEqual(scope_refs.parse_repo("acme/ops.git"), "acme/ops")
        self.assertEqual(scope_refs.parse_ref("https://github.com/acme/ops/issues/42"), "acme/ops#42")
        for bad in ("ops", "https://gitlab.com/a/b/c"):
            with self.assertRaises(ValueError):
                scope_refs.parse_repo(bad)
        for bad in ("#42", "acme/ops", "acme/ops#1 acme/ops#2"):
            with self.assertRaises(ValueError):
                scope_refs.parse_ref(bad)

    def test_only_task_items_count_with_their_sub_lines(self):
        items = scope_refs.task_items(SCOPE, "acme/ops")
        self.assertEqual([i["refs"] for i in items], [
            ["acme/shop-api#11", "acme/shop-api#12", "acme/ops#1", "acme/ops#2"],
            ["acme/shop-api#13", "acme/ops#1"], ["acme/shop-api#14"]])
        self.assertEqual({i["section"] for i in items}, {"shop-api"})

    def test_checked_item_still_counts_and_is_warned(self):
        items = scope_refs.task_items(SCOPE, "acme/ops")
        self.assertEqual([i["checked"] for i in items], [False, True, False])
        warnings = scope_refs.item_warnings(items)
        self.assertEqual(len(warnings), 1)
        self.assertIn("acme/shop-api#13", warnings[0])
        self.assertIn("checked", warnings[0])

    def test_bare_ref_in_a_note_is_not_a_ref(self):
        body = ("- [ ] acme/infra#7 → acme/infra#8(ALLe、#7の上に積んだPR)\n"
                "  - #53 IAM: trim roles(#60: a PR already open before)\n"
                "- [X] acme/web#8 (hotfix, acme/web#9, https://github.com/acme/web/pull/10)\n")
        items = scope_refs.task_items(body, "acme/ops")
        self.assertEqual(items[0]["refs"], ["acme/infra#7", "acme/infra#8", "acme/ops#53"])
        self.assertEqual(items[1]["refs"], ["acme/web#8", "acme/web#9", "acme/web#10"])
        self.assertEqual([w.split(":")[0] for w in scope_refs.item_warnings(items)], ["acme/web#8"])

    def test_scope_mentions_skip_bare_refs_in_notes(self):
        body = "- container PRs (home #3734, villa acme/villa#1049) deploy with the worker\n- release PR: #50\n"
        self.assertEqual(scope_refs.scope_mentions(body, "acme/ops"), ["acme/villa#1049", "acme/ops#50"])

    def test_bare_ref_outside_a_note_still_counts(self):
        items = scope_refs.task_items("- [ ] acme/shop-api#11\n  - #1 (migration)\n", "acme/ops")
        self.assertEqual(items[0]["refs"], ["acme/shop-api#11", "acme/ops#1"])
        self.assertEqual(scope_refs.item_warnings(items), [])

    def test_date_candidates_keep_the_order_of_the_texts(self):
        found = scope_refs.date_candidates(["Weekly release (20261210)", "Release 20261217", "on 2026/12/10, 2026-13-01"])
        self.assertEqual(found, ["2026-12-10", "2026-12-17"])


class ReleaseTest(unittest.TestCase):
    def fetched(self):
        return {"acme/shop-api#50": pr("release_v8.17.4", "master", body=(
                    "## Included PRs\n- #11 a\n- #12 b\n- acme/shop-api#13 c\n\n### Not included\n- #14 d\n\n"
                    "## Deploy notes\n<!-- order -->\n1. Run #11 first\n\n## DB migration & rollback\nRedeploy 8.17.3")),
                "acme/shop-api#51": pr("release_v8.18.0", "master"),
                "acme/shop-web#60": pr("release_v1.2.2", "master", body="## Included PRs\n- #61"),
                "acme/shop-web#61": pr("feat-61"),
                "acme/shop-api#11": pr("feat-11", files=["db/migrate/1_add.rb", "app/x.rb"]),
                "acme/shop-api#12": pr("feat-12", files=["lib/tasks/fill.rake"], truncated=True),
                "acme/shop-api#13": pr("feat-13"), "acme/shop-api#14": pr("feat-14"),
                "acme/shop-api#15": pr("feature.weekly-20261210", "staging"),
                "acme/shop-api#16": dict(pr("feat-16"), state="OPEN", merged=False),
                "acme/ops#1": issue("Fix login #9"), "acme/ops#2": issue(), "acme/ops#3": issue()}

    def test_mentioned_release_pr_wins_over_a_newer_open_one(self):
        chosen, warnings = rs.pick_release_prs(CFG, self.fetched(), ["acme/shop-api#50", "acme/shop-api#11"],
                                               ["acme/shop-api#51", "acme/shop-web#60"])
        self.assertEqual(chosen, {"acme/shop-api": "acme/shop-api#50", "acme/shop-web": "acme/shop-web#60"})
        self.assertEqual(warnings, [])

    def test_two_mentioned_release_prs_keep_the_highest_and_warn(self):
        chosen, warnings = rs.pick_release_prs(CFG, self.fetched(), ["acme/shop-api#50", "acme/shop-api#51"], [])
        self.assertEqual(chosen["acme/shop-api"], "acme/shop-api#51")
        self.assertEqual(len(warnings), 1)

    def test_release_info_reads_the_sections_of_the_body(self):
        info = rs.release_info(CFG, "acme/shop-api#50", self.fetched()["acme/shop-api#50"])
        self.assertEqual(info["included"], ["acme/shop-api#11", "acme/shop-api#12", "acme/shop-api#13"])
        self.assertEqual((info["version"], info["key"], info["side"]), ("v8.17.4", "shop-api", "be"))
        self.assertEqual(info["deploy"], "1. Run #11 first")
        self.assertEqual(info["rollback"], "Redeploy 8.17.3")
        self.assertEqual(rs.release_info(CFG, "acme/shop-web#60", self.fetched()["acme/shop-web#60"])
                         ["missing_sections"], ["deploy", "rollback"])

    def rows(self):
        fetched = self.fetched()
        items = scope_refs.task_items(SCOPE, "acme/ops") + [{"section": None, "refs": ["acme/ops#3", "acme/shop-api#15"]},
                                                         {"section": None, "refs": ["acme/ops#2", "acme/shop-api#16"]}]
        release = {"acme/shop-api": rs.release_info(CFG, "acme/shop-api#50", fetched["acme/shop-api#50"])}
        rows = rs.build_rows(items, fetched, skip={"acme/shop-api#50"})
        return {r["key"]: r for r in rs.classify(CFG, rows, release, fetched)}

    def test_an_issue_in_two_items_is_one_row_with_all_their_prs(self):
        rows = self.rows()
        self.assertEqual(list(rows), ["acme/ops#1", "acme/ops#2", "acme/shop-api#14", "acme/ops#3"])
        self.assertEqual(rows["acme/ops#1"]["related"], ["acme/shop-api#11", "acme/shop-api#12", "acme/shop-api#13"])
        self.assertEqual(rows["acme/ops#1"]["prs_open_outside"], [])
        self.assertEqual(rows["acme/ops#2"]["prs_open_outside"], ["acme/shop-api#16"])

    def test_in_release_from_included_prs_and_migrations_from_files(self):
        rows = self.rows()
        one = rows["acme/ops#1"]
        self.assertTrue(one["in_release"])
        self.assertEqual(one["sides"], ["be"])
        self.assertEqual(one["migrations"], {"acme/shop-api#11": ["db/migrate/1_add.rb"],
                                             "acme/shop-api#12": ["lib/tasks/fill.rake"]})
        self.assertEqual(one["files_truncated"], ["acme/shop-api#12"])

    def test_infra_prs_are_kept_apart_and_never_decide_the_release(self):
        fetched = dict(self.fetched(), **{"acme/infra#70": pr("infra-70"),
                                          "acme/infra#71": dict(pr("infra-71"), state="OPEN", merged=False)})
        cfg = dict(CFG, issue=dict(CFG["issue"], infra_repos=["acme/infra"]))
        items = [{"section": None, "refs": ["acme/ops#1", "acme/shop-api#11", "acme/infra#71"]},
                 {"section": None, "refs": ["acme/ops#3", "acme/infra#70"]}]
        release = {"acme/shop-api": rs.release_info(cfg, "acme/shop-api#50", fetched["acme/shop-api#50"])}
        rows = {r["key"]: r for r in rs.classify(cfg, rs.build_rows(items, fetched, skip=set()), release, fetched)}
        one, three = rows["acme/ops#1"], rows["acme/ops#3"]
        self.assertEqual(one["prs_infra"], [{"pr": "acme/infra#71", "state": "OPEN"}])
        self.assertEqual((one["in_release"], one["sides"], one["prs_open_outside"]), (True, ["be"], []))
        self.assertEqual(three["prs_infra"], [{"pr": "acme/infra#70", "state": "MERGED"}])
        self.assertEqual((three["in_release"], three["prs_other"], three["migrations"]), (False, [], {}))

    def test_pr_without_issue_is_its_own_row_and_container_prs_do_not_count(self):
        rows = self.rows()
        self.assertFalse(rows["acme/shop-api#14"]["in_release"])
        self.assertEqual(rows["acme/shop-api#14"]["prs_other"], ["acme/shop-api#14"])
        self.assertEqual(rows["acme/ops#3"]["prs_in_release"] + rows["acme/ops#3"]["prs_other"], [])
        self.assertEqual(rows["acme/ops#3"]["sides"], [])


class IssueFromPrBodyTest(unittest.TestCase):
    """PR body `Refs` -> issue -> its [Story] sub-issues."""

    def rows(self, refs, bodies):
        fetched = {"acme/ops#%d" % n: issue() for n in (1, 2, 3)}
        fetched.update({p: pr("feat", body=b) for p, b in bodies.items()})
        items = [{"section": None, "refs": refs}]
        rows = rs.build_rows(items, fetched, set(), rs.body_refs(CFG, items, fetched, set()))
        return {r["key"]: r["related"] for r in rows}, rs.replaced_warnings(items, fetched, rows)

    def test_only_refs_lines_count(self):
        for body, want in (("Fix #5\n\nRefs #6", ["acme/api#6"]),
                           ("**Refs**: https://github.com/acme/ops/issues/7, acme/ops#8", ["acme/ops#7", "acme/ops#8"]),
                           ("## Refs\n\n- #6\n- #7\n\n## Test\n- #9", ["acme/api#6", "acme/api#7"]),
                           ("Refs:\nnone\n#9", []), ("Refsheet #4, see refs #5", [])):
            self.assertEqual(scope_refs.refs_line_refs(body, "acme/api"), want, body)

    def test_refs_inside_a_sentence_take_only_what_follows_the_word(self):
        url = "https://github.com/acme/ops/issues/7"
        for body, want in (
                ("Adds X after #60. Refs acme/ops#6 (follow-up of acme/web#61, #62).", ["acme/ops#6"]),
                ("Adds X, refs: %s and acme/ops#8; see acme/web#9" % url, ["acme/ops#7", "acme/ops#8"]),
                ("Adds X. **Refs** [#7](%s), then acme/web#9" % url, ["acme/ops#7"]),
                ("A. Refs acme/ops#6. B. Refs acme/ops#7.", ["acme/ops#6", "acme/ops#7"]),
                ("対応。Refs acme/ops#6、acme/ops#8(#62の続き)", ["acme/ops#6", "acme/ops#8"]),
                ("Cleans the refs of acme/web#9", [])):
            self.assertEqual(scope_refs.refs_line_refs(body, "acme/api"), want, body)

    def test_a_note_on_a_refs_line_is_not_a_ref(self):
        for body, want in (("Refs acme/ops#6 (see #60, acme/web#61)", ["acme/ops#6"]),
                           ("Refs [#7](https://github.com/acme/ops/issues/7) (see #60)", ["acme/ops#7"]),
                           ("Refs (#6)", ["acme/api#6"])):
            self.assertEqual(scope_refs.refs_line_refs(body, "acme/api"), want, body)

    def test_refs_in_an_html_comment_do_not_count(self):
        self.assertEqual(gh.refs_lines("acme/api#1", pr(body="<!--\nRefs #6\n-->\nRefs #7")), ["acme/api#7"])

    def test_pr_without_scope_issue_goes_to_the_issue_of_its_body(self):
        rows, warnings = self.rows(["acme/api#11", "acme/web#21"], {"acme/api#11": "Refs acme/ops#1", "acme/web#21": ""})
        self.assertEqual((rows["acme/ops#1"], warnings), (["acme/api#11", "acme/web#21"], []))

    def test_refs_win_over_the_scope_issue_which_is_warned(self):
        rows, warnings = self.rows(["acme/ops#2", "acme/api#11"], {"acme/api#11": "Refs acme/ops#1"})
        self.assertEqual(rows, {"acme/ops#1": ["acme/api#11"]})
        self.assertEqual(len(warnings), 1)
        self.assertIn("acme/ops#2", warnings[0])

    def test_pr_without_refs_keeps_the_scope_issue(self):
        rows, warnings = self.rows(["acme/ops#2", "acme/api#11", "acme/web#21"],
                                   {"acme/api#11": "Refs acme/ops#1", "acme/web#21": ""})
        self.assertEqual(rows, {"acme/ops#2": ["acme/web#21"], "acme/ops#1": ["acme/api#11"]})
        self.assertEqual(warnings, [])

    def test_stories_are_the_sub_issues_with_the_prefix(self):
        sub = lambda n, title: {"number": n, "title": title, "repository": {"nameWithOwner": "acme/plan"}}
        data = {"r0": {"issue": {"subIssues": {"nodes": [sub(8, "[STORY] Log in"), sub(7, "[story] Out"), sub(9, "[Task] x [Story]")]}}},
                "r1": None}
        with mock.patch.object(gh, "graphql", return_value=data):
            found = gh.stories_of(["acme/ops#1", "acme/ops#2"])
        self.assertEqual(found, {"acme/ops#1": [{"ref": "acme/plan#8", "title": "[STORY] Log in"},
                                                {"ref": "acme/plan#7", "title": "[story] Out"}], "acme/ops#2": []})

    def test_stories_by_title_name_the_issue_in_the_repo_searched(self):
        found = [{"number": n, "title": t} for n, t in (
            (8, "[Story] Log in (api#1)"), (9, "[STORY] Log out (acme/api#1, api#2)"), (10, "[Task] Table (api#1)"),
            (11, "[Story] Other (api#12)"), (12, "[Story] Other owner (foo/api#1)"), (13, "[Story] my-api#1"))]
        with mock.patch.object(gh, "gh_json", return_value=found) as call:
            stories, cut = gh.stories_by_title("acme/plan", ["acme/api#1", "acme/api#2", "acme/api#3"])
        self.assertEqual({k: [s["ref"] for s in v] for k, v in stories.items()}, {
            "acme/api#1": ["acme/plan#8", "acme/plan#9"], "acme/api#2": ["acme/plan#9"], "acme/api#3": []})
        self.assertFalse(cut)
        call.assert_called_once()

    def test_issue_is_found_only_when_a_pr_names_it_or_the_user_gave_it(self):
        fetched = {"acme/api#11": pr(body="Refs acme/ops#1"), "acme/api#12": pr(body="see acme/ops#2")}
        rows = [{"key": k, "kind": kind, "related": rel, "in_release": True} for k, kind, rel in (
            ("acme/ops#1", "issue", ["acme/api#11"]), ("acme/ops#2", "issue", ["acme/api#12"]), ("acme/api#12", "pr", []))]
        rs.mark_issue_found(rows, fetched, given=False)
        self.assertEqual([r["issue_found"] for r in rows], [True, False, False])
        self.assertIn("2 rows", rs.no_refs_warnings(rows)[0])
        rs.mark_issue_found(rows, fetched, given=True)
        self.assertEqual([r["issue_found"] for r in rows], [True, True, False])


class PlannedTest(unittest.TestCase):
    """Round 1: no release PR is open yet, so every PR written in the scope is planned."""

    def test_every_scope_pr_is_planned_by_its_repo_and_cross_references_are_not(self):
        fetched = dict(ReleaseTest().fetched(), **{
            "acme/infra#70": pr("infra-70"), "acme/shop-api#17": dict(pr("feat-17"), state="CLOSED", merged=False),
            "acme/shop-web#22": pr("feat-22")})
        cfg = dict(CFG, issue=dict(CFG["issue"], infra_repos=["acme/infra"]))
        items = [{"section": None, "refs": ["acme/ops#1", "acme/shop-api#11", "acme/shop-web#61", "acme/infra#70"]},
                 {"section": None, "refs": ["acme/ops#2", "acme/shop-api#15", "acme/shop-api#17"]},
                 {"section": None, "refs": ["acme/shop-api#14"]}]
        rows = rs.build_rows(items, fetched, skip=set())
        planned = rs.planned_release(cfg, rows, fetched)
        self.assertEqual(sorted(planned), ["acme/shop-api", "acme/shop-web"])
        self.assertEqual(planned["acme/shop-api"]["included"], ["acme/shop-api#11", "acme/shop-api#14"])
        self.assertEqual((planned["acme/shop-api"]["pr"], planned["acme/shop-api"]["state"],
                          planned["acme/shop-api"]["side"]), (None, "PLANNED", "be"))
        rows[0]["related"].append("acme/shop-web#22")  # a cross-referencing PR, added after the plan
        by_key = {r["key"]: r for r in rs.classify(cfg, rows, planned, fetched)}
        self.assertEqual(by_key["acme/ops#1"]["sides"], ["be", "fe"])
        self.assertEqual(by_key["acme/ops#1"]["prs_open_outside"], [])
        self.assertEqual(by_key["acme/ops#1"]["prs_other"], ["acme/shop-web#22"])
        self.assertFalse(by_key["acme/ops#2"]["in_release"])
        self.assertTrue(by_key["acme/shop-api#14"]["in_release"])


class NoPrTest(unittest.TestCase):
    """An issue of the scope with no PR yet (a container PR does not count)."""

    def rows(self):
        return ReleaseTest().rows()

    def test_only_rows_without_any_pr_count_as_no_pr(self):
        rows = self.rows()
        self.assertEqual([k for k, r in rows.items() if r["no_pr"]], ["acme/ops#3"])

    def test_round_one_lists_them_as_planned_with_no_pr(self):
        warnings = rs.no_pr_warnings(list(self.rows().values()), planned=True)
        self.assertEqual(len(warnings), 1)
        self.assertIn("acme/ops#3", warnings[0])
        self.assertIn("Planned, no PR yet", warnings[0])

    def test_round_two_says_they_are_not_in_this_release(self):
        warnings = rs.no_pr_warnings(list(self.rows().values()), planned=False)
        self.assertEqual(len(warnings), 1)
        self.assertIn("acme/ops#3", warnings[0])
        self.assertIn("not in this release", warnings[0])

    def test_a_pr_the_gh_login_cannot_read_is_not_no_pr(self):
        fetched = dict(ReleaseTest().fetched(), **{"acme/infra#60": None})
        items = [{"section": None, "refs": ["acme/ops#2", "acme/infra#60"]}]
        rows = rs.classify(CFG, rs.build_rows(items, fetched, skip=set()), {}, fetched)
        self.assertEqual((rows[0]["unread"], rows[0]["no_pr"]), (["acme/infra#60"], False))
        self.assertEqual(rs.no_pr_warnings(rows, planned=True), [])

    def test_no_warning_when_every_row_has_a_pr(self):
        rows = [r for r in self.rows().values() if not r["no_pr"]]
        self.assertEqual(rs.no_pr_warnings(rows, planned=True), [])


class ReleasePrsOfTheIssueTest(unittest.TestCase):
    """A re-run with --issue: the release PRs may be merged by now."""

    BODY = ("| Release date | 2026-12-10 |\n\n| Repo | Side | Release PR | Version |\n|---|---|---|---|\n"
            "| acme/shop-api | BE | acme/shop-api#50 | v8.17.4 |\n| acme/shop-web | FE | pending | pending |\n"
            "- see acme/shop-web#9\n")

    def test_the_table_of_the_issue_body_names_the_release_prs(self):
        self.assertEqual(scope_refs.release_table_refs(self.BODY), ["acme/shop-api#50"])
        self.assertEqual(scope_refs.release_table_refs("edited by hand, acme/shop-api#50"), [])

    def test_earlier_groups_win(self):
        fetched = {"acme/shop-api#50": pr("release_v1.0.0", "master"), "acme/shop-api#51": dict(pr("release_v1.1.0", "master"), state="OPEN"),
                   "acme/shop-web#61": dict(pr("release_v2.0.1", "master"), state="OPEN")}
        chosen, _ = rs.pick_release_prs(CFG, fetched, [], ["acme/shop-api#50"], [],
                                        ["acme/shop-api#51", "acme/shop-web#61"])
        self.assertEqual(chosen, {"acme/shop-api": "acme/shop-api#50", "acme/shop-web": "acme/shop-web#61"})

    def test_merged_release_prs_are_those_merged_since_the_issue_was_created(self):
        found = [{"number": 50, "headRefName": "release_v1.0.0", "mergedAt": "2026-12-10T01:00:00Z"},
                 {"number": 49, "headRefName": "release_v0.9.0", "mergedAt": "2026-12-01T01:00:00Z"},
                 {"number": 48, "headRefName": "fix", "mergedAt": "2026-12-10T01:00:00Z"}]
        with mock.patch.object(gh, "gh_json", return_value=found):
            self.assertEqual(gh.merged_release_prs(CFG, "acme/shop-api", "2026-12-05T00:00:00Z"), ["acme/shop-api#50"])


class CollectRerunTest(unittest.TestCase):
    """collect() from a scope issue and --issue only, with the GitHub reads faked."""

    def collect(self, body, merged=(), infra=(), scope="- [ ] acme/ops#1 acme/shop-api#11\n- [ ] acme/ops#2 acme/tf#7\n",
                unread=(), closed=(), **kwargs):
        data = {"acme/ops#42": issue("Scope"), "acme/ops#1": issue(), "acme/ops#2": issue(),
                "acme/shop-api#11": pr("feat-11", body="Refs acme/ops#1"),
                "acme/tf#7": pr("tf-7", "main", body="Refs acme/ops#2"),
                "acme/shop-api#50": pr("release_v8.17.4", "master", body="## Included PRs\n- #11\n## Deploy\nx\n## Rollback\nx")}
        for ref in unread:
            data[ref] = None
        for ref in closed:
            data[ref] = dict(data[ref], state="CLOSED")
        bodies = {"acme/ops#42": {"body": scope}, "acme/ops#90": {"body": body, "created_at": "2026-12-05T00:00:00Z"}}
        cfg = dict(CFG, issue=dict(CFG["issue"], infra_repos=list(infra)))
        with mock.patch.multiple(gh, fetch_refs=lambda refs: {r: data.get(r) for r in refs},
                                 open_release_prs=lambda cfg, repo: [], stories_of=lambda refs: {},
                                 merged_release_prs=lambda cfg, repo, since: [r for r in merged if r.startswith(repo + "#")],
                                 stories_by_title=lambda repo, refs: ({}, False),
                                 cross_referencing_prs=lambda refs: ({}, []), private_repos=lambda repos: {}), \
                mock.patch.object(collector, "issue_json", lambda ref: bodies[ref]):
            return collector.collect(cfg, "acme/ops", ["acme/ops#42"], **kwargs)

    def test_merged_release_prs_come_from_the_issue_table(self):
        found = self.collect("| acme/shop-api | BE | acme/shop-api#50 | v8.17.4 |\n", issue=90)
        self.assertFalse(found["planned"])
        self.assertEqual(found["release"]["acme/shop-api"]["pr"], "acme/shop-api#50")

    def test_a_table_pr_closed_unmerged_is_not_used(self):
        found = self.collect("| acme/shop-api | BE | acme/shop-api#50 | v8.17.4 |\n", closed=["acme/shop-api#50"], issue=90)
        self.assertEqual(found["planned"], True)

    def test_a_pending_table_names_the_merged_release_pr_and_leaves_the_choice_to_the_user(self):
        pending = "| acme/shop-api | BE | pending | pending |\n"
        found = self.collect(pending, merged=["acme/shop-api#50"], issue=90)
        hint = [w for w in found["warnings"] if "--release-pr acme/shop-api#50" in w]
        self.assertEqual((len(hint), found["planned"]), (1, True))
        self.assertFalse([w for w in found["warnings"] if "round 1 creates" in w])
        found = self.collect(pending, merged=["acme/shop-api#50"], issue=90, release_prs=["acme/shop-api#50"])
        self.assertEqual((found["planned"], found["release"]["acme/shop-api"]["state"]), (False, "MERGED"))

    def test_a_release_pr_given_by_hand_must_be_one(self):
        with self.assertRaises(ValueError):
            self.collect("", release_prs=["acme/shop-api#11"])

    def test_a_repo_that_is_neither_target_nor_infra_is_asked_about(self):
        for unread in ((), ("acme/tf#7",)):
            found = self.collect("", unread=unread)
            self.assertEqual(len([w for w in found["warnings"] if w.startswith("acme/tf ") and "infra_repos" in w]), 1, unread)
        found = self.collect("", infra=["acme/tf"])
        self.assertFalse([w for w in found["warnings"] if "infra_repos" in w])

    def test_an_issue_with_infra_prs_only_is_flagged_and_stays_out_of_the_release(self):
        found = self.collect("", infra=["acme/tf"], release_prs=["acme/shop-api#50"])
        rows = {r["key"]: r for r in found["rows"]}
        self.assertEqual((rows["acme/ops#2"]["infra_only"], rows["acme/ops#2"]["in_release"]), (True, False))
        self.assertFalse(rows["acme/ops#1"]["infra_only"])


class SitesTest(unittest.TestCase):
    def release(self, *keys):
        return {CFG["targets"][k]["repo"]: {"key": k, "side": CFG["targets"][k]["side"]} for k in keys}

    def test_each_fe_site_lists_the_api_of_its_product_even_when_shared(self):
        sites = rs.build_sites(CFG, self.release("shop-api", "shop-as", "shop-fc", "blog-api"))
        self.assertEqual(sites, [
            {"name": "shop-as", "fe": "acme/shop-web", "be": ["acme/shop-api"]},
            {"name": "shop-fc", "fe": "acme/shop-fan", "be": ["acme/shop-api"]},
            {"name": "blog-api", "fe": None, "be": ["acme/blog-api"], "unknown_side": None}])

    def test_repo_outside_the_targets_is_a_site_with_unknown_side(self):
        release = dict(self.release("blog-as"), **{"acme/tool": {"key": None, "side": None}})
        sites = rs.build_sites(CFG, release)
        self.assertEqual(sites[0], {"name": "blog-as", "fe": "acme/blog-web", "be": []})
        self.assertEqual(sites[1]["unknown_side"], "acme/tool")


if __name__ == "__main__":
    unittest.main()
