"""Pydantic request and response schemas for PlaceMate AI API."""

from __future__ import annotations

from typing import Any
from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    query: str = Field(..., min_length=1, description="Natural-language student or placement query.")


class ChatResponse(BaseModel):
    query: str
    answer: str
    route: str
    sub_intent: str
    confidence: float
    is_fallback: bool
    citations: list[str]
    conflicts: list[dict[str, Any]]
    reasoning_steps: list[str]
    sql_rows: list[dict[str, Any]]
    retrieved_chunks: list[dict[str, Any]]


class EligibilityRequest(BaseModel):
    cgpa: float = Field(..., ge=0.0, le=10.0)
    backlogs: int = Field(0, ge=0, le=20)
    bond_free_only: bool = False
    tech_focus: str | None = None


class CompareRequest(BaseModel):
    companies: list[str] = Field(..., min_length=1, max_length=6)
