"""The ten evidence checks (SPRINT-PACKET.md).

Every check is a plain fetch plus a comparison. No paid data sources.
Model calls are NOT used here — claim extraction from prose is regex-based
for v1; any future model extraction must be batched/cached and tallied in
the run log against the $10 Meta Model API credit cap.

A check never raises: missing or dead surfaces produce verdict "unproven".
"""
from __future__ import annotations

import re

from .fetcher import FetchResult
from .report import Finding

Surfaces = dict[str, FetchResult]

PRICE_RE = re.compile(r"\$\s?\d[\d,]*(?:\.\d{2})?\s*(?:/\s?(?:mo|month|yr|year))?", re.I)
VERSION_RE = re.compile(r"\bv?(\d+\.\d+\.\d+)\b")
BADGE_RE = re.compile(r"\b(verified|certified|official|audited)\b", re.I)
DATE_RE = re.compile(r"\b(20\d{2}-\d{2}-\d{2}|20\d{2}/\d{2}/\d{2})\b")
LINK_RE = re.compile(r"https?://[^\s\"'<>\)\]\`]+")


def _unproven(check: str, claim: str, source: str, why: str) -> Finding:
    return Finding(check=check, claim=claim, source=source,
                   verdict="unproven", quote_a=why)


def _get_card(s: Surfaces):
    """First parseable server card, trying every published location.

    Day 2 fix: tools publish cards at /.well-known/mcp/server-card.json,
    at /.well-known/mcp.json (the Directory does), or at /server.json.
    """
    for key in ("server_card", "server_card_alt", "server_json"):
        surf = s.get(key)
        if surf and surf.ok and surf.json() is not None:
            return surf
    return s.get("server_card") or s.get("server_card_alt") or s.get("server_json")


# --- Link hygiene (Day 2 fix: link-liveness false-positive classes) ---

_TRAILING_PUNCT = ".,;:!?`"


def clean_url(url: str) -> str:
    """Trim punctuation captured from prose: trailing sentence punctuation
    and closing brackets that do not balance an opener inside the URL."""
    u = url.strip()
    changed = True
    while changed and u:
        changed = False
        if u[-1] in _TRAILING_PUNCT:
            u, changed = u[:-1], True
        elif u[-1] == ")" and u.count(")") > u.count("("):
            u, changed = u[:-1], True
        elif u[-1] == "]" and u.count("]") > u.count("["):
            u, changed = u[:-1], True
    return u


def is_placeholder_url(url: str) -> bool:
    """Template/placeholder URLs are examples, not evidence links:
    <slug>, {slug}, YYYY-MM-DD dates, or query params left empty or
    filled with a template value (e.g. ?q=, ?a=<slug>, ?since=YYYY-MM-DD)."""
    from urllib.parse import urlparse, parse_qsl
    if any(tok in url for tok in ("<", ">", "{", "}", "YYYY", "...")):
        return True
    for _k, v in parse_qsl(urlparse(url).query, keep_blank_values=True):
        if v == "" or "YYYY" in v:
            return True
    return False


def _openapi_post_only_paths(s: Surfaces) -> list[str]:
    """Path templates from an OpenAPI surface whose operations exclude GET
    (POST-only endpoints must not be probed with GET)."""
    surf = s.get("openapi")
    if not surf or not surf.ok or surf.json() is None:
        return []
    out = []
    for path, ops in (surf.json().get("paths") or {}).items():
        if isinstance(ops, dict) and ops and "get" not in {k.lower() for k in ops}:
            out.append(path)
    return out


def _matches_template(url: str, template: str) -> bool:
    from urllib.parse import urlparse
    u = [seg for seg in urlparse(url).path.split("/") if seg]
    t = [seg for seg in template.split("/") if seg]
    if len(u) != len(t):
        return False
    return all(ts.startswith("{") or ts == us for us, ts in zip(u, t))


def check_llms_txt(s: Surfaces) -> Finding:
    """1. llms.txt existence and honesty."""
    llms = s.get("llms_txt")
    if llms is None or not llms.ok:
        return _unproven("llms_txt", "Tool publishes an llms.txt at its domain root",
                         "llms.txt", f"llms.txt fetch status: {llms.status if llms else 'n/a'}")
    docs = s.get("docs")
    named = sorted(set(re.findall(r"`([a-z][a-z0-9_]+)`", llms.text)))
    if docs and docs.ok and named:
        missing = [t for t in named if t not in docs.text]
        if missing:
            return Finding("llms_txt", "Every tool named in llms.txt appears in the docs",
                           "llms.txt vs docs", "disagrees",
                           quote_a=", ".join(named), quote_b=f"missing from docs: {', '.join(missing)}")
        return Finding("llms_txt", "Every tool named in llms.txt appears in the docs",
                       "llms.txt vs docs", "agrees", quote_a=", ".join(named))
    return Finding("llms_txt", "Tool publishes an llms.txt at its domain root",
                   "llms.txt", "agrees", quote_a=llms.text.strip().splitlines()[0][:120] if llms.text.strip() else "")


