from datetime import datetime
from typing import Any, TypedDict

from pydantic import BaseModel, Field


class ResearchRun(TypedDict):
    research_id: str
    user_email: str
    user_role: str
    question: str
    status: str
    research_plan: dict[str, Any]
    sources: list[dict[str, Any]]
    verified_sources: list[dict[str, Any]]
    verification_notes: list[str]
    analysis: dict[str, Any]
    final_report: str
    errors: list[str]
    created_at: datetime


class ResearchRunResponse(BaseModel):
    research_id: str
    user_email: str
    user_role: str
    question: str
    status: str
    research_plan: dict[str, Any] = Field(default_factory=dict)
    sources: list[dict[str, Any]] = Field(default_factory=list)
    verified_sources: list[dict[str, Any]] = Field(default_factory=list)
    verification_notes: list[str] = Field(default_factory=list)
    analysis: dict[str, Any] = Field(default_factory=dict)
    final_report: str = ""
    errors: list[str] = Field(default_factory=list)
    created_at: datetime
