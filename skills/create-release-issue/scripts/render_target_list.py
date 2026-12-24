"""Artifact "1. Target list": a table to read, then the boxes to tick.

In round 1 (context "planned", no release PR open yet) the rows are the PRs written in the
scope; the list is rewritten in round 2 from the release PRs' "Included PRs".

GitHub renders no checkbox inside a table cell, so the table only links down: its Migration /
data cell jumps to the row's box in "Migration / data (Dev)". Rows on both BE and FE come first.
The Issue cell is the issue on a PR's Refs line, the Story cell its [Story] issues; each says
"Not found" when there is none (the boxes below still name the row's scope issue or PR). The Infra column lists the row's PRs in release.issue.infra_repos, marked when not merged.
A row whose PRs are all in those repos has its own section and one box, without the state of its
PRs: a merge would change the line, and --refresh matches a ticked box by its text.
"""
import render_links as rl

_ORDER = {("be", "fe"): 0, ("be",): 1, ("fe",): 2}
CHECK = "☐ Check ↓"
NOT_FOUND = "Not found"


def _kind(row):
    return "pr" if row["kind"] == "pr" else "issue"


def _title(row):
    return rl.qualify(row["title"], row["key"].split("#")[0])


def _issue_cell(row):
    cell = "%s %s" % (rl.link(row["key"]), rl.cell(_title(row))) if row["issue_found"] else NOT_FOUND
    outside = row.get("prs_open_outside") or []
    if row["in_release"] and outside:
        cell += "<br>⚠ still open, not in this release: " + " ".join(rl.repo_link(p) for p in outside)
    return cell


def _story_cell(row):
    stories = row["stories"] if row["issue_found"] else []
    return "<br>".join("%s %s" % (rl.link(s["ref"]), rl.cell(rl.qualify(s["title"], s["ref"].split("#")[0])))
                       for s in stories) or NOT_FOUND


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


def _outside_line(row):
    groups = {}
    for pr in row["prs_other"]:
        groups.setdefault(pr.split("#")[0], []).append(rl.link(pr, "pr"))
    groups.update(_infra(row))
    prs = " · ".join("%s %s" % (rl.short(r), " ".join(v)) for r, v in groups.items())
    unread = " ".join(rl.repo_link(r, "issue") for r in row.get("unread") or [])
    return "- %s %s%s%s" % (rl.link(row["key"], _kind(row)), _title(row),
                            " · PRs: " + prs if prs else "" if unread else " · no PR yet",
                            " · not readable with this gh login: " + unread if unread else "")


def _infra_only_line(row):
    prs = " · ".join("%s %s" % (rl.short(repo), " ".join(rl.link(p["pr"], "pr") for p in row["prs_infra"]
                                                        if p["pr"].split("#")[0] == repo)) for repo in _infra(row))
    return "- [ ] %s %s · PRs: %s" % (rl.link(row["key"], _kind(row)), _title(row), prs)


def ordered(rows):
    inside = [r for r in rows if r["in_release"]]
    return sorted(inside, key=lambda r: _ORDER.get(tuple(r["sides"]), 3))


def render(context, approval_label):
    release, rows = context["release"], ordered(context["rows"])
    scope, planned = context["scope"], context.get("planned")
    infra = [r for r in context["rows"] if r.get("infra_only")]
    outside = [r for r in context["rows"] if not r["in_release"] and r not in infra]
    waiting = [r for r in outside if r.get("no_pr")] if planned else []
    outside = [r for r in outside if r not in waiting]
    rule = ("Planned: no release PR is open yet, so an issue is planned when the scope names one of its PRs. "
            "This list is rewritten from the release PRs once they are open; a ticked box stays ticked."
            if planned else "An issue is in this release when one of its PRs is listed under \"Included PRs\" "
            "of a release PR.")
    lines = ["Scope: %s. %s Issues on both BE and FE come first." % (
                 scope["ref"] if scope else "the %d issues given" % len(context["rows"]), rule),
             "", "## %s (%d)" % ("Planned for this release" if planned else "In this release", len(rows)), "",
             "| # | Issue | Story | Side | BE | FE | Infra | Migration / data |", "|---|---|---|---|---|---|---|---|"]
    for n, row in enumerate(rows, 1):
        lines.append("| %d | %s | %s | %s | %s | %s | %s | [%s](#user-content-%s) |" % (
            n, _issue_cell(row), _story_cell(row), _side_label(row), _prs_of_side(row, release, "be"),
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
    if infra:
        lines += ["", "## Infra only (%d)" % len(infra),
                  "Every PR of these issues is in an infra repo, which has no release PR. Tick once the PRs are "
                  "merged and applied on production.", ""]
        lines += [_infra_only_line(r) for r in infra]
    if waiting:
        lines += ["", "## Planned, no PR yet (%d)" % len(waiting),
                  "In the scope, with no PR yet. Their boxes come in round 2, once a release PR includes their PRs; "
                  "an issue still without a PR then is not in this release.", ""]
        lines += [_outside_line(r) for r in waiting]
    lines += ["", "## Not in this release (%d)" % len(outside),
              "No PR of these issues is %s. Check they are meant to wait." % (
                  "both written in the scope and readable" if planned else "in a release PR"), ""]
    lines += [_outside_line(r) for r in outside]
    return "\n".join(lines)
