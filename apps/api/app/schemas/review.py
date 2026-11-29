from datetime import UTC, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.domain.rules import Direction

ElementType = Literal[
    "research_question",
    "objective",
    "variable",
    "population",
    "method",
    "instrument",
    "analysis",
    "claim",
    "limitation",
]


class ElementIn(BaseModel):
    type: ElementType
    content: str = Field(min_length=1, max_length=2000)
    quote: str = Field(min_length=1, max_length=2000)
    page: int = Field(ge=1)


class ElementOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    type: str
    content: str
    quote: str
    page: int
    verified: bool
    source: str
    status: str


class EvidenceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    element: str
    document: str
    page: int


class GuidelineRefOut(BaseModel):
    page: int
    snippet: str


class FindingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    rule_id: str
    priority: str
    title: str
    why_flagged: str
    suggested_clarification: str
    confidence: float
    status: str
    ai_generated: bool
    evidence: list[EvidenceOut]
    topic_id: str | None = None  # utas memori lintas versi
    guideline_refs: list[GuidelineRefOut] = []  # halaman panduan prodi yang relevan
    basis: str | None = None  # dasar aturan (dari rules/*.yaml)
    references: list[str] = []
    source_types: list[str] = []
    directions: list[Direction] = []


class StatusIn(BaseModel):
    target: Literal["student_confirmed", "rejected", "resolved"]
    note: str | None = Field(default=None, max_length=2000)  # alasan, masuk utas topik


class FeedbackIn(BaseModel):
    text: str = Field(min_length=1, max_length=20000)


class FeedbackOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    text: str
    anchor_element_id: str | None
    anchor_type: str | None
    anchor_text: str | None


class NoteIn(BaseModel):
    text: str = Field(min_length=1, max_length=2000)

    @field_validator("text")
    @classmethod
    def _not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Catatan tidak boleh kosong.")
        return v.strip()


class NoteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    author: Literal["student", "supervisor", "system", "ai"]
    kind: Literal["note", "event", "explanation"]
    text: str
    version_no: int | None
    ai_generated: bool
    at: datetime

    @field_validator("at")
    @classmethod
    def _utc(cls, v: datetime) -> datetime:
        return v if v.tzinfo else v.replace(tzinfo=UTC)


class TopicOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    rule_id: str
    title: str


class TopicThreadOut(BaseModel):
    topic: TopicOut
    notes: list[NoteOut]


class CommentReviewIn(BaseModel):
    addressed: bool


class DecisionIn(BaseModel):
    confirm: bool
    note: str | None = Field(default=None, max_length=2000)


class ShareOut(BaseModel):
    token: str
    path: str
    expires_at: datetime

    @field_validator("expires_at")
    @classmethod
    def _utc(cls, v: datetime) -> datetime:
        return v if v.tzinfo else v.replace(tzinfo=UTC)


class GraphEdge(BaseModel):
    src: str
    dst: str
    type: str


class GraphGap(BaseModel):
    from_type: str
    to_type: str
    relation: str


class GraphOut(BaseModel):
    nodes: list[ElementOut]
    edges: list[GraphEdge]
    gaps: list[GraphGap]


class StressQuestionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    position: int
    kind: str
    text: str
    reason: str
    answer: str | None
    rating: int | None


class AnswerIn(BaseModel):
    answer: str = Field(min_length=1, max_length=4000)


class RatingIn(BaseModel):
    score: int = Field(ge=1, le=5)
