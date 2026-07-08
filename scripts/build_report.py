"""Build report/index.html — a single self-contained case study.

Reads data/results.json, data/patterns.json, data/verification.json and injects them as
inline JSON into the template. No network, no external assets: the page renders offline and
can be hosted anywhere. Charts are drawn in vanilla JS from the embedded data using the
validated dataviz palette (status colors for verdicts; single-hue blue for magnitude).
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(ROOT, "report", "index.html")


def load(name, default):
    path = os.path.join(DATA, name)
    if os.path.exists(path):
        with open(path) as f:
            return json.load(f)
    return default


def main():
    results = load("results.json", [])
    patterns = load("patterns.json", {})
    verification = load("verification.json", {})
    composio = load("composio_probe.json", {})
    blob = {
        "results": results,
        "patterns": patterns,
        "verification": verification,
        "composio": composio,
    }
    html = TEMPLATE.replace("/*__DATA__*/", json.dumps(blob))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        f.write(html)
    # Also emit docs/index.html so GitHub Pages can serve from main /docs.
    docs = os.path.join(ROOT, "docs")
    os.makedirs(docs, exist_ok=True)
    with open(os.path.join(docs, "index.html"), "w") as f:
        f.write(html)
    open(os.path.join(docs, ".nojekyll"), "w").close()  # serve files as-is
    print(f"wrote {OUT} + docs/index.html ({len(html)//1024} KB, {len(results)} findings)")


TEMPLATE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Composio · 100-App Buildability Study</title>
<style>
:root{
  --plane:#f9f9f7; --surface:#fcfcfb; --ink:#0b0b0b; --ink2:#52514e; --muted:#898781;
  --grid:#e1e0d9; --axis:#c3c2b7; --ring:rgba(11,11,11,.10);
  --blue:#2a78d6; --blue-d:#184f95; --blue-l:#9ec5f4; --aqua:#1baf7a;
  --good:#0ca30c; --warn:#fab219; --serious:#ec835a; --crit:#d03b3b;
  --readytxt:#006300;
  --card-sh:0 1px 2px rgba(11,11,11,.04),0 4px 16px rgba(11,11,11,.05);
}
@media (prefers-color-scheme:dark){:root{
  --plane:#0d0d0d; --surface:#1a1a19; --ink:#fff; --ink2:#c3c2b7; --muted:#898781;
  --grid:#2c2c2a; --axis:#383835; --ring:rgba(255,255,255,.10);
  --blue:#3987e5; --blue-d:#1c5cab; --blue-l:#256abf; --aqua:#199e70;
  --good:#0ca30c; --warn:#fab219; --serious:#ec835a; --crit:#d03b3b; --readytxt:#0ca30c;
  --card-sh:0 1px 2px rgba(0,0,0,.3),0 4px 20px rgba(0,0,0,.35);
}}
:root[data-theme=dark]{
  --plane:#0d0d0d; --surface:#1a1a19; --ink:#fff; --ink2:#c3c2b7; --muted:#898781;
  --grid:#2c2c2a; --axis:#383835; --ring:rgba(255,255,255,.10);
  --blue:#3987e5; --blue-d:#1c5cab; --blue-l:#256abf; --aqua:#199e70; --readytxt:#0ca30c;
  --card-sh:0 1px 2px rgba(0,0,0,.3),0 4px 20px rgba(0,0,0,.35);
}
:root[data-theme=light]{
  --plane:#f9f9f7; --surface:#fcfcfb; --ink:#0b0b0b; --ink2:#52514e; --muted:#898781;
  --grid:#e1e0d9; --axis:#c3c2b7; --ring:rgba(11,11,11,.10);
  --blue:#2a78d6; --blue-d:#184f95; --blue-l:#9ec5f4; --aqua:#1baf7a; --readytxt:#006300;
  --card-sh:0 1px 2px rgba(11,11,11,.04),0 4px 16px rgba(11,11,11,.05);
}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--plane);color:var(--ink);
  font-family:system-ui,-apple-system,"Segoe UI",sans-serif;line-height:1.5;
  font-size:15px;-webkit-font-smoothing:antialiased}
.wrap{max-width:1080px;margin:0 auto;padding:0 20px}
h1,h2,h3{line-height:1.15;letter-spacing:-.02em;margin:0}
h1{font-size:clamp(28px,4.4vw,44px);font-weight:760}
h2{font-size:clamp(21px,2.6vw,27px);font-weight:720;margin-bottom:6px}
h3{font-size:15px;font-weight:700;color:var(--ink)}
p{margin:.5em 0}
a{color:var(--blue);text-decoration:none}
a:hover{text-decoration:underline}
.sub{color:var(--ink2)}
.muted{color:var(--muted)}
.tabnum{font-variant-numeric:tabular-nums}
section{padding:34px 0;border-top:1px solid var(--grid)}
section:first-of-type{border-top:none}
.eyebrow{font-size:12px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:var(--blue)}
.card{background:var(--surface);border:1px solid var(--ring);border-radius:14px;
  box-shadow:var(--card-sh)}
/* header */
header{padding:46px 0 8px}
.topbar{display:flex;justify-content:space-between;align-items:center;gap:16px;margin-bottom:26px}
.brand{font-weight:700;font-size:14px;letter-spacing:-.01em}
.brand span{color:var(--muted);font-weight:500}
.themebtn{border:1px solid var(--ring);background:var(--surface);color:var(--ink2);
  border-radius:999px;padding:6px 13px;font-size:12.5px;cursor:pointer;font-weight:600}
.lead{font-size:clamp(16px,2vw,19px);color:var(--ink2);max-width:74ch;margin-top:14px}
.lead b{color:var(--ink);font-weight:680}
/* stat tiles */
.tiles{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin-top:28px}
.tile{padding:18px 18px 16px}
.tile .n{font-size:38px;font-weight:770;letter-spacing:-.03em;line-height:1}
.tile .lb{font-size:13px;color:var(--ink2);margin-top:8px;font-weight:560}
.tile .hint{font-size:11.5px;color:var(--muted);margin-top:3px}
.tile.good .n{color:var(--readytxt)}
/* headline bullets */
.headline{display:grid;grid-template-columns:1fr 1fr;gap:14px 30px;margin-top:6px}
.hl{display:flex;gap:13px;align-items:flex-start;padding:4px 0}
.hl .dot{flex:none;width:11px;height:11px;border-radius:3px;margin-top:5px}
.hl b{font-weight:700}
.hl p{margin:2px 0 0;font-size:13.5px;color:var(--ink2)}
/* charts grid */
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:18px}
.chart{padding:18px 20px 20px}
.chart h3{margin-bottom:2px}
.chart .cap{font-size:12.5px;color:var(--muted);margin-bottom:14px}
.bar-row{display:grid;grid-template-columns:132px 1fr 42px;align-items:center;gap:10px;margin:7px 0}
.bar-row .k{font-size:12.5px;color:var(--ink2);text-align:right;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.bar-track{background:var(--grid);border-radius:4px;height:16px;overflow:hidden}
.bar-fill{height:100%;border-radius:4px;min-width:3px}
.bar-row .v{font-size:12.5px;font-weight:660;color:var(--ink);text-align:left}
.legend{display:flex;flex-wrap:wrap;gap:12px;margin-top:14px;font-size:12px;color:var(--ink2)}
.legend span{display:inline-flex;align-items:center;gap:6px}
.legend i{width:11px;height:11px;border-radius:3px;display:inline-block}
.stacked{display:flex;height:30px;border-radius:7px;overflow:hidden;margin:10px 0 4px;gap:2px;background:transparent}
.stacked > div{display:flex;align-items:center;justify-content:center;font-size:11.5px;
  font-weight:700;color:#fff;min-width:26px}
/* matrix */
.controls{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:4px 0 14px}
.controls select,.controls input{font:inherit;font-size:13px;padding:7px 10px;border-radius:9px;
  border:1px solid var(--ring);background:var(--surface);color:var(--ink)}
.controls .count{margin-left:auto;font-size:12.5px;color:var(--muted)}
.tablewrap{overflow-x:auto;border:1px solid var(--ring);border-radius:12px;background:var(--surface)}
table{border-collapse:collapse;width:100%;font-size:12.8px}
th,td{padding:9px 11px;text-align:left;border-bottom:1px solid var(--grid);vertical-align:top}
th{position:sticky;top:0;background:var(--surface);z-index:1;font-size:11px;text-transform:uppercase;
  letter-spacing:.05em;color:var(--muted);font-weight:700;cursor:pointer;white-space:nowrap}
tbody tr:hover{background:color-mix(in srgb,var(--blue) 6%,transparent)}
td .app{font-weight:660;color:var(--ink)}
td .ol{color:var(--ink2);font-size:11.6px;display:block;margin-top:1px;max-width:30ch}
.chip{display:inline-flex;align-items:center;gap:5px;padding:2px 8px;border-radius:999px;
  font-size:11px;font-weight:660;white-space:nowrap;border:1px solid transparent}
.chip.ready{background:color-mix(in srgb,var(--good) 15%,transparent);color:var(--readytxt);border-color:color-mix(in srgb,var(--good) 32%,transparent)}
.chip.caveat{background:color-mix(in srgb,var(--warn) 18%,transparent);color:var(--ink);border-color:color-mix(in srgb,var(--warn) 42%,transparent)}
.chip.blocked{background:color-mix(in srgb,var(--crit) 15%,transparent);color:var(--crit);border-color:color-mix(in srgb,var(--crit) 34%,transparent)}
.chip.dot::before{content:"";width:7px;height:7px;border-radius:50%;background:currentColor;display:inline-block}
.mcp-off{color:var(--blue);font-weight:680}
.mcp-com{color:var(--aqua);font-weight:600}
.mcp-none{color:var(--muted)}
td.ss{font-size:11.6px;color:var(--ink2)}
.gated{color:var(--serious);font-weight:600}
.ev a{font-size:11px}
/* pipeline diagram */
.flow{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-top:8px}
.node{padding:15px 15px 14px;position:relative}
.node .st{font-size:11px;font-weight:700;color:var(--blue);letter-spacing:.04em;text-transform:uppercase}
.node h3{margin:7px 0 5px;font-size:14px}
.node p{font-size:12.3px;color:var(--ink2);margin:0}
.node .arr{position:absolute;right:-11px;top:50%;transform:translateY(-50%);color:var(--axis);font-size:18px;z-index:2}
@media(max-width:760px){.node .arr{display:none}}
.human{margin-top:16px}
.human .hitem{display:grid;grid-template-columns:26px 1fr;gap:12px;padding:12px 0;border-top:1px solid var(--grid)}
.human .hitem:first-child{border-top:none}
.human .ic{font-size:16px}
.human b{font-weight:680}
.human p{margin:3px 0 0;font-size:13px;color:var(--ink2)}
/* verify */
.vgrid{display:grid;grid-template-columns:320px 1fr;gap:18px;align-items:start}
.acc{padding:20px}
.acc .row{display:flex;justify-content:space-between;align-items:baseline;margin:14px 0 4px}
.acc .row .lb{font-size:13px;color:var(--ink2);font-weight:560}
.acc .row .pc{font-size:15px;font-weight:720}
.acc .bar-track{height:12px}
.delta{font-size:12px;color:var(--muted);margin-top:2px}
.miss{padding:6px 0;border-top:1px solid var(--grid);font-size:12.7px}
.miss:first-child{border-top:none}
.miss b{font-weight:680}
.miss .arw{color:var(--serious);font-weight:700}
.pill{display:inline-block;font-size:10.5px;font-weight:700;padding:1px 7px;border-radius:999px;
  background:color-mix(in srgb,var(--blue) 13%,transparent);color:var(--blue);margin-left:6px}
.note{font-size:12.5px;color:var(--muted);margin-top:10px}
footer{padding:30px 0 60px;color:var(--muted);font-size:12.5px}
.callout{border-left:3px solid var(--blue);padding:2px 0 2px 15px;margin:14px 0;color:var(--ink2);font-size:13.5px}
.proof{padding:14px 18px;margin:16px 0 4px;display:flex;flex-direction:column;gap:7px}
.proof a{font-weight:660}
.proof .plbl{font-weight:700;color:var(--ink)}
.proof .prun{font-size:12.5px;color:var(--ink2)}
.proof code{background:color-mix(in srgb,var(--blue) 12%,transparent);padding:1px 6px;border-radius:5px;font-size:11.5px}
td .blk{font-size:11px;color:var(--muted);margin-top:4px;max-width:26ch;line-height:1.3}
@media(max-width:760px){
  .tiles{grid-template-columns:repeat(2,1fr)}
  .grid2,.headline,.vgrid,.flow{grid-template-columns:1fr}
  .bar-row{grid-template-columns:110px 1fr 38px}
}
</style>
</head>
<body>
<header><div class="wrap">
  <div class="topbar">
    <div class="brand">Composio · Primary Filter <span>/ app-buildability study</span></div>
    <div style="display:flex;gap:8px;align-items:center">
      <a class="themebtn" href="https://github.com/AartiChhabaria/composio-app-research" target="_blank" rel="noopener">Source &amp; agent ↗</a>
      <button class="themebtn" id="theme">◐ Theme</button>
    </div>
  </div>
  <div class="eyebrow">Research pipeline + findings + verification</div>
  <h1 style="margin-top:10px">Can we build an agent toolkit for it — today?</h1>
  <p class="lead">An agent researched <b>100 apps</b> across 10 categories for the facts a
  Composio toolkit needs: auth, whether a developer can self-serve credentials or it's
  gated, the API surface, and whether an MCP already exists. Below: the <b>patterns</b>
  first, then the full matrix, the <b>agent</b> that produced it, and an honest
  <b>accuracy check</b>.</p>
  <div class="tiles" id="tiles"></div>
</div></header>

<section><div class="wrap">
  <div class="eyebrow">The headline</div>
  <h2>What the 100 apps actually tell us</h2>
  <p class="sub" style="max-width:74ch">Five patterns do most of the explaining. Colours below match the charts and the matrix.</p>
  <div class="headline" id="headline"></div>
</div></section>

<section><div class="wrap">
  <h2>The clusters</h2>
  <p class="sub">Where the easy wins are, and where the walls are.</p>
  <div class="grid2" style="margin-top:16px">
    <div class="card chart"><h3>Buildability verdict</h3><div class="cap">Can a toolkit ship today?</div><div id="c-verdict"></div></div>
    <div class="card chart"><h3>Existing MCP server</h3><div class="cap">Vendor-official vs community vs none</div><div id="c-mcp"></div></div>
    <div class="card chart"><h3>Auth method (apps using each)</h3><div class="cap">Apps list more than one; counted per app</div><div id="c-auth"></div></div>
    <div class="card chart"><h3>Self-serve rate by category</h3><div class="cap">% where a dev gets free/trial credentials alone</div><div id="c-cat"></div></div>
    <div class="card chart"><h3>Credential access</h3><div class="cap" id="cap-ss"></div><div id="c-ss"></div></div>
    <div class="card chart"><h3>The blocker, when there is one</h3><div class="cap">Why the other apps aren't trivial</div><div id="c-block"></div></div>
  </div>
</div></section>

<section><div class="wrap">
  <div class="eyebrow">Live Composio SDK probe</div>
  <h2>Does Composio already cover these?</h2>
  <p class="sub" style="max-width:80ch">Ran against the real Composio SDK (v0.17, authenticated). It answers the practical
  question directly — of our 100, which are <b>already a Composio toolkit</b> vs. net-new build work — and the cross-reference itself needed a verification pass.</p>
  <div class="tiles" id="ctiles" style="margin-top:20px"></div>
  <div class="grid2" style="margin-top:18px">
    <div class="card chart"><h3>Coverage by category</h3><div class="cap">Apps already in Composio's catalog / 10</div><div id="c-cov"></div></div>
    <div class="card chart"><h3>What the SDK exposed</h3><div class="cap">Verified live, this session</div>
      <div class="human" id="cfeat" style="margin-top:2px"></div>
    </div>
  </div>
  <div class="callout" id="ccross"></div>
</div></section>

<section><div class="wrap">
  <h2>The matrix · all 100</h2>
  <p class="sub">Filter and sort. Every row links to the evidence behind its verdict.</p>
  <div class="controls">
    <select id="f-cat"></select>
    <select id="f-verdict">
      <option value="">All verdicts</option><option>ready</option>
      <option>ready-with-caveats</option><option>blocked</option>
    </select>
    <select id="f-mcp">
      <option value="">Any MCP</option><option value="official">Official MCP</option>
      <option value="community">Community MCP</option><option value="none">No MCP</option>
    </select>
    <input id="f-q" placeholder="search app…" style="min-width:150px">
    <span class="count" id="rowcount"></span>
  </div>
  <div class="tablewrap"><table id="matrix">
    <thead><tr>
      <th data-k="id">#</th><th data-k="name">App</th><th data-k="category">Category</th>
      <th data-k="auth">Auth</th><th data-k="self_serve">Access</th>
      <th data-k="api">API</th><th data-k="mcp">MCP</th>
      <th data-k="verdict">Verdict</th><th>Evidence</th>
    </tr></thead>
    <tbody id="mbody"></tbody>
  </table></div>
</div></section>

<section><div class="wrap">
  <h2>The agent that did it</h2>
  <p class="sub" style="max-width:78ch">A schema-forced research loop, fanned out across the 100. Provider-neutral: runs on
  OpenAI's hosted web search or Composio's own web-search tools — same loop, swappable backend.</p>
  <div class="card proof">
    <div><span class="plbl">The app →</span> <a href="https://github.com/AartiChhabaria/composio-app-research" target="_blank" rel="noopener">github.com/AartiChhabaria/composio-app-research ↗</a></div>
    <div class="prun"><b>Run it:</b> <code>pip install -r requirements.txt</code> → <code>python -m research_agent.run research</code> · backend <code>PROVIDER=openai&nbsp;|&nbsp;composio&nbsp;|&nbsp;mock</code> · offline proof <code>python -m tests.smoke</code></div>
  </div>
  <div class="flow">
    <div class="card node"><div class="st">1 · Research</div><h3>Search → typed finding</h3><p>Per app, the LLM searches vendor docs/pricing/MCP pages, then is <b>forced</b> to emit one schema-validated finding. Bad output is rejected & retried.</p><span class="arr">→</span></div>
    <div class="card node"><div class="st">2 · Fan-out</div><h3>10 category agents</h3><p>One agent per category runs concurrently; 100 findings assembled and schema-checked into <code>results.json</code>.</p><span class="arr">→</span></div>
    <div class="card node"><div class="st">3 · Analyze</div><h3>Cluster the patterns</h3><p><code>patterns.py</code> computes auth mix, self-serve by category, blockers, easy-wins — insight, not a raw table.</p><span class="arr">→</span></div>
    <div class="card node"><div class="st">4 · Verify</div><h3>Blind adversarial recheck</h3><p>A separate agent re-derives the two riskiest fields <b>without seeing</b> the first answer, prompted to falsify. Agreement = accuracy.</p></div>
  </div>
  <div class="callout">Everything is typed at the tool boundary (a pydantic <code>AppFinding</code> schema becomes the model's only way to "answer"), so the pipeline can't emit an unparseable or out-of-enum result — the failure mode is a retry, not a bad row.</div>

  <h3 style="margin-top:26px">Where a human was needed</h3>
  <div class="human" id="human"></div>
</div></section>

<section><div class="wrap">
  <div class="eyebrow">Proof it's trustworthy</div>
  <h2>Verification &amp; accuracy</h2>
  <p class="sub" style="max-width:78ch">A blind, adversarial second agent re-checked a stratified 20-app sample (oversampling the
  obscure apps, where errors hide) on the two highest-stakes fields. It never saw the first
  answer. Here's how it landed — and what it caught.</p>
  <div class="vgrid" style="margin-top:16px">
    <div class="card acc" id="acc"></div>
    <div class="card chart"><h3>Confirmed misses — shown honestly</h3><div class="cap" id="misscap"></div><div id="misses"></div>
      <p class="note" id="vnote"></p>
    </div>
  </div>
</div></section>

<footer><div class="wrap">
  <p><b>Method &amp; honesty.</b> Findings reflect public docs as of the research date; auth/MCP/pricing
  change fast (many MCP servers here shipped in 2025–26). "Gated" or "no public API" with
  evidence is a correct finding, not a failure — no paid app accounts were purchased.
  Full code, schema, and raw per-category agent output are in the repo; the analysis is
  reproducible offline with <code>python -m research_agent.run analyze</code>.</p>
</div></footer>

<script id="DATA" type="application/json">/*__DATA__*/</script>
<script>
const D = JSON.parse(document.getElementById('DATA').textContent);
const R = D.results, P = D.patterns, V = D.verification;
const $ = (s,r=document)=>r.querySelector(s);
const el=(t,c,h)=>{const e=document.createElement(t);if(c)e.className=c;if(h!=null)e.innerHTML=h;return e;};
const esc=s=>String(s==null?'':s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');

/* theme toggle */
(function(){const b=$('#theme');b.onclick=()=>{
  const cur=document.documentElement.getAttribute('data-theme');
  const sysDark=matchMedia('(prefers-color-scheme:dark)').matches;
  const now=cur? cur : (sysDark?'dark':'light');
  document.documentElement.setAttribute('data-theme', now==='dark'?'light':'dark');
};})();

const css=v=>getComputedStyle(document.documentElement).getPropertyValue(v).trim();
const VERDICT_COLOR={'ready':'--good','ready-with-caveats':'--warn','blocked':'--crit'};

/* stat tiles */
const pv=P.verdicts||{}, buildable=(pv.ready||0)+(pv['ready-with-caveats']||0);
const tiles=[
  {n:P.n||R.length,lb:'apps researched',hint:'10 categories'},
  {n:buildable,lb:'buildable today',hint:(pv.ready||0)+' ready · '+(pv['ready-with-caveats']||0)+' with caveats',good:true},
  {n:P.self_serve_ok,lb:'self-serve credentials',hint:'no sales call needed'},
  {n:P.mcp_official,lb:'have an official MCP',hint:(P.mcp_any)+' incl. community'},
];
tiles.forEach(t=>{const c=el('div','card tile'+(t.good?' good':''));
  c.innerHTML=`<div class="n tabnum">${t.n}</div><div class="lb">${t.lb}</div><div class="hint">${t.hint}</div>`;
  $('#tiles').append(c);});

/* headline bullets */
const HL=[
 {c:'--blue',t:`Auth is nearly settled: ${P.oauth_or_key_pct}% use OAuth2 or an API key/token.`,
  p:`OAuth2 leads (${(P.auth||{}).OAuth2} apps), then API keys (${(P.auth||{})['API key']}). A toolkit's auth layer is a solved, reusable problem — Basic/HMAC/none are the rare exceptions.`},
 {c:'--good',t:`${P.self_serve_ok} of 100 are self-serve; only ${100-P.self_serve_ok} are gated.`,
  p:`For three-quarters of apps a developer can get working credentials free or on a trial — the toolkit can be built and tested without talking to anyone.`},
 {c:'--blue-d',t:`${P.mcp_official} already ship an official MCP; ${P.mcp_any} have some MCP.`,
  p:`MCP has gone mainstream. For most apps the question isn't "is there a surface" but "wrap the official MCP vs. the REST API".`},
 {c:'--warn',t:`The #1 blocker isn't tech — it's payment/credits (${(P.blockers||{})['Paid plan / credits required']} apps).`,
  p:`When an app isn't a slam-dunk it's usually a paywall or credit balance, then app-review/verification. Pure "no public API" is rarer (${(P.blockers||{})['No self-serve / public API']}).`},
 {c:'--crit',t:`The walls cluster in Finance and Ads.`,
  p:`Dev-tools & productivity are 100% self-serve; Finance (${(P.self_serve_by_category||{})['Finance and Fintech']}%) and Marketing/Ads (${(P.self_serve_by_category||{})['Marketing, Ads, Email and Social']}%) are where outreach, partnerships, or business verification are needed.`},
];
HL.forEach(h=>{const d=el('div','hl');
  d.innerHTML=`<span class="dot" style="background:${css(h.c)}"></span><div><b>${h.t}</b><p>${h.p}</p></div>`;
  $('#headline').append(d);});

/* generic horizontal bar chart */
function barChart(mount,rows,{color,max,fmt}={}){
  const host=$(mount); host.innerHTML='';
  const mx=max||Math.max(...rows.map(r=>r.v));
  rows.forEach(r=>{
    const row=el('div','bar-row');
    const col=r.color?css(r.color):(color?css(color):css('--blue'));
    row.innerHTML=`<div class="k" title="${r.k}">${r.k}</div>
      <div class="bar-track"><div class="bar-fill" style="width:${Math.max(3,100*r.v/mx)}%;background:${col}"></div></div>
      <div class="v tabnum">${fmt?fmt(r.v):r.v}</div>`;
    host.append(row);
  });
}

barChart('#c-verdict',[
  {k:'Ready',v:pv.ready||0,color:'--good'},
  {k:'Ready · caveats',v:pv['ready-with-caveats']||0,color:'--warn'},
  {k:'Blocked',v:pv.blocked||0,color:'--crit'},
],{max:P.n});

const pm=P.mcp||{};
barChart('#c-mcp',[
  {k:'Official',v:pm.official||0,color:'--blue'},
  {k:'Community',v:pm.community||0,color:'--aqua'},
  {k:'None',v:pm.none||0,color:'--axis'},
],{max:P.n});

const authRows=Object.entries(P.auth||{}).filter(([k,v])=>v>=2)
  .map(([k,v])=>({k,v})).sort((a,b)=>b.v-a.v).slice(0,8);
barChart('#c-auth',authRows,{color:'--blue'});

barChart('#c-cat',Object.entries(P.self_serve_by_category||{})
  .map(([k,v])=>({k:k.split(',')[0].replace(' and',' &').replace('Developer','Dev').replace(' Project Management',''),v}))
  ,{color:'--blue',max:100,fmt:v=>v+'%'});

barChart('#c-block',Object.entries(P.blockers||{}).map(([k,v])=>({k,v})),{color:'--serious'});

/* credential access stacked bar */
(function(){
  const ss=P.self_serve||{};
  const segs=[
    {k:'self-serve · free',v:ss['self-serve-free']||0,c:'--good'},
    {k:'self-serve · trial',v:ss['self-serve-trial']||0,c:'--aqua'},
    {k:'paid plan',v:ss['paid-plan-required']||0,c:'--warn'},
    {k:'admin approval',v:ss['admin-approval']||0,c:'--serious'},
    {k:'contact-sales',v:ss['contact-sales']||0,c:'--crit'},
    {k:'partner-gated',v:ss['partner-gated']||0,c:'--blue-d'},
    {k:'no public API',v:ss['no-public-api']||0,c:'--axis'},
  ].filter(s=>s.v>0);
  const tot=segs.reduce((a,s)=>a+s.v,0);
  $('#cap-ss').textContent=`${P.self_serve_ok} self-serve vs ${(P.n||100)-P.self_serve_ok} gated`;
  const bar=el('div','stacked');
  segs.forEach(s=>{const d=el('div',null,s.v);
    d.style.flex=s.v; d.style.background=css(s.c);
    d.title=`${s.k}: ${s.v}`; if(s.c==='--axis'||s.c==='--warn')d.style.color='#0b0b0b';
    bar.append(d);});
  $('#c-ss').append(bar);
  const lg=el('div','legend');
  segs.forEach(s=>lg.append(el('span',null,`<i style="background:${css(s.c)}"></i>${s.k}`)));
  $('#c-ss').append(lg);
})();

/* human-in-the-loop items */
const HUMAN=[
 {ic:'🕵️',b:'Ambiguous product identity',p:'"Paygent Connect" and "iPayX" barely exist publicly. The agent flagged low confidence; a human confirmed Paygent has no independent public API (NMI-powered) and iPayX is a niche FX-audit tool — both correct calls, but they needed a human to trust.'},
 {ic:'🏷️',b:'Official vs community MCP',p:'The riskiest label. Agents sometimes see a popular third-party MCP and call it "official". A human spot-checked the vendor domain (e.g. mcp.stripe.com vs a GitHub fork) on every disputed case.'},
 {ic:'🚪',b:'What counts as "self-serve"',p:'Trial-only (Close, Pipedrive), paywalled-API (Copper, Ahrefs), and admin-gated (WhatsApp) blur together. A human set the rule — "credentials without a sales call or paid plan" — and adjudicated the edges.'},
 {ic:'🔒',b:'Login-gated docs',p:'A few dev portals (fanbasis) sit behind a login, so breadth was inferred from public API references. The page marks these as medium-confidence rather than guessing.'},
];
HUMAN.forEach(h=>{const d=el('div','hitem');
  d.innerHTML=`<div class="ic">${h.ic}</div><div><b>${h.b}</b><p>${h.p}</p></div>`;
  $('#human').append(d);});

/* ---------- matrix ---------- */
const AUTH_SHORT=a=>a.replace('OAuth2','OAuth').replace(/ *\(.*?\)/g,'');
function authCell(f){return (f.auth_methods||[]).map(AUTH_SHORT).slice(0,3).join(', ');}
function apiCell(f){const s=f.api_surface||{};return `${s.type||'?'}·${(s.breadth||'')[0]?.toUpperCase()||''}`;}
function verdictChip(v){const cls=v==='ready'?'ready':v==='blocked'?'blocked':'caveat';
  const lab=v==='ready'?'ready':v==='blocked'?'blocked':'caveats';
  return `<span class="chip dot ${cls}">${lab}</span>`;}
function mcpCell(m){const s=(m||{}).status;
  if(s==='official')return `<span class="mcp-off">● official</span>`;
  if(s==='community')return `<span class="mcp-com">○ community</span>`;
  return `<span class="mcp-none">— none</span>`;}
function ssCell(v){const gated=!['self-serve-free','self-serve-trial'].includes(v);
  return `<span class="${gated?'gated':''}">${v.replace(/-/g,' ')}</span>`;}

const catSel=$('#f-cat');
catSel.append(el('option',null,'All categories')); catSel.firstChild.value='';
[...new Set(R.map(f=>f.category))].forEach(c=>{const o=el('option',null,c);o.value=c;catSel.append(o);});

let sortK='id',sortAsc=true;
function rows(){
  let x=R.slice();
  const cat=catSel.value,vd=$('#f-verdict').value,mc=$('#f-mcp').value,q=$('#f-q').value.toLowerCase();
  if(cat)x=x.filter(f=>f.category===cat);
  if(vd)x=x.filter(f=>f.buildability.verdict===vd);
  if(mc)x=x.filter(f=>f.mcp.status===mc);
  if(q)x=x.filter(f=>f.name.toLowerCase().includes(q));
  const key={id:f=>f.id,name:f=>f.name.toLowerCase(),category:f=>f.category,
    auth:f=>authCell(f),self_serve:f=>f.self_serve,api:f=>apiCell(f),
    mcp:f=>({official:0,community:1,none:2})[f.mcp.status],
    verdict:f=>({ready:0,'ready-with-caveats':1,blocked:2})[f.buildability.verdict]}[sortK]||(f=>f.id);
  x.sort((a,b)=>{const ka=key(a),kb=key(b);return (ka>kb?1:ka<kb?-1:0)*(sortAsc?1:-1);});
  return x;
}
function render(){
  const body=$('#mbody');body.innerHTML='';
  const x=rows();
  x.forEach(f=>{
    const ev=(f.evidence||[])[0];
    const tr=el('tr');
    tr.innerHTML=`<td class="tabnum muted">${f.id}</td>
      <td><span class="app">${f.name}</span><span class="ol">${f.one_liner||''}</span></td>
      <td class="ss">${f.category.split(',')[0]}</td>
      <td class="ss">${authCell(f)}</td>
      <td class="ss">${ssCell(f.self_serve)}</td>
      <td class="ss tabnum">${apiCell(f)}</td>
      <td>${mcpCell(f.mcp)}</td>
      <td>${verdictChip(f.buildability.verdict)}${(f.buildability.verdict!=='ready'&&f.buildability.blocker)?`<div class="blk">${esc(f.buildability.blocker)}</div>`:''}</td>
      <td class="ev">${ev?`<a href="${ev}" target="_blank" rel="noopener">docs ↗</a>`:''}</td>`;
    body.append(tr);
  });
  $('#rowcount').textContent=`${x.length} of ${R.length} apps`;
}
document.querySelectorAll('#matrix th[data-k]').forEach(th=>th.onclick=()=>{
  const k=th.dataset.k; if(sortK===k)sortAsc=!sortAsc; else{sortK=k;sortAsc=true;} render();});
['#f-cat','#f-verdict','#f-mcp','#f-q'].forEach(s=>$(s).oninput=render);
render();

/* ---------- Composio live coverage ---------- */
(function(){
  const C=D.composio; if(!C || !C.apps_in_catalog){return;}
  const t=[
    {n:C.apps_in_catalog,lb:'already a Composio toolkit',hint:'of 100 researched',good:true},
    {n:C.apps_net_new,lb:'net-new (would need building)',hint:'no toolkit yet'},
    {n:(C.catalog_size||0).toLocaleString(),lb:'toolkits in catalog',hint:'total, live count'},
    {n:C.mcp_can_mint?'yes':'—',lb:'can mint an MCP server',hint:'client.mcp.create()'},
  ];
  t.forEach(x=>{const c=el('div','card tile'+(x.good?' good':''));
    c.innerHTML=`<div class="n tabnum">${x.n}</div><div class="lb">${x.lb}</div><div class="hint">${x.hint}</div>`;
    $('#ctiles').append(c);});
  const rows=Object.entries(C.by_category||{}).map(([k,v])=>({
    k:k.split(',')[0].replace(' and',' &').replace('Developer','Dev').replace(' Project Management',''),
    v:v.in_composio, total:v.total})).sort((a,b)=>b.v-a.v);
  barChart('#c-cov',rows,{color:'--blue',max:10,fmt:v=>v+'/10'});
  const feats=[
    {ic:'🧰',b:'Ready-made tools',p:'A single toolkit (e.g. GitHub) exposes hundreds of typed, agent-callable tools via <code>tools.list</code> — no per-endpoint wiring.'},
    {ic:'🔎',b:'Search tools',p:'The COMPOSIO_SEARCH toolkit ships ~20 tools (Exa, DuckDuckGo, fetch-URL) — exactly what powers this research agent under <code>PROVIDER=composio</code>.'},
    {ic:'🔌',b:'Managed auth',p:'<code>connected_accounts</code> + <code>auth_configs</code> handle OAuth/API-key flows — the "self-serve vs gated" work becomes config, not code.'},
    {ic:'🛰️',b:'MCP minting',p:'<code>client.mcp.create()</code> turns chosen toolkits into a hosted MCP server — the "can it be an MCP" answer for any covered app is yes.'},
  ];
  feats.forEach(f=>{const d=el('div','hitem');
    d.innerHTML=`<div class="ic">${f.ic}</div><div><b>${f.b}</b><p>${f.p}</p></div>`;
    $('#cfeat').append(d);});
  const cv=C.crossref_verification||{};
  $('#ccross').innerHTML=`<b>Even this cross-reference needed verifying.</b> A naive name-match
    claimed ${cv.naive_hits} hits. Auditing each against the live catalog found
    <b>${(cv.false_positives||[]).length} false positives</b> (${(cv.false_positives||[]).join(', ')} matched a <i>different</i> product's toolkit) and
    <b>${(cv.false_negatives||[]).length} false negatives</b> (${(cv.false_negatives||[]).join(', ')} exist as <code>*_mcp</code> slugs). Corrected total: <b>${cv.final_hits}/100</b>.`;
})();

/* ---------- verification ---------- */
(function(){
  if(!V || !V.sample_size){$('#acc').innerHTML='<p class="muted">Run <code>verify</code> to populate.</p>';return;}
  const a=$('#acc');
  const first=V.first_pass_accuracy||{}, fin=V.final_accuracy||{};
  function accRow(lb,val,base){
    const wrap=el('div');
    wrap.innerHTML=`<div class="row"><span class="lb">${lb}</span><span class="pc tabnum">${val}%</span></div>
      <div class="bar-track"><div class="bar-fill" style="width:${val}%;background:${css('--good')}"></div></div>
      ${base!=null&&base!==val?`<div class="delta">first pass ${base}% → ${val}% after fixes</div>`:''}`;
    return wrap;
  }
  a.innerHTML=`<h3>Blind sample · ${V.sample_size} apps</h3>
    <div class="cap" style="color:var(--muted);font-size:12.5px;margin-top:2px">Agreement between the independent checker and the first pass</div>`;
  a.append(accRow('Self-serve status', fin.self_serve??V.self_serve_accuracy, first.self_serve));
  a.append(accRow('MCP status', fin.mcp??V.mcp_accuracy, first.mcp));
  if(V.overall_first!=null){
    a.append(el('div','delta',`Overall first-pass field accuracy on the sample rose from
      <b>${V.overall_first}%</b> to <b>${V.overall_final}%</b> once the verifier's confirmed
      catches were corrected.`));
  }
  const misses=V.misses||[];
  $('#misscap').textContent=misses.length?`${misses.length} disagreement(s) the checker raised`:'No disagreements on the sample';
  const host=$('#misses');
  misses.forEach(m=>{
    const d=el('div','miss');
    d.innerHTML=`<b>${m.app}</b> ${m.field?`<span class="pill">${m.field}</span>`:''}<br>
      first pass <b>${m.first}</b> <span class="arw">→</span> checker <b>${m.checker}</b>.
      <span class="muted">${m.resolution||''}</span>`;
    host.append(d);
  });
  $('#vnote').innerHTML=V.note||'';
})();
</script>
</body>
</html>
"""

if __name__ == "__main__":
    main()
