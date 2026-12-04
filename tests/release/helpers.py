"""Shared fixtures of the release tests: import paths and a multi-repo config like a real one."""
import os
import sys

PLUGIN_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(PLUGIN_ROOT, "lib"))
sys.dont_write_bytecode = True

from release import config  # noqa: E402


def script_dir(skill):
    return os.path.join(PLUGIN_ROOT, "skills", skill, "scripts")


def use_scripts(skill):
    path = script_dir(skill)
    if path not in sys.path:
        sys.path.insert(0, path)


MULTI_REPO = {
    "language": "vi",
    "release": {
        "production_branch": "master",
        "legacy_release_branches": ["releases/v", "release/v"],
        "head_prefix": "feature.weekly-",
        "long_lived": ["develop", "staging"],
        "timezone": "+09:00",
        "major_dependencies": ["rails"],
        "targets": {
            "shop-as": {"repo": "acme/shop-web", "side": "fe", "stack": "node"},
            "shop-fc": {"repo": "acme/shop-fan", "side": "fe", "stack": "node"},
            "shop-api": {"repo": "acme/shop-api", "side": "be", "stack": "rails",
                         "staging": ["staging1", "staging2"]},
            "blog-as": {"repo": "acme/blog-web", "side": "fe", "stack": "node"},
            "blog-api": {"repo": "acme/blog-api", "side": "be", "stack": "rails"},
        },
        "groups": {"product": {"both": ["shop", "blog"]},
                   "site": {"both": ["as", "fc"], "all": ["as", "fc", "api"]}},
        "checklists": {"be": ".claude/release/be-checklist.md"},
    },
}


def multi_repo_settings(root="/project"):
    return config.build(MULTI_REPO, root)
