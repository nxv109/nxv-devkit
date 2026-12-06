"""Find the tells of unfinished or machine-written text before it is posted to a ticket, PR or release.

FAIL: template leftovers, chat residue, AI attribution, local paths, words the caller bans, and, with no_code, any
reference to code. WARN: a lead-in line, slop words, -ing riders, exclamation marks, email addresses.
The word lists follow references/post-text-tells.md.
"""
import re

HTML_TAGS = {"a", "abbr", "b", "blockquote", "br", "code", "dd", "del", "details", "div", "dl", "dt", "em",
             "h1", "h2", "h3", "h4", "h5", "h6", "hr", "i", "img", "ins", "kbd", "li", "ol", "p", "picture",
             "pre", "q", "s", "samp", "source", "span", "strong", "sub", "summary", "sup", "table", "tbody",
             "td", "tfoot", "th", "thead", "tr", "tt", "u", "ul", "var", "video"}
ANGLE = re.compile(r"<(?![\s!])([^<>\n]+)>")
HTML_TAG = re.compile(r"^/?([a-zA-Z][a-zA-Z0-9]*)(\s+[a-zA-Z-]+(=(\"[^\"]*\"|'[^']*'|[^\s\"'=<>]+))?)*\s*/?$")
PLACEHOLDERS = [
    re.compile(r"\[(?:TODO|TBD|NEED|FIXME|PLACEHOLDER|INSERT[^\]]*|[^\]\n]*\b(?:name|link|url|date)\b[^\]\n]*)\](?![(\[:])",
               re.I),
    re.compile(r"\{\{[^}\n]*\}\}|\$\{[^}\n]*\}"),
    re.compile(r"(?<![\w$\\])\$[a-z_][a-z0-9_]*\b"),
    re.compile(r"\blorem ipsum\b", re.I),
]
UNFINISHED = re.compile(r"\b(?:TODO|FIXME|TBD)\b")
CHAT_RESIDUE = re.compile(
    r"^\s*(?:certainly|sure|of course|absolutely)\s*[!,.]|\bas an ai\b|\bi hope this helps\b|\bfeel free to\b"
    r"|\blet me know if (?:you|anything)\b|\bi'?d be happy to\b|\bhappy to help\b|\bgreat question\b"
    r"|^\s*chắc chắn rồi|\bhy vọng (?:điều này|thông tin này|báo cáo này|nội dung này)"
    r"|\bnếu (?:bạn|anh|chị) cần thêm\b|\brất vui được (?:hỗ trợ|giúp)"
    r"|お役に立てれば|^\s*もちろんです", re.I | re.M)
AI_TOOLS = r"(?:claude|chatgpt|gpt-?\d|copilot|gemini|cursor|an? ai\b|ai\b)"
AI_TRACE = re.compile(
    r"\bgenerated (?:with|by|using) \[?" + AI_TOOLS + r"|\bco-authored-by:\s*" + AI_TOOLS
    + r"|noreply@anthropic\.com|claude\.(?:com|ai)/(?:claude-)?code"
    + r"|(?:được )?tạo (?:bởi|bằng) " + AI_TOOLS + r"|(?:claude|chatgpt|copilot|ai)\s*(?:で|により|によって)生成",
    re.I)
LEAD_IN = re.compile(r"^\s*(?:here is|here's|here are|below is|the following is|dưới đây là|以下(?:は|に|が))", re.I)
SLOP_WORDS = ("delve", "tapestry", "testament", "realm", "embark", "beacon", "multifaceted", "paradigm", "myriad",
              "plethora", "meticulous", "meticulously", "seamless", "seamlessly", "effortless", "effortlessly",
              "cutting-edge", "revolutionary", "transformative", "holistic", "game-changer", "game-changing",
              "state-of-the-art", "synergy", "supercharge", "unleash", "elevate", "empower", "robust",
              "leverage", "leveraging", "comprehensive", "crucial", "pivotal", "streamline", "streamlined")
SLOP = re.compile(r"(?<![\w-])(" + "|".join(re.escape(w) for w in SLOP_WORDS) + r")(?![\w-])", re.I)
ING_RIDER = re.compile(r",\s+(?:ensuring|allowing|enabling|providing|making sure|resulting in)\b", re.I)
EXCLAMATION = re.compile(r"[^\s!\[(]!(?=\s|$)")
EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b")
LOCAL_PATH = re.compile(r"(?:^|[\s(`\"'=])(/Users/|/home/|/private/(?:tmp|var)/|/tmp/|[A-Za-z]:\\Users\\)")
URL = re.compile(r"<?https?://[^\s>)]+>?")
INLINE_CODE = re.compile(r"`[^`\n]+`")
FENCE = re.compile(r"^\s*(```|~~~)")
CODE_EXT = r"(?:tsx?|jsx?|mjs|py|rb|php|go|java|kt|swift|vue|svelte|s?css|sql|ya?ml|json|sh|html|erb)"
CODE_PATTERNS = [
    re.compile(r"(?:[\w.-]+/)+[\w.-]+\." + CODE_EXT + r"\b|(?<![\w./-])[a-z0-9_-]+\." + CODE_EXT + r"\b"),
    re.compile(r"\b[A-Za-z_]\w*\(\)"),
    re.compile(r"\b[a-z]{2,}(?:[A-Z][a-z0-9]+)+\b"),
    re.compile(r"\b[a-z][a-z0-9]*(?:_[a-z0-9]+)+\b"),
]


