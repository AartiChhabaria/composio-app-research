"""Turn 100 findings into the patterns that are the actual point of the exercise."""
from __future__ import annotations

from collections import Counter, defaultdict
from typing import Dict, List

# Which self_serve buckets count as "a developer can start today, no gate".
SELF_SERVE_OK = {"self-serve-free", "self-serve-trial"}
GATED = {"paid-plan-required", "admin-approval", "partner-gated", "contact-sales",
         "waitlist", "no-public-api"}


def _norm_auth(a: str) -> str:
    """Collapse noisy auth labels into canonical buckets for counting."""
    x = a.lower()
    if "oauth" in x:
        return "OAuth2"
    if "hmac" in x:
        return "API key (signed/HMAC)"
    if "pat" in x or "personal access" in x:
        return "Token / PAT"
    if "bearer" in x or "token" in x:
        return "Token / PAT"
    if "api key" in x or "apikey" in x or "api-key" in x:
        return "API key"
    if "basic" in x:
        return "Basic"
    if "jwt" in x:
        return "OAuth2"
    if "none" in x:
        return "None (local/CLI)"
    return a


def analyze(findings: List[dict]) -> Dict:
    n = len(findings)
    verdicts = Counter(f["buildability"]["verdict"] for f in findings)
    mcp = Counter(f["mcp"]["status"] for f in findings)
    self_serve = Counter(f["self_serve"] for f in findings)

    # Auth: an app can list several methods; count presence per app (deduped).
    auth = Counter()
    oauth_or_key = 0
    for f in findings:
        seen = {_norm_auth(a) for a in f["auth_methods"]}
        for s in seen:
            auth[s] += 1
        if {"OAuth2", "API key", "Token / PAT", "API key (signed/HMAC)"} & seen:
            oauth_or_key += 1

    # Buildability by category.
    by_cat = defaultdict(lambda: Counter())
    for f in findings:
        by_cat[f["category"]][f["buildability"]["verdict"]] += 1

    # Self-serve rate by category.
    cat_self_serve = {}
    cat_totals = Counter(f["category"] for f in findings)
    cat_ok = Counter()
    for f in findings:
        if f["self_serve"] in SELF_SERVE_OK:
            cat_ok[f["category"]] += 1
    for c in cat_totals:
        cat_self_serve[c] = round(100 * cat_ok[c] / cat_totals[c])

    # Blockers among gated / caveated apps.
    blockers = Counter()
    for f in findings:
        b = f["buildability"].get("blocker", "").strip()
        if b:
            blockers[_bucket_blocker(b)] += 1

    easy_wins = [f["name"] for f in findings
                 if f["buildability"]["verdict"] == "ready"
                 and f["self_serve"] in SELF_SERVE_OK]
    needs_outreach = [f["name"] for f in findings
                      if f["self_serve"] in {"contact-sales", "partner-gated"}
                      or f["buildability"]["verdict"] == "blocked"]

    return {
        "n": n,
        "verdicts": dict(verdicts),
        "mcp": dict(mcp),
        "mcp_any": mcp["official"] + mcp["community"],
        "mcp_official": mcp["official"],
        "self_serve": dict(self_serve),
        "self_serve_ok": sum(self_serve[k] for k in SELF_SERVE_OK),
        "auth": dict(auth.most_common()),
        "oauth_or_key_pct": round(100 * oauth_or_key / n),
        "by_category_verdict": {c: dict(v) for c, v in by_cat.items()},
        "self_serve_by_category": dict(sorted(cat_self_serve.items(),
                                              key=lambda kv: kv[1], reverse=True)),
        "blockers": dict(blockers.most_common()),
        "easy_wins": easy_wins,
        "easy_wins_count": len(easy_wins),
        "needs_outreach": needs_outreach,
        "needs_outreach_count": len(needs_outreach),
    }


def _bucket_blocker(b: str) -> str:
    x = b.lower()
    if "no public" in x or "no self-serve" in x or "no hosted api" in x or "local" in x and "cli" in x:
        return "No self-serve / public API"
    if "enterprise" in x or "contact" in x or "sales" in x or "contract" in x:
        return "Enterprise / contact-sales only"
    if "paid" in x or "plan" in x or "subscription" in x or "credit" in x or "fund" in x:
        return "Paid plan / credits required"
    if "approval" in x or "review" in x or "verification" in x or "partner" in x or "token" in x and "approv" in x:
        return "App review / business verification"
    if "database" in x or "instance" in x:
        return "Infra (needs a running instance)"
    return "Other account/setup friction"
