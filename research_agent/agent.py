"""The research agent: one app in, one validated AppFinding out.

Provider-neutral tool-use loop. The LLM is given (a) web search (OpenAI's hosted
`web_search`, or Composio function tools) and (b) the `record_app_finding` function tool
derived from the pydantic schema. It searches as needed, then is forced to emit a typed
finding — invalid output is rejected and retried, never parsed loosely.
"""
from __future__ import annotations

from typing import Callable, Optional

from pydantic import ValidationError

from .llm import get_llm
from .prompts import RESEARCH_SYSTEM, RESEARCH_USER
from .schema import AppFinding, record_tool_schema

MAX_TURNS = 8


def research_app(
    app: dict,
    search_fn_tools: list,
    tool_executor: Callable,
    llm=None,
    hosted_search: bool = True,
) -> Optional[AppFinding]:
    """Research a single app. Returns a validated AppFinding, or None on hard failure.

    search_fn_tools: function-type search tools (e.g. Composio) the model may call; empty
    when using the model's hosted web search. hosted_search: let the backend attach its
    built-in web search tool.
    """
    llm = llm or get_llm("openai")
    fn_tools = [*search_fn_tools, record_tool_schema()]
    transcript = [{
        "role": "user",
        "content": RESEARCH_USER.format(
            id=app["id"], name=app["name"],
            website=app["website"], category=app["category"]),
    }]

    for _ in range(MAX_TURNS):
        resp = llm.complete(RESEARCH_SYSTEM, transcript, fn_tools, hosted_search=hosted_search)
        transcript.append({"role": "assistant", "text": resp.text, "tool_calls": resp.tool_calls})

        # Did the model emit the structured finding?
        record = next((tc for tc in resp.tool_calls if tc["name"] == "record_app_finding"), None)
        if record:
            payload = dict(record["input"])
            payload.setdefault("id", app["id"])
            payload.setdefault("name", app["name"])
            payload.setdefault("website", app["website"])
            payload.setdefault("category", app["category"])
            try:
                return AppFinding.model_validate(payload)
            except ValidationError as e:
                transcript.append({"role": "tool", "tool_call_id": record["id"],
                                   "content": f"Schema validation failed, fix and re-call: {e}"})
                continue

        # Otherwise run any search tool calls (Composio path) and loop.
        ran = False
        for tc in resp.tool_calls:
            if tc["name"] != "record_app_finding":
                out = tool_executor(tc["name"], tc["input"])
                transcript.append({"role": "tool", "tool_call_id": tc["id"], "content": out})
                ran = True
        if not ran and not resp.tool_calls:
            transcript.append({"role": "user",
                               "content": "You must now call record_app_finding with your findings."})

    return None
