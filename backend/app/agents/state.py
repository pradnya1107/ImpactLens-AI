from typing import TypedDict, List, Dict, Any


class ResearchState(TypedDict, total=False):
    research_id: str
    question: str

    research_plan: Dict[str, Any]

    search_queries: List[str]
    sources: List[Dict[str, Any]]

    verified_sources: List[Dict[str, Any]]
    verification_notes: List[str]

    analysis: Dict[str, Any]

    final_report: str

    errors: List[str]
    status: str