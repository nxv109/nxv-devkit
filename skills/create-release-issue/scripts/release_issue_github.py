"""Read-only GitHub calls of create-release-issue: issues, PRs, cross-references, release PRs.

GraphQL queries go out in batches of 20 aliases, one repository() block per reference.
"""
import json
import re

import scope_refs
from release import branches
from release.gh import GhError, gh_json, run_gh

BATCH = 20
_HEADING = re.compile(r"^#{2,3}\s+(.+?)\s*$")
_COMMENT = re.compile(r"<!--.*?-->", re.S)
_ITEM = ("... on Issue { title state url milestone { title } } "
         "... on PullRequest { title state url merged isDraft baseRefName headRefName body "
         "files(first: 100) { nodes { path } pageInfo { hasNextPage } } }")
_XREF = ("timelineItems(itemTypes: [CROSS_REFERENCED_EVENT], first: 100) { pageInfo { hasNextPage } nodes { "
         "... on CrossReferencedEvent { source { __typename "
         "... on PullRequest { number repository { nameWithOwner } } } } } }")

_SUB = "subIssues(first: 100) { nodes { number title repository { nameWithOwner } } }"
_STORY = "[story]"
SEARCH_LIMIT = 1000  # GitHub search returns no more


def graphql(query):
    proc = run_gh(["api", "graphql", "-f", "query=" + query])
    out = json.loads(proc.stdout or "{}")
    if proc.returncode != 0 and not out.get("data"):
        raise GhError("gh api graphql\n%s" % (proc.stderr.strip() or out.get("errors")))
    return out.get("data") or {}


def _blocks(refs, inner):
    for start in range(0, len(refs), BATCH):
        chunk = refs[start:start + BATCH]
        parts = []
        for i, ref in enumerate(chunk):
            repo, number = ref.split("#")
            owner, name = repo.split("/")
            parts.append('r%d: repository(owner: "%s", name: "%s") { %s }' % (i, owner, name, inner(int(number))))
        data = graphql("{ " + " ".join(parts) + " }")
        yield chunk, data


def _item(node):
    if not node:
        return None
    if node["__typename"] == "Issue":
        return {"kind": "issue", "title": node["title"], "state": node["state"], "url": node["url"],
                "milestone": (node.get("milestone") or {}).get("title")}
    files = node.get("files") or {}
    return {"kind": "pr", "title": node["title"], "state": node["state"], "url": node["url"],
            "merged": node["merged"], "draft": node["isDraft"], "base": node["baseRefName"],
            "head": node["headRefName"], "body": node.get("body") or "",
            "files": [f["path"] for f in files.get("nodes") or []],
            "files_truncated": bool((files.get("pageInfo") or {}).get("hasNextPage"))}


def fetch_refs(refs):
    """{ref: item or None (not found or no access)} for issue and PR references."""
    found = {}
    query = lambda n: "issueOrPullRequest(number: %d) { __typename %s }" % (n, _ITEM)
    for chunk, data in _blocks(list(refs), query):
        for i, ref in enumerate(chunk):
            found[ref] = _item(((data.get("r%d" % i) or {}).get("issueOrPullRequest")))
    return found


def cross_referencing_prs(issues):
    """({issue ref: [PR refs that mention the issue]}, [issues with more than 100 such events])."""
    found, truncated = {}, []
    query = lambda n: "issue(number: %d) { %s }" % (n, _XREF)
    for chunk, data in _blocks(list(issues), query):
        for i, ref in enumerate(chunk):
            items = ((data.get("r%d" % i) or {}).get("issue") or {}).get("timelineItems") or {}
            nodes = items.get("nodes") or []
            if (items.get("pageInfo") or {}).get("hasNextPage"):
                truncated.append(ref)
            prs = ["%s#%d" % (s["repository"]["nameWithOwner"], s["number"])
                   for s in (n.get("source") or {} for n in nodes) if s.get("__typename") == "PullRequest"]
            found[ref] = list(dict.fromkeys(prs))
    return found, truncated


