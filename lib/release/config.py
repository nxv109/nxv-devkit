"""Project settings of the release skills: the `release:` section of .claude/nxv-devkit.yml.

The file lives in the consuming project, at the git toplevel of the working directory. It is
data only. A missing file or key falls back to the default below, so a single-repo project
needs no file at all; a key of the wrong type is reported on stderr and replaced by its default.
Schema: references/config-schema.md of the plugin ("release").
"""
import os
import re
import sys

from devkit.project import project_root, read_config, remote_repo
from devkit.settings import merge, names, path, section, warn
from devkit.yaml_loader import ConfigError, read_yaml  # noqa: F401 (re-exported)

PLUGIN_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

DEFAULTS = {
    "production_branch": "main",
    "release_branch": "release_v",
    "legacy_release_branches": [],
    "head_prefix": "",
    "staging_branch": "staging",
    "long_lived": [],
    "tag_prefix": "",
    "timezone": "",
    "release_label": "Scheduled release",
    "major_dependencies": [],
    "targets": {},
    "groups": {"product": {}, "site": {}},
    "checklists": {
        "fe": "skills/review-release-pr/defaults/fe-checklist.md",
        "be": "skills/review-release-pr/defaults/be-checklist.md",
        "release_checks": "skills/create-release-issue/defaults/release-checks.md",
    },
    "templates": {
        "pr_body": "skills/prepare-release-pr/defaults/pr-body-template.md",
        "release_notes": "skills/create-release-tag/defaults/release-notes-template.md",
        "release_issue": "skills/create-release-issue/defaults/release-issue-body.md",
    },
    "issue": {"title": "[OPERATION] Release $date", "approval_label": "Client approval", "infra_repos": []},
    "process_notes": "",
}
_REPO = re.compile(r"^[\w.-]+/[\w.-]+$")
_SIDES = ("fe", "be")
_NAME_LISTS = ("legacy_release_branches", "long_lived", "major_dependencies")
_TIMEZONE = re.compile(r"[+-]\d{2}:?\d{2}")
_cache = {}


def _clean(merged):
    """Values whose container type was right but whose contents cannot be used."""
    if not merged["release_branch"]:
        warn("release.release_branch must not be empty; using the default")
        merged["release_branch"] = DEFAULTS["release_branch"]
    for key in _NAME_LISTS:
        merged[key] = names(merged[key], "release." + key)
    groups = {}
    for kind in ("product", "site"):
        given = merged["groups"].get(kind) or {}
        named = {str(name): names(members, "release.groups.%s.%s" % (kind, name))
                 for name, members in given.items()}
        groups[kind] = {name: members for name, members in named.items() if members}
    merged["groups"] = groups
    if "$date" not in merged["issue"]["title"]:
        warn("release.issue.title must contain $date; using the default")
        merged["issue"] = dict(merged["issue"], title=DEFAULTS["issue"]["title"])
    infra = merged["issue"]["infra_repos"]
    kept = [r for r in infra if isinstance(r, str) and _REPO.match(r)]
    if len(kept) != len(infra):
        warn("release.issue.infra_repos: only owner/repo names are kept")
    merged["issue"] = dict(merged["issue"], infra_repos=kept)
    if merged["timezone"] and not _TIMEZONE.fullmatch(merged["timezone"]):
        warn("release.timezone must look like +09:00; using the machine's time zone")
        merged["timezone"] = ""
    return merged


def _targets(raw, root):
    """{key: {repo, side, stack, staging}}; without targets, the project's own GitHub repo."""
    if not raw:
        repo = remote_repo(root)
        return {repo.split("/")[1]: {"repo": repo, "side": None, "stack": None, "staging": []}} \
            if repo else {}
    targets = {}
    for key, spec in raw.items():
        spec = spec if isinstance(spec, dict) else {}
        repo = spec.get("repo")
        if not isinstance(repo, str) or not _REPO.match(repo):
            raise ConfigError("release.targets.%s.repo must be owner/name, got %r" % (key, repo))
        side = spec.get("side")
        if side not in _SIDES + (None,):
            raise ConfigError("release.targets.%s.side must be fe or be, got %r" % (key, side))
        stack = spec.get("stack")
        if stack is not None and not isinstance(stack, str):
            warn("release.targets.%s.stack must be a name; ignored" % key)
            stack = None
        targets[str(key)] = {"repo": repo, "side": side, "stack": stack,
                             "staging": names(spec.get("staging") or [], "release.targets.%s.staging" % key)}
    return targets


def build(data, root):
    """Settings dict from the parsed YAML (the whole file) and the project root."""
    given = section(data, "release")
    merged = _clean(merge(DEFAULTS, given, "release.", opaque=("targets",)))
    settings = dict(merged, root=root, language=(data or {}).get("language"))
    settings["targets"] = _targets(merged["targets"], root)
    for group in ("checklists", "templates"):
        settings[group] = {
            name: path(value, root if value != DEFAULTS[group].get(name) else PLUGIN_ROOT)
            for name, value in merged[group].items()}
    settings["process_notes"] = path(merged["process_notes"], root)
    return settings


def load(cwd=None):
    """Settings of the project around cwd (cached per process)."""
    root = project_root(cwd)
    if root not in _cache:
        _cache[root] = build(read_config(root), root)
    return _cache[root]


def get():
    """Settings of the current project; exits with the reason when the config is unusable."""
    try:
        return load()
    except ConfigError as exc:
        sys.exit(str(exc))
