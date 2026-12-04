"""Code access of the review-release-pr scripts: a bare, blobless clone per repo in the temp dir.

PR metadata comes from GitHub through `gh`. The diff and the merge commits come from the clone:
GitHub has no API for `git show --remerge-diff`, which shows how a merge conflict was resolved.
A local checkout of the project is never touched. Python 3.9 compatible.
"""
import os
import re
import subprocess
import tempfile

from release.gh import GhError, gh_ok, git

CACHE_DIR = os.path.join(tempfile.gettempdir(), "nxv-release-review")
# Lockfiles and generated API docs: listed, but left out of the diff to read.
SKIPPED_FILE = re.compile(
    r"(?:^|/)(?:package-lock\.json|yarn\.lock|pnpm-lock\.yaml|Gemfile\.lock)$"
    r"|^public/api-doc/|\.snap$|\.min\.js$|\.map$"
)
# Checklist items are the "## N. Name" headings of the side's checklist file.
_ITEM_HEADING = re.compile(r"^##\s+\d+\.\s+(.+?)\s*$", re.M)


def checklist_items(path):
    """Item names of a checklist file, in order."""
    with open(path, encoding="utf-8") as handle:
        return _ITEM_HEADING.findall(handle.read())


def ensure_clone(repo, branches):
    """Bare blobless clone of repo with the given branches fetched; returns its path.

    Blobs are fetched on demand, so only the files the diff touches are downloaded.
    """
    path = os.path.join(CACHE_DIR, repo.replace("/", "__") + ".git")
    if not os.path.isdir(path):
        os.makedirs(CACHE_DIR, exist_ok=True)
        gh_ok(["repo", "clone", repo, path, "--", "--bare", "--filter=blob:none", "--quiet"])
    refspecs = ["+refs/heads/%s:refs/heads/%s" % (b, b) for b in branches]
    git(path, ["fetch", "--quiet", "--force", "origin"] + refspecs)
    return path


def show(path, ref, file):
    """Content of file at ref, or None when it does not exist there."""
    try:
        return git(path, ["show", "%s:%s" % (ref, file)])
    except GhError:
        return None


def conflicts_with(path, base, head):
    """Files that conflict when head is merged into base now ([] = merges cleanly)."""
    proc = subprocess.run(["git", "-C", path, "merge-tree", "--write-tree", "--name-only",
                           "--no-messages", base, head], capture_output=True, text=True)
    if proc.returncode == 0:
        return []
    if proc.returncode == 1:
        return proc.stdout.splitlines()[1:]  # first line is the tree id
    raise GhError("git merge-tree %s %s\n%s" % (base, head, proc.stderr.strip()))


def is_skipped(path):
    return bool(SKIPPED_FILE.search(path))
