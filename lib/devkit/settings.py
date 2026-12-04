"""Merging a config section over its defaults, the same way for every nxv skill.

A missing key takes its default; a key of the wrong type is reported on stderr and takes its
default; an unknown key is reported and ignored. Nothing here raises: the caller decides which
values are fatal.
"""
import os
import sys


def warn(message):
    sys.stderr.write("nxv-devkit.yml: %s\n" % message)


def merge(defaults, given, prefix, opaque=()):
    """defaults overlaid with given; nested mappings merge, keys in `opaque` are taken as given."""
    merged = dict(defaults)
    for key, value in (given or {}).items():
        if key not in defaults:
            warn("unknown key %s%s ignored" % (prefix, key))
            continue
        default = defaults[key]
        if isinstance(default, dict) and isinstance(value, dict) and key not in opaque:
            merged[key] = merge(default, value, "%s%s." % (prefix, key)) if default else value
        elif value is None or isinstance(value, type(default)):
            merged[key] = default if value is None else value
        else:
            warn("%s%s must be a %s; using the default" % (prefix, key, type(default).__name__))
    return merged


def names(value, where):
    """A list of non-empty strings (a single string counts as one); other items are dropped."""
    items = [value] if isinstance(value, str) else value if isinstance(value, list) else None
    if items is None:
        warn("%s must be a list of names; ignored" % where)
        return []
    kept = [item for item in items if isinstance(item, str) and item]
    if len(kept) != len(items):
        warn("%s: only non-empty names are kept" % where)
    return kept


def section(data, key):
    """The `key:` mapping of the parsed config file ({} with a warning when it is not a mapping)."""
    given = (data or {}).get(key) or {}
    if not isinstance(given, dict):
        warn("%s must be a mapping; using the defaults" % key)
        return {}
    return given


def path(value, base):
    """value resolved against base (absolute and ~ paths kept); None for an empty value."""
    return os.path.normpath(os.path.join(base, os.path.expanduser(value))) if value else None
