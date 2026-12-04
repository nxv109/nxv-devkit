#!/usr/bin/env python3
"""Create the Playwright workspace of the project from the plugin's template, or refresh its site data.

Usage:
  init-e2e-workspace.py [--dry-run]     # create <workspace> (verify.playwright_dir, default e2e)
  init-e2e-workspace.py --refresh       # rewrite sites.json and .env.example after an e2e: change

Never overwrites a file that already exists, except sites.json and .env.example with --refresh.
Never reads or writes .env.<env> files: the user fills them from .env.example.
Keeps the workspace out of git: adds it to .git/info/exclude when git does not ignore it yet.
Prints one JSON object with what it did and the next commands to run.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True  # keep __pycache__ out of the plugin
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "..", "lib")]

from e2e import config  # noqa: E402

TEMPLATE = os.path.join(os.path.dirname(HERE), "workspace-template")
GENERATED = ("sites.json", ".env.example")


def sites_json(cfg):
    keys = ("label", "env_prefix", "login", "login_form", "local_dir", "dev_command", "dev_env")
    return {
        "locale": cfg["locale"], "timezone": cfg["timezone"], "chromeLanguage": cfg["chrome_language"],
        "localPort": cfg["local_port"], "busySelector": cfg["busy_selector"],
        "sites": [dict({"name": name}, **{k: site[k] for k in keys}) for name, site in cfg["sites"].items()],
    }


def env_example(cfg):
    lines = ["# Copy to .env.stg and .env.local (E2E_TARGET picks which one is loaded; default stg).",
             "# Never commit the copies. Use test accounts, never production ones.",
             "# Leave a URL empty to skip that site.", ""]
    for name, site in cfg["sites"].items():
        prefix = site["env_prefix"]
        lines += ["# %s (%s)" % (site["label"], name), "%s_URL=" % prefix]
        if site["login"]:
            lines += ["%s_EMAIL=" % prefix, "%s_PASSWORD=" % prefix]
        lines += ["# Extra texts to blur in videos and screenshots, comma-separated (the email always is)",
                  "%s_MASK_TEXT=" % prefix,
                  "# Basic auth in front of the site (staging only)",
                  "%s_BASIC_AUTH_USER=" % prefix, "%s_BASIC_AUTH_PASSWORD=" % prefix, ""]
    lines += ["# Delay between actions in ms, so the video is easy to follow", "SLOW_MO=300", ""]
    return "\n".join(lines)


def template_files():
    for base, _, names in os.walk(TEMPLATE):
        for name in sorted(names):
            if name != ".DS_Store":
                yield os.path.relpath(os.path.join(base, name), TEMPLATE)


def copy_template(workspace, dry_run):
    created, kept = [], []
    for rel in sorted(template_files()):
        dest = os.path.join(workspace, rel)
        if os.path.exists(dest):
            kept.append(rel)
            continue
        created.append(rel)
        if not dry_run:
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            shutil.copy2(os.path.join(TEMPLATE, rel), dest)
    return created, kept


def exclude_from_git(root, workspace, dry_run):
    """'added' / 'already ignored' / 'outside the repo' / 'not a git repo'."""
    rel = os.path.relpath(workspace, root)
    if rel == os.pardir or rel.startswith(os.pardir + os.sep):
        return "outside the repo"
    ignored = subprocess.run(["git", "-C", root, "check-ignore", "-q", os.path.join(rel, "x")])
    if ignored.returncode == 0:
        return "already ignored"
    git_path = subprocess.run(["git", "-C", root, "rev-parse", "--git-path", "info/exclude"],
                              capture_output=True, text=True)
    if git_path.returncode != 0:
        return "not a git repo"
    exclude = os.path.join(root, git_path.stdout.strip())
    if not dry_run:
        os.makedirs(os.path.dirname(exclude), exist_ok=True)
        with open(exclude, "a", encoding="utf-8") as handle:
            handle.write("\n# nxv test-pr-e2e workspace (local only)\n/%s/\n" % rel.replace(os.sep, "/"))
    return "added"


def write_generated(cfg, workspace, overwrite, dry_run):
    written = []
    contents = {"sites.json": json.dumps(sites_json(cfg), ensure_ascii=False, indent=2) + "\n",
                ".env.example": env_example(cfg)}
    for name in GENERATED:
        dest = os.path.join(workspace, name)
        if os.path.exists(dest) and not overwrite:
            continue
        written.append(name)
        if not dry_run:
            os.makedirs(workspace, exist_ok=True)
            with open(dest, "w", encoding="utf-8") as handle:
                handle.write(contents[name])
    return written


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("--refresh", action="store_true", help="rewrite sites.json and .env.example")
    parser.add_argument("--dry-run", action="store_true", help="show what would be done, write nothing")
    args = parser.parse_args()
    cfg = config.get()
    workspace = cfg["workspace"]
    if not cfg["sites"]:
        sys.exit("No site to test: set e2e.sites in .claude/nxv-devkit.yml (or run inside a GitHub clone).")
    if os.path.realpath(workspace) == os.path.realpath(cfg["root"]):
        sys.exit("The workspace would be the project root; set verify.playwright_dir to a folder such as e2e.")
    exists = os.path.isfile(os.path.join(workspace, "playwright.config.ts"))
    if args.refresh and not exists:
        sys.exit("There is no workspace at %s to refresh; run without --refresh to create it." % workspace)
    if args.refresh and not os.path.isfile(os.path.join(workspace, "sites.json")):
        sys.exit("%s was not created from the template (no sites.json); refresh would overwrite its "
                 ".env.example. Edit that workspace by hand." % workspace)
    if exists and not args.refresh:
        print(json.dumps({"status": "exists", "workspace": workspace}, indent=2))
        return
    created, kept = ([], []) if args.refresh else copy_template(workspace, args.dry_run)
    written = write_generated(cfg, workspace, args.refresh, args.dry_run)
    result = {
        "status": ("would_refresh" if args.refresh else "would_create") if args.dry_run
        else ("refreshed" if args.refresh else "created"),
        "workspace": workspace, "created": created, "kept_existing": kept, "generated": written,
        "git_exclude": exclude_from_git(cfg["root"], workspace, args.dry_run),
        "sites": list(cfg["sites"]),
        "next": ["cd %s && pnpm install && pnpm exec playwright install chromium" % workspace,
                 "cp .env.example .env.stg && cp .env.example .env.local, then fill them in (the user, not the agent)"],
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
