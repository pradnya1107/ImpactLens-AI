from typing import Any, Optional

from pydantic import BaseModel, Field, field_validator


class ResearchPlan(BaseModel):
    objective: str = Field(min_length=3)
    subtopics: list[str] = Field(default_factory=list)
    search_queries: list[str] = Field(min_length=1)

    @field_validator("objective")
    @classmethod
    def clean_objective(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Research objective cannot be empty.")
        return cleaned

    @field_validator("subtopics", "search_queries", mode="before")
    @classmethod
    def clean_string_list(cls, value: Any) -> list[str]:
        if not isinstance(value, list):
            raise ValueError("Expected a list of strings.")
        cleaned = []
        seen = set()
        for item in value:
            if isinstance(item, str):
                text = item.strip()
                if text and text.lower() not in seen:
                    seen.add(text.lower())
                    cleaned.append(text)
        return cleaned

    @field_validator("search_queries")
    @classmethod
    def require_non_empty_queries(cls, value: list[str]) -> list[str]:
        if not value:
            raise ValueError("Planner did not generate valid search queries.")
        return value[:5]


class SourceRecord(BaseModel):
    title: str = ""
    url: str
    content: str = ""
    score: Optional[float] = None
    query: str = ""
    retrieved_at: str = ""


class VerificationResult(BaseModel):
    verified_sources: list[dict[str, Any]] = Field(default_factory=list)
    verification_notes: list[str] = Field(default_factory=list)
    evidence_sufficient: bool = False
    coverage_score: float = Field(default=0.0, ge=0.0, le=1.0)
    missing_topics: list[str] = Field(default_factory=list)
    conflicting_claims: list[str] = Field(default_factory=list)
    unsupported_claims: list[str] = Field(default_factory=list)
    retry_reason: Optional[str] = None


class AnalysisOutput(BaseModel):
    summary: str = ""
    main_findings: list[str] = Field(default_factory=list)
    facts: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    interpretations: list[str] = Field(default_factory=list)
    trends: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)
    opportunities: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
