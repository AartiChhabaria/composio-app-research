"""Offline proof that the pipeline is real, runnable standalone code — no key, no network.

Run: python -m tests.smoke   (exit 0 = pass)

Exercises the REAL agent loop, schema enforcement, retry-on-invalid, and analysis. The
only thing faked is the model's reply (via MockLLM); every other line executed is
production code, identical to the OpenAI path.
"""
import sys

from research_agent.agent import research_app
from research_agent.llm import MockLLM, LLMResponse
from research_agent.schema import AppFinding
from research_agent.patterns import analyze

APP = {"id": 42, "name": "Airtable", "website": "airtable.com", "category": "Productivity"}


def test_happy_path():
    """Mock model returns a valid finding -> loop yields a schema-validated AppFinding."""
    f = research_app(APP, [], lambda n, i: "", llm=MockLLM(), hosted_search=False)
    assert isinstance(f, AppFinding), "did not return an AppFinding"
    assert f.id == 42 and f.name == "Airtable"
    assert f.self_serve.value == "self-serve-free"
    print("  ok  happy path -> valid AppFinding")


def test_schema_retry():
    """First model reply is INVALID (bad enum); loop must reject it and retry to success.

    Proves the schema is a hard gate, not decoration: a malformed field can't leak through.
    """
    calls = {"n": 0}
    good = {
        "id": 42, "name": "Airtable", "website": "airtable.com", "category": "Productivity",
        "one_liner": "x", "auth_methods": ["OAuth2"], "self_serve": "self-serve-free",
        "api_surface": {"type": "REST", "breadth": "medium", "notes": ""},
        "mcp": {"status": "none", "note": "", "url": ""},
        "buildability": {"verdict": "ready", "blocker": ""},
        "evidence": ["https://x"], "confidence": "low", "notes": "",
    }

    class FlakyLLM:
        def complete(self, system, transcript, fn_tools, hosted_search=True):
            calls["n"] += 1
            payload = dict(good, self_serve="totally-not-an-enum") if calls["n"] == 1 else good
            return LLMResponse(tool_calls=[{"id": "t", "name": "record_app_finding", "input": payload}],
                               stop_reason="tool_use")

    f = research_app(APP, [], lambda n, i: "", llm=FlakyLLM(), hosted_search=False)
    assert isinstance(f, AppFinding), "retry did not recover a valid finding"
    assert calls["n"] == 2, f"expected 1 reject + 1 retry, got {calls['n']} calls"
    print("  ok  invalid reply rejected, retried, recovered")


def test_analyze_offline():
    rows = [research_app(APP, [], lambda n, i: "", llm=MockLLM(), hosted_search=False).model_dump(mode="json")]
    p = analyze(rows)
    assert p["n"] == 1 and p["verdicts"]["ready"] == 1
    print("  ok  analyze() runs offline")


if __name__ == "__main__":
    for t in (test_happy_path, test_schema_retry, test_analyze_offline):
        t()
    print("PASS: pipeline runs as standalone code (model mocked, everything else real)")
    sys.exit(0)
