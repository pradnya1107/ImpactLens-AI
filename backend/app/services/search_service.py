from tavily import TavilyClient

from app.config import settings


def search_web(query: str):
    if not settings.TAVILY_API_KEY:
        raise RuntimeError(
            "TAVILY_API_KEY is missing in backend/.env"
        )

    client = TavilyClient(
        api_key=settings.TAVILY_API_KEY
    )

    response = client.search(
        query=query,
        search_depth="basic",
        max_results=5,
        include_answer=False,
    )

    return response.get("results", [])