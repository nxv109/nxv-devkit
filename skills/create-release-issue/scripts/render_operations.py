"""Artifacts "3. Production deploy", "4. Operation finish", "5. Rollback", one section per site.

A site is a frontend target with the API it calls (context["sites"]). The deploy plan, written
by the skill from the release PRs' deploy notes, says per site which side goes first and why,
and adds the repo's own steps (a migration to watch, a script to run). An API shared by two
sites is listed in both; the second marks its steps "shared with site N".
"""
import render_links as rl
from render_checklists import TICK


def validate(context, plan):
    """Reasons the plan does not fit the context (empty list = fine)."""
    if not isinstance(plan.get("sites"), list) or not all(
            isinstance(s, dict) and isinstance(s.get("name"), str) for s in plan["sites"]):
        return ["plan sites must be a list of objects, each with a name"]
    if not context["release"] or not any(r["in_release"] for r in context["rows"]):
        return ["nothing is in this release: no release PR, or no row whose PR it includes"]
    errors = []
    names = [s["name"] for s in context["sites"]]
    given = [s.get("name") for s in plan.get("sites", [])]
    if sorted(given) != sorted(names):
        errors.append("plan sites %s must be exactly the context sites %s" % (given, names))
    for site in context["sites"]:
        if site.get("unknown_side"):
            errors.append("%s is not a target with a side: add it to release.targets with side fe or be"
                          % site["unknown_side"])
    by_name = {s["name"]: s for s in context["sites"]}
    for s in plan.get("sites", []):
        if s.get("first") not in ("fe", "be"):
            errors.append("site %s: first must be fe or be" % s.get("name"))
        if s.get("rollback_first") not in (None, "fe", "be"):
            errors.append("site %s: rollback_first must be fe or be" % s.get("name"))
        both = (by_name.get(s.get("name")) or {}).get("fe") and (by_name.get(s.get("name")) or {}).get("be")
        if both and not s.get("why"):
            errors.append("site %s: why (the order and its source in the deploy notes) is required" % s.get("name"))
    unknown = set(plan.get("repos", {})) - set(context["release"])
    if unknown:
        errors.append("plan repos without a release PR: %s" % ", ".join(sorted(unknown)))
    return errors


def _sites(context, plan):
    by_name = {s["name"]: s for s in context["sites"]}
    return [dict(by_name[s["name"]], **s) for s in plan["sites"]]


def _repos(site, first, reverse=False):
    fe = [site["fe"]] if site.get("fe") else []
    be = list(reversed(site["be"])) if reverse else site["be"]
    return fe + be if first == "fe" else be + fe


def _numbered(lines):
    out, n = [], 0
    for line in lines:
        if line == "" or line.startswith("  "):
            out.append(line)
        else:
            n += 1
            out.append("- [ ] **%d.** %s" % (n, line))
    return out


def _head(n, site):
    parts = (["%s (FE)" % rl.short(site["fe"])] if site.get("fe") else []) + ["%s (BE)" % rl.short(b) for b in site["be"]]
    return "### %d. %s — %s" % (n, site.get("label") or site["name"], " + ".join(parts))


