from pydantic import ValidationError

from app.agents.models import AnalysisOutput
from app.services.llm_service import get_llm, invoke_llm, parse_json_from_response


def analyst_agent(state: dict):
    question = str(state.get("question") or "").strip()
    sources = state.get("verified_sources", [])
    notes = list(state.get("verification_notes", []))

    if not sources:
        empty_analysis = AnalysisOutput(
            summary="Insufficient verified evidence for analysis.",
            limitations=notes or ["No verified sources available."],
        )
        return {
            "analysis": empty_analysis.model_dump(),
            "status": "analysed",
        }

    llm = get_llm()

    prompt = f"""
    You are the Analyst Agent of ImpactLens AI.

    Research question:
    {question}

    Verified Evidence:
    {sources}

    Verification notes:
    {notes}

    Analyse the evidence strictly based on the supplied sources.
    Clearly separate directly stated facts, assumptions, and interpretations.
    Do not invent statistics, facts, or URLs.

    Return valid JSON only with this exact structure:
    {{
        "summary": "Concise evidence-based summary",
        "main_findings": ["finding 1", "finding 2"],
        "facts": ["directly observed fact 1"],
        "assumptions": ["explicit assumption or unknown 1"],
        "interpretations": ["evidence-grounded interpretation 1"],
        "trends": ["trend 1"],
        "risks": ["risk 1"],
        "opportunities": ["opportunity 1"],
        "limitations": ["evidence limitation 1"]
    }}
    """

    raw_output = invoke_llm(prompt, llm=llm)

    try:
        parsed = parse_json_from_response(raw_output)
        analysis = AnalysisOutput.model_validate(parsed)
        combined_limitations = list(dict.fromkeys([*analysis.limitations, *notes]))
        analysis = analysis.model_copy(update={"limitations": combined_limitations})
    except (ValueError, ValidationError):
        analysis = AnalysisOutput(
            summary=raw_output,
            interpretations=["Analyst output returned unstructured narrative text."],
            limitations=notes or ["Structured JSON parsing fallback applied."],
        )

    return {
        "analysis": analysis.model_dump(),
        "status": "analysed",
    }
