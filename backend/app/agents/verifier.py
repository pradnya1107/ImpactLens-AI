import re
from urllib.parse import urlparse

from app.agents.models import VerificationResult


_STOPWORDS = {
    "about", "after", "against", "among", "and", "are", "between", "from",
    "have", "impact", "into", "more", "most", "over", "some", "such", "than",
    "that", "their", "them", "these", "this", "through", "what", "when",
    "where", "which", "while", "with", "within",
}
_CONTRADICTION_MARKERS = ("however", "contradict", "dispute", "mixed results", "inconclusive")


def _is_valid_http_url(url: str) -> bool:
    parsed = urlparse(url)
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def _extract_keywords(text: str) -> set[str]:
    tokens = re.findall(r"[a-z0-9]{4,}", text.lower())
    return {token for token in tokens if token not in _STOPWORDS}


def verifier_agent(state: dict):
    sources = state.get("sources", [])
    research_plan = state.get("research_plan") or {}
    subtopics = research_plan.get("subtopics", []) if isinstance(research_plan, dict) else []

    verified_sources = []
    notes = [
        "Verification checks source URL format, non-empty snippet content, and topic coverage; it does not independently establish factual truth."
    ]
    conflicting_claims: list[str] = []
    unsupported_claims: list[str] = []

    for source in sources:
        url = str(source.get("url") or "").strip()
        content = str(source.get("content") or "").strip()

        if not _is_valid_http_url(url) or not content:
            notes.append(
                f"Insufficient source information: {url or 'Missing URL'}"
            )
            continue

        if len(content) < 20:
            unsupported_claims.append(f"Very brief snippet from {url}; full claim context unavailable.")

        lower_content = content.lower()
        if any(marker in lower_content for marker in _CONTRADICTION_MARKERS):
            conflicting_claims.append(f"Potential conflicting or mixed evidence noted in {url}.")

        verified_sources.append({**source, "url": url, "content": content})

    missing_topics: list[str] = []
    if subtopics and verified_sources:
        combined_text = " ".join(
            f"{src.get('title', '')} {src.get('content', '')}"
            for src in verified_sources
        )
        source_keywords = _extract_keywords(combined_text)
        for topic in subtopics:
            topic_keywords = _extract_keywords(str(topic))
            if topic_keywords and not (topic_keywords & source_keywords):
                missing_topics.append(str(topic))
    elif subtopics and not verified_sources:
        missing_topics = [str(topic) for topic in subtopics]

    if not verified_sources:
        notes.append(
            "No usable evidence was collected. The report must identify this limitation."
        )
    elif len(verified_sources) < 2 and subtopics:
        notes.append("Limited source count collected relative to research subtopics.")

    if missing_topics:
        notes.append(f"Uncovered research subtopics: {', '.join(missing_topics)}.")

    if subtopics:
        coverage_score = round((len(subtopics) - len(missing_topics)) / len(subtopics), 2)
    else:
        coverage_score = 1.0 if verified_sources else 0.0

    min_required = 2 if subtopics else 1
    evidence_sufficient = bool(verified_sources) and len(verified_sources) >= min_required and not missing_topics

    retry_reason = None
    if not evidence_sufficient:
        if not verified_sources:
            retry_reason = "No valid verified sources collected."
        elif missing_topics:
            retry_reason = f"Missing coverage for subtopics: {', '.join(missing_topics)}"
        else:
            retry_reason = "Fewer verified sources collected than required."

    result = VerificationResult(
        verified_sources=verified_sources,
        verification_notes=notes,
        evidence_sufficient=evidence_sufficient,
        coverage_score=coverage_score,
        missing_topics=missing_topics,
        conflicting_claims=conflicting_claims,
        unsupported_claims=unsupported_claims,
        retry_reason=retry_reason,
    )

    return {
        **result.model_dump(),
        "status": "verified",
    }
