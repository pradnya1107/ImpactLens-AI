from app.agents.verifier import verifier_agent


def test_verifier_removes_invalid_sources():
    state = {
        "sources": [
            {
                "title": "Valid source",
                "url": "https://example.com",
                "content": "Research information",
            },
            {
                "title": "Invalid source",
                "url": "",
                "content": "",
            },
        ]
    }

    result = verifier_agent(state)

    assert len(result["verified_sources"]) == 1
    assert result["verified_sources"][0]["url"] == "https://example.com"


def test_verifier_handles_empty_sources():
    result = verifier_agent({"sources": []})

    assert result["verified_sources"] == []
    assert result["verification_notes"]