"""Render the release notes from the template (release.templates.release_notes).

The template is plain Markdown with $placeholders (string.Template), so the format can change
without touching code. PRs are grouped by their title, head branch and labels; a group with no
PR is left out. Placeholders: $kind $date $source $level $previous_version $version $changes
$release_pr $migrations $env_changes $compare_url.
"""
import re
from string import Template

# (heading, test) in display order; the first group whose test matches takes the PR.
_TAG = r"^(?:\[[^\]]*\]\s*)*"  # leading "[Security] [Area] ..." tags


def _is_security(pr):
    return ("security" in pr["title"].lower()
            or any(label.lower() == "security" for label in pr["labels"]))


def _is_fix(pr):
    return (re.match(_TAG + r"(?:fix|hotfix|bugfix|bug)\b", pr["title"], re.I) is not None
            or pr["head"].lower().startswith(("fix/", "hotfix/", "bugfix/", "hotfix.", "fix.")))


def _is_feature(pr):
    return (re.match(_TAG + r"feat\b", pr["title"], re.I) is not None
            or pr["head"].lower().startswith(("feat/", "feature/", "feature.new.")))


GROUPS = [
    ("### 🔒 Security", _is_security),
    ("### 🐛 Bug fixes", _is_fix),
    ("### ✨ Features", _is_feature),
    ("### 📦 Dependencies / Others", lambda pr: True),
]


def pr_line(pr):
    """Same line GitHub's generated notes use."""
    return "* %s by @%s in %s" % (pr["title"], pr["author"], pr["url"])


def group_changes(prs):
    """Markdown of the 'What's Changed' body, one ### heading per non-empty group."""
    buckets = [[] for _ in GROUPS]
    for pr in prs:
        for index, (_, test) in enumerate(GROUPS):
            if test(pr):
                buckets[index].append(pr)
                break
    blocks = []
    for (heading, _), items in zip(GROUPS, buckets):
        if items:
            blocks.append("\n".join([heading] + [pr_line(p) for p in items]))
    return "\n\n".join(blocks) if blocks else "* (no PR found; check the compare link below)"


def _file_list(paths):
    return "none" if not paths else "".join("\n  - `%s`" % p for p in paths)


def render(cfg, info):
    """Release notes Markdown for one ready repo (the dict built by the collect script)."""
    pr = info["release_pr"]
    if pr:
        approvers = ", ".join("@" + a for a in pr["approvers"]) or "no approval recorded"
        release_pr = "#%d (`%s → %s`), approved by %s" % (pr["number"], pr["head"],
                                                          cfg["production_branch"], approvers)
    else:
        release_pr = "none (hotfix PRs merged into %s directly)" % cfg["production_branch"]
    source = info.get("source_branch")
    values = {
        "kind": cfg["release_label"] if info["kind"] == "scheduled" else "Hotfix release",
        "date": info["release_date"],
        "source": " (`%s`)" % source if source else "",
        "level": info["level"] or "RELEASE",
        "previous_version": info["previous_version"] or "-",
        "version": info["version"],
        "changes": group_changes(info["prs"]["included"]),
        "release_pr": release_pr,
        "migrations": _file_list(info["migrations"]),
        "env_changes": ("none" if not info["env_files"] else
                        _file_list(info["env_files"]) + "\n  <!-- check what changed -->"),
        "compare_url": info["compare_url"],
    }
    with open(cfg["templates"]["release_notes"], encoding="utf-8") as handle:
        return Template(handle.read()).safe_substitute(values)
