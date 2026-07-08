"""Structured output schema for the app-research pipeline.

Every app produces one `AppFinding`. The JSON Schema derived from these models
is handed to the LLM as a tool so the model is *forced* to return valid,
typed data (no brittle string parsing).
"""
from __future__ import annotations

from enum import Enum
from typing import List

from pydantic import BaseModel, Field


class SelfServe(str, Enum):
    self_serve_free = "self-serve-free"        # free API key, no card
    self_serve_trial = "self-serve-trial"      # free during trial / sandbox
    paid_plan_required = "paid-plan-required"  # API only on a paid tier
    admin_approval = "admin-approval"          # workspace admin must enable
    partner_gated = "partner-gated"            # partner program required
    contact_sales = "contact-sales"            # enterprise, talk to sales
    waitlist = "waitlist"                       # API behind a waitlist
    no_public_api = "no-public-api"            # no public API at all


class ApiType(str, Enum):
    rest = "REST"
    graphql = "GraphQL"
    both = "both"
    cli = "CLI"
    sdk = "SDK"
    none = "none"


class Breadth(str, Enum):
    broad = "broad"
    medium = "medium"
    narrow = "narrow"


class McpStatus(str, Enum):
    official = "official"    # vendor-published MCP server
    community = "community"  # third-party MCP server exists
    none = "none"


class Verdict(str, Enum):
    ready = "ready"                          # ship a toolkit today
    ready_with_caveats = "ready-with-caveats"  # buildable, watch the blocker
    blocked = "blocked"                      # cannot build a self-serve toolkit


class Confidence(str, Enum):
    high = "high"
    med = "med"
    low = "low"


class ApiSurface(BaseModel):
    type: ApiType
    breadth: Breadth
    notes: str = ""


class Mcp(BaseModel):
    status: McpStatus
    note: str = ""
    url: str = ""


class Buildability(BaseModel):
    verdict: Verdict
    blocker: str = ""


class AppFinding(BaseModel):
    id: int
    name: str
    website: str
    category: str
    one_liner: str
    auth_methods: List[str] = Field(default_factory=list)
    self_serve: SelfServe
    api_surface: ApiSurface
    mcp: Mcp
    buildability: Buildability
    evidence: List[str] = Field(default_factory=list)
    confidence: Confidence
    notes: str = ""


def record_tool_schema() -> dict:
    """Neutral function-tool spec (name/description/parameters). Each LLM backend adapts
    it to its own wire format (OpenAI function tool, etc.)."""
    return {
        "name": "record_app_finding",
        "description": "Record the researched facts for one app.",
        "parameters": AppFinding.model_json_schema(),
    }
