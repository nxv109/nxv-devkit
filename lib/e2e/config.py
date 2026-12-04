"""Project settings of the test-pr-e2e skill: the `e2e:` section of .claude/nxv-devkit.yml.

The workspace (the Playwright folder) is `verify.playwright_dir`, default `e2e`. Without
`e2e.sites`, the project's own GitHub repo is the only site and is served locally from the
project root. Schema: references/config-schema.md of the plugin ("e2e").
"""
import re
import sys

from devkit.project import project_root, read_config, remote_repo
from devkit.settings import merge, names, path, section, warn
from devkit.yaml_loader import ConfigError  # noqa: F401 (re-exported)

DEFAULTS = {
    "staging_branch": "staging",
    "locale": "",
    "timezone": "",
    "chrome_language": "",
    "local_port": 3000,
    "busy_selector": "",
    "pr_template_placeholders": [],
    "process_notes": "",
    "sites": {},
}
LOGIN_FORM = {"path": "/login", "email": 'input[name="email"]', "password": 'input[name="password"]',
              "submit": 'form button[type="submit"]'}
SITE_DEFAULTS = {
    "repo": "", "label": "", "env_prefix": "", "local_dir": "", "dev_command": "pnpm dev -p {port}",
    "dev_env": {}, "login": False, "login_form": LOGIN_FORM, "stg_hosts": [], "stg_path_prefix": "",
}
_REPO = re.compile(r"^[\w.-]+/[\w.-]+$")
_SITE_NAME = re.compile(r"^[a-z0-9][a-z0-9-]*$")


def _env_prefix(name):
    return re.sub(r"[^A-Z0-9]+", "_", name.upper()).strip("_")


def _site(name, spec, root):
    where = "e2e.sites.%s." % name
    if not _SITE_NAME.match(name):
        raise ConfigError("e2e.sites.%s: site names are lowercase letters, digits and '-'" % name)
    site = merge(SITE_DEFAULTS, spec if isinstance(spec, dict) else {}, where, opaque=("dev_env",))
    if not _REPO.match(site["repo"]):
        raise ConfigError("%srepo must be owner/name, got %r" % (where, site["repo"]))
    if not site["dev_command"].strip():
        warn("%sdev_command must not be empty; using the default" % where)
        site["dev_command"] = SITE_DEFAULTS["dev_command"]
    site["stg_hosts"] = names(site["stg_hosts"], where + "stg_hosts")
    site["dev_env"] = {str(k): str(v) for k, v in site["dev_env"].items()}
    site["label"] = site["label"] or name
    site["env_prefix"] = _env_prefix(site["env_prefix"] or name)
    site["local_dir"] = path(site["local_dir"], root)
    return site


def _sites(raw, root):
    if raw:
        sites = {str(name): _site(str(name), spec, root) for name, spec in raw.items()}
        prefixes = [site["env_prefix"] for site in sites.values()]
        shared = sorted({p for p in prefixes if prefixes.count(p) > 1})
        if shared:
            raise ConfigError("e2e.sites: env_prefix %s is used by more than one site; each site needs "
                              "its own URL and account variables" % ", ".join(shared))
        return sites
    repo = remote_repo(root)
    if not repo:
        return {}
    name = re.sub(r"[^a-z0-9-]+", "-", repo.split("/")[1].lower()).strip("-")
    return {name: _site(name, {"repo": repo, "local_dir": "."}, root)}


def build(data, root):
    """Settings dict from the parsed YAML (the whole file) and the project root."""
    merged = merge(DEFAULTS, section(data, "e2e"), "e2e.", opaque=("sites",))
    merged["pr_template_placeholders"] = names(merged["pr_template_placeholders"],
                                               "e2e.pr_template_placeholders")
    verify = section(data, "verify")
    workspace = verify.get("playwright_dir") if isinstance(verify.get("playwright_dir"), str) else ""
    return dict(merged, root=root, language=(data or {}).get("language"),
                workspace=path(workspace or "e2e", root), sites=_sites(merged["sites"], root),
                process_notes=path(merged["process_notes"], root))


def site_of_repo(settings, repo):
    """(site name, site) serving that owner/name repo, or (None, None)."""
    return next(((n, s) for n, s in settings["sites"].items() if s["repo"].lower() == repo.lower()),
                (None, None))


def load(cwd=None):
    root = project_root(cwd)
    return build(read_config(root), root)


def get():
    """Settings of the current project; exits with the reason when the config is unusable."""
    try:
        return load()
    except ConfigError as exc:
        sys.exit(str(exc))

