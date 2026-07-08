"""Provider-neutral LLM layer.

The agent loop talks to an `LLM` through one method — `complete(system, transcript,
function_tools, hosted_search)` — and gets back a normalized `LLMResponse`. Swapping the
model is swapping the backend; the loop never changes.

Backends:
- **OpenAILLM** (default): OpenAI Responses API, with the hosted `web_search` tool plus the
  caller's function tools. Needs `OPENAI_API_KEY`; model via `OPENAI_MODEL` (default gpt-4o).
- **MockLLM**: canned replies for offline tests — no key, no network, no SDK.

Transcript is a small neutral format the loop builds:
  {"role":"user","content": str}
  {"role":"assistant","text": str, "tool_calls":[{"id","name","input"}]}
  {"role":"tool","tool_call_id": str, "content": str}
"""
from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field
from typing import List


@dataclass
class LLMResponse:
    text: str = ""
    tool_calls: List[dict] = field(default_factory=list)  # [{id,name,input}]
    stop_reason: str = "stop"


# ---------------------------------------------------------------- OpenAI ----
def _to_openai_input(transcript: list) -> list:
    items = []
    for t in transcript:
        if t["role"] == "user":
            items.append({"role": "user", "content": t["content"]})
        elif t["role"] == "assistant":
            for tc in t.get("tool_calls", []):
                items.append({"type": "function_call", "call_id": tc["id"],
                              "name": tc["name"], "arguments": json.dumps(tc["input"])})
            if t.get("text"):
                items.append({"role": "assistant", "content": t["text"]})
        elif t["role"] == "tool":
            items.append({"type": "function_call_output",
                          "call_id": t["tool_call_id"], "output": t["content"]})
    return items


def _to_openai_tools(function_tools: list, hosted_search: bool) -> list:
    tools = []
    if hosted_search:
        tools.append({"type": "web_search"})
    for f in function_tools:
        tools.append({"type": "function", "name": f["name"],
                      "description": f.get("description", ""), "parameters": f["parameters"]})
    return tools


class OpenAILLM:
    def __init__(self, model: str | None = None):
        from openai import OpenAI  # lazy: keeps the loop importable without the SDK
        self.client = OpenAI()
        self.model = model or os.environ.get("OPENAI_MODEL", "gpt-4o")

    def complete(self, system, transcript, function_tools, hosted_search=True) -> LLMResponse:
        resp = self.client.responses.create(
            model=self.model,
            instructions=system,
            input=_to_openai_input(transcript),
            tools=_to_openai_tools(function_tools, hosted_search),
        )
        calls = []
        for item in getattr(resp, "output", []) or []:
            if getattr(item, "type", None) == "function_call":
                try:
                    args = json.loads(item.arguments or "{}")
                except json.JSONDecodeError:
                    args = {}
                calls.append({"id": item.call_id, "name": item.name, "input": args})
        text = getattr(resp, "output_text", "") or ""
        return LLMResponse(text=text, tool_calls=calls,
                           stop_reason="tool_use" if calls else "stop")


# ------------------------------------------------------------------ Mock ----
def _parse_app(transcript: list) -> dict:
    text = "\n".join(t.get("content", "") for t in transcript if t["role"] == "user")
    mid = re.search(r"App #(\d+): (.+)", text)
    site = re.search(r"Website / hint: (.+)", text)
    cat = re.search(r"Category: (.+)", text)
    name_v = re.search(r"App: (.+?) \(", text)
    return {
        "id": int(mid.group(1)) if mid else 0,
        "name": mid.group(2).strip() if mid else (name_v.group(1).strip() if name_v else "Unknown"),
        "website": site.group(1).strip() if site else "",
        "category": cat.group(1).strip() if cat else "",
    }


class MockLLM:
    """Offline stand-in. Returns a synthetic, schema-valid tool call. No key/network/SDK."""
    def complete(self, system, transcript, function_tools, hosted_search=True) -> LLMResponse:
        names = {f["name"] for f in function_tools}
        app = _parse_app(transcript)
        if "record_app_finding" in names:
            payload = {
                "id": app["id"], "name": app["name"], "website": app["website"],
                "category": app["category"], "one_liner": f"[mock] {app['name']}",
                "auth_methods": ["OAuth2"], "self_serve": "self-serve-free",
                "api_surface": {"type": "REST", "breadth": "medium", "notes": "mock"},
                "mcp": {"status": "none", "note": "mock", "url": ""},
                "buildability": {"verdict": "ready", "blocker": ""},
                "evidence": ["https://example.com/docs"], "confidence": "low",
                "notes": "synthetic mock finding",
            }
            return LLMResponse(tool_calls=[{"id": "mock_1", "name": "record_app_finding", "input": payload}],
                               stop_reason="tool_use")
        return LLMResponse(tool_calls=[{"id": "mock_v", "name": "record_verification", "input": {
            "self_serve": "self-serve-free", "mcp_status": "none",
            "self_serve_agrees": True, "mcp_agrees": True,
            "justification": "mock verifier", "confidence": "low"}}], stop_reason="tool_use")


def get_llm(provider: str):
    if provider == "mock":
        return MockLLM()
    if provider in ("openai", "composio"):
        return OpenAILLM()
    raise ValueError(f"unknown provider {provider!r}")