def finding(level, rule, line, excerpt, message):
    return {"level": level, "rule": rule, "line": line, "excerpt": excerpt.strip()[:80], "message": message}


def placeholder_hits(prose):
    hits = [m.group(0) for m in ANGLE.finditer(prose) if not is_html_or_autolink(m.group(1))]
    for pattern in PLACEHOLDERS:
        hits += [m.group(0) for m in pattern.finditer(prose)]
    return hits


def is_html_or_autolink(inner):
    if re.match(r"(?:https?|mailto):", inner):
        return True
    tag = HTML_TAG.match(inner)
    return bool(tag) and tag.group(1).lower() in HTML_TAGS


def code_hits(prose_without_urls, raw_line):
    hits = [m.group(0) for m in INLINE_CODE.finditer(raw_line)]
    for pattern in CODE_PATTERNS:
        hits += [m.group(0) for m in pattern.finditer(prose_without_urls)]
    return hits


def banned_pattern(banned):
    terms = [t.strip() for t in banned if t and t.strip()]
    if not terms:
        return None
    return re.compile(r"(?<![\w-])(" + "|".join(re.escape(t) for t in terms) + r")(?![\w-])", re.I)


def check(text, no_code=False, banned=()):
    findings, slop_counts = [], {}
    ban = banned_pattern(banned)
    in_fence, fence_start, first_prose_seen = False, 0, False
    for number, raw in enumerate(text.splitlines(), 1):
        if FENCE.match(raw):
            if not in_fence:
                fence_start = number
            elif no_code:
                findings.append(finding("FAIL", "code-ref", fence_start, "```", "code block: describe the behavior"))
            in_fence = not in_fence
            continue
        if ban:
            for m in ban.finditer(raw):
                findings.append(finding("FAIL", "banned-word", number, raw, "banned word '%s'" % m.group(0)))
        if AI_TRACE.search(raw):
            findings.append(finding("FAIL", "ai-trace", number, raw, "AI attribution: delete the line"))
        if LOCAL_PATH.search(raw):
            findings.append(finding("FAIL", "local-path", number, raw, "local path: remove it"))
        if in_fence or not raw.strip():
            continue
        prose = INLINE_CODE.sub("", raw)
        bare = URL.sub("", prose)
        for hit in placeholder_hits(prose):
            findings.append(finding("FAIL", "placeholder", number, hit, "template leftover '%s': fill it in" % hit))
        if "<!--" in prose:
            findings.append(finding("FAIL", "leftover-comment", number, raw, "HTML comment left in: delete it"))
        if UNFINISHED.search(bare):
            findings.append(finding("FAIL", "unfinished", number, raw, "unfinished marker: resolve or remove it"))
        if CHAT_RESIDUE.search(bare):
            findings.append(finding("FAIL", "chat-residue", number, raw, "chat residue: delete the sentence"))
        if no_code:
            hits = code_hits(bare, raw)
            if hits:
                findings.append(finding("FAIL", "code-ref", number, raw,
                                        "code reference %s: describe the behavior" % ", ".join(sorted(set(hits)))))
        if not first_prose_seen:
            first_prose_seen = True
            if LEAD_IN.search(bare):
                findings.append(finding("WARN", "lead-in", number, raw, "lead-in line: start with the content"))
        for m in SLOP.finditer(bare):
            word = m.group(1).lower()
            slop_counts.setdefault(word, [number, raw, 0])[2] += 1
        if ING_RIDER.search(bare):
            findings.append(finding("WARN", "ing-rider", number, raw, "-ing rider: state the effect as its own fact"))
        if EXCLAMATION.search(bare.replace("!=", "")):
            findings.append(finding("WARN", "exclamation", number, raw, "exclamation mark in a report"))
        for m in EMAIL.finditer(bare):
            findings.append(finding("WARN", "email", number, m.group(0), "email address: is it meant to be public?"))
    for word, (number, raw, count) in slop_counts.items():
        findings.append(finding("WARN", "slop-word", number, raw,
                                "'%s' %dx: replace with the fact it stands for" % (word, count)))
    return sorted(findings, key=lambda f: (f["line"], f["level"] != "FAIL", f["rule"]))
