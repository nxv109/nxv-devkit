"""GitHub issue and issue-artifact calls (REST only: artifacts are not in GraphQL).

https://docs.github.com/en/rest/issues/artifacts — a write may answer 429; it is retried after a
pause, a few times, so a run that creates ten artifacts in a row does not stop halfway.
"""
import json
import time

from release.gh import GhError, run_gh

API_VERSION = "2026-03-10"
RETRIES = (5, 15, 30)


def _call(method, path, payload=None):
    args = ["api", "-X", method, "-H", "X-GitHub-Api-Version: " + API_VERSION, path]
    if payload is not None:
        args += ["--input", "-"]
    stdin = json.dumps(payload, ensure_ascii=False) if payload is not None else None
    for pause in RETRIES + (None,):
        proc = run_gh(args, stdin=stdin)
        if proc.returncode == 0:
            text = proc.stdout.strip()
            return json.loads(text) if text else None
        if pause is None or not ("429" in proc.stderr or "rate limit" in proc.stderr.lower()):
            raise GhError("gh api %s %s\n%s" % (method, path, proc.stderr.strip()))
        time.sleep(pause)


def create_issue(repo, title, body):
    """New issue with no assignee, label, type or milestone: the user fills those in."""
    return _call("POST", "repos/%s/issues" % repo, {"title": title, "body": body})


def update_issue_body(repo, number, body):
    return _call("PATCH", "repos/%s/issues/%d" % (repo, number), {"body": body})


def get_issue(repo, number):
    return _call("GET", "repos/%s/issues/%d" % (repo, number))


def open_issues_titled(repo, title):
    """Numbers of the open issues of repo with exactly this title (latest 100 open issues)."""
    found = _call("GET", "repos/%s/issues?state=open&per_page=100" % repo) or []
    return [i["number"] for i in found if i.get("title") == title and "pull_request" not in i]


def list_artifacts(repo, number):
    found = _call("GET", "repos/%s/issues/%d/artifacts?per_page=100" % (repo, number)) or []
    return found.get("artifacts", []) if isinstance(found, dict) else found


def get_artifact(repo, number, artifact):
    """The artifact, from either documented response: flat, or {"artifact": {...}, "versions": [...]}.
    GhError without a body: read as empty, it would be rewritten and its ticks lost."""
    path = "repos/%s/issues/%d/artifacts/%d" % (repo, number, artifact)
    found = _call("GET", path) or {}
    found = found.get("artifact") or found
    if not isinstance(found.get("body"), str):
        raise GhError("gh api GET %s\nno artifact body in the response" % path)
    return found


def update_artifact(repo, number, artifact, body):
    """A new version of the artifact; GitHub keeps the old one in its history."""
    return _call("PATCH", "repos/%s/issues/%d/artifacts/%d" % (repo, number, artifact), {"body": body})


def create_artifact(repo, number, name, body):
    return _call("POST", "repos/%s/issues/%d/artifacts" % (repo, number), {"name": name, "body": body})
