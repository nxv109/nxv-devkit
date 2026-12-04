"""Read a PR body: its check sections, the site URLs it mentions and the paths it names."""
import re
from fnmatch import fnmatchcase

SECTION_KEYS = {
    "not_checked": re.compile(r"not checked", re.I),
    "how_checked": re.compile(r"how (i|we|to) check", re.I),
    "what_to_check": re.compile(r"what to check", re.I),
}
_URL = re.compile(r"^https?://([^/:]+)(?::(\d+))?(/[^\s)`'\"<>]*)?")


def split_sections(body):
    sections, current, lines = {}, None, []
    for line in body.splitlines():
        heading = re.match(r"^#{1,4}\s+(.*)$", line)
        if heading:
            if current:
                sections[current] = "\n".join(lines).strip()
            current, lines = heading.group(1).strip(), []
        elif current:
            lines.append(line)
    if current:
        sections[current] = "\n".join(lines).strip()
    return sections


def check_notes(body, placeholders=()):
    """The PR's Not checked / How I checked / What to check sections, template placeholders removed."""
    notes = {key: "" for key in SECTION_KEYS}
    for heading, text in split_sections(body).items():
        for placeholder in placeholders:
            text = text.replace("- %s" % placeholder, "").replace(placeholder, "").strip()
        for key, pattern in SECTION_KEYS.items():
            if pattern.search(heading) and text and not notes[key]:
                notes[key] = text
    return notes


def site_for_url(settings, url):
    """{env, site, path} for a staging URL of a configured site, or a local URL; else None.

    Several sites may share a host pattern; the one whose stg_path_prefix matches longest wins.
    """
    m = _URL.match(url)
    if not m:
        return None
    host, port, path = m.group(1).lower(), m.group(2), m.group(3) or "/"
    matches = [(len(site["stg_path_prefix"]), name) for name, site in settings["sites"].items()
               if any(fnmatchcase(host, pattern.lower()) for pattern in site["stg_hosts"])
               and path.startswith(site["stg_path_prefix"])]
    if matches:
        return {"env": "stg", "site": max(matches)[1], "path": path}
    if host in ("localhost", "127.0.0.1") or (port and int(port) == settings["local_port"]):
        return {"env": "local", "site": None, "path": path}
    return None


def urls_and_paths(settings, body):
    urls = sorted(set(re.findall(r"https?://[^\s)`'\"<>|]+", body)))
    url_hints = []
    for url in urls:
        hint = site_for_url(settings, url)
        if hint:
            url_hints.append(dict({"url": url}, **hint))
    paths = sorted(set(re.findall(r"`(/[^`\s]*)`", body)))
    return url_hints, paths


def issue_refs(body, owner, repo):
    """(owner/repo, number) of every #n / owner/repo#n written in the prose (code spans ignored)."""
    refs = set()
    prose = re.sub(r"```.*?```|`[^`]*`", " ", body, flags=re.S)
    for ref_owner, name, number in re.findall(r"(?<![\w/&])(?:([\w.-]+)/([\w.-]+))?#(\d+)(?!\w)", prose):
        refs.add(("%s/%s" % (ref_owner, name) if ref_owner else "%s/%s" % (owner, repo), int(number)))
    return sorted(refs)
