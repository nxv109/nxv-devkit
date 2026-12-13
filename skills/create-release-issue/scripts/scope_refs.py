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
_TASK = re.compile(r"^[-*] \[[ xX]\] (.*)$")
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
    """Task-list items of a scope issue: [{"section", "text", "refs"}].

    Only `- [ ]` / `- [x]` lines count, with the indented lines under them; a list that is not a
    task list (a schedule, items deferred to a later release) is left out. `### ` headings name
    the section of the items under them.
    """
    items, section, current = [], None, None
    for line in body.splitlines():
        if line.startswith("#"):
            section, current = line.lstrip("#").strip(), None
            continue
        task = _TASK.match(line)
        if task:
            current = {"section": section, "text": task.group(1).strip(), "lines": [task.group(1)]}
            items.append(current)
        elif current is not None and line.startswith((" ", "\t")) and line.strip():
            current["lines"].append(line.strip())
        elif line.strip():
            current = None
    for item in items:
        item["refs"] = refs_in("\n".join(item.pop("lines")), repo)
    return items


def date_candidates(texts):
    """Dates written as YYYYMMDD / YYYY-MM-DD / YYYY/MM/DD, as YYYY-MM-DD, in the order they first
    appear: pass the texts most likely to name the release day first (scope title, milestones)."""
    found = []
    for text in texts:
        found += ["-".join(m.groups()) for m in _DATES.finditer(text or "")]
    return list(dict.fromkeys(found))