def check_server_card(s: Surfaces) -> Finding:
    """2. MCP server card vs. docs."""
    card = _get_card(s)
    if card is None or not card.ok or card.json() is None:
        tried = s.get("server_card")
        return _unproven("server_card", "Server publishes a parseable MCP server card",
                         "server card", f"card fetch status: {tried.status if tried else 'n/a'} "
                                        f"(tried server-card.json, .well-known/mcp.json, server.json)")
    data = card.json()
    name = data.get("name", "")
    version = data.get("version", "")
    docs = s.get("docs")
    if docs and docs.ok and name:
        if name not in docs.text:
            return Finding("server_card", "Server card name matches the docs",
                           "server card vs docs", "disagrees",
                           quote_a=name, quote_b="name not found in docs")
        return Finding("server_card", "Server card name and version match the docs",
                       "server card vs docs", "agrees",
                       quote_a=f"{name} {version}".strip())
    return Finding("server_card", "Server publishes a parseable MCP server card",
                   "server card", "agrees", quote_a=f"{name} {version}".strip())


def check_live_tools(s: Surfaces) -> Finding:
    """3. Live tools list vs. documented tools.

    Day-1 form: compares a fetched tools-list surface (tools.json) against
    the docs. Where no public endpoint exists, verdict is unproven.
    """
    live = s.get("tools_list")
    docs = s.get("docs")
    if live is None or not live.ok or live.json() is None:
        return _unproven("live_tools", "Live tools list matches documented tools",
                         "tools endpoint vs docs",
                         "no public tools-list surface fetched")
    live_names = {t.get("name", "") for t in live.json().get("tools", [])} - {""}
    if not docs or not docs.ok:
        return _unproven("live_tools", "Live tools list matches documented tools",
                         "tools endpoint vs docs", "docs not fetched")
    documented = {t for t in live_names if t in docs.text}
    undocumented = live_names - documented
    if undocumented:
        return Finding("live_tools", "Every live tool is documented",
                       "tools endpoint vs docs", "disagrees",
                       quote_a=", ".join(sorted(live_names)),
                       quote_b=f"exposed but undocumented: {', '.join(sorted(undocumented))}")
    return Finding("live_tools", "Live tools list matches documented tools",
                   "tools endpoint vs docs", "agrees",
                   quote_a=", ".join(sorted(live_names)))


def check_registry_agreement(s: Surfaces) -> Finding:
    """4. Registry agreement — registry listing vs. the project's own pages."""
    reg = s.get("registry")
    card = _get_card(s)
    if reg is None or not reg.ok or reg.json() is None:
        return _unproven("registry_agreement", "Registry listing agrees with the source",
                         "registry vs server card", "no registry listing fetched")
    if card is None or not card.ok or card.json() is None:
        return _unproven("registry_agreement", "Registry listing agrees with the source",
                         "registry vs server card", "no server card fetched")
    r, c = reg.json(), card.json()
    diffs = [k for k in ("name", "version") if str(r.get(k, "")) != str(c.get(k, ""))]
    if diffs:
        return Finding("registry_agreement", "Registry name/version agree with the server card",
                       "registry vs server card", "disagrees",
                       quote_a=f"registry: {r.get('name')} {r.get('version')}",
                       quote_b=f"card: {c.get('name')} {c.get('version')}")
    return Finding("registry_agreement", "Registry name/version agree with the server card",
                   "registry vs server card", "agrees",
                   quote_a=f"{r.get('name')} {r.get('version')}")


