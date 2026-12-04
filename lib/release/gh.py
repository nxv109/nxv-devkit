"""gh and git calls of the release skills. Python 3.9, stdlib only."""
import json
import subprocess


class GhError(RuntimeError):
    """A gh or git call failed for a reason other than 'not found'."""


def run_gh(args, stdin=None):
    return subprocess.run(["gh"] + list(args), input=stdin, capture_output=True, text=True)


def gh_ok(args):
    proc = run_gh(args)
    if proc.returncode != 0:
        raise GhError("gh %s\n%s" % (" ".join(args), proc.stderr.strip()))
    return proc.stdout


def gh_json(args):
    out = gh_ok(args).strip()
    return json.loads(out) if out else None


def git(path, args):
    cmd = ["git", "-C", path] + list(args)
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise GhError("%s\n%s" % (" ".join(cmd), proc.stderr.strip()))
    return proc.stdout


def ref_sha(repo, ref):
    """Commit sha of refs/<ref> (e.g. 'heads/master', 'tags/1.2.2'), or None when it does not exist."""
    proc = run_gh(["api", "repos/%s/git/ref/%s" % (repo, ref), "--jq", ".object.sha"])
    if proc.returncode == 0:
        return proc.stdout.strip()
    if "404" in proc.stderr or "Not Found" in proc.stderr:
        return None
    raise GhError("gh api ref %s/%s\n%s" % (repo, ref, proc.stderr.strip()))


def matching_refs(repo, prefix):
    """Short names of refs starting with prefix, e.g. prefix='heads/release_v' or 'tags'."""
    kind = prefix.split("/", 1)[0]
    out = gh_ok(["api", "--paginate", "repos/%s/git/matching-refs/%s" % (repo, prefix),
                 "--jq", ".[].ref"])
    strip = "refs/%s/" % kind
    return [line[len(strip):] for line in out.splitlines() if line.startswith(strip)]


def compare(repo, base, head):
    """GitHub compare base...head: what head has that base does not (up to 250 commits)."""
    return gh_json(["api", "repos/%s/compare/%s...%s" % (repo, base, head)]) or {}