def stories_of(issues):
    """{issue ref: [{"ref", "title"}]}: the sub-issues whose title starts with [Story]."""
    found = {}
    query = lambda n: "issue(number: %d) { %s }" % (n, _SUB)
    for chunk, data in _blocks(list(issues), query):
        for i, ref in enumerate(chunk):
            subs = ((data.get("r%d" % i) or {}).get("issue") or {}).get("subIssues") or {}
            found[ref] = [{"ref": "%s#%d" % (s["repository"]["nameWithOwner"], s["number"]), "title": s["title"]}
                          for s in subs.get("nodes") or [] if s and s["title"].strip().lower().startswith(_STORY)]
    return found


def stories_by_title(repo, issues):
    """({issue ref: [{"ref", "title"}]}, True when the search was cut): the [Story] issues of repo whose
    title names the issue as name#n or owner/name#n. One search for all the issues."""
    found = gh_json(["search", "issues", "Story", "--repo", repo, "--match", "title", "--sort", "created",
                     "--limit", str(SEARCH_LIMIT), "--json", "number,title"]) or []
    stories = [s for s in found if s["title"].strip().lower().startswith(_STORY)]
    by_issue = {}
    for ref in issues:
        owner, name = ref.split("/")
        names = re.compile(r"(?<![\w./-])(?:%s/)?%s\b" % (re.escape(owner), re.escape(name)), re.I | re.A)
        by_issue[ref] = [{"ref": "%s#%d" % (repo, s["number"]), "title": s["title"]}
                         for s in stories if names.search(s["title"])]
    return by_issue, len(found) >= SEARCH_LIMIT


def private_repos(repos):
    """{repo: True when private} (None when it cannot be read)."""
    repos = list(dict.fromkeys(repos))
    parts = ['r%d: repository(owner: "%s", name: "%s") { isPrivate }' % ((i,) + tuple(r.split("/")))
             for i, r in enumerate(repos)]
    data = graphql("{ " + " ".join(parts) + " }") if parts else {}
    return {r: (data.get("r%d" % i) or {}).get("isPrivate") for i, r in enumerate(repos)}


def open_release_prs(cfg, repo):
    """Open release branch -> production PRs of repo, as refs."""
    prs = gh_json(["pr", "list", "-R", repo, "--base", cfg["production_branch"], "--state", "open",
                   "--json", "number,headRefName"]) or []
    return ["%s#%d" % (repo, p["number"]) for p in prs if branches.release_branch_version(cfg, p["headRefName"])]


def merged_release_prs(cfg, repo, since):
    """Release branch -> production PRs of repo merged at or after since (ISO time), as refs."""
    prs = gh_json(["pr", "list", "-R", repo, "--base", cfg["production_branch"], "--state", "merged",
                   "--json", "number,headRefName,mergedAt"]) or []
    return ["%s#%d" % (repo, p["number"]) for p in prs
            if p["mergedAt"] >= since and branches.release_branch_version(cfg, p["headRefName"])]


def is_release_pr(cfg, pr):
    return bool(pr) and pr["kind"] == "pr" and pr["base"] == cfg["production_branch"] \
        and branches.release_branch_version(cfg, pr["head"]) is not None


def is_container(cfg, pr):
    """A PR that only carries other PRs: a release branch, a collecting branch, a long-lived branch."""
    head = pr["head"]
    return (branches.release_branch_version(cfg, head) is not None
            or bool(cfg["head_prefix"]) and head.startswith(cfg["head_prefix"])
            or head in (cfg["production_branch"],) + branches.receive_only(cfg))


def refs_lines(ref, pr):
    """Refs written on the `Refs` lines of a PR body; HTML comments dropped."""
    return scope_refs.refs_line_refs(_COMMENT.sub("", pr["body"] or ""), ref.split("#")[0])


def sections(body):
    """{heading in lower case: text} of a PR body; HTML comments dropped."""
    found, current = {}, None
    for line in _COMMENT.sub("", body or "").splitlines():
        m = _HEADING.match(line)
        if m:
            current = m.group(1).lower()
            found[current] = []
        elif current is not None:
            found[current].append(line)
    return {k: "\n".join(v).strip() for k, v in found.items()}


def section(found, word):
    """Text of the first heading that contains word ('deploy', 'rollback', 'included'), or None."""
    return next((text for heading, text in found.items()
                 if word in heading and not heading.startswith("not ")), None)
