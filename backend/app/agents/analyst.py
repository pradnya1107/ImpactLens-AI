from app.services.llm_service import get_llm


def analyst_agent(state: dict):
    llm = get_llm()

    question = state["question"]
    sources = state.get("verified_sources", [])
    notes = state.get("verification_notes", [])

    if not sources:
        return {
            "analysis": {
                "summary": "Insufficient evidence for analysis.",
                "findings": [],
                "limitations": notes,
            },
            "status": "analysed",
        }

    prompt = f"""
    You are the Analyst Agent of ImpactLens AI.

    Research question:
    {question}

    Evidence:
    {sources}

    Verification notes:
    {notes}

    Analyse the evidence.

    Identify:
    1. Main findings
    2. Important trends
    3. Risks
    4. Opportunities
    5. Evidence limitations

    Do not invent statistics or facts.
    Base your analysis only on the supplied evidence.
    """

    response = llm.invoke(prompt)

    return {
        "analysis": {
            "content": response.content,
            "limitations": notes,
        },
        "status": "analysed",
    }