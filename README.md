# Composio App-Buildability Research Agent

An agent pipeline that researches, for 100 apps, whether Composio could ship an
agent-callable toolkit today: **auth method, self-serve vs gated, API surface, existing
MCP, a buildability verdict, and evidence URLs** — then clusters the results into the
patterns that actually matter, and verifies its own accuracy with an adversarial second
pass.

- **Live case study:** `report/index.html` (self-contained; open it or host it anywhere).
- **Data:** `data/results.json` (100 findings), `data/patterns.json` (clusters),
  `data/verification.json` (accuracy audit).

---

## What it does

```
apps.csv ──► research agent (per app, concurrent)
                 │  OpenAI + web search  ──► record_app_finding (typed, schema-forced)
                 ▼
           results.json  ──► patterns.py ──► patterns.json   (the headline clusters)
                 │
                 └────────► verify agent (blind, adversarial, sampled) ──► verification.json
```

1. **Research** — for each app, an LLM tool-use loop is given web search plus one
   structured `record_app_finding` tool derived from a pydantic schema. The model searches
   the vendor's real docs/pricing/MCP pages, then is *forced* to emit a typed finding
   (`research_agent/schema.py`). No brittle text parsing; invalid output is rejected and
   retried.
2. **Analyze** — `patterns.py` clusters the 100 findings: dominant auth, self-serve rate by
   category, most common blocker, easy wins vs needs-outreach.
3. **Verify** — a *separate, adversarial* agent re-derives the two highest-stakes fields
   (`self_serve`, `mcp.status`) for a sampled app **without seeing the first-pass answer**,
   and is prompted to falsify rather than confirm. Agreement rate on the sample is the
   measured accuracy; disagreements are surfaced as honest "misses".

## Quickstart

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # add OPENAI_API_KEY

# Reproduce the analysis from the shipped findings (NO key needed):
python scripts/merge_raw.py                    # data/raw/*.json -> data/results.json
python -m research_agent.run analyze           # -> data/patterns.json
python scripts/build_report.py                 # -> report/index.html

# Prove the pipeline runs as standalone code, offline (NO key, NO network):
python -m tests.smoke
python -m research_agent.run research --provider mock   # real loop, mocked model

# Run the research agent live (needs OPENAI_API_KEY):
python -m research_agent.run research --apps data/apps.csv --out data/results.json

# Run it through Composio's web-search tools instead of OpenAI-hosted search:
PROVIDER=composio python -m research_agent.run research   # needs COMPOSIO_API_KEY

# Verify a blind, adversarial sample and write the accuracy report:
python -m research_agent.run verify --sample 20 --out data/verification.json
```

## Providers (swappable backend)

The loop is provider-neutral (`research_agent/llm.py`); the model is one line to swap.

| Provider | Flag | Needs | Web search |
|---|---|---|---|
| OpenAI | `PROVIDER=openai` (default) | `OPENAI_API_KEY` | OpenAI hosted `web_search` (Responses API) — no separate search key |
| Composio | `PROVIDER=composio` | `OPENAI_API_KEY` + `COMPOSIO_API_KEY` | web-search tools from Composio's catalog (`composio_openai`) — "use Composio's own SDK to build it" |
| Mock | `PROVIDER=mock` | nothing | none — offline, for tests/CI |

## Layout

```
research_agent/
  schema.py     # pydantic AppFinding + neutral tool spec (the contract)
  prompts.py    # research + adversarial-verify prompts
  llm.py        # provider-neutral LLM layer: OpenAILLM + MockLLM
  tools.py      # web-search backends: OpenAI-hosted / Composio / none
  agent.py      # per-app research loop (search -> structured finding)
  verify.py     # blind adversarial checker
  patterns.py   # clustering / pattern analysis
  run.py        # CLI: research | verify | analyze
scripts/merge_raw.py        # assemble data/raw/*.json (the live run's output) into results.json
scripts/explore_composio.py # LIVE probe of the Composio SDK: catalog + our-100 cross-reference
scripts/build_report.py     # render report/index.html from the JSON
tests/smoke.py           # offline proof the pipeline runs (mock model, real everything else)
data/
  apps.csv, raw/*.json, results.json, patterns.json, verification.json
report/index.html        # the case study
```

## Composio coverage (live SDK)

`scripts/explore_composio.py` runs against the **real Composio SDK (v0.17, authenticated)**
and cross-references our 100 apps against Composio's catalog (~1,047 toolkits):

```bash
echo 'COMPOSIO_API_KEY=ak_...' >> .env
python scripts/explore_composio.py     # -> data/composio_probe.json
```

Result: **54/100 already have a Composio toolkit, 46 are net-new.** The cross-reference
itself needed a verification pass — a naive name-match had 3 false positives (Salesforce
Commerce Cloud / YouTube Transcript / Zoho Cliq matched a *different* product's toolkit) and
2 false negatives (Devin, Pylon exist as `*_mcp` slugs). The probe also confirmed the SDK
capabilities the pipeline relies on: `tools.list` (hundreds of tools per toolkit),
`COMPOSIO_SEARCH` (~20 search tools — the `PROVIDER=composio` backend), managed auth via
`connected_accounts`/`auth_configs`, and `client.mcp.create()` to mint an MCP server.

## How this dataset was produced (honesty note)

The shipped `data/raw/*.json` was produced by running this pipeline's design as a live
fan-out: ten category research agents (one per app category), each doing real web searches
against vendor docs, pricing, and MCP announcements, emitting the same typed schema. That
run was orchestrated in Claude Code. The code here implements the same loop and is runnable
with your own key — OpenAI by default, Composio as an alternate search backend;
`python -m tests.smoke` exercises the loop end-to-end offline (the live model call is the
only unexercised part). See the case study's "Where a human was needed" section for the four
places the agent needed adjudication.

## Verification & accuracy

`data/verification.json` holds a blind adversarial re-check of a stratified 20-app sample
(oversampling obscure apps, where errors hide). First-pass exact field accuracy was 80%
and rose to 98% after correcting the verifier's confirmed catches; the case study shows the
hits, the misses, and the one both-defensible edge case honestly.
