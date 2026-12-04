"""Scan a release diff for evidence the checklist items need.

These are pointers, not verdicts: each hit names a file and line for the reviewer to read.
Python 3.9 compatible, stdlib only.
"""
import re

from devkit import floor_guard  # lib/ is on the path of every caller

# Lines matched per checklist item, by the stack of the target (release.targets.<key>.stack).
# "+" = added lines only, "+-" = added and removed lines. Other stacks get no hints.
HINTS = {
    "node": {
        "api_calls": ("+-", r"\baxios\w*\.(?:get|post|put|patch|delete)\(|\bfetch\(|\buseSWR\w*\("
                            r"|\bAxios\w*\.(?:get|post|put|patch|delete)\("),
        "error_handling": ("+-", r"\bonError\b|\bcatch\s*\(|\.catch\(|\bstatus(?:Code)?\s*===?\s*"
                                 r"(?:40[134]|500)\b|HTTP_ERROR_CODES|API_ERROR_CODES|notFound:"),
    },
    "rails": {
        "routes": ("+-", r"^\s*(?:get|post|put|patch|delete|resources?|namespace|scope|match|mount)\b"),
        "auth_skip": ("+-", r"\bskip_before_action\b|\bskip_after_action\b|\bauthenticate_user\b(?!!)"
                            r"|\bskip_authorization\b|\bskip_policy_scope\b"),
        "policies": ("+-", r"\bauthorize\b|\bpolicy_scope\b|\bverify_authorized\b|\bverify_policy_scoped\b"
                           r"|class \w+Policy\b|def resolve\b"),
        "caching": ("+-", r"Rails\.cache|\bcache_key\b|\bexpires_in\b|\bcaches_\w+|\bfresh_when\b"
                          r"|\bstale\?|\bmemoize\b"),
        "race": ("+", r"\bwith_lock\b|\block!|\bFOR UPDATE\b|\btransaction\b|\bfind_or_create_by\b"
                      r"|\bfind_or_initialize_by\b|\bincrement!|\bdecrement!|\bupdate_counters\b"
                      r"|\bfirst_or_create\b|\bperform_(?:async|later|in|at)\b"),
        "third_party": ("+", r"\bFaraday\b|Net::HTTP|\bHTTParty\b|\bRestClient\b|\bAws::\w+|\bStripe::"
                             r"|\bGmo\w*::|\bGMO\b|\bShopify\w*::|\bTwilio\b|\bopen_timeout\b"
                             r"|\bread_timeout\b|\bretry_on\b|\bretry\b|Too ?Many ?Requests|\b429\b"),
        "workers": ("+-", r"\bdef perform\b|\bsidekiq_options\b|\bqueue_as\b|\bperform_(?:async|later|in|at)\b"),
        "migrations": ("+", r"\b(?:remove_column|rename_column|change_column\w*|remove_index|add_index"
                            r"|add_reference|add_foreign_key|change_table|drop_table|rename_table"
                            r"|add_column|execute|update_all|in_batches|find_each)\b"),
    },
}
# Files a hint group is limited to (None = any app file).
HINT_FILES = {
    "routes": r"^config/routes",
    "migrations": r"^db/(?:migrate|data)/",
    "workers": r"^(?:app/(?:workers|jobs|sidekiq)/|config/sidekiq|config/schedule)",
}
# Payment code gets a separate list: race conditions there cost money (checklist "Race condition").
_COMMENT = re.compile(r"^\s*(?:#|//|/\*|\*|<!--)")
PAYMENT_PATH = re.compile(r"payment|billing|gmo|stripe|charge|order|refund|subscription|renewal", re.I)

_ENV_REF = re.compile(
    r"process\.env\.([A-Z][A-Z0-9_]*)|process\.env\[['\"]([A-Z0-9_]+)['\"]\]"
    r"|import\.meta\.env\.([A-Z0-9_]+)|ENV(?:\.fetch)?\s*[\[(]\s*['\"]([A-Z0-9_]+)['\"]"
)
_ENV_IGNORED = {"NODE_ENV", "RAILS_ENV", "RACK_ENV", "CI", "TZ", "NEXT_RUNTIME"}
_CREDENTIALS = re.compile(r"Rails\.application\.credentials(?:\.dig\(([^)]*)\)|((?:\.\w+)+))")
_EXAMPLE_FILE = re.compile(r"^\.env[.-](?:example|sample|template)$")

