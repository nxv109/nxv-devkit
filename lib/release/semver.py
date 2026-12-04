"""X.Y.Z versions as (major, minor, patch) tuples."""
import re

# Tags are "8.16.7" on some repos and "v2.1.2" on others; junk like "104" is ignored.
_SEMVER = re.compile(r"^v?(\d+)\.(\d+)\.(\d+)$")


def parse_version(text):
    m = _SEMVER.match(text.strip())
    return tuple(int(x) for x in m.groups()) if m else None


def fmt(version):
    return "%d.%d.%d" % version


def bump(version, level):
    major, minor, patch = version
    if level == "major":
        return (major + 1, 0, 0)
    if level == "minor":
        return (major, minor + 1, 0)
    return (major, minor, patch + 1)


def bump_level(previous, version):
    """'MAJOR' / 'MINOR' / 'PATCH' between two versions; None when there is no previous one."""
    if previous is None:
        return None
    if version[0] != previous[0]:
        return "MAJOR"
    return "MINOR" if version[1] != previous[1] else "PATCH"
