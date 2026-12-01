from typing import Any
from uuid import uuid4

from langgraph.graph import StateGraph, START, END

from app.agents.state import ResearchState
from app.agents.planner import planner_agent
from app.agents.researcher import researcher_agent
from app.agents.verifier import verifier_agent
from app.agents.analyst import analyst_agent
from app.agents.reporter import reporter_agent


def build_research_graph():
    graph = StateGraph(ResearchState)

    graph.add_node("planner", planner_agent)
    graph.add_node("researcher", researcher_agent)
    graph.add_node("verifier", verifier_agent)
    graph.add_node("analyst", analyst_agent)
    graph.add_node("reporter", reporter_agent)

    graph.add_edge(START, "planner")
    graph.add_edge("planner", "researcher")
    graph.add_edge("researcher", "verifier")
    graph.add_edge("verifier", "analyst")
    graph.add_edge("analyst", "reporter")
    graph.add_edge("reporter", END)

    return graph.compile()


research_graph = build_research_graph()


def run_research(question: str) -> dict[str, Any]:
    question = question.strip()

    if not question:
        raise ValueError("Research question cannot be empty.")

    initial_state: ResearchState = {
        "research_id": str(uuid4()),
        "question": question,
        "status": "started",
        "errors": [],
    }

    return research_graph.invoke(initial_state)