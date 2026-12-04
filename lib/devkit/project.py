"""Where the consuming project is, and its config file (.claude/nxv-devkit.yml)."""
import os
import re
import subprocess

from devkit.yaml_loader import read_yaml

CONFIG_FILE = os.path.join(".claude", "nxv-devkit.yml")


def _git(cwd, *args):
    proc = subprocess.run(["git"] + list(args), cwd=cwd, capture_output=True, text=True)
    return proc.stdout.strip() if proc.returncode == 0 else ""


def project_root(cwd=None):
    """Git toplevel of cwd; inside a submodule whose toplevel has no config, the superproject."""
    top = _git(cwd, "rev-parse", "--show-toplevel")
    if not top:
        return os.path.abspath(cwd or os.getcwd())
    if not os.path.isfile(os.path.join(top, CONFIG_FILE)):
        superproject = _git(cwd, "rev-parse", "--show-superproject-working-tree")
        if superproject:
            return superproject
    return top


def read_config(root):
    """The whole parsed config file of the project, or {} when it has none."""
    path = os.path.join(root, CONFIG_FILE)
    return read_yaml(path) if os.path.isfile(path) else {}


def remote_repo(root):
    """owner/name of the project's GitHub origin, or None."""
    url = _git(root, "remote", "get-url", "origin")
    m = re.search(r"github\.com[:/]([\w.-]+/[\w.-]+?)(?:\.git)?$", url)
    return m.group(1) if m else None
