"""PR body of the release PRs, one template for the three flows.

The template (release.templates.pr_body) is Markdown with $placeholders (string.Template):
  $facts         - Repo / Version / Branch lines
  $included      - the PRs the head branch carries (with their own PRs on a to-master PR)
  $not_included  - reverted and still-open PRs, or "- None"
  $checklist     - the section rendered by review-release-pr
  $migrations    - the migrations in the release, or "None"
"""
from string import Template

import release_state as rs
import release_to_master as rtm
from release import files
from release.gh import compare

NO_CHECKLIST = "<!-- review-release-pr: checklist not run (dry run) -->"


def _pr_line(pr, indent=""):
    return "%s- #%d %s" % (indent, pr["number"], pr["title"])


def _facts(cfg, repo, head, base, flow, version, master_sha):
    lines = ["- Repo: `%s`" % repo]
    if version:
        lines.append("- Version: v%s" % version)
    branch = "- Branch: `%s` → `%s`" % (head, base)
    if flow == "release" and master_sha:
        branch += " (cut from `%s` @ `%s`)" % (cfg["production_branch"], master_sha)
    return "\n".join(lines + [branch])


def values(cfg, repo, head, base, flow, prs, migrations, version=None, master_sha=None, checklist=None):
    included = []
    for pr in prs["included"]:
        included.append(_pr_line(pr))
        included += [_pr_line(sub, "  ") for sub in pr.get("included", [])]
    not_included = ["- Reverted on `%s`: #%d %s" % (head, p["number"], p["title"]) for p in prs["reverted"]]
    not_included += ["- Still open against `%s`: #%d %s" % (head, p["number"], p["title"])
                     for p in prs["open"]]
    return {
        "facts": _facts(cfg, repo, head, base, flow, version, master_sha),
        "included": "\n".join(included) or "- None (commits pushed directly to `%s`)" % head,
        "not_included": "\n".join(not_included) or "- None",
        "checklist": (checklist or NO_CHECKLIST).rstrip(),
        "migrations": ", ".join(migrations) or "None",
    }


def render(template_path, vals):
    with open(template_path, encoding="utf-8") as handle:
        return Template(handle.read()).safe_substitute(vals).rstrip() + "\n"


def build(cfg, repo, head, base, flow, version=None, master_sha=None, checklist=None):
    """flow: 'release' (head -> release branch), 'direct' (head -> staging...), 'to_master'."""
    production = cfg["production_branch"]
    cmp = compare(repo, production, head)
    if flow == "to_master":
        prs = rtm.nested_prs(cfg, repo, head, cmp)
    elif flow == "release":  # the release branch equals production (or does not exist on a dry run)
        prs = rs.head_prs(cfg, repo, head, production, cmp)
    else:
        prs = rs.head_prs(cfg, repo, head, base)
    migrations = ["`%s` (%s)" % (f["filename"], f["status"]) for f in cmp.get("files") or []
                  if files.is_migration(f["filename"])]
    vals = values(cfg, repo, head, base, flow, prs, migrations, version, master_sha, checklist)
    return render(cfg["templates"]["pr_body"], vals)
