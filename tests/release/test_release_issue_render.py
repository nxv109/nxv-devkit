"""create-release-issue: the rendered issue and artifacts."""
import importlib.util
import os
import re
import unittest

from helpers import PLUGIN_ROOT, multi_repo_settings, script_dir, use_scripts

use_scripts("create-release-issue")
import render_links as rl  # noqa: E402
import render_operations as ops  # noqa: E402
import render_target_list as tl  # noqa: E402

spec = importlib.util.spec_from_file_location(
    "render_release_issue", os.path.join(script_dir("create-release-issue"), "render-release-issue.py"))
render = importlib.util.module_from_spec(spec)
spec.loader.exec_module(render)
CFG = multi_repo_settings()
CFG["checklists"] = dict(CFG["checklists"], be=os.path.join(PLUGIN_ROOT, "skills/review-release-pr/defaults/be-checklist.md"))


def row(key, sides, in_release=True, migrations=None, kind="issue", title="Fix #3 login", infra=()):
    prs = {"be": ["acme/shop-api#11"], "fe": ["acme/shop-web#21"]}
    inside = [p for s in sides for p in prs[s]] if in_release else []
    return {"key": key, "kind": kind, "title": title, "url": "u", "in_release": in_release, "sides": sides,
            "prs_in_release": inside, "prs_other": [] if in_release else ["acme/shop-api#19"],
            "migrations": migrations or {}, "files_truncated": [], "related": inside, "sections": [], "no_pr": False,
            "issue_found": kind == "issue", "stories": [],
            "prs_infra": [{"pr": p, "state": s} for p, s in infra]}


def release(repo, key, side, version):
    return {"pr": repo + "#50", "url": "u", "state": "OPEN", "key": key, "side": side, "version": version,
            "included": [], "deploy": "1. Deploy after #11.\n```sql\nUPDATE t SET a = 1; -- #7\n```",
            "rollback": "Redeploy 1.0.0. Do not roll back #11.", "missing_sections": []}


CONTEXT = {
    "target_repo": "acme/ops", "scope": {"ref": "acme/ops#42", "title": "t", "url": "u"},
    "rows": [row("acme/ops#1", ["be"], migrations={"acme/shop-api#11": ["db/migrate/1_add.rb"]}),
             row("acme/ops#2", ["be", "fe"], infra=[("acme/infra#70", "MERGED"), ("acme/infra#71", "OPEN")]),
             row("acme/ops#3", ["fe"]), row("acme/ops#4", [], in_release=False, infra=[("acme/infra#72", "MERGED")]), row("acme/shop-api#14", ["be"], kind="pr", title="Bump gem")],
    "release": {"acme/shop-api": release("acme/shop-api", "shop-api", "be", "v8.17.4"),
                "acme/shop-web": release("acme/shop-web", "shop-as", "fe", "v1.2.2"),
                "acme/shop-fan": release("acme/shop-fan", "shop-fc", "fe", "v1.3.5")},
    "sites": [{"name": "shop-as", "fe": "acme/shop-web", "be": ["acme/shop-api"]},
              {"name": "shop-fc", "fe": "acme/shop-fan", "be": ["acme/shop-api"]}],
    "date_candidates": [], "warnings": []}
PLAN = {"between_sites": "Site 1 goes first ({issue:acme/ops#2}).",
        "sites": [{"name": "shop-as", "label": "shop admin", "first": "fe", "why": "FE first (notes {pr:acme/shop-api#50} item 1)."},
                  {"name": "shop-fc", "first": "be", "why": "BE first: no order written in the deploy notes.",
                   "rollback_first": "be", "rollback_why": "API first (rollback notes {pr:acme/shop-api#50})."}],
        "repos": {"acme/shop-api": {"deploy_hint": "behind the feature flag", "deploy": ["migration {pr:acme/shop-api#11} done"],
                                    "finish": ["remove `OLD_BUCKET`"]}}}


class TargetListTest(unittest.TestCase):
    def setUp(self):
        self.text = tl.render(CONTEXT, "Client approval")

    def test_rows_on_both_sides_come_first_and_rows_outside_are_listed_apart(self):
        table = [l for l in self.text.splitlines() if re.match(r"\| \d+ \|", l)]
        self.assertEqual([re.search(r"mig-[a-z-]+-(\d+)\)", l).group(1) for l in table], ["2", "1", "14", "3"])
        self.assertIn("## Not in this release (1)", self.text)
        self.assertIn("[#4](https://github.com/acme/ops/issues/4) Fix acme/ops#3 login · PRs: shop-api", self.text)

    def test_infra_column_after_fe_lists_the_infra_prs_and_marks_the_unmerged(self):
        table = [l for l in self.text.splitlines() if l.startswith("|")]
        self.assertEqual(table[0], "| # | Issue | Story | Side | BE | FE | Infra | Migration / data |")
        cells = {re.search(r"\[#(\d+)\]", l).group(1): [c.strip() for c in l.split(" | ")] for l in table[2:]}
        self.assertEqual(cells["2"][6], "infra [#70](https://github.com/acme/infra/pull/70) "
                                        "[#71](https://github.com/acme/infra/pull/71) (open)")
        self.assertEqual(cells["1"][6], "—")
        self.assertIn("· PRs: shop-api [#19](https://github.com/acme/shop-api/pull/19) · "
                      "infra [#72](https://github.com/acme/infra/pull/72)", self.text)

    def test_story_column_after_issue_lists_the_stories_or_not_found(self):
        stories = [{"ref": "acme/plan#8", "title": "[Story] Log in | #9"}, {"ref": "acme/plan#10", "title": "[Story] Out"}]
        context = dict(CONTEXT, rows=[dict(CONTEXT["rows"][0], stories=stories), CONTEXT["rows"][2]])
        text = tl.render(context, "Client approval")
        table = [l for l in text.splitlines() if re.match(r"\| \d+ \|", l)]
        self.assertIn("login | [#8](https://github.com/acme/plan/issues/8) [Story] Log in \\| acme/plan#9<br>"
                      "[#10](https://github.com/acme/plan/issues/10) [Story] Out | BE |", table[0])
        self.assertIn("login | Not found | FE |", table[1])
        self.assertEqual(rl.bare_refs(text), [])

    def test_issue_and_story_say_not_found_when_no_pr_names_the_issue(self):
        stories = [{"ref": "acme/plan#8", "title": "[Story] Log in"}]
        context = dict(CONTEXT, rows=[dict(CONTEXT["rows"][0], issue_found=False, stories=stories), CONTEXT["rows"][4]])
        text = tl.render(context, "Client approval")
        for n in (1, 2):
            self.assertIn("| %d | Not found | Not found | BE |" % n, text)
        self.assertIn("**1.** [#1](https://github.com/acme/ops/issues/1)", text)

    def test_every_check_cell_jumps_to_a_box_of_the_same_row(self):
        links = re.findall(r"\[%s\]\(#user-content-([\w-]+)\)" % re.escape(tl.CHECK), self.text)
        ids = re.findall(r'<a id="([\w-]+)"></a>', self.text)
        self.assertEqual(links, ids)
        self.assertEqual(len(set(ids)), 4)

    def test_two_boxes_per_row_and_migration_named_with_its_file(self):
        self.assertEqual(self.text.count("- [ ]"), 8)
        self.assertIn("⚠ shop-api [#11](https://github.com/acme/shop-api/pull/11) migration `1_add.rb`", self.text)
        self.assertIn("## Client approval", self.text)
        self.assertIn("(BE + FE)", self.text)
        self.assertIn("[#14](https://github.com/acme/shop-api/pull/14) Bump gem", self.text)

    def test_an_issue_with_infra_prs_only_gets_a_box_and_is_not_listed_as_out(self):
        infra = dict(row("acme/ops#5", [], in_release=False, infra=[("acme/infra#73", "OPEN")]), prs_other=[], infra_only=True)
        context = dict(CONTEXT, rows=CONTEXT["rows"] + [infra])
        for planned in (False, True):
            text = tl.render(dict(context, planned=planned), "Client approval")
            part = text.split("## Infra only (1)")[1].split("\n## ")[0]
            self.assertIn("- [ ] [#5](https://github.com/acme/ops/issues/5) Fix acme/ops#3 login · PRs: "
                          "infra [#73](https://github.com/acme/infra/pull/73)\n", part + "\n")
            self.assertNotIn("(open)", part)  # a merge would change the line and lose its tick on --refresh
            self.assertIn("## Not in this release (1)", text)
        self.assertNotIn("Infra only", self.text)

    def test_no_bare_ref_and_no_box_inside_the_table(self):
        self.assertEqual(rl.bare_refs(self.text), [])
        self.assertFalse([l for l in self.text.splitlines() if l.startswith("|") and "[ ]" in l])


