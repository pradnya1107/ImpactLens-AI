from app.services.search_service import search_web


def researcher_agent(state: dict):
    queries = state.get("search_queries", [])

    if not queries:
        raise ValueError("No research queries available.")

    existing_sources = list(state.get("sources", []))
    all_sources = list(existing_sources)
    seen_urls = {
        str(src.get("url")).strip()
        for src in existing_sources
        if src.get("url")
    }
    errors = list(state.get("errors", []))
    failed_queries = 0
    executed_queries = queries[:5]

    for query in executed_queries:
        try:
            results = search_web(query)
        except Exception as error:
            failed_queries += 1
            errors.append(f"Search failed for query '{query}': {error}")
            continue

        for result in results:
            url = str(result.get("url") or "").strip()
            if not url or url in seen_urls:
                continue

            seen_urls.add(url)
            all_sources.append({
                "title": result.get("title", ""),
                "url": url,
                "content": result.get("content", ""),
                "score": result.get("score"),
                "query": result.get("query", query),
                "retrieved_at": result.get("retrieved_at", ""),
            })

    status = "research_failed" if failed_queries == len(executed_queries) and not all_sources else "researched"

    return {
        "sources": all_sources,
        "errors": errors,
        "status": status,
    }
