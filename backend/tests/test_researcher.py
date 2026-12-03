from unittest.mock import patch

from app.agents.researcher import researcher_agent


@patch("app.agents.researcher.search_web")
def test_researcher_collects_and_deduplicates_sources(mock_search):
    mock_search.return_value = [
        {
            "title": "AI Healthcare",
            "url": "https://example.com/ai",
            "content": "AI is improving healthcare.",
            "score": 0.95,
            "query": "AI healthcare in India",
            "retrieved_at": "2026-12-03T00:00:00Z",
        },
        {
            "title": "Duplicate AI Healthcare",
            "url": "https://example.com/ai",
            "content": "Duplicate URL.",
            "score": 0.90,
            "query": "AI healthcare in India",
            "retrieved_at": "2026-12-03T00:00:00Z",
        },
    ]

    state = {
        "search_queries": [
            "AI healthcare in India"
        ]
    }

    result = researcher_agent(state)

    assert len(result["sources"]) == 1
    assert result["sources"][0]["title"] == "AI Healthcare"
    assert result["status"] == "researched"


@patch("app.agents.researcher.search_web")
def test_researcher_preserves_partial_results_on_search_failure(mock_search):
    mock_search.side_effect = [
        RuntimeError("Search service unavailable (TimeoutError)."),
        [
            {
                "title": "Partial Source",
                "url": "https://example.com/partial",
                "content": "Useful partial evidence.",
                "score": 0.85,
            }
        ],
    ]

    result = researcher_agent({"search_queries": ["query 1", "query 2"]})

    assert result["status"] == "researched"
    assert len(result["sources"]) == 1
    assert len(result["errors"]) == 1


@patch("app.agents.researcher.search_web")
def test_researcher_marks_failed_when_all_queries_fail(mock_search):
    mock_search.side_effect = RuntimeError("Search service unavailable.")

    result = researcher_agent({"search_queries": ["query 1"]})

    assert result["status"] == "research_failed"
    assert result["sources"] == []
    assert len(result["errors"]) == 1


def test_researcher_rejects_empty_queries():
    try:
        researcher_agent({"search_queries": []})
        assert False, "Expected ValueError"
    except ValueError:
        assert True
