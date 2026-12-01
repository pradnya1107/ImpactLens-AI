import json

from app.services.llm_service import get_llm


def planner_agent(state: dict):
    llm = get_llm()

    question = state["question"]

    prompt = f"""
    You are the Planner Agent of ImpactLens AI.

    Create a structured research plan for this question:

    {question}

    Return valid JSON with:
    {{
        "objective": "Research objective",
        "subtopics": ["subtopic 1", "subtopic 2"],
        "search_queries": ["query 1", "query 2", "query 3"]
    }}

    Return JSON only.
    """

    response = llm.invoke(prompt)

    try:
        plan = json.loads(response.content)
    except (json.JSONDecodeError, TypeError):
        raise ValueError(
            "Planner Agent returned invalid JSON."
        )

    queries = plan.get("search_queries", [])

    if not isinstance(queries, list) or not queries:
        raise ValueError(
            "Planner did not generate valid search queries."
        )

    return {
        "research_plan": plan,
        "search_queries": queries,
        "status": "planned",
    }