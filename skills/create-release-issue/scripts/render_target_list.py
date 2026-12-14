"""Artifact "1. Target list": a table to read, then the boxes to tick.

GitHub renders no checkbox inside a table cell, so the table only links down: its Migration /
data cell jumps to the row's box in "Migration / data (Dev)". Rows on both BE and FE come first.
The Infra column lists the row's PRs in release.issue.infra_repos, marked when not merged.
"""
import render_links as rl

_ORDER = {("be", "fe"): 0, ("be",): 1, ("fe",): 2}
CHECK = "☐ Check ↓"


def _kind(row):
    return "pr" if row["kind"] == "pr" else "issue"


def _title(row):
    return rl.qualify(row["title"], row["key"].split("#")[0])


def _issue_cell(row):
    cell = "%s %s" % (rl.link(row["key"], _kind(row)), rl.cell(_title(row)))
    outside = row.get("prs_open_outside") or []
    if row["in_release"] and outside:
        cell += "<br>⚠ still open, not in this release: " + " ".join(rl.repo_link(p) for p in outside)
    return cell


def _side_label(row):
    return " + ".join(s.upper() for s in row["sides"])


def _prs_of_side(row, release, side):
    groups = {}
    for pr in row["prs_in_release"]:
        repo = pr.split("#")[0]
        if (release.get(repo) or {}).get("side") == side:
            groups.setdefault(repo, []).append(rl.link(pr, "pr"))
    return "<br>".join("%s %s" % (rl.short(r), " ".join(links)) for r, links in groups.items()) or "—"


def _infra(row):
    groups = {}
    for p in row.get("prs_infra") or []:
        mark = "" if p["state"] == "MERGED" else " (%s)" % p["state"].lower()
        groups.setdefault(p["pr"].split("#")[0], []).append(rl.link(p["pr"], "pr") + mark)
    return groups


def _infra_cell(row):
    return "<br>".join("%s %s" % (rl.short(r), " ".join(v)) for r, v in _infra(row).items()) or "—"


def _file_kind(files):
    return "migration" if any(f.endswith(".sql") or "migrat" in f for f in files) else "data script"


def _found(row):
    found = ["⚠ %s %s `%s`" % (rl.repo_link(pr), _file_kind(files),
                               "`, `".join(f.rsplit("/", 1)[-1] for f in files))
             for pr, files in row["migrations"].items()]
    if found:
        return "; ".join(found)
    return "none detected: confirm no migration or data script is needed"


def ordered(rows):
    inside = [r for r in rows if r["in_release"]]
    return sorted(inside, key=lambda r: _ORDER.get(tuple(r["sides"]), 3))


def render(context, approval_label):
    release, rows = context["release"], ordered(context["rows"])
    outside = [r for r in context["rows"] if not r["in_release"]]
    scope = context["scope"]
    lines = ["Scope: %s. An issue is in this release when one of its PRs is listed under \"Included PRs\" "
             "of a release PR. Issues on both BE and FE come first." % (scope["ref"] if scope else
                                                                       "the %d issues given" % len(context["rows"])),
             "", "## In this release (%d)" % len(rows), "",
             "| # | Issue | Side | BE | FE | Infra | Migration / data |", "|---|---|---|---|---|---|---|"]
    for n, row in enumerate(rows, 1):
        lines.append("| %d | %s | %s | %s | %s | %s | [%s](#user-content-%s) |" % (
            n, _issue_cell(row), _side_label(row), _prs_of_side(row, release, "be"),
            _prs_of_side(row, release, "fe"), _infra_cell(row), CHECK, rl.anchor(row["key"])))
    lines += ["", "## Migration / data (Dev)",
              "One box per issue of the table, same number; \"%s\" in the table jumps here. Migrations and "
              "data scripts are found from the PR files (db/migrate, migrations, .sql, rake tasks). Tick once "
              "they are run and checked on production, or once you confirm none is needed. A script written "
              "only in the deploy notes is in 3. Production deploy." % CHECK, ""]
    for n, row in enumerate(rows, 1):
        truncated = " (more than 100 files in %s: check the rest by hand)" % ", ".join(
            rl.repo_link(p) for p in row["files_truncated"]) if row["files_truncated"] else ""
        lines.append("- [ ] <a id=\"%s\"></a>**%d.** %s (%s) — %s%s" % (
            rl.anchor(row["key"]), n, rl.link(row["key"], _kind(row)), _side_label(row), _found(row), truncated))
    lines += ["", "## %s" % approval_label,
              "Ticked by hand once the client approves. An issue on both BE and FE is approved once, after "
              "both sides are deployed and checked.", ""]
    lines += ["- [ ] %s %s%s" % (rl.link(r["key"], _kind(r)), _title(r), " (BE + FE)" if len(r["sides"]) > 1 else "")
              for r in rows]
    lines += ["", "## Not in this release (%d)" % len(outside),
              "No PR of these issues is in a release PR. Check they are meant to wait.", ""]
    for row in outside:
        groups = {}
        for pr in row["prs_other"]:
            groups.setdefault(pr.split("#")[0], []).append(rl.link(pr, "pr"))
        groups.update(_infra(row))
        prs = " · ".join("%s %s" % (rl.short(r), " ".join(v)) for r, v in groups.items())
        lines.append("- %s %s%s" % (rl.link(row["key"], _kind(row)), _title(row),
                                    " · PRs: " + prs if prs else " · no PR yet"))
    return "\n".join(lines)
