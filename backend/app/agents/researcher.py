from app.services.search_service import search_web


def researcher_agent(state: dict):
    queries = state.get("search_queries", [])

    if not queries:
        raise ValueError("No research queries available.")

    all_sources = []
    seen_urls = set()

    for query in queries[:5]:
        results = search_web(query)

        for result in results:
            url = result.get("url")

            if not url or url in seen_urls:
                continue

            seen_urls.add(url)

            all_sources.append({
                "title": result.get("title", ""),
                "url": url,
                "content": result.get("content", ""),
                "score": result.get("score"),
            })

    return {
        "sources": all_sources,
        "status": "researched",
    }