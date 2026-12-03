from datetime import datetime, timezone
import logging
import time
from typing import Any

from tavily import TavilyClient

from app.config import settings


logger = logging.getLogger(__name__)

_TRANSIENT_KEYWORDS = (
    "429",
    "rate limit",
    "timeout",
    "timed out",
    "temporarily unavailable",
    "service unavailable",
    "503",
    "connection",
)
_NON_RETRYABLE_KEYWORDS = (
    "api key",
    "unauthorized",
    "401",
    "403",
)


def _is_retryable_search_error(error: Exception) -> bool:
    if isinstance(error, (TimeoutError, ConnectionError, OSError)):
        return True
    message = str(error).lower()
    if any(token in message for token in _NON_RETRYABLE_KEYWORDS):
        return False
    return any(token in message for token in _TRANSIENT_KEYWORDS)


def _normalize_result(item: dict[str, Any], query: str, retrieved_at: str) -> dict[str, Any]:
    return {
        "title": str(item.get("title") or "").strip(),
        "url": str(item.get("url") or "").strip(),
        "content": str(item.get("content") or "").strip(),
        "score": item.get("score"),
        "query": query,
        "retrieved_at": retrieved_at,
    }


def search_web(
    query: str,
    max_results: int | None = None,
    max_retries: int | None = None,
    backoff_seconds: float = 0.5,
) -> list[dict[str, Any]]:
    if not settings.TAVILY_API_KEY:
        raise RuntimeError("TAVILY_API_KEY is missing in backend/.env")

    cleaned_query = query.strip()
    if not cleaned_query:
        raise ValueError("Search query cannot be empty.")

    limit = settings.TAVILY_MAX_RESULTS if max_results is None else max_results
    retries = settings.TAVILY_MAX_RETRIES if max_retries is None else max_retries

    client = TavilyClient(api_key=settings.TAVILY_API_KEY)

    last_error: Exception | None = None
    for attempt in range(retries + 1):
        try:
            response = client.search(
                query=cleaned_query,
                search_depth="basic",
                max_results=limit,
                include_answer=False,
                timeout=settings.TAVILY_TIMEOUT_SECONDS,
            )
            retrieved_at = datetime.now(timezone.utc).isoformat()
            raw_results = response.get("results", []) if isinstance(response, dict) else []
            return [
                _normalize_result(item, cleaned_query, retrieved_at)
                for item in raw_results
                if isinstance(item, dict)
            ]
        except Exception as error:
            last_error = error
            if attempt < retries and _is_retryable_search_error(error):
                logger.warning(
                    "Transient Tavily search error (%s); retrying attempt %d/%d.",
                    type(error).__name__,
                    attempt + 1,
                    retries,
                )
                if backoff_seconds > 0:
                    time.sleep(backoff_seconds * (2 ** attempt))
                continue
            logger.error("Tavily search failed (%s).", type(error).__name__)
            raise RuntimeError(f"Search service unavailable ({type(error).__name__}).") from error

    raise RuntimeError("Search service unavailable.") from last_error