_SECRETS = [
    ("aws_key", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("private_key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("stripe_key", re.compile(r"\b[sr]k_(?:live|test)_[0-9A-Za-z]{16,}")),
    ("github_token", re.compile(r"\b(?:ghp|gho|ghs|ghu|github_pat)_[0-9A-Za-z_]{20,}")),
    ("slack_token", re.compile(r"\bxox[abprs]-[0-9A-Za-z-]{10,}")),
    ("google_api_key", re.compile(r"\bAIza[0-9A-Za-z_\-]{35}\b")),
    ("jwt", re.compile(r"\beyJ[0-9A-Za-z_-]{10,}\.eyJ[0-9A-Za-z_-]{10,}\.[0-9A-Za-z_-]{10,}")),
    ("url_credentials", re.compile(r"\b[a-z][a-z0-9+.-]*://[^/\s:@'\"]+:([^/\s@'\"]{3,})@")),
    ("hardcoded_value", re.compile(
        r"(?i)\b\w*(?:password|passwd|pass|secret|api_?key|access_?key|token|client_?secret"
        r"|private_?key|shop_?pass|site_?pass)\w*['\"]?\s*(?:=>|[:=])\s*['\"]([\x21-\x7e]{8,})['\"]")),
]
_PLACEHOLDER = re.compile(r"^(?:x+|\*+|changeme|password|dummy\w*|test\w*|example\w*|your\w*)$"
                          r"|[<>{}$#]|ENV|process\.env", re.I)
_SENSITIVE_FILE = re.compile(r"(?:^|/)(?:\.env(?:\.(?!example|sample|template)[\w.]+)?|master\.key"
                             r"|[^/]*\.(?:pem|p12|pfx|key)|credentials[^/]*\.json|id_rsa\w*)$")


def parse_diff(text):
    """Unified diff -> list of (sign, file, line, text); line is the new line for '+', old for '-'."""
    out, path, old, new = [], None, 0, 0
    for raw in text.splitlines():
        if raw.startswith("diff --git "):
            path = raw.rsplit(" b/", 1)[-1]
        elif raw.startswith("@@"):
            m = re.match(r"@@ -(\d+)(?:,\d+)? \+(\d+)", raw)
            old, new = int(m.group(1)), int(m.group(2))
        elif raw.startswith(("+++", "---", "\\")) or path is None:
            continue
        elif raw.startswith("+"):
            out.append(("+", path, new, raw[1:]))
            new += 1
        elif raw.startswith("-"):
            out.append(("-", path, old, raw[1:]))
            old += 1
        else:
            old, new = old + 1, new + 1
    return out


def _hit(sign, path, line, text):
    return {"sign": sign, "file": path, "line": line, "text": text.strip()[:160]}


def scan_hints(stack, lines):
    """{group: [hits]} for the app diff of a target of that stack ('node', 'rails'; else {}).

    Comment lines are skipped: a comment that says "retry" is not a retry.
    """
    result = {}
    lines = [entry for entry in lines if not _COMMENT.match(entry[3])]
    for group, (signs, pattern) in HINTS.get(stack, {}).items():
        regex, files = re.compile(pattern), HINT_FILES.get(group)
        hits = [_hit(s, p, n, t) for s, p, n, t in lines
                if s in signs and (not files or re.search(files, p)) and regex.search(t)]
        if group == "race":
            hits = [h for h in hits if PAYMENT_PATH.search(h["file"])] + \
                   [h for h in hits if not PAYMENT_PATH.search(h["file"])]
        if hits:
            result[group] = hits[:80]
    return result


def scan_env(lines, example_head, example_master):
    """Env vars and credentials the changed code reads, with whether .env example lists them."""
    found = {}
    for sign, path, line, text in lines:
        for m in _ENV_REF.finditer(text):
            name = next(g for g in m.groups() if g)
            if name in _ENV_IGNORED:
                continue
            entry = found.setdefault(name, {"added": [], "removed": False})
            if sign == "+":
                entry["added"].append("%s:%d" % (path, line))
            else:
                entry["removed"] = True
    env = [{"name": name, "refs": e["added"][:5], "also_removed": e["removed"],
            "in_example": bool(re.search(r"(?m)^\s*%s\s*=" % name, example_head or "")),
            "in_example_on_master": bool(re.search(r"(?m)^\s*%s\s*=" % name, example_master or ""))}
           for name, e in sorted(found.items()) if e["added"]]
    creds = [_hit(s, p, n, t) for s, p, n, t in lines if s == "+" and _CREDENTIALS.search(t)]
    return {"vars": env, "credentials": creds[:40]}


def find_example_file(paths):
    return next((p for p in sorted(paths) if _EXAMPLE_FILE.match(p)), None)


def scan_secrets(lines, is_test, added_files):
    """Values that look like hard-coded secrets, masked so the transcript never holds them."""
    hits = []
    for sign, path, line, text in lines:
        if sign != "+":
            continue
        for kind, regex in _SECRETS:
            m = regex.search(text)
            if not m:
                continue
            value = m.group(m.lastindex or 0)
            if kind == "hardcoded_value" and _PLACEHOLDER.search(value):
                continue
            hits.append({"kind": kind, "file": path, "line": line, "in_test": is_test(path),
                         "masked": "%s… (%d chars)" % (value[:4], len(value))})
            break
    files = [p for p in added_files if _SENSITIVE_FILE.search(p)]
    return {"values": hits[:60], "sensitive_files": files}


def schema_check(diff_lines, master_text, head_text):
    """db/schema.rb: version on master vs head, and column / table lines the release drops."""
    def version(text):
        m = re.search(r"define\(version: ([\d_]+)\)", text or "")
        return int(m.group(1).replace("_", "")) if m else None
    removed = [_hit(s, p, n, t) for s, p, n, t in diff_lines
               if s == "-" and p == "db/schema.rb"
               and re.match(r"\s*(?:t\.\w+|create_table|add_foreign_key|t\.index)\b", t)]
    v_master, v_head = version(master_text), version(head_text)
    return {"version_master": v_master, "version_head": v_head,
            "version_rolled_back": bool(v_master and v_head and v_head < v_master),
            "removed_lines": removed}


def scan_floor(app_lines, test_lines, grouped):
    """Moves in the release that lower the quality bar (checklist item "Quality Floor")."""
    deleted = [f[2:] for group in grouped.values() for f in group if f.startswith("D ")]
    return floor_guard.scan(app_lines + test_lines, deleted)
