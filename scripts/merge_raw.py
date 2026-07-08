"""Merge the per-category raw agent outputs (data/raw/*.json) into one ordered results.json.

The raw files are exactly what the 10 category research agents returned during the live
orchestrated run. This script concatenates them, sorts by app id, and validates every
record against the AppFinding schema so a malformed field fails loudly.
"""
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from research_agent.schema import AppFinding  # noqa: E402

RAW_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "raw")
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "results.json")


def main():
    findings = []
    for path in sorted(glob.glob(os.path.join(RAW_DIR, "*.json"))):
        with open(path) as f:
            rows = json.load(f)
        for row in rows:
            AppFinding.model_validate(row)  # raises on schema drift
            findings.append(row)
    findings.sort(key=lambda r: r["id"])
    ids = [f["id"] for f in findings]
    assert ids == list(range(1, 101)), f"expected ids 1..100, got {len(ids)}: gaps possible"
    with open(OUT, "w") as f:
        json.dump(findings, f, indent=2)
    print(f"merged {len(findings)} findings -> {OUT}")


if __name__ == "__main__":
    main()
