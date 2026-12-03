import json
import logging
import re
import time
from typing import Any

from langchain_google_genai import ChatGoogleGenerativeAI

from app.config import settings


logger = logging.getLogger(__name__)

_TRANSIENT_KEYWORDS = (
    "429",
    "rate limit",
    "resource exhausted",
    "timeout",
    "timed out",
    "temporarily unavailable",
    "service unavailable",
    "503",
    "connection",
)
_NON_RETRYABLE_KEYWORDS = (
    "api key",
    "api_key",
    "unauthorized",
    "401",
    "403",
    "permission denied",
    "invalid argument",
)


def get_llm():
    api_key = settings.GOOGLE_API_KEY

    if not api_key:
        raise RuntimeError("GOOGLE_API_KEY is missing in backend/.env")

    return ChatGoogleGenerativeAI(
        model=settings.GEMINI_MODEL,
        google_api_key=api_key,
        temperature=0.2,
        timeout=settings.LLM_TIMEOUT_SECONDS,
        max_retries=0,
    )


def extract_text_content(response: Any) -> str:
    content = getattr(response, "content", response)
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict) and "text" in item:
                parts.append(str(item["text"]))
        return "\n".join(parts).strip()
    return str(content).strip() if content is not None else ""


def parse_json_from_response(raw_text: str) -> dict[str, Any]:
    if not isinstance(raw_text, str) or not raw_text.strip():
        raise ValueError("LLM returned an empty response.")

    cleaned = raw_text.strip()
    fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)```", cleaned, re.IGNORECASE)
    if fence_match:
        cleaned = fence_match.group(1).strip()

    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError:
        brace_match = re.search(r"\{[\s\S]*\}", cleaned)
        if not brace_match:
            raise ValueError("LLM response did not contain valid JSON.")
        try:
            parsed = json.loads(brace_match.group(0))
        except json.JSONDecodeError as error:
            raise ValueError("LLM response contained malformed JSON.") from error

    if not isinstance(parsed, dict):
        raise ValueError("Expected a JSON object from LLM response.")

    return parsed


def _is_retryable_error(error: Exception) -> bool:
    if isinstance(error, (TimeoutError, ConnectionError, OSError)):
        return True
    message = str(error).lower()
    if any(token in message for token in _NON_RETRYABLE_KEYWORDS):
        return False
    return any(token in message for token in _TRANSIENT_KEYWORDS)


def invoke_llm(
    prompt: str,
    llm: Any = None,
    max_retries: int | None = None,
    backoff_seconds: float = 0.5,
) -> str:
    model = llm if llm is not None else get_llm()
    retries = settings.LLM_MAX_RETRIES if max_retries is None else max_retries

    last_error: Exception | None = None
    for attempt in range(retries + 1):
        try:
            response = model.invoke(prompt)
            return extract_text_content(response)
        except Exception as error:
            last_error = error
            if attempt < retries and _is_retryable_error(error):
                logger.warning(
                    "Transient LLM call error (%s); retrying attempt %d/%d.",
                    type(error).__name__,
                    attempt + 1,
                    retries,
                )
                if backoff_seconds > 0:
                    time.sleep(backoff_seconds * (2 ** attempt))
                continue
            logger.error("LLM invocation failed (%s).", type(error).__name__)
            raise RuntimeError(f"LLM service unavailable ({type(error).__name__}).") from error

    raise RuntimeError("LLM service unavailable.") from last_error
