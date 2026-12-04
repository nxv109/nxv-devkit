"""Turn the head-branch diff (head vs production) into MAJOR / MINOR / PATCH evidence.

The output is a recommendation plus the evidence behind it; the user confirms the version.
  - MAJOR: an explicit BREAKING CHANGE / `type!:` marker, or a major upgrade of a dependency
    named in release.major_dependencies (e.g. rails).
  - MINOR: `feat:` commits, `feature.new.*` / `feat/*` branches, new page files (Next.js / Nuxt),
    new Rails controllers and tables, a major upgrade of any other dependency.
  - PATCH: everything else (fixes, security fixes, dependency patch / minor bumps, config).
Migrations are also listed under "rollback_risk", whatever the level: a schema change is what
redeploying the previous version does not undo.
"""
import re

from release.files import TEST_FILE

_BREAKING = re.compile(r"BREAKING[ -]CHANGE|^\w+(\([^)]*\))?!:", re.I)
_FEAT_SUBJECT = re.compile(r"^feat(?:\(|:|\s|\[)", re.I)
_FEAT_BRANCH = re.compile(r"^(?:feature\.new|feature/|feat/|feat\.)", re.I)
# Next.js pages router (not api/ or _app-style files), app router page files, Nuxt pages.
_PAGE_FILE = re.compile(
    r"(?:^|/)pages/(?!api/)(?!_)[^\s]*\.(?:tsx|jsx|ts|js|vue)$"
    r"|(?:^|/)app/(?:.*/)?page\.(?:tsx|jsx|ts|js)$"
)
# Rails: a new controller is a new endpoint or admin screen; a create_* migration a new table.
_CONTROLLER_FILE = re.compile(r"(?:^|/)app/controllers/.+_controller\.rb$")
_MIGRATION_FILE = re.compile(r"(?:^|/)db/migrate/\d+_(\w+)\.rb$")
# Dependency lines of a package.json or Gemfile.lock patch -> (sign, name, version).
_NPM_LINE = re.compile(r'^([+-])\s*"([^"]+)":\s*"[~^>=<\s]*v?(\d+\.\d+\.\d+[^"]*)"')
# Top-level gems sit 4 spaces deep in Gemfile.lock; a platform suffix (-x86_64-linux) is dropped.
_GEM_LINE = re.compile(r"^([+-]) {4}([A-Za-z0-9_.-]+) \((\d+\.\d+[^)\s-]*)[^)]*\)$")
_SKIP_KEYS = {
    "version", "node", "npm", "yarn", "pnpm",
    # Rails components always move with the rails gem itself; listing them is noise.
    "actioncable", "actionmailbox", "actionmailer", "actionpack", "actiontext", "actionview",
    "activejob", "activemodel", "activerecord", "activestorage", "activesupport", "railties",
}
_MAX_EVIDENCE = 12


def _dep_pattern(filename):
    if filename.endswith("package.json"):
        return _NPM_LINE
    if filename.endswith("Gemfile.lock"):
        return _GEM_LINE
    return None


def _triple(text):
    m = re.match(r"(\d+)\.(\d+)(?:\.(\d+))?", text)
    return tuple(int(x or 0) for x in m.groups())


def _level(old, new):
    """Semver level of old -> new; 8.1.4 -> 8.1.4.1 counts as patch."""
    a, b = _triple(old), _triple(new)
    return "major" if b[0] != a[0] else "minor" if b[1] != a[1] else "patch"


def dependency_changes(files):
    """Version changes of packages in any package.json or Gemfile.lock touched by the diff."""
    changes = []
    for f in files:
        pattern = _dep_pattern(f["filename"])
        if not pattern:
            continue
        before, after = {}, {}
        for line in (f.get("patch") or "").splitlines():
            m = pattern.match(line)
            if not m or m.group(2) in _SKIP_KEYS:
                continue
            (before if m.group(1) == "-" else after)[m.group(2)] = m.group(3)
        for name in sorted(set(before) & set(after)):
            old, new = before[name], after[name]
            if old != new:
                changes.append({"file": f["filename"], "name": name, "from": old, "to": new,
                                "level": _level(old, new)})
        for name in sorted(set(after) - set(before)):
            changes.append({"file": f["filename"], "name": name, "from": None,
                            "to": after[name], "level": "added"})
    return changes


def _file_signals(files, signals):
    for f in files:
        name = f["filename"]
        added = f.get("status") == "added" and not TEST_FILE.search(name)
        if added and _PAGE_FILE.search(name):
            signals["minor"].append("new page file: " + name)
        elif added and _CONTROLLER_FILE.search(name):
            signals["minor"].append("new controller: " + name)
        migration = _MIGRATION_FILE.search(name)
        if migration:
            if added and migration.group(1).startswith("create_"):
                signals["minor"].append("new table: " + name)
            signals["rollback_risk"].append("migration %s: %s" % (f.get("status"), name))


def classify(commit_subjects, included_prs, files, major_dependencies=()):
    """Return (level, signals, dependency_changes). Level is the highest signal found.

    A major upgrade of a dependency in major_dependencies is a MAJOR signal; of any other, MINOR.

    signals["rollback_risk"] lists migrations and never raises the level.
    """
    signals = {"major": [], "minor": [], "patch": [], "rollback_risk": []}

    for subject in commit_subjects:
        if _BREAKING.search(subject):
            signals["major"].append("commit: " + subject)
        elif _FEAT_SUBJECT.match(subject):
            signals["minor"].append("commit: " + subject)

    for pr in included_prs:
        label = "PR #%d %s (%s)" % (pr["number"], pr["title"], pr["head"])
        if _BREAKING.search(pr["title"]):
            signals["major"].append(label)
        elif _FEAT_BRANCH.match(pr["head"]) or _FEAT_SUBJECT.match(pr["title"]):
            signals["minor"].append(label)
        else:
            signals["patch"].append(label)

    _file_signals(files, signals)

    deps = dependency_changes(files)
    for d in deps:
        text = "%s %s -> %s (%s)" % (d["name"], d["from"], d["to"], d["file"])
        if d["level"] == "major":
            key = "major" if d["name"] in major_dependencies else "minor"
            signals[key].append("major dependency upgrade: " + text)
        elif d["level"] in ("minor", "patch"):
            signals["patch"].append("dependency %s bump: %s" % (d["level"], text))

    level = "major" if signals["major"] else "minor" if signals["minor"] else "patch"
    trimmed = {k: v[:_MAX_EVIDENCE] for k, v in signals.items()}
    return level, trimmed, deps
