from pydantic import ValidationError

from app.agents.models import ResearchPlan
from app.services.llm_service import get_llm, invoke_llm, parse_json_from_response


def planner_agent(state: dict):
    question = str(state.get("question") or "").strip()
    if not question:
        raise ValueError("Research question cannot be empty.")

    llm = get_llm()

    prompt = f"""
    You are the Planner Agent of ImpactLens AI.

    Create a structured research plan for this question:

    {question}

    Return valid JSON only with this exact structure:
    {{
        "objective": "Clear research objective",
        "subtopics": ["subtopic 1", "subtopic 2", "subtopic 3"],
        "search_queries": ["query 1", "query 2", "query 3"]
    }}
    """

    raw_output = invoke_llm(prompt, llm=llm)

    try:
        parsed = parse_json_from_response(raw_output)
        plan = ResearchPlan.model_validate(parsed)
    except (ValueError, ValidationError) as error:
        raise ValueError(f"Planner Agent returned invalid JSON: {error}") from error

    return {
        "research_plan": plan.model_dump(),
        "search_queries": plan.search_queries,
        "status": "planned",
    }
