"""Tags and GitHub releases of a repo. Everything goes through `gh`. Python 3.9 compatible."""
from release import semver
from release.gh import gh_json, gh_ok


def tag_variants(tag):
    """The tag and its spelling with or without a leading 'v' (1.2.2 <-> v1.2.2)."""
    return [tag, tag[1:] if tag.startswith("v") else "v" + tag]


def semver_tags(repo):
    """{version: tag name} of every semver tag in the repo (1.2.3 and v1.2.3 both count)."""
    out = gh_ok(["api", "--paginate", "repos/%s/git/matching-refs/tags" % repo, "--jq", ".[].ref"])
    tags = {}
    for line in out.splitlines():
        name = line[len("refs/tags/"):]
        version = semver.parse_version(name)
        if version:
            tags[version] = name
    return tags


def existing_release(repo, tag):
    """The release (published or draft) whose tag is `tag` in either spelling, or None.

    Drafts have no tag yet, so /releases/tags/<tag> misses them: scan the recent releases.
    """
    names = set(tag_variants(tag))
    releases = gh_json(["api", "repos/%s/releases?per_page=50" % repo]) or []
    for rel in releases:
        if rel.get("tag_name") in names:
            return {"name": rel.get("name"), "tag": rel.get("tag_name"),
                    "draft": rel.get("draft"), "url": rel.get("html_url")}
    return None
