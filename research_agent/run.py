"""CLI entrypoint.

  python -m research_agent.run research   --apps data/apps.csv --out data/results.json
  python -m research_agent.run verify      --results data/results.json --sample 18
  python -m research_agent.run analyze     --results data/results.json --out data/patterns.json

`research` fans the research agent across every app concurrently (thread pool). `verify`
samples the results and runs the adversarial checker. `analyze` computes the patterns.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import random
from concurrent.futures import ThreadPoolExecutor, as_completed

from .patterns import analyze

# NB: agent/verify/tools and the openai SDK are imported lazily inside the commands that
# need them, so `analyze` (pure, offline) runs with zero API dependencies installed.


def _load_apps(path: str) -> list:
    with open(path, newline="") as f:
        return [
            {"id": int(r["id"]), "name": r["name"], "website": r["website"], "category": r["category"]}
            for r in csv.DictReader(f)
        ]


def _backend(provider):
    """Return (llm, search_fn_tools, executor, hosted_search) for the chosen provider."""
    from .llm import get_llm
    from .tools import search_backend
    fn_tools, executor, hosted = search_backend(provider)
    return get_llm(provider), fn_tools, executor, hosted


def cmd_research(args):
    from .agent import research_app

    apps = _load_apps(args.apps)
    llm, tools, executor, hosted = _backend(args.provider)
    results = {}

    def _one(app):
        f = research_app(app, tools, executor, llm=llm, hosted_search=hosted)
        return app["id"], (f.model_dump(mode="json") if f else None)

    with ThreadPoolExecutor(max_workers=args.concurrency) as pool:
        futs = [pool.submit(_one, a) for a in apps]
        for fut in as_completed(futs):
            app_id, finding = fut.result()
            results[app_id] = finding
            print(f"  done #{app_id}: {'ok' if finding else 'FAILED'}")

    ordered = [results[a["id"]] for a in apps if results.get(a["id"])]
    with open(args.out, "w") as f:
        json.dump(ordered, f, indent=2)
    print(f"wrote {len(ordered)}/{len(apps)} findings -> {args.out}")


def cmd_verify(args):
    from .verify import verify_app

    with open(args.results) as f:
        findings = json.load(f)
    rng = random.Random(args.seed)
    sample = rng.sample(findings, min(args.sample, len(findings)))
    llm, tools, executor, hosted = _backend(args.provider)

    audits = []
    with ThreadPoolExecutor(max_workers=args.concurrency) as pool:
        futs = {pool.submit(verify_app, f, tools, executor, llm, hosted): f for f in sample}
        for fut in as_completed(futs):
            v = fut.result()
            if v:
                audits.append(v)

    ss_hits = sum(1 for a in audits if a["self_serve_agrees"])
    mcp_hits = sum(1 for a in audits if a["mcp_agrees"])
    total = len(audits)
    report = {
        "sample_size": total,
        "self_serve_accuracy": round(100 * ss_hits / total) if total else 0,
        "mcp_accuracy": round(100 * mcp_hits / total) if total else 0,
        "misses": [a for a in audits if not (a["self_serve_agrees"] and a["mcp_agrees"])],
        "audits": audits,
    }
    with open(args.out, "w") as f:
        json.dump(report, f, indent=2)
    print(json.dumps({k: report[k] for k in ("sample_size", "self_serve_accuracy", "mcp_accuracy")}, indent=2))


def cmd_analyze(args):
    with open(args.results) as f:
        findings = json.load(f)
    patterns = analyze(findings)
    with open(args.out, "w") as f:
        json.dump(patterns, f, indent=2)
    print(json.dumps(patterns, indent=2))


def main():
    p = argparse.ArgumentParser(description="Composio app-research agent")
    sub = p.add_subparsers(required=True)
    common = dict()

    r = sub.add_parser("research"); r.set_defaults(fn=cmd_research)
    r.add_argument("--apps", default="data/apps.csv")
    r.add_argument("--out", default="data/results.json")
    r.add_argument("--provider", default=os.environ.get("PROVIDER", "openai"),
                   choices=["openai", "composio", "mock"])
    r.add_argument("--concurrency", type=int, default=6)

    v = sub.add_parser("verify"); v.set_defaults(fn=cmd_verify)
    v.add_argument("--results", default="data/results.json")
    v.add_argument("--out", default="data/verification.json")
    v.add_argument("--sample", type=int, default=18)
    v.add_argument("--seed", type=int, default=7)
    v.add_argument("--provider", default=os.environ.get("PROVIDER", "openai"),
                   choices=["openai", "composio", "mock"])
    v.add_argument("--concurrency", type=int, default=6)

    a = sub.add_parser("analyze"); a.set_defaults(fn=cmd_analyze)
    a.add_argument("--results", default="data/results.json")
    a.add_argument("--out", default="data/patterns.json")

    args = p.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
