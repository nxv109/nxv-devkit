"""Links and references in the issue text.

The issue lives in another repo than the issues and PRs it lists, so a bare `#n` there would link
to the wrong repo. Everything is written as `[#n](url)` or `owner/repo#n`, and bare_refs() finds
any that slipped through.
"""
import re

_BARE = re.compile(r"(?<![\w/#\[])#(\d+)\b", re.A)
_TOKEN = re.compile(r"\{(rel|pr|issue):([^}]+)\}")


def short(repo):
    return repo.split("/")[1]


def url(ref, kind="issues"):
    repo, number = ref.split("#")
    return "https://github.com/%s/%s/%s" % (repo, "pull" if kind == "pr" else "issues", number)


def link(ref, kind="issue"):
    return "[#%s](%s)" % (ref.split("#")[1], url(ref, kind))


def repo_link(ref, kind="pr"):
    """'shop-api [#12](...)'."""
    return "%s %s" % (short(ref.split("#")[0]), link(ref, kind))


_CODE = re.compile(r"(```.*?```|`[^`\n]*`)", re.S)


def qualify(text, repo):
    """Bare #n written in repo's own text -> owner/repo#n (GitHub links it to the right repo).
    Code is copied as it is: GitHub does not link inside it."""
    parts = _CODE.split(text or "")
    return "".join(p if i % 2 else _BARE.sub(lambda m: "%s#%s" % (repo, m.group(1)), p)
                   for i, p in enumerate(parts))


def bare_refs(text):
    """Bare #n left in text, outside link labels and code."""
    plain = _CODE.sub("", text)
    return _BARE.findall(re.sub(r"\[#\d+\]\([^)]*\)", "", plain))


def expand(text, release):
    """Tokens of a deploy plan: {rel:owner/repo} -> repo, release PR and version;
    {pr:owner/repo#n} and {issue:owner/repo#n} -> links. ValueError on an unknown release repo."""
    def one(m):
        kind, value = m.group(1), m.group(2).strip()
        if kind == "rel":
            if value not in release:
                raise ValueError("{rel:%s}: no release PR for that repo" % value)
            r = release[value]
            return "%s (%s)" % (repo_link(r["pr"]), r["version"])
        if not re.fullmatch(r"[\w.-]+/[\w.-]+#\d+", value, re.A):
            raise ValueError("{%s:%s} is not owner/repo#n" % (kind, value))
        return repo_link(value) if kind == "pr" else link(value)
    return _TOKEN.sub(one, text)


def indent(text, by="  "):
    return "\n".join(by + line if line.strip() else "" for line in text.splitlines())


def cell(text):
    return text.replace("|", "\\|").replace("\n", " ")


def anchor(ref):
    """Id of the Migration / data box of a row; GitHub serves it as user-content-<id>."""
    return "mig-" + re.sub(r"[^a-z0-9]+", "-", ref.split("/", 1)[1].lower(), flags=re.A)
