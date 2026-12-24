"""Issue and PR references: parsing the inputs and the body of a scope issue.

A reference is `owner/repo#n`, a bare `#n` (the repo it was written in), or a GitHub URL
`https://github.com/owner/repo/issues/n` or `/pull/n`. The regexes are ASCII only: with Unicode
`\w`, a ref written right after non-ASCII text would take that text into its repo name.
"""
import re

_URL = re.compile(r"https://github\.com/([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)/(?:issues|pull)/(\d+)", re.A)
_REF = re.compile(r"(?<![\w/#])(?:([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+))?#(\d+)\b", re.A)
_REPO_URL = re.compile(r"^(?:https://github\.com/)?([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+?)(?:\.git)?/?$", re.A)
_LABEL = re.compile(r"\[#\d+\](?=\()")
_TASK = re.compile(r"^[-*] \[([ xX])\] (.*)$")
_REFS = re.compile(r"^\s*(?:[-*]\s+|#{1,6}\s+)?\**refs?\b\**(.*)$", re.I | re.A)
_LINK = r"https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/(?:issues|pull)/\d+"
_FULL = r"(?:\[[^\]]*\]\(%s\)|%s|[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+#\d+)" % (_LINK, _LINK)
_INLINE_REFS = re.compile(r"\brefs\b[\s:*]*(%s(?:\s*(?:[,\u3001&]|\band\b)\s*%s)*)" % (_FULL, _FULL), re.I | re.A)
_NOTE = re.compile(r"\([^()]*\)")
_REFS_NOTE = re.compile(r"(?<!\])\([^()]*\)")
_TABLE_ROW = re.compile(r"^\|\s*([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)\s*\|[^|]*\|([^|]*)\|", re.A | re.M)
_DATES = re.compile(r"(?<!\d)(20\d\d)[-/.]?(0[1-9]|1[0-2])[-/.]?(0[1-9]|[12]\d|3[01])(?!\d)", re.A)


def refs_in(text, repo):
    """Every reference in text, in order, without duplicates; bare #n belong to repo."""
    found = []
    for m in _URL.finditer(text):
        found.append((m.start(), "%s#%s" % (m.group(1), m.group(2))))
    blank = lambda m: " " * len(m.group(0))
    without_urls = _LABEL.sub(blank, _URL.sub(blank, text))
    for m in _REF.finditer(without_urls):
        found.append((m.start(), "%s#%s" % (m.group(1) or repo, m.group(2))))
    return list(dict.fromkeys(ref for _, ref in sorted(found)))


def _without_note_bare_refs(text):
    """text with every bare #n inside a (...) note blanked out. Such a note names a PR of the item's
    own repo ("(stacked on #3715)", "(#60: a PR open since before)"), not an issue of the scope's repo."""
    bare = lambda m: m.group(0) if m.group(1) else " " * len(m.group(0))
    return _NOTE.sub(lambda note: _REF.sub(bare, note.group(0)), text)


def scope_mentions(body, repo):
    """Every reference in a scope issue's body, with the same note rule as task_items."""
    return refs_in(_without_note_bare_refs(body), repo)


def refs_line_refs(body, repo):
    """References on the `Refs` lines of a PR body ("Refs #17", "Refs: <url>") without those in a (...)
    note, or right under a `Refs` line or heading that names none itself. Inside a sentence, only the
    owner/repo#n and URLs right after the word `Refs`. Other references in the body do not count."""
    found, under = [], False
    for line in body.splitlines():
        start = _REFS.match(line)
        text = start.group(1) if start else line
        refs = (refs_in(_REFS_NOTE.sub(" ", text), repo) if start else []) or refs_in(text, repo)
        inline = [] if start else [r for m in _INLINE_REFS.finditer(line) for r in refs_in(m.group(1), repo)]
        if start:
            found += refs
            under = not refs and not start.group(1).strip(" :*")
        elif inline:
            found += inline
        elif under and refs:
            found += refs
        elif line.strip():
            under = False
    return list(dict.fromkeys(found))


def release_table_refs(body):
    """Release PRs in the "Repo | Side | Release PR | Version" table of a release issue's body."""
    return [ref for m in _TABLE_ROW.finditer(body) for ref in refs_in(m.group(2), m.group(1))
            if ref.split("#")[0] == m.group(1)]


def parse_repo(text):
    """'https://github.com/acme/ops' or 'acme/ops' -> 'acme/ops'; ValueError otherwise."""
    m = _REPO_URL.match(text.strip())
    if not m:
        raise ValueError("not a GitHub repo: %r (give https://github.com/owner/repo)" % text)
    return m.group(1)


def parse_ref(text):
    """One issue given as a URL or owner/repo#n; ValueError otherwise."""
    found = refs_in(text.strip(), None)
    if len(found) != 1 or found[0].startswith("None#"):
        raise ValueError("not an issue link: %r (give a URL or owner/repo#n)" % text)
    return found[0]


def task_items(body, repo):
    """Task-list items of a scope issue: [{"section", "text", "checked", "refs"}].

    Only `- [ ]` / `- [x]` lines count, with the indented lines under them; a list that is not a
    task list (a schedule, items deferred to a later release) is left out. `### ` headings name
    the section of the items under them. A bare #n inside a (...) note is not a ref; owner/repo#n
    and URLs there still are.
    """
    items, section, current = [], None, None
    for line in body.splitlines():
        if line.startswith("#"):
            section, current = line.lstrip("#").strip(), None
            continue
        task = _TASK.match(line)
        if task:
            current = {"section": section, "text": task.group(2).strip(), "checked": task.group(1) != " ",
                       "lines": [task.group(2)]}
            items.append(current)
        elif current is not None and line.startswith((" ", "\t")) and line.strip():
            current["lines"].append(line.strip())
        elif line.strip():
            current = None
    for item in items:
        item["refs"] = refs_in(_without_note_bare_refs("\n".join(item.pop("lines"))), repo)
    return items


def item_warnings(items):
    """Checked ([x]) task items: they still count toward the release, so the user confirms each."""
    return ["%s: the task item is checked ([x]) but still counts toward the release; confirm it is part "
            "of this release" % (item["refs"][0] if item["refs"] else item["text"][:40])
            for item in items if item["checked"]]


def date_candidates(texts):
    """Dates written as YYYYMMDD / YYYY-MM-DD / YYYY/MM/DD, as YYYY-MM-DD, in the order they first
    appear: pass the texts most likely to name the release day first (scope title, milestones)."""
    found = []
    for text in texts:
        found += ["-".join(m.groups()) for m in _DATES.finditer(text or "")]
    return list(dict.fromkeys(found))
