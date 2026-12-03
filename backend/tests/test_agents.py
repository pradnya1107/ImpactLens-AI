from unittest.mock import MagicMock, patch
import pytest

from app.agents.analyst import analyst_agent
from app.agents.planner import planner_agent
from app.agents.reporter import reporter_agent
from app.agents.verifier import verifier_agent
from app.services import llm_service, search_service


def test_planner_parses_fenced_json_and_validates_plan(monkeypatch):
    fake_llm = MagicMock()
    fake_llm.invoke.return_value = MagicMock(
        content='```json\n{"objective": "Analyze solar grid impact", "subtopics": ["Storage", "Grid stability"], "search_queries": ["solar grid storage", "solar grid storage", "battery grid stability"]}\n```'
    )
    monkeypatch.setattr("app.agents.planner.get_llm", lambda: fake_llm)

    result = planner_agent({"question": "What is the impact of solar storage on grids?"})

    assert result["status"] == "planned"
    assert result["research_plan"]["objective"] == "Analyze solar grid impact"
    assert result["search_queries"] == ["solar grid storage", "battery grid stability"]


def test_planner_rejects_malformed_json(monkeypatch):
    fake_llm = MagicMock()
    fake_llm.invoke.return_value = MagicMock(content="not valid json at all")
    monkeypatch.setattr("app.agents.planner.get_llm", lambda: fake_llm)

    with pytest.raises(ValueError, match="invalid JSON"):
        planner_agent({"question": "Test question"})


def test_planner_rejects_empty_search_queries(monkeypatch):
    fake_llm = MagicMock()
    fake_llm.invoke.return_value = MagicMock(
        content='{"objective": "Analyze topic", "subtopics": ["A"], "search_queries": []}'
    )
    monkeypatch.setattr("app.agents.planner.get_llm", lambda: fake_llm)

    with pytest.raises(ValueError, match="invalid JSON"):
        planner_agent({"question": "Test question"})


def test_llm_service_retries_transient_error_and_handles_content_blocks():
    fake_llm = MagicMock()
    fake_llm.invoke.side_effect = [
        TimeoutError("temporary timeout"),
        MagicMock(content=[{"type": "text", "text": '{"ok": true}'}]),
    ]

    output = llm_service.invoke_llm("prompt", llm=fake_llm, max_retries=1, backoff_seconds=0)
    assert llm_service.parse_json_from_response(output) == {"ok": True}
    assert fake_llm.invoke.call_count == 2


def test_llm_service_does_not_retry_auth_errors():
    fake_llm = MagicMock()
    fake_llm.invoke.side_effect = RuntimeError("401 invalid api key")

    with pytest.raises(RuntimeError, match="LLM service unavailable"):
        llm_service.invoke_llm("prompt", llm=fake_llm, max_retries=2, backoff_seconds=0)
    assert fake_llm.invoke.call_count == 1


def test_search_service_retries_timeout_and_fails_safely(monkeypatch):
    monkeypatch.setattr(search_service.settings, "TAVILY_API_KEY", "test-key")
    fake_client = MagicMock()
    fake_client.search.side_effect = [
        TimeoutError("timed out"),
        {"results": [{"title": "Doc", "url": "https://example.com/doc", "content": "Valid snippet", "score": 0.9}]},
    ]
    monkeypatch.setattr(search_service, "TavilyClient", lambda api_key: fake_client)

    results = search_service.search_web("renewable energy", max_retries=1, backoff_seconds=0)
    assert len(results) == 1
    assert results[0]["url"] == "https://example.com/doc"
    assert results[0]["retrieved_at"]


def test_verifier_removes_invalid_sources():
    state = {
        "sources": [
            {
                "title": "Valid source",
                "url": "https://example.com",
                "content": "Research information with enough context.",
            },
            {
                "title": "Invalid source",
                "url": "",
                "content": "",
            },
            {
                "title": "Bad scheme",
                "url": "javascript:alert(1)",
                "content": "Malicious",
            },
        ]
    }

    result = verifier_agent(state)

    assert len(result["verified_sources"]) == 1
    assert result["verified_sources"][0]["url"] == "https://example.com"
    assert result["evidence_sufficient"] is True


def test_verifier_handles_empty_sources_and_missing_subtopics():
    empty_res = verifier_agent({"sources": []})
    assert empty_res["verified_sources"] == []
    assert empty_res["evidence_sufficient"] is False
    assert empty_res["verification_notes"]

    partial_res = verifier_agent({
        "research_plan": {"subtopics": ["Grid battery cost", "Carbon emissions reduction"]},
        "sources": [
            {
                "title": "Battery Study",
                "url": "https://example.com/battery",
                "content": "Grid battery cost declined significantly in 2025.",
            }
        ],
    })
    assert partial_res["evidence_sufficient"] is False
    assert "Carbon emissions reduction" in partial_res["missing_topics"]
    assert partial_res["retry_reason"] is not None


def test_analyst_consistent_schema_on_empty_and_valid_sources(monkeypatch):
    empty_out = analyst_agent({"question": "Test?", "verified_sources": [], "verification_notes": ["No sources"]})
    assert empty_out["status"] == "analysed"
    assert "summary" in empty_out["analysis"]
    assert "facts" in empty_out["analysis"]
    assert "limitations" in empty_out["analysis"]

    fake_llm = MagicMock()
    fake_llm.invoke.return_value = MagicMock(
        content='{"summary": "Evidence shows growth.", "main_findings": ["Growth 20%"], "facts": ["Cited 20%"], "assumptions": ["Stable grid"], "interpretations": ["Positive trend"], "trends": ["Upward"], "risks": ["Cost"], "opportunities": ["Scale"], "limitations": []}'
    )
    monkeypatch.setattr("app.agents.analyst.get_llm", lambda: fake_llm)

    valid_out = analyst_agent({
        "question": "Test?",
        "verified_sources": [{"title": "S1", "url": "https://example.com", "content": "Growth 20%"}],
        "verification_notes": ["Note 1"],
    })
    assert valid_out["status"] == "analysed"
    assert valid_out["analysis"]["facts"] == ["Cited 20%"]
    assert "Note 1" in valid_out["analysis"]["limitations"]


def test_reporter_status_for_insufficient_vs_sufficient_evidence(monkeypatch):
    insufficient = reporter_agent({
        "question": "Test?",
        "research_plan": {"objective": "Test"},
        "verified_sources": [],
        "verification_notes": ["No evidence"],
        "errors": [],
    })
    assert insufficient["status"] == "partial"
    assert "Insufficient evidence" in insufficient["final_report"]

    fake_llm = MagicMock()
    fake_llm.invoke.return_value = MagicMock(content="# Executive Summary\nGrounded report.")
    monkeypatch.setattr("app.agents.reporter.get_llm", lambda: fake_llm)

    completed = reporter_agent({
        "question": "Test?",
        "research_plan": {"objective": "Test"},
        "verified_sources": [{"title": "S1", "url": "https://example.com/1", "content": "Valid evidence"}],
        "analysis": {"summary": "Grounded"},
        "verification_notes": ["Checked"],
        "evidence_sufficient": True,
        "errors": [],
    })
    assert completed["status"] == "completed"
    assert "## References" in completed["final_report"]
    assert "https://example.com/1" in completed["final_report"]
