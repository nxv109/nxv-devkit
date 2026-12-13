"""Artifacts "2.N PR checklist": one per release PR, the pre-release checklist then the release checks.

Pre-release items are the `## N. Name` headings of the side's checklist (release.checklists.fe /
.be, the files nxv:review-release-pr runs), each with its `- OK:` line. Release checks come from
release.checklists.release_checks (`## BE` / `## FE`, `- Name: OK when` lines).
"""
import re

_ITEM = re.compile(r"^##\s+\d+\.\s+(.+?)\s*$")
_SIDE = re.compile(r"^##\s+(BE|FE)\s*$", re.I)
_CHECK = re.compile(r"^- ([^:]+):\s*(.+)$")
TICK = 'Tick = OK · NG: leave it unticked and comment why on the issue · No Check: tick and append "— No Check: <reason>".'


def checklist_items(path):
    """[(name, OK when)] of a checklist file; an item with no `- OK:` line gets a pointer to the file."""
    items, current, open_ok = [], None, False
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            heading = _ITEM.match(line)
            if heading:
                current, open_ok = [heading.group(1), ""], False
                items.append(current)
            elif current is not None and not current[1] and line.startswith("- OK:"):
                current[1], open_ok = line[len("- OK:"):].strip(), True
            elif open_ok and line.startswith("  ") and line.strip():
                current[1] += " " + line.strip()
            else:
                open_ok = False
    return [(name, ok or "see item %r of the checklist" % name) for name, ok in items]


def release_check_items(path):
    """{"be": [(name, OK when)], "fe": [...]}."""
    found, side = {"be": [], "fe": []}, None
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            heading = _SIDE.match(line)
            if heading:
                side = heading.group(1).lower()
                continue
            item = _CHECK.match(line.strip())
            if side and item:
                found[side].append((item.group(1).strip(), item.group(2).strip()))
    return found


def _box(name, ok):
    return "- [ ] **%s** — OK when: %s" % (name, ok)


def render(context, cfg):
    """[(artifact name, body)], BE release PRs first, then FE."""
    checks = release_check_items(cfg["checklists"]["release_checks"])
    pre_release = {side: checklist_items(cfg["checklists"][side]) for side in ("be", "fe")}
    release = sorted(context["release"].items(), key=lambda kv: kv[1]["side"] != "be")
    out = []
    for n, (repo, r) in enumerate(release, 1):
        side = r["side"]
        lines = ["Release PR: %s (%s) · %s" % (r["pr"], r["version"], TICK), "",
                 "### Pre-release checklist (%s)" % side.upper(), *[_box(*item) for item in pre_release[side]], "",
                 "### Release checks", *[_box(*item) for item in checks[side]]]
        out.append(("2.%d PR checklist - %s - %s" % (n, repo.split("/")[1], side.upper()), "\n".join(lines)))
    return out
