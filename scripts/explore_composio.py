"""Probe the Composio SDK (v0.17) with a real API key and report what it does for us.

Reads COMPOSIO_API_KEY from env or .env. Answers the case-study question directly:
**how many of our 100 apps are already in Composio's catalog** (already solved) vs net-new.
Writes data/composio_probe.json.

Run:  python scripts/explore_composio.py
"""
from __future__ import annotations

import csv
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _load_env():
    p = os.path.join(ROOT, ".env")
    if os.path.exists(p):
        for line in open(p):
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


def _apps():
    with open(os.path.join(ROOT, "data", "apps.csv"), newline="") as f:
        return list(csv.DictReader(f))


def _norm(s):
    return "".join(c for c in s.lower() if c.isalnum())


def _items(resp):
    """Pull the list out of a composio_client response (defensive across shapes)."""
    for attr in ("items", "data", "toolkits", "tools"):
        v = getattr(resp, attr, None)
        if isinstance(v, list):
            return v
    return list(resp) if isinstance(resp, (list, tuple)) else []


def _cursor(resp):
    for attr in ("next_cursor", "next_page", "cursor"):
        v = getattr(resp, attr, None)
        if v:
            return v
    return None


def section(t):
    print("\n" + "=" * 62 + f"\n{t}\n" + "=" * 62)


def main():
    _load_env()
    if not os.environ.get("COMPOSIO_API_KEY"):
        print("!! COMPOSIO_API_KEY not set (env or .env)."); sys.exit(2)

    import composio
    from composio import Composio
    print("composio SDK", getattr(composio, "__version__", "?"))
    client = Composio().client
    report = {"sdk": getattr(composio, "__version__", "?")}

    # ---- 1. Full catalog via cursor pagination ----
    section("Composio catalog — every supported toolkit")
    slugs, names, cursor, pages = [], {}, None, 0
    while True:
        resp = client.toolkits.list(limit=500, **({"cursor": cursor} if cursor else {}))
        for it in _items(resp):
            slug = getattr(it, "slug", None) or getattr(it, "name", None)
            nm = getattr(it, "name", None) or slug
            if slug:
                slugs.append(slug); names[_norm(nm)] = nm; names[_norm(slug)] = nm
        pages += 1
        cursor = _cursor(resp)
        if not cursor or pages > 40:
            break
    print(f"  {len(slugs)} toolkits across {pages} page(s)")
    print("  sample:", sorted(slugs)[:20])
    report["toolkit_count"] = len(slugs)

    # ---- 2. Cross-reference our 100 apps ----
    section("Our 100 research apps vs Composio catalog")
    catalog = set(names)  # normalized slugs + names
    hits, misses = [], []
    for row in _apps():
        present = _norm(row["name"]) in catalog or _norm(row["website"].split("/")[0].split(".")[0]) in catalog
        (hits if present else misses).append(row["name"])
    print(f"  ALREADY in Composio : {len(hits)}/100")
    print(f"  NET-NEW (not found) : {len(misses)}")
    print("  present sample:", hits[:14])
    print("  missing sample:", misses[:14])
    report.update({"apps_in_catalog": len(hits), "apps_present": hits, "apps_missing": misses})

    # ---- 3. Real tools for a sample toolkit ----
    section("Live tools for GITHUB")
    try:
        resp = client.tools.list(toolkit_slug="github", limit=10)
        tools = _items(resp)
        tnames = [getattr(t, "slug", None) or getattr(t, "name", None) for t in tools]
        print(f"  {len(tools)} tools (first page):", tnames[:10])
        report["github_sample_tools"] = tnames[:10]
    except Exception as e:
        print("  ", type(e).__name__, str(e)[:140])

    # ---- 4. Search toolkit (would power our research agent) ----
    section("COMPOSIO_SEARCH tools")
    try:
        resp = client.tools.list(toolkit_slug="composio_search", limit=20)
        s = _items(resp)
        print(f"  {len(s)}:", [getattr(t, "slug", None) or getattr(t, "name", None) for t in s][:12])
        report["search_tools"] = [getattr(t, "slug", None) or getattr(t, "name", None) for t in s]
    except Exception as e:
        print("  ", type(e).__name__, str(e)[:140])

    # ---- 5. MCP capability ----
    section("MCP servers (client.mcp)")
    try:
        resp = client.mcp.list()
        existing = _items(resp)
        print(f"  existing MCP servers on this account: {len(existing)}")
        print("  create/generate available -> can mint an MCP server for chosen toolkits")
        report["mcp_servers_existing"] = len(existing)
    except Exception as e:
        print("  ", type(e).__name__, str(e)[:140])

    with open(os.path.join(ROOT, "data", "composio_probe.json"), "w") as f:
        json.dump(report, f, indent=2)
    print("\nwrote data/composio_probe.json")


if __name__ == "__main__":
    main()
