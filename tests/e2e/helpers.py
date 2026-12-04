"""Shared fixtures of the e2e tests: import paths and a multi-site config like a real one."""
import os
import subprocess
import sys

PLUGIN_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRIPTS = os.path.join(PLUGIN_ROOT, "skills", "test-pr-e2e", "scripts")
TEMPLATE = os.path.join(PLUGIN_ROOT, "skills", "test-pr-e2e", "workspace-template")
sys.path[:0] = [os.path.join(PLUGIN_ROOT, "lib"), SCRIPTS]
sys.dont_write_bytecode = True

from e2e import config  # noqa: E402

MULTI_SITE = {
    "language": "vi",
    "verify": {"playwright_dir": "qa/e2e"},
    "e2e": {
        "locale": "ja-JP",
        "timezone": "Asia/Tokyo",
        "chrome_language": "ja",
        "busy_selector": ".spinner",
        "pr_template_placeholders": ["Write what to check."],
        "process_notes": "docs/e2e-notes.md",
        "sites": {
            "shop-web": {"repo": "acme/shop-web", "label": "shop site", "local_dir": "apps/web",
                         "stg_hosts": ["stg.shop.example"]},
            "shop-fan": {"repo": "acme/shop-fan", "login": True, "env_prefix": "FAN",
                         "login_form": {"path": "/signin"}, "dev_env": {"NEXTAUTH_URL": "{origin}", "N": 1},
                         "stg_hosts": ["stg-tenant-*.example.info"]},
            "shop-artist": {"repo": "acme/shop-artist", "stg_hosts": ["stg-tenant-*.example.info"],
                            "stg_path_prefix": "/artists"},
        },
    },
}


def multi_site_settings(root="/project"):
    return config.build(MULTI_SITE, root)


def git(cwd, *args):
    subprocess.run(["git", "-c", "protocol.file.allow=always", "-c", "user.email=t@example.com",
                    "-c", "user.name=t"] + list(args), cwd=cwd, check=True, capture_output=True)
