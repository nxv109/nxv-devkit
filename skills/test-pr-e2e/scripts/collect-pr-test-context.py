#!/usr/bin/env python3
"""Collect what is needed to plan a browser check of frontend PRs (the sites of e2e.sites).

Usage: collect-pr-test-context.py <PR> [<PR> ...]
  <PR> = https://github.com/<owner>/<repo>/pull/<n> | <owner>/<repo>#<n> | <repo>#<n>
  (<repo>#<n> works when every configured site has the same owner)

Prints one JSON object: {"workspace": {...}, "prs": [...], "errors": [...]}.
"""
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True  # keep __pycache__ out of the plugin
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "..", "lib")]

import pr_text  # noqa: E402
from e2e import config  # noqa: E402

MAX_LINKED_BODY = 4000


def gh(*args):
    result = subprocess.run(["gh"] + list(args), capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "gh %s failed" % " ".join(args))
    return result.stdout


def default_owner(cfg):
    owners = {site["repo"].split("/")[0] for site in cfg["sites"].values()}
    return owners.pop() if len(owners) == 1 else None


def parse_pr_ref(cfg, ref):
    m = re.match(r"^https://github\.com/([\w.-]+)/([\w.-]+)/pull/(\d+)", ref)
    if m:
        return m.group(1), m.group(2), int(m.group(3))
    m = re.match(r"^(?:([\w.-]+)/)?([\w.-]+)#(\d+)$", ref)
    if m and (m.group(1) or default_owner(cfg)):
        return m.group(1) or default_owner(cfg), m.group(2), int(m.group(3))
    raise ValueError("Not a PR reference: %s" % ref)


def linked_items(owner, repo, body):
    items = []
    for full_repo, number in pr_text.issue_refs(body, owner, repo):
        try:
            data = json.loads(gh("api", "repos/%s/issues/%d" % (full_repo, number)))
        except RuntimeError as error:
            items.append({"ref": "%s#%d" % (full_repo, number), "error": str(error)})
            continue
        items.append({
            "ref": "%s#%d" % (full_repo, number),
            "kind": "pull" if data.get("pull_request") else "issue",
            "title": data.get("title", ""),
            "state": data.get("state", ""),
            "body": (data.get("body") or "")[:MAX_LINKED_BODY],
        })
    return items


def contained_in(full_repo, branch, sha):
    if not sha:
        return False
    try:
        status = json.loads(gh("api", "repos/%s/compare/%s...%s" % (full_repo, branch, sha)))["status"]
    except (RuntimeError, KeyError, ValueError):
        return None
    return status in ("identical", "behind")


def collect(cfg, ref):
    owner, repo, number = parse_pr_ref(cfg, ref)
    full_repo = "%s/%s" % (owner, repo)
    name, site = config.site_of_repo(cfg, full_repo)
    if site is None:
        raise ValueError("%s#%d: not a site of e2e.sites (%s)" % (
            full_repo, number, ", ".join(s["repo"] for s in cfg["sites"].values()) or "none configured"))
    pr = json.loads(gh(
        "pr", "view", str(number), "-R", full_repo, "--json",
        "number,title,url,state,isDraft,mergedAt,mergeCommit,baseRefName,headRefName,headRefOid,body,files,author",
    ))
    body = pr.get("body") or ""
    url_hints, paths = pr_text.urls_and_paths(cfg, body)
    merge_sha = (pr.get("mergeCommit") or {}).get("oid")
    in_staging = contained_in(full_repo, cfg["staging_branch"], merge_sha or pr["headRefOid"])
    return {
        "repo": full_repo,
        "number": pr["number"],
        "url": pr["url"],
        "title": pr["title"],
        "author": (pr.get("author") or {}).get("login", ""),
        "state": pr["state"],
        "draft": pr["isDraft"],
        "merged_at": pr.get("mergedAt"),
        "base": pr["baseRefName"],
        "head": pr["headRefName"],
        "head_sha": pr["headRefOid"],
        "merge_sha": merge_sha,
        "site": name,
        "site_label": site["label"],
        "local_dir": site["local_dir"],
        "in_staging": in_staging,
        "suggested_env": "stg" if in_staging else "local",
        "check_notes": pr_text.check_notes(body, cfg["pr_template_placeholders"]),
        "url_hints": url_hints,
        "paths_in_body": paths,
        "linked": linked_items(owner, repo, body),
        "files": [
            {
                "path": f["path"],
                "additions": f["additions"],
                "deletions": f["deletions"],
                "is_test": bool(re.search(r"(__tests__/|\.test\.|\.spec\.)", f["path"])),
            }
            for f in pr.get("files", [])
        ],
        "body": body,
    }


def main(argv):
    if not argv:
        print(__doc__, file=sys.stderr)
        return 2
    cfg = config.get()
    workspace = cfg["workspace"]
    output = {"workspace": {"dir": workspace,
                            "ready": os.path.isfile(os.path.join(workspace, "playwright.config.ts"))},
              "process_notes": cfg["process_notes"],
              "prs": [], "errors": []}
    for ref in argv:
        try:
            output["prs"].append(collect(cfg, ref))
        except (ValueError, RuntimeError) as error:
            output["errors"].append({"ref": ref, "error": str(error)})
    json.dump(output, sys.stdout, ensure_ascii=False, indent=2)
    print()
    return 1 if output["errors"] and not output["prs"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
