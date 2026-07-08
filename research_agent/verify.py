"""Adversarial verification agent.

A second agent independently re-derives the two highest-stakes fields (self_serve and
mcp.status) for a sampled app and reports whether it AGREES with the first pass. It is
prompted to falsify, not confirm. Accuracy of the first pass is the agreement rate on the
sample; disagreements surface as the honest "misses" list.
"""
from __future__ import annotations

from typing import Callable

from .llm import get_llm
from .prompts import VERIFY_SYSTEM, VERIFY_USER

MAX_TURNS = 8

VERIFY_TOOL = {
    "name": "record_verification",
    "description": "Record the independent audit of one app's self-serve and MCP status.",
    "parameters": {
        "type": "object",
        "properties": {
            "self_serve": {"type": "string", "description": "independently derived value"},
            "mcp_status": {"type": "string", "enum": ["official", "community", "none"]},
            "self_serve_agrees": {"type": "boolean"},
            "mcp_agrees": {"type": "boolean"},
            "justification": {"type": "string"},
            "confidence": {"type": "string", "enum": ["high", "med", "low"]},
        },
        "required": ["self_serve", "mcp_status", "self_serve_agrees", "mcp_agrees",
                     "justification", "confidence"],
        "additionalProperties": False,
    },
}


def verify_app(finding: dict, search_fn_tools: list, tool_executor: Callable,
               llm=None, hosted_search: bool = True):
    llm = llm or get_llm("openai")
    fn_tools = [*search_fn_tools, VERIFY_TOOL]
    transcript = [{
        "role": "user",
        "content": VERIFY_USER.format(
            name=finding["name"], website=finding["website"],
            self_serve=finding["self_serve"], mcp_status=finding["mcp"]["status"],
            evidence=", ".join(finding.get("evidence", [])[:3])),
    }]

    for _ in range(MAX_TURNS):
        resp = llm.complete(VERIFY_SYSTEM, transcript, fn_tools, hosted_search=hosted_search)
        transcript.append({"role": "assistant", "text": resp.text, "tool_calls": resp.tool_calls})

        rec = next((tc for tc in resp.tool_calls if tc["name"] == "record_verification"), None)
        if rec:
            out = dict(rec["input"])
            out["app"] = finding["name"]
            out["id"] = finding["id"]
            return out

        ran = False
        for tc in resp.tool_calls:
            if tc["name"] != "record_verification":
                res = tool_executor(tc["name"], tc["input"])
                transcript.append({"role": "tool", "tool_call_id": tc["id"], "content": res})
                ran = True
        if not ran and not resp.tool_calls:
            transcript.append({"role": "user", "content": "Call record_verification now."})
    return None
