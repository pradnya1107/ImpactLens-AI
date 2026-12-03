from app.services.llm_service import get_llm, invoke_llm


def _format_references(verified_sources: list[dict]) -> str:
    if not verified_sources:
        return "- No verified external sources were available."
    lines = []
    for idx, src in enumerate(verified_sources, start=1):
        title = src.get("title") or "Untitled Source"
        url = src.get("url", "")
        lines.append(f"{idx}. [{title}]({url})")
    return "\n".join(lines)


def reporter_agent(state: dict):
    question = state.get("question", "")
    verified_sources = state.get("verified_sources", [])
    notes = state.get("verification_notes", [])
    errors = state.get("errors", [])
    evidence_sufficient = bool(state.get("evidence_sufficient", bool(verified_sources)))

    if not verified_sources:
        limitations_block = "\n".join(f"- {note}" for note in notes) if notes else "- No verified sources were collected."
        error_block = "\n".join(f"- {err}" for err in errors) if errors else "- None recorded."
        report = (
            f"# Research Report: {question}\n\n"
            "## Status\n"
            "Insufficient evidence to produce a full verified research report.\n\n"
            "## Verification Limitations\n"
            f"{limitations_block}\n\n"
            "## Recorded Errors\n"
            f"{error_block}\n\n"
            "## References\n"
            "- No verified external sources were available.\n"
        )
        return {
            "final_report": report,
            "status": "partial" if state.get("research_plan") else "failed",
        }

    llm = get_llm()

    prompt = f"""
    You are the Reporter Agent of ImpactLens AI.

    Generate a clear, well-structured Markdown research report.

    Research Question:
    {question}

    Research Plan:
    {state.get("research_plan")}

    Verified Sources:
    {verified_sources}

    Analysis:
    {state.get("analysis")}

    Verification Notes:
    {notes}

    Required Report Sections:
    1. Executive Summary
    2. Research Objective
    3. Methodology
    4. Key Findings
    5. Evidence-Based Analysis
    6. Risks and Limitations
    7. Recommendations
    8. Conclusion
    9. References

    Strict rules:
    - Use only the provided evidence and verified source URLs.
    - Never invent references, facts, or statistics.
    - Explicitly mention evidence limitations and verification notes.
    """

    report_text = invoke_llm(prompt, llm=llm)
    if "## References" not in report_text:
        report_text = f"{report_text.rstrip()}\n\n## References\n{_format_references(verified_sources)}\n"

    final_status = "completed" if evidence_sufficient and not errors else "partial"

    return {
        "final_report": report_text,
        "status": final_status,
    }