class _Layout:
    def __init__(self, context, plan, cfg):
        self.release, self.plan, self.cfg = context["release"], plan, cfg
        self.sites = _sites(context, plan)
        self.first_site = {}
        for n, site in enumerate(self.sites, 1):
            for repo in _repos(site, "be"):
                self.first_site.setdefault(repo, n)

    def x(self, text):
        return rl.expand(text, self.release)

    def shared(self, repo, n):
        return " · *shared with site %d*" % self.first_site[repo] if self.first_site[repo] != n else ""

    def repo_plan(self, repo):
        return self.plan.get("repos", {}).get(repo, {})

    def side(self, repo):
        return self.release[repo]["side"].upper()

    def deploy_steps(self, repo, n):
        r, own, mark = self.release[repo], self.repo_plan(repo), self.shared(repo, n)
        side, name = self.side(repo), rl.short(repo)
        hint = " — " + self.x(own["deploy_hint"]) if own.get("deploy_hint") else ""
        steps = ["%s: create a backup branch from the production branch of %s%s" % (side, name, mark)] if side == "BE" else []
        steps.append("%s: merge and deploy %s (%s)%s%s" % (side, rl.repo_link(r["pr"]), r["version"], hint, mark))
        notes = rl.qualify(r["deploy"], repo) if r["deploy"] else "No deploy notes in the release PR."
        steps += ["  <details><summary>Deploy notes: %s PR %s (%s)</summary>" % (name, r["pr"].split("#")[1], r["version"]),
                  "", rl.indent(notes), "", "  </details>"]
        steps += ["%s: %s%s" % (side, self.x(t), mark) for t in own.get("deploy", [])]
        if side == "BE":
            steps.append("BE: check the deploy logs and the database changes of %s%s" % (name, mark))
        return steps

    def finish_steps(self, repo, n):
        r, mark, side, name = self.release[repo], self.shared(repo, n), self.side(repo), rl.short(repo)
        branches = ", ".join(self.cfg["long_lived"]) or "its long-lived branches"
        return ["%s: create the tag and GitHub release %s of %s%s" % (side, r["version"], name, mark),
                "%s: back-merge the production branch of %s into %s%s" % (side, name, branches, mark),
                *["%s: %s%s" % (side, self.x(t), mark) for t in self.repo_plan(repo).get("finish", [])]]

    def rollback_steps(self, repo, n):
        r, mark, side, name = self.release[repo], self.shared(repo, n), self.side(repo), rl.short(repo)
        steps = ["%s: create the revert PR of %s and run its PR checklist%s" % (side, rl.repo_link(r["pr"]), mark),
                 "%s: deploy the revert of %s%s" % (side, name, mark),
                 "%s: check the code of %s on production is the previous version%s" % (side, name, mark)]
        if r["rollback"]:
            steps += ["  > Rollback notes of the release PR:"] + ["  > " + l for l in rl.qualify(r["rollback"], repo).splitlines()]
        return steps


def render(context, plan, cfg):
    """[(name, body)] of the three artifacts."""
    lay = _Layout(context, plan, cfg)
    shared = "A shared API is %s once: in the second site, tick its steps once they are done."
    dep = [TICK, "Each site lists its BE and FE work in the order to run it. The order line names its source in "
           "the deploy notes, or says none is written. The deploy notes of each release PR sit under its deploy "
           "step. " + shared % "deployed", "", "### Before you start", "- [ ] Every PR checklist artifact (2.x) is done"]
    dep += ["- " + lay.x(plan["between_sites"]) if plan.get("between_sites") else "", ""]
    fin = [TICK, shared % "tagged and back-merged", ""]
    rb = ["Only if the release fails. Follow the order; do not start a step before the previous one is done. "
          + shared % "rolled back", ""]
    for n, site in enumerate(lay.sites, 1):
        steps = [s for repo in _repos(site, site["first"]) for s in lay.deploy_steps(repo, n)]
        steps.append("Report that the %s deploy is done" % (site.get("label") or site["name"]))
        order = ["Order: " + lay.x(site["why"]), ""] if site.get("why") else []
        dep += [_head(n, site), *order, *_numbered(steps), ""]
        fin += [_head(n, site), *_numbered([s for repo in _repos(site, "be") for s in lay.finish_steps(repo, n)]), ""]
        back = site.get("rollback_first") or ("be" if site["first"] == "fe" else "fe")
        both = site.get("fe") and site["be"]
        why = lay.x(site["rollback_why"]) if site.get("rollback_why") else \
            "reverse of the deploy order; no rollback order written in the notes." if both else ""
        steps = [s for repo in _repos(site, back, reverse=True) for s in lay.rollback_steps(repo, n)]
        steps.append("Report that %s is rolled back" % (site.get("label") or site["name"]))
        rb += [_head(n, site), *(["Order: " + why, ""] if why else []), *_numbered(steps), ""]
    scope = (context["scope"] or {}).get("ref")
    fin += ["### Wrap-up", "- [ ] Review this issue: every artifact is ticked or explained",
            "- [ ] Smoke test production on every site (login, logout, the main flows of the Target list)",
            "- [ ] Report the release as complete to the client",
            "- [ ] Close the released issues%s; move the issues left open to the next milestone"
            % (" and " + scope if scope else "")]
    return [("3. Production deploy", "\n".join(dep)), ("4. Operation finish", "\n".join(fin)),
            ("5. Rollback", "\n".join(rb))]
