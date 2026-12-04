"""Branch and tag names of the release flow, from the project settings.

production_branch  receives only release branches (master / main)
release_branch     prefix of the release branch cut per version: <prefix>X.Y.Z
head_prefix        name prefix of the branch that collects a release (feature.weekly-); a bare
                   YYYYMMDD head is shorthand for <head_prefix>YYYYMMDD
long_lived         branches that only receive production after a release; refused as a head
staging_branch     a base of this name means the target's `staging` list when it has one
"""
import datetime
import re

from release.semver import fmt


def _release_pattern(settings):
    prefixes = [settings["release_branch"]] + list(settings["legacy_release_branches"])
    return re.compile(r"^(?:%s)(\d+)\.(\d+)\.(\d+)$" % "|".join(re.escape(p) for p in prefixes))


def release_branch_version(settings, name):
    m = _release_pattern(settings).match(name)
    return tuple(int(x) for x in m.groups()) if m else None


def release_branch(settings, version):
    return settings["release_branch"] + fmt(version)


def release_prefixes(settings):
    return [settings["release_branch"]] + list(settings["legacy_release_branches"])


def receive_only(settings):
    staging = [b for t in settings["targets"].values() for b in t["staging"]]
    return tuple(settings["long_lived"]) + tuple(b for b in staging if b not in settings["long_lived"])


def normalize_head(settings, text):
    """Head branch name as given; a bare 'YYYYMMDD' becomes <head_prefix>YYYYMMDD.

    Production and long-lived branches are refused: as a head they almost always mean base and
    head were swapped. Raises ValueError with the reason.
    """
    text = text.strip()
    if text == settings["production_branch"] or text in receive_only(settings):
        raise ValueError("head %s is not allowed: it only receives %s after a release; "
                         "were base and head swapped?" % (text, settings["production_branch"]))
    if settings["head_prefix"] and re.fullmatch(r"\d{8}", text):
        return settings["head_prefix"] + text
    return text


def normalize_base(settings, text, head=None):
    """Base branch of a direct PR head -> base (staging, develop...).

    Empty or '-' -> None: the release flow, which cuts the release branch from production.
    Production and release branches are refused. Raises ValueError with the reason.
    """
    text = (text or "").strip()
    if text in ("", "-"):
        return None
    production = settings["production_branch"]
    if text == production or text.startswith(tuple(release_prefixes(settings))):
        raise ValueError("base %s is not allowed; leave the base empty to cut %sX.Y.Z from %s"
                         % (text, settings["release_branch"], production))
    if text == head:
        raise ValueError("base and head are the same branch (%s)" % text)
    return text


def resolve_bases(settings, key, base):
    """Real base branches of a target: the staging base expands to the target's staging list."""
    staging = settings["targets"][key]["staging"]
    if base == settings["staging_branch"] and staging:
        return list(staging)
    return [base]


def sibling_prefix(head):
    """Prefix shared by branches named like head: 'feature.weekly-20261119' -> 'feature.weekly-'."""
    cut = max(head.rfind(sep) for sep in "-/.")
    return head[:cut + 1] if cut > 0 else head


def tag_name(settings, version):
    return settings["tag_prefix"] + fmt(version)


def is_new_tag(settings, name):
    return re.fullmatch(re.escape(settings["tag_prefix"]) + r"\d+\.\d+\.\d+", name) is not None


def timezone(settings):
    """release.timezone ('+09:00') as a tzinfo; None = the machine's local time zone."""
    m = re.fullmatch(r"([+-])(\d{2}):?(\d{2})", settings["timezone"] or "")
    if not m:
        return None
    delta = datetime.timedelta(hours=int(m.group(2)), minutes=int(m.group(3)))
    return datetime.timezone(-delta if m.group(1) == "-" else delta)
