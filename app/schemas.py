from typing import Any, Literal

from pydantic import BaseModel, Field


class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=2000)
    device_id: str | None = Field(default=None, max_length=100)


class RetrievedChunk(BaseModel):
    id: str | None = None
    score: float = 0.0
    text: str = ""
    source: str | None = None
    title: str | None = None
    doc_type: str | None = None
    date: str | None = None
    page: int | None = None
    chunk_index: int | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class AskResponse(BaseModel):
    run_id: str
    answer: str
    latency_ms: int
    confidence: Literal["none", "low", "medium", "high"]
    abstained: bool
    rewritten_query: str
    sources: list[RetrievedChunk] = Field(default_factory=list)