class OperationsTest(unittest.TestCase):
    def setUp(self):
        self.deploy, self.finish, self.rollback = [b for _, b in ops.render(CONTEXT, PLAN, CFG)]

    def site(self, text, n):
        return text.split("### %d. " % n)[1].split("\n### ")[0]

    def test_plan_must_fit_the_sites(self):
        self.assertEqual(ops.validate(CONTEXT, PLAN), [])
        bad = dict(PLAN, sites=[dict(PLAN["sites"][0], first="api", why="")], repos={"acme/x": {}})
        errors = " ".join(ops.validate(CONTEXT, bad))
        for part in ("exactly the context sites", "first must be fe or be", "why", "acme/x"):
            self.assertIn(part, errors)

    def test_deploy_follows_the_site_order_and_marks_the_shared_api(self):
        one, two = self.site(self.deploy, 1), self.site(self.deploy, 2)
        self.assertLess(one.index("FE: merge and deploy"), one.index("BE: merge and deploy"))
        self.assertLess(two.index("BE: merge and deploy"), two.index("FE: merge and deploy"))
        self.assertNotIn("shared with", one)
        self.assertNotIn("backup branch", self.deploy)
        self.assertEqual(two.count("*shared with site 1*"), 3)
        self.assertIn("behind the feature flag", one)
        self.assertIn("BE: migration shop-api [#11](https://github.com/acme/shop-api/pull/11) done", one)
        self.assertIn("Report that the shop admin deploy is done", one)

    def test_deploy_notes_sit_indented_under_their_step_with_code_kept(self):
        block = self.deploy.split("<details><summary>Deploy notes: shop-api PR 50 (v8.17.4)</summary>")[1].split("</details>")[0]
        self.assertIn("  1. Deploy after acme/shop-api#11.", block)
        self.assertIn("  UPDATE t SET a = 1; -- #7", block)
        self.assertFalse([l for l in block.splitlines() if l and not l.startswith("  ")])

    def test_rollback_reverses_the_deploy_unless_the_plan_says_otherwise(self):
        one, two = self.site(self.rollback, 1), self.site(self.rollback, 2)
        self.assertLess(one.index("BE: create the revert PR"), one.index("FE: create the revert PR"))
        self.assertIn("reverse of the deploy order", one)
        self.assertLess(two.index("BE: create the revert PR"), two.index("FE: create the revert PR"))
        self.assertIn("  > Redeploy 1.0.0. Do not roll back acme/shop-api#11.", one)

    def test_finish_tags_every_repo_and_adds_the_plan_steps(self):
        self.assertIn("BE: back-merge the production branch of shop-api into develop, staging", self.finish)
        self.assertIn("BE: remove `OLD_BUCKET` · *shared with site 1*", self.finish)
        self.assertIn("Close the released issues and acme/ops#42", self.finish)

    def test_numbering_restarts_per_site_and_skips_note_lines(self):
        numbers = re.findall(r"- \[ \] \*\*(\d+)\.\*\*", self.site(self.deploy, 1))
        self.assertEqual(numbers, [str(n) for n in range(1, len(numbers) + 1)])


class ReviewFixesTest(unittest.TestCase):
    def test_open_pr_outside_the_release_is_flagged_in_the_table(self):
        context = dict(CONTEXT, rows=[dict(CONTEXT["rows"][0], prs_open_outside=["acme/shop-web#29"])])
        self.assertIn("⚠ still open, not in this release: shop-web [#29]", tl.render(context, "Client approval"))

    def test_empty_release_and_malformed_plan_are_refused(self):
        empty = dict(CONTEXT, rows=[row("acme/ops#4", [], in_release=False)])
        self.assertIn("nothing is in this release", ops.validate(empty, PLAN)[0])
        self.assertIn("list of objects", ops.validate(CONTEXT, {"sites": [{}, {}]})[0])

    def test_rollback_of_a_site_with_two_apis_reverses_them_and_be_only_has_no_order_line(self):
        context = dict(CONTEXT, release=dict(CONTEXT["release"], **{"acme/blog-api": release("acme/blog-api", "blog-api", "be", "v2.0.0")}),
                       sites=[{"name": "shop-as", "fe": "acme/shop-web", "be": ["acme/shop-api", "acme/blog-api"]},
                              {"name": "shop-fc", "fe": None, "be": ["acme/shop-api"]}])
        plan = dict(PLAN, sites=[PLAN["sites"][0], {"name": "shop-fc", "first": "be"}])
        rollback = ops.render(context, plan, CFG)[2][1]
        one = rollback.split("### 1. ")[1].split("### 2. ")[0]
        self.assertLess(one.index("revert PR of blog-api"), one.index("revert PR of shop-api"))
        self.assertNotIn("Order:", rollback.split("### 2. ")[1])


NO_PR = dict(row("acme/ops#5", [], in_release=False, title="Add audit log"), prs_other=[], no_pr=True)
PLANNED = dict(CONTEXT, planned=True, rows=CONTEXT["rows"] + [NO_PR], release={
    repo: dict(r, pr=None, url=None, state="PLANNED", version=None, deploy="", rollback="")
    for repo, r in CONTEXT["release"].items()})


class PlannedTest(unittest.TestCase):
    """Round 1: no release PR yet."""

    def test_round_one_is_the_target_list_only_with_no_plan(self):
        arts = render.artifacts(PLANNED, None, CFG)
        self.assertEqual([n for n, _ in arts], ["1. Target list"])
        self.assertIn("## Planned for this release (4)", arts[0][1])
        self.assertIn("no release PR is open yet", arts[0][1])
        body = render.body(PLANNED, CFG, "2026-12-10", ["1. Target list"])
        self.assertIn("| acme/shop-api | BE | pending | pending |", body)
        self.assertEqual(render.problems("[OPERATION] Release 2026-12-10", body, arts), [])

    def test_issue_with_no_pr_is_planned_apart_without_a_box(self):
        text = tl.render(PLANNED, "Client approval")
        planned_no_pr = text.split("## Planned, no PR yet (1)")[1].split("## Not in this release (1)")[0]
        self.assertIn("acme/ops/issues/5) Add audit log · no PR yet", planned_no_pr)
        self.assertNotIn("- [ ]", planned_no_pr)
        self.assertIn("acme/ops/issues/4)", text.split("## Not in this release (1)")[1])
        body = render.body(PLANNED, CFG, "2026-12-10", ["1. Target list"])
        self.assertIn("4 planned for this release, 1 with no PR yet, 1 not.", body)

    def test_unreadable_refs_are_named_in_the_line_of_the_row(self):
        unread = dict(row("acme/ops#6", [], in_release=False), prs_other=[], unread=["acme/infra#60"])
        text = tl.render(dict(PLANNED, rows=PLANNED["rows"] + [unread]), "Client approval")
        line = [l for l in text.splitlines() if "acme/ops/issues/6)" in l][0]
        self.assertIn("not readable with this gh login: infra [#60](https://github.com/acme/infra/issues/60)", line)

    def test_round_two_keeps_an_issue_with_no_pr_out_of_the_release(self):
        text = tl.render(dict(CONTEXT, rows=CONTEXT["rows"] + [NO_PR]), "Client approval")
        self.assertNotIn("Planned, no PR yet", text)
        self.assertIn("Add audit log · no PR yet", text.split("## Not in this release (2)")[1])

    def test_release_rows_name_the_release_pr_once_it_is_open(self):
        self.assertIn("| acme/shop-api | BE | acme/shop-api#50 | v8.17.4 |", render.release_rows(CONTEXT))


class IssueTest(unittest.TestCase):
    def test_release_date_forms(self):
        self.assertEqual(render.check_date("20261210"), "2026-12-10")
        self.assertEqual(render.check_date(" 2026/12/10 "), "2026-12-10")
        for bad in ("2026-02-30", "12/10", "2026-1-5", ""):
            with self.assertRaises(ValueError):
                render.check_date(bad)

    def test_whole_issue_passes_its_checks(self):
        arts = render.artifacts(CONTEXT, PLAN, CFG)
        names = [n for n, _ in arts]
        self.assertEqual(names[0], "1. Target list")
        self.assertEqual(names[1:4], ["2.1 PR checklist - shop-api - BE", "2.2 PR checklist - shop-web - FE",
                                      "2.3 PR checklist - shop-fan - FE"])
        body = render.body(CONTEXT, CFG, "2026-12-10", names)
        self.assertIn("| Release date | 2026-12-10 |", body)
        self.assertIn("- 5. Rollback", body)
        self.assertEqual(render.problems("[OPERATION] Release 2026-12-10", body, arts), [])

    def test_checks_catch_a_bare_ref_a_bad_name_and_a_left_placeholder(self):
        found = render.problems("Release $date", "body #5", [("1/2 list", "see #3")])
        self.assertEqual(len(found), 4)

    def test_plan_with_an_unknown_release_repo_is_refused(self):
        with self.assertRaises(ValueError):
            rl.expand("{rel:acme/none}", CONTEXT["release"])


if __name__ == "__main__":
    unittest.main()
