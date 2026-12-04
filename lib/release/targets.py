"""Target keys of the release skills (release.targets) and how a user's tokens expand to them.

Keys named `<product>-<site>` (shop-fc, blog-api) can be addressed in groups: a product or site
named in release.groups expands to its members (both-api, shop-both), `all` means every target,
and a bare product (`shop`) means every target of that product.
"""
import re


def repo_of(settings, key):
    return settings["targets"][key]["repo"]


def side_of(settings, key):
    return settings["targets"][key]["side"]


def stack_of(settings, key):
    return settings["targets"][key]["stack"]


def key_of(settings, repo):
    return next((k for k, t in settings["targets"].items() if t["repo"] == repo), None)


def _product(key):
    return key.split("-", 1)[0]


def _fits(settings, key, side):
    return side is None or side_of(settings, key) in (side, None)


def _candidates(settings, token, side):
    targets, groups = settings["targets"], settings["groups"]
    if token in targets:
        return [token]
    if token == "all":
        return [k for k in targets if _fits(settings, k, side)]
    product, dash, site = token.partition("-")
    products = groups["product"].get(product, [product])
    if not dash:
        return [k for k in targets if _product(k) in products and _fits(settings, k, side)]
    sites = groups["site"].get(site, [site])
    return ["%s-%s" % (p, s) for p in products for s in sites]


def expand_targets(settings, raw, side=None):
    """'shop-both, blog-api' -> ['shop-as', 'shop-fc', 'blog-api']; order kept, no duplicates.

    raw is a string (split on spaces and commas) or a list of tokens. With a side ('fe' / 'be'),
    `all` and a bare product keep only the targets of that side. Raises ValueError on an
    unknown token.
    """
    tokens = re.split(r"[\s,]+", raw.strip()) if isinstance(raw, str) else list(raw)
    keys = []
    for token in (t.strip().lower() for t in tokens):
        if not token:
            continue
        candidates = _candidates(settings, token, side)
        unknown = [k for k in candidates if k not in settings["targets"]]
        if unknown or not candidates:
            raise ValueError("Unknown target '%s'. Known: all, %s." % (
                token, ", ".join(settings["targets"]) or "(none: set release.targets)"))
        keys += [k for k in candidates if k not in keys]
    return keys


def paired_targets(settings, key):
    """The other side of the API contract: same product, other side (a frontend -> its API)."""
    side = side_of(settings, key)
    if side is None:
        return []
    return [k for k in settings["targets"]
            if k != key and _product(k) == _product(key) and side_of(settings, k) not in (side, None)]
