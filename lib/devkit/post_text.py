"""Find the tells of unfinished or machine-written text before it is posted to a ticket, PR or release.

FAIL: template leftovers, chat residue, AI attribution, local paths, curly quotes in code, words the caller bans,
and, with no_code, any reference to code. WARN: a lead-in line, slop words, -ing riders, "not X but Y" frames,
significance claims, hedges, unnamed sources, a closing summary line, emoji or Title Case in headings, em dashes
past a density, exclamation marks, email addresses. The word lists follow references/post-text-tells.md.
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
    r"|^\s*(?:great|perfect|excellent)\s*!"
    r"|\bnếu (?:bạn|anh|chị) cần thêm\b|\brất vui được (?:hỗ trợ|giúp)|\brất sẵn lòng\b"
    r"|^\s*tuyệt vời\s*[!,.]|\bcâu hỏi (?:rất )?hay\b"
    r"|お役に立てれば|^\s*もちろんです", re.I | re.M)
AI_TOOLS = r"(?:claude|chatgpt|gpt-?\d|copilot|gemini|cursor|an? ai\b|ai\b)"
AI_TRACE = re.compile(
    r"\bgenerated (?:with|by|using) \[?" + AI_TOOLS + r"|\bco-authored-by:\s*" + AI_TOOLS
    + r"|noreply@anthropic\.com|claude\.(?:com|ai)/(?:claude-)?code"
    + r"|(?:được )?tạo (?:bởi|bằng) " + AI_TOOLS + r"|(?:claude|chatgpt|copilot|ai)\s*(?:で|により|によって)生成",
    re.I)
LEAD_IN = re.compile(r"^\s*(?:here is|here's|here are|below is|the following is|i've put together"
                     r"|let me walk you through|dưới đây là|sau đây là|以下(?:は|に|が))", re.I)
SLOP_WORDS = ("delve", "tapestry", "testament", "realm", "embark", "beacon", "multifaceted", "paradigm", "myriad",
              "plethora", "meticulous", "meticulously", "seamless", "seamlessly", "effortless", "effortlessly",
              "cutting-edge", "revolutionary", "transformative", "holistic", "game-changer", "game-changing",
              "state-of-the-art", "synergy", "supercharge", "unleash", "elevate", "empower", "robust",
              "leverage", "leveraging", "comprehensive", "crucial", "pivotal", "streamline", "streamlined",
              "then chốt", "toàn diện", "liền mạch", "mạnh mẽ", "vượt trội", "nâng tầm", "đột phá", "minh chứng",
              "hãy cùng")
SLOP_WORDS_JA = ("包括的", "シームレス", "画期的", "革新的", "飛躍的", "堅牢")
SLOP = re.compile(r"(?<![\w-])(" + "|".join(re.escape(w) for w in SLOP_WORDS) + r")(?![\w-])"
                  r"|(" + "|".join(SLOP_WORDS_JA) + r")", re.I)
ING_RIDER = re.compile(r",\s+(?:ensuring|allowing|enabling|providing|making sure|resulting in|highlighting"
                       r"|underscoring|reflecting|showcasing|emphasizing|fostering|solidifying|contributing to"
                       r"|paving the way|góp phần)\b", re.I)
PHRASE_RULES = (
    ("negative-parallel", "'not X but Y' frame: say Y", re.compile(
        r"\bnot (?:just|only|merely|simply)\b[^.\n]{0,80}?\bbut\b|\bit'?s not\b[^.\n]{1,50}?[,;] it'?s\b"
        r"|\bkhông (?:chỉ|những)\b[^.\n]{0,80}?\bmà còn\b", re.I)),
    ("inflation", "significance claim: say what it changes, or use 'is'", re.compile(
        r"\b(?:serves|serve|serving|stands|stand) as\b"
        r"|\bplays? an? (?:crucial|key|vital|pivotal|significant|important|central) role\b"
        r"|\bunderscor(?:es|ed|ing) (?:the|that|how|its|our|their|this)\b|\bhighlights? the importance\b"
        r"|\bsetting the stage\b|\bpav(?:e|es|ing) the way\b|\bindelible\b"
        r"|\bđóng (?:một )?vai trò (?:quan trọng|then chốt|chủ chốt|trọng yếu)|重要な役割を果た", re.I)),
    ("hedge", "aside or hedge: state the point", re.compile(
        r"\bit(?:'s| is) (?:important|worth|crucial|essential) (?:to note|noting|to mention|mentioning|to remember)\b"
        r"|\bbased on (?:the )?(?:available|provided) information\b"
        r"|\bcần lưu ý rằng\b|\bđiều (?:quan trọng|đáng chú ý) cần lưu ý\b|と言えるでしょう", re.I)),
    ("vague-source", "unnamed source: name it or drop the claim", re.compile(
        r"\b(?:experts|observers|critics|analysts|many developers|studies) (?:say|says|agree|argue|suggest|believe"
        r"|note|show)\b|\bbest practices (?:suggest|recommend|dictate)\b"
        r"|\b(?:widely|generally) (?:regarded|considered|recognized|accepted)\b"
        r"|\b(?:các chuyên gia|nhiều người) cho rằng\b", re.I)),
)
CLOSING = re.compile(r"^\s*(?:[-*]\s+)?(?:(?:in conclusion|in summary|to sum up|to summarize|overall|all in all"
                     r"|tóm lại|nhìn chung|tổng kết lại)\s*[,:]|まとめると|いかがでしたか)", re.I)
HEADING = re.compile(r"^\s*#{1,6}\s+(.+?)\s*#*\s*$")
DECOR_EMOJI = re.compile(r"^\s*(?:#{1,6}\s+|[-*+]\s+|\d+[.)]\s+)(?:\*\*)?"
                         "[\U0001F300-\U0001F533\U0001F536-\U0001F6FF\U0001F900-\U0001F9FF✨⭐]")
SMALL_WORDS = {"a", "an", "the", "and", "or", "but", "for", "nor", "of", "on", "in", "to", "at", "by", "with", "vs",
               "via", "from", "as", "per", "into", "is"}
EM_DASH_PER_WORDS = 150
ROW = re.compile(r"^\s*(?:\||[-*] \[[ xX]\])")
CURLY = re.compile("[“”‘’]")
PROSE_FENCES = {"", "text", "txt", "md", "markdown", "plain", "log", "output"}
EXCLAMATION = re.compile(r"[^\s!\[(]!(?=\s|$)")
EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b")
LOCAL_PATH = re.compile(r"(?:^|[\s(`\"'=])(/Users/|/home/|/private/(?:tmp|var)/|/tmp/|[A-Za-z]:\\Users\\)")
URL = re.compile(r"<?https?://[^\s>)]+>?")
INLINE_CODE = re.compile(r"`[^`\n]+`")
FENCE = re.compile(r"^\s*(```|~~~)\s*([\w+-]*)")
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


def is_title_case(heading):
    words = re.findall(r"[A-Za-z][A-Za-z'-]*", heading)[1:]
    long_words = [w for w in words if w.lower() not in SMALL_WORDS and not w.isupper()]
    return len(long_words) >= 3 and all(w[0].isupper() for w in long_words)


def style_findings(number, raw, bare):
    found = []
    for rule, message, pattern in PHRASE_RULES:
        if pattern.search(bare):
            found.append(finding("WARN", rule, number, raw, message))
    if CLOSING.search(bare):
        found.append(finding("WARN", "closing-summary", number, raw, "closing summary: the reader just read it"))
    if DECOR_EMOJI.search(bare):
        found.append(finding("WARN", "heading-emoji", number, raw, "emoji in a heading or list item: drop it"))
    heading = HEADING.match(bare)
    if heading and is_title_case(heading.group(1)):
        found.append(finding("WARN", "title-case", number, raw, "Title Case heading: use sentence case"))
    return found


def check(text, no_code=False, banned=()):
    findings, slop_counts = [], {}
    ban = banned_pattern(banned)
    in_fence, fence_start, fence_lang, first_prose_seen = False, 0, "", False
    dash_count, dash_line, word_count = 0, None, 0
    for number, raw in enumerate(text.splitlines(), 1):
        fence = FENCE.match(raw)
        if fence:
            if not in_fence:
                fence_start, fence_lang = number, fence.group(2).lower()
            elif no_code:
                findings.append(finding("FAIL", "code-ref", fence_start, "```", "code block: describe the behavior"))
            in_fence = not in_fence
            continue
        if in_fence and fence_lang not in PROSE_FENCES and CURLY.search(raw):
            findings.append(finding("FAIL", "curly-quote", number, raw, "curly quote in code: use straight quotes"))
        if ban:
            for m in ban.finditer(raw):
                findings.append(finding("FAIL", "banned-word", number, raw, "banned word '%s'" % m.group(0)))
        if AI_TRACE.search(raw):
            findings.append(finding("FAIL", "ai-trace", number, raw, "AI attribution: delete the line"))
        if LOCAL_PATH.search(raw):
            findings.append(finding("FAIL", "local-path", number, raw, "local path: remove it"))
        if in_fence or not raw.strip():
            continue
        if any(CURLY.search(code) for code in INLINE_CODE.findall(raw)):
            findings.append(finding("FAIL", "curly-quote", number, raw, "curly quote in code: use straight quotes"))
        prose = INLINE_CODE.sub("", raw)
        bare = URL.sub("", prose)
        if not ROW.match(bare):
            word_count += len(re.findall(r"\w+", bare))
            if "—" in bare:
                dash_count += bare.count("—")
                dash_line = dash_line or (number, raw)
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
            word = m.group(0).lower()
            slop_counts.setdefault(word, [number, raw, 0])[2] += 1
        if ING_RIDER.search(bare):
            findings.append(finding("WARN", "ing-rider", number, raw, "-ing rider: state the effect as its own fact"))
        findings += style_findings(number, raw, bare)
        if EXCLAMATION.search(bare.replace("!=", "")):
            findings.append(finding("WARN", "exclamation", number, raw, "exclamation mark in a report"))
        for m in EMAIL.finditer(bare):
            findings.append(finding("WARN", "email", number, m.group(0), "email address: is it meant to be public?"))
    for word, (number, raw, count) in slop_counts.items():
        findings.append(finding("WARN", "slop-word", number, raw,
                                "'%s' %dx: replace with the fact it stands for" % (word, count)))
    if dash_count > max(3, word_count // EM_DASH_PER_WORDS):
        findings.append(finding("WARN", "em-dash", dash_line[0], dash_line[1],
                                "%d em dashes: use a period, comma, colon or parentheses" % dash_count))
    return sorted(findings, key=lambda f: (f["line"], f["level"] != "FAIL", f["rule"]))