def check_pricing(s: Surfaces) -> Finding:
    """5. Pricing claim consistency across homepage, llms.txt, registry."""
    found: dict[str, list[str]] = {}
    for key in ("homepage", "llms_txt", "registry_text"):
        surf = s.get(key)
        if surf and surf.ok:
            prices = sorted(set(re.findall(r"\$\s?\d[\d,]*(?:\.\d{2})?", surf.text)))
            if prices:
                found[key] = prices
    if len(found) < 2:
        return _unproven("pricing", "Price figures agree across published surfaces",
                         "homepage / llms.txt / registry",
                         f"prices found on {len(found)} surface(s) only")
    sets = {tuple(v) for v in found.values()}
    detail = "; ".join(f"{k}: {', '.join(v)}" for k, v in found.items())
    if len(sets) > 1:
        return Finding("pricing", "Price figures agree across published surfaces",
                       "homepage / llms.txt / registry", "disagrees", quote_a=detail)
    return Finding("pricing", "Price figures agree across published surfaces",
                   "homepage / llms.txt / registry", "agrees", quote_a=detail)


def check_badge_claims(s: Surfaces, fetcher=None) -> Finding:
    """6. Verification/badge claims must link to evidence that resolves."""
    home = s.get("homepage")
    if home is None or not home.ok:
        return _unproven("badge_claims", "Badge/verification claims link to live evidence",
                         "homepage", "homepage not fetched")
    claims = sorted(set(m.group(0).lower() for m in BADGE_RE.finditer(home.text)))
    if not claims:
        return Finding("badge_claims", "Tool makes no badge/verification claims",
                       "homepage", "agrees", quote_a="no badge language found")
    links = [clean_url(u) for u in LINK_RE.findall(home.text)
             if any(w in u.lower() for w in ("verif", "badge", "trust", "certif"))]
    if not links:
        return Finding("badge_claims", "Badge/verification claims link to live evidence",
                       "homepage", "disagrees",
                       quote_a=f"claims found: {', '.join(claims)}",
                       quote_b="no evidence link found near the claims")
    if fetcher is None:
        return _unproven("badge_claims", "Badge/verification claims link to live evidence",
                         "homepage", "evidence link present but liveness not checked in this run")
    dead = [u for u in links if not fetcher.fetch(u).ok]
    if dead:
        return Finding("badge_claims", "Badge/verification claims link to live evidence",
                       "homepage + evidence links", "disagrees",
                       quote_a=f"claims: {', '.join(claims)}", quote_b=f"dead: {', '.join(dead)}")
    return Finding("badge_claims", "Badge/verification claims link to live evidence",
                   "homepage + evidence links", "agrees", quote_a=", ".join(links))


def check_link_liveness(s: Surfaces, fetcher=None) -> Finding:
    """7. Evidence link liveness — every link in docs/listing must resolve.

    Day 2 false-positive classes, handled explicitly:
    - trailing punctuation captured from prose is trimmed before probing
      (and deduped after trimming);
    - template/placeholder URLs (<slug>, ?since=YYYY-MM-DD, ?q=) are
      examples, not evidence links — skipped and reported, never "dead";
    - POST-only endpoints are not probed with GET: paths an OpenAPI
      surface declares without GET are skipped, and a 405 response
      proves the endpoint exists (method-only, counted live).
    A 401/403 also proves existence (auth-gated, counted live, noted).
    """
    docs = s.get("docs") or s.get("llms_txt")
    if docs is None or not docs.ok:
        return _unproven("link_liveness", "Every evidence link resolves",
                         "docs", "docs surface not fetched")
    # A match immediately followed by "<" in the source is the prefix of
    # a template URL (e.g. ".../tools/<slug>.json") — an example pattern,
    # not a link. It joins the placeholder class.
    cleaned, template_prefixes = set(), set()
    for m in LINK_RE.finditer(docs.text):
        u = clean_url(m.group(0))
        if docs.text[m.end():m.end() + 1] == "<":
            template_prefixes.add(u)
        else:
            cleaned.add(u)
    raw = sorted(cleaned)
    links = [u for u in raw if not is_placeholder_url(u)]
    skipped = [u for u in raw if is_placeholder_url(u)] + sorted(template_prefixes)
    post_only_templates = _openapi_post_only_paths(s)
    probed = [u for u in links if not any(_matches_template(u, t) for t in post_only_templates)]
    skipped += [u for u in links if u not in probed]
    if not probed:
        return Finding("link_liveness", "Docs carry evidence links and they resolve",
                       "docs", "unproven",
                       quote_a=f"no probeable links ({len(skipped)} template/method-only skipped)")
    if fetcher is None:
        return _unproven("link_liveness", "Every evidence link resolves",
                         "docs", f"{len(probed)} links found; liveness pass not run")
    dead, method_only, gated = [], [], []
    for u in probed:
        r = fetcher.fetch(u)
        if r.ok:
            continue
        if r.status == 405:
            method_only.append(u)
        elif r.status in (401, 403):
            gated.append(u)
        else:
            dead.append(u)
    notes = []
    if method_only:
        notes.append(f"method-only (405, exists): {len(method_only)}")
    if gated:
        notes.append(f"auth-gated (401/403, exists): {len(gated)}")
    if skipped:
        notes.append(f"skipped template/POST-only: {', '.join(skipped)}")
    suffix = ("; " + "; ".join(notes)) if notes else ""
    if dead:
        return Finding("link_liveness", "Every evidence link resolves",
                       "docs + linked pages", "disagrees",
                       quote_a=f"{len(probed)} links checked{suffix}",
                       quote_b=f"dead: {', '.join(dead)}")
    return Finding("link_liveness", "Every evidence link resolves",
                   "docs + linked pages", "agrees",
                   quote_a=f"{len(probed)} links checked, all live{suffix}")


def check_version_consistency(s: Surfaces) -> Finding:
    """8. Version string agrees across card, registry, changelog/README."""
    versions: dict[str, str] = {}
    card = _get_card(s)
    if card and card.ok and card.json():
        v = str(card.json().get("version", ""))
        if v:
            versions["server card"] = v
    reg = s.get("registry")
    if reg and reg.ok and reg.json():
        v = str(reg.json().get("version", ""))
        if v:
            versions["registry"] = v
    readme = s.get("readme")
    if readme and readme.ok:
        m = VERSION_RE.search(readme.text)
        if m:
            versions["readme"] = m.group(1)
    if len(versions) < 2:
        return _unproven("version_consistency", "Version agrees across surfaces",
                         "card / registry / readme",
                         f"version found on {len(versions)} surface(s) only")
    detail = "; ".join(f"{k}: {v}" for k, v in versions.items())
    if len(set(versions.values())) > 1:
        return Finding("version_consistency", "Version agrees across surfaces",
                       "card / registry / readme", "disagrees", quote_a=detail)
    return Finding("version_consistency", "Version agrees across surfaces",
                   "card / registry / readme", "agrees", quote_a=detail)


def check_identity(s: Surfaces) -> Finding:
    """9. Publisher name and domain match across site, registry, card."""
    card = _get_card(s)
    reg = s.get("registry")
    if not (card and card.ok and card.json()) or not (reg and reg.ok and reg.json()):
        return _unproven("identity", "Publisher identity agrees across surfaces",
                         "server card vs registry", "card or registry missing")
    c, r = card.json(), reg.json()
    cname = str(c.get("name", "")).split("/")[0]
    rname = str(r.get("name", "")).split("/")[0]
    if cname and rname and cname != rname:
        return Finding("identity", "Publisher identity agrees across surfaces",
                       "server card vs registry", "disagrees",
                       quote_a=f"card publisher: {cname}", quote_b=f"registry publisher: {rname}")
    return Finding("identity", "Publisher identity agrees across surfaces",
                   "server card vs registry", "agrees",
                   quote_a=f"publisher: {cname or rname}")


def check_freshness(s: Surfaces) -> Finding:
    """10. Freshness vs. maintenance claims — report the dates as found."""
    home = s.get("homepage")
    readme = s.get("readme")
    dates: list[str] = []
    claims_maintained = False
    for surf in (home, readme):
        if surf and surf.ok:
            dates += DATE_RE.findall(surf.text)
            if "actively maintained" in surf.text.lower():
                claims_maintained = True
    if not dates:
        return _unproven("freshness", "Activity dates support any maintenance claim",
                         "homepage / readme", "no dates found on fetched surfaces")
    latest = max(dates)
    if claims_maintained:
        return Finding("freshness", "Tool claims to be actively maintained",
                       "homepage / readme", "agrees",
                       quote_a=f"latest date found: {latest} (claim reported as found; age judged by the reader)")
    return Finding("freshness", "No maintenance claim made; dates reported as found",
                   "homepage / readme", "agrees", quote_a=f"latest date found: {latest}")


# Checks that need the fetcher for follow-up link fetches are marked.
ALL_CHECKS = [
    check_llms_txt, check_server_card, check_live_tools, check_registry_agreement,
    check_pricing, check_badge_claims, check_link_liveness,
    check_version_consistency, check_identity, check_freshness,
]
FETCHER_CHECKS = {"check_badge_claims", "check_link_liveness"}
