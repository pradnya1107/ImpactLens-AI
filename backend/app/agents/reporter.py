from app.services.llm_service import get_llm


def reporter_agent(state: dict):
    llm = get_llm()

    prompt = f"""
    You are the Reporter Agent of ImpactLens AI.

    Generate a professional research report.

    Research Question:
    {state.get("question")}

    Research Plan:
    {state.get("research_plan")}

    Sources:
    {state.get("verified_sources", [])}

    Analysis:
    {state.get("analysis")}

    Verification Notes:
    {state.get("verification_notes", [])}

    Report sections:
    1. Executive Summary
    2. Research Objective
    3. Methodology
    4. Key Findings
    5. Evidence-Based Analysis
    6. Risks and Limitations
    7. Recommendations
    8. Conclusion
    9. References

    Use only the provided evidence.
    Never invent references, facts, or statistics.
    Clearly mention when evidence is insufficient.
    """

    response = llm.invoke(prompt)

    return {
        "final_report": response.content,
        "status": "completed",
    }