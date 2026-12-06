import importlib.util
import os
import unittest

PLUGIN_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRIPT = os.path.join(PLUGIN_ROOT, ".github", "upstream", "scan-upstream-changes.py")
SOURCES = os.path.join(PLUGIN_ROOT, ".github", "upstream", "sources.yml")

spec = importlib.util.spec_from_file_location("scan_upstream_changes", SCRIPT)
scan = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scan)

SOURCE = {
    "repo": "acme/skills",
    "baseline": "base000",
    "watch": {
        "skills/": [],
        "skills/tdd/": ["skills/test-driven-development/"],
        "CLAUDE.md": ["skills/project-claude-md/"],
    },
    "new_items": ["skills/"],
}


def fake_api(responses):
    def api(path):
        if path not in responses:
            raise scan.NotFound(path)
        return responses[path]
    return api


def commit(sha, message, files):
    return {"sha": sha, "commit": {"message": message}, "files": [{"filename": f} for f in files]}


def standard_responses(compare_files, commits, base_dirs=("tdd",), head_dirs=("tdd",)):
    responses = {
        "repos/acme/skills": {"default_branch": "main"},
        "repos/acme/skills/compare/base000...main": {
            "total_commits": len(commits),
            "commits": [{"sha": c["sha"], "commit": c["commit"]} for c in commits],
            "files": [{"filename": f, "status": s} for f, s in compare_files],
        },
        "repos/acme/skills/contents/skills?ref=base000": [{"name": d, "type": "dir"} for d in base_dirs],
        "repos/acme/skills/contents/skills?ref=main": [{"name": d, "type": "dir"} for d in head_dirs]
        + [{"name": "README.md", "type": "file"}],
    }
    for c in commits:
        responses["repos/acme/skills/commits/" + c["sha"]] = c
    return responses


class MatchTest(unittest.TestCase):
    def test_longest_prefix_wins(self):
        self.assertEqual(scan.match("skills/tdd/SKILL.md", SOURCE["watch"]), "skills/tdd/")

    def test_falls_back_to_shorter_prefix(self):
        self.assertEqual(scan.match("skills/other/SKILL.md", SOURCE["watch"]), "skills/")

    def test_exact_file_key(self):
        self.assertEqual(scan.match("CLAUDE.md", SOURCE["watch"]), "CLAUDE.md")

    def test_prefix_does_not_match_sibling_name(self):
        self.assertIsNone(scan.match("CLAUDE.md.bak", {"CLAUDE.md": []}))

    def test_unwatched_path(self):
        self.assertIsNone(scan.match("README.md", SOURCE["watch"]))

    def test_license_detection(self):
        self.assertTrue(scan.is_license("LICENSE"))
        self.assertTrue(scan.is_license("LICENSE.md"))
        self.assertFalse(scan.is_license("docs/license-notes.md"))


class ScanSourceTest(unittest.TestCase):
    def test_reports_only_commits_touching_watched_files(self):
        commits = [
            commit("aaa1111", "fix(tdd): stop mocking the seam\n\nbody", ["skills/tdd/SKILL.md"]),
            commit("bbb2222", "docs: readme", ["README.md"]),
        ]
        api = fake_api(standard_responses([("skills/tdd/SKILL.md", "modified"), ("README.md", "modified")], commits))
        result = scan.scan_source(SOURCE, api)
        self.assertEqual(result["head"], "bbb2222")
        self.assertEqual([c["sha"] for c in result["commits"]], ["aaa1111"])
        self.assertEqual(result["commits"][0]["title"], "fix(tdd): stop mocking the seam")
        self.assertEqual(result["files"][0]["locals"], ["skills/test-driven-development/"])
        self.assertEqual(result["other_files"], 1)
        self.assertTrue(scan.has_changes(result))

    def test_no_commit_details_fetched_when_nothing_watched_changed(self):
        commits = [commit("bbb2222", "docs: readme", ["README.md"])]
        responses = standard_responses([("README.md", "modified")], commits)
        del responses["repos/acme/skills/commits/bbb2222"]
        result = scan.scan_source(SOURCE, fake_api(responses))
        self.assertEqual(result["commits"], [])
        self.assertFalse(scan.has_changes(result))

    def test_license_change_is_flagged(self):
        commits = [commit("ccc3333", "chore: relicense", ["LICENSE"])]
        result = scan.scan_source(SOURCE, fake_api(standard_responses([("LICENSE", "modified")], commits)))
        self.assertEqual(result["license"], ["LICENSE"])
        self.assertEqual([c["sha"] for c in result["commits"]], ["ccc3333"])
        self.assertTrue(scan.has_changes(result))

    def test_new_item_folder_is_reported(self):
        commits = [commit("ddd4444", "feat: add grill skill", ["skills/grill/SKILL.md"])]
        responses = standard_responses([("skills/grill/SKILL.md", "added")], commits, head_dirs=("tdd", "grill"))
        result = scan.scan_source(SOURCE, fake_api(responses))
        self.assertEqual(result["new_items"], ["skills/grill/"])

    def test_missing_baseline_is_an_error_not_a_crash(self):
        responses = {"repos/acme/skills": {"default_branch": "main"}}
        result = scan.scan_source(SOURCE, fake_api(responses))
        self.assertIn("base000", result["error"])
        self.assertTrue(scan.has_changes(result))

    def test_up_to_date_source(self):
        api = fake_api(standard_responses([], []))
        result = scan.scan_source(SOURCE, api)
        self.assertEqual(result["head"], "base000")
        self.assertFalse(scan.has_changes(result))

    def test_patch_kept_for_adapted_files_only(self):
        commits = [commit("aaa1111", "both", ["skills/tdd/SKILL.md", "skills/x/SKILL.md"])]
        responses = standard_responses([("skills/tdd/SKILL.md", "modified"), ("skills/x/SKILL.md", "modified")], commits)
        files = responses["repos/acme/skills/compare/base000...main"]["files"]
        files[0]["patch"] = "@@ -1 +1 @@\n-old\n+new"
        files[1]["patch"] = "@@ -1 +1 @@\n-idea\n+idea2"
        by_path = {f["path"]: f for f in scan.scan_source(SOURCE, fake_api(responses))["files"]}
        self.assertEqual(by_path["skills/tdd/SKILL.md"]["patch"], "@@ -1 +1 @@\n-old\n+new")
        self.assertNotIn("patch", by_path["skills/x/SKILL.md"])

    def test_long_patch_is_cut_with_a_marker(self):
        commits = [commit("aaa1111", "big", ["skills/tdd/SKILL.md"])]
        responses = standard_responses([("skills/tdd/SKILL.md", "modified")], commits)
        long_patch = "\n".join("+line %d" % i for i in range(scan.PATCH_LINE_CAP + 50))
        responses["repos/acme/skills/compare/base000...main"]["files"][0]["patch"] = long_patch
        patch = scan.scan_source(SOURCE, fake_api(responses))["files"][0]["patch"]
        self.assertEqual(len(patch.splitlines()), scan.PATCH_LINE_CAP + 1)
        self.assertIn("50 more line(s) cut", patch.splitlines()[-1])

    def test_truncated_compare_is_flagged(self):
        commits = [commit("eee5555", "big", ["skills/tdd/SKILL.md"])]
        responses = standard_responses([("skills/tdd/SKILL.md", "modified")], commits)
        responses["repos/acme/skills/compare/base000...main"]["total_commits"] = 400
        self.assertTrue(scan.scan_source(SOURCE, fake_api(responses))["truncated"])


class RenderTest(unittest.TestCase):
    def test_render_lists_changes_and_quiet_sources(self):
        commits = [commit("aaa1111", "fix(tdd): stop mocking", ["skills/tdd/SKILL.md", "skills/x/SKILL.md"])]
        files = [("skills/tdd/SKILL.md", "modified"), ("skills/x/SKILL.md", "modified")]
        changed = scan.scan_source(SOURCE, fake_api(standard_responses(files, commits)))
        quiet = {"repo": "acme/quiet", "baseline": "q1", "head": "q1", "commits": [], "files": [],
                 "license": [], "new_items": [], "other_files": 0, "truncated": False}
        text = scan.render([changed, quiet])
        self.assertIn("## acme/skills", text)
        self.assertIn("aaa1111 fix(tdd): stop mocking", text)
        self.assertIn("skills/tdd/SKILL.md → skills/test-driven-development/", text)
        self.assertIn("skills/x/SKILL.md → (not adapted, ideas only)", text)
        self.assertIn("No changes: acme/quiet", text)

    def test_render_when_everything_is_quiet(self):
        quiet = {"repo": "acme/quiet", "baseline": "q1", "head": "q1", "commits": [], "files": [],
                 "license": [], "new_items": [], "other_files": 0, "truncated": False}
        self.assertIn("No upstream changes", scan.render([quiet]))


class RenderFromJsonTest(unittest.TestCase):
    def test_render_flag_reads_saved_json_without_api_calls(self):
        import contextlib
        import io
        import json
        import tempfile
        quiet = {"repo": "acme/quiet", "baseline": "q1", "head": "q1", "commits": [], "files": [],
                 "license": [], "new_items": [], "other_files": 0, "truncated": False}
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as handle:
            json.dump({"has_changes": False, "sources": [quiet]}, handle)
        out = io.StringIO()
        original, scan.gh_api = scan.gh_api, None
        try:
            with contextlib.redirect_stdout(out):
                self.assertEqual(scan.main(["--render", handle.name]), 0)
        finally:
            scan.gh_api = original
            os.unlink(handle.name)
        self.assertIn("No upstream changes", out.getvalue())


class SourcesFileTest(unittest.TestCase):
    def test_every_local_target_exists(self):
        for source in scan.load_sources(SOURCES):
            for prefix, targets in source["watch"].items():
                for target in targets:
                    with self.subTest(repo=source["repo"], prefix=prefix, target=target):
                        self.assertTrue(os.path.exists(os.path.join(PLUGIN_ROOT, target)), "missing: " + target)

    def test_every_source_has_a_baseline(self):
        for source in scan.load_sources(SOURCES):
            with self.subTest(repo=source["repo"]):
                self.assertRegex(str(source.get("baseline", "")), r"^[0-9a-f]{7,40}$")


if __name__ == "__main__":
    unittest.main()
