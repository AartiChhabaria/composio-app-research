"""Web-search wiring per provider.

Returns (search_fn_tools, executor, hosted_search):
- **openai**  → ([], noop, True): use the model's built-in hosted `web_search` tool.
- **composio** → (function tools from Composio's catalog, executor, False): "use Composio's
  own SDK to build it" — search runs through Composio via the `composio_openai` provider.
- **mock**    → ([], noop, False): offline, no search.

search_fn_tools are neutral function-tool dicts {name, description, parameters}; the LLM
layer adapts them to the wire format.
"""
from __future__ import annotations

import os
from typing import Callable, Tuple


def _noop(name: str, tool_input: dict) -> str:
    return ""


def search_backend(provider: str, user_id: str = "default") -> Tuple[list, Callable, bool]:
    if provider in ("openai", "mock"):
        return [], _noop, provider == "openai"
    if provider == "composio":
        from composio import Composio
        from composio_openai import OpenAIProvider
        toolkit = os.environ.get("COMPOSIO_SEARCH_TOOLKIT", "COMPOSIO_SEARCH")
        composio = Composio(provider=OpenAIProvider())
        raw = composio.tools.get(user_id=user_id, toolkits=[toolkit])
        # Normalize OpenAI-format tool specs -> neutral {name, description, parameters}.
        fn_tools = []
        for t in raw:
            fn = t.get("function", t)
            fn_tools.append({"name": fn["name"], "description": fn.get("description", ""),
                             "parameters": fn.get("parameters", {"type": "object", "properties": {}})})

        def _exec(name: str, tool_input: dict) -> str:
            # v0.17: tool_slug is positional; arguments/user_id are keyword.
            return str(composio.tools.execute(name, arguments=tool_input, user_id=user_id))

        return fn_tools, _exec, False
    raise ValueError(f"unknown provider {provider!r}")
