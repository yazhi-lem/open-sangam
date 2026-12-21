from typing import Literal, Optional

from pydantic import BaseModel, Field

from ..schemas import (
    AbstentionReason,
    AvaiDiscussion,
    EvidenceStatus,
    PulavarAnswer,
    PulavarCitation,
    PulavarClaim,
    PulavarSourceMetadata,
)

Workflow = Literal["qa", "search", "reimagine", "scenario", "imagery", "general"]
SessionFocus = Literal["auto", "agam", "puram"]


class AskContext(BaseModel):
    """Optional filters forwarded to the agent as a hint, not enforced server-side."""

    tinai: str | None = Field(
        default=None, description="Filter by tiṇai, e.g. 'kurinji'."
    )
    poem: str | None = Field(
        default=None, description="Scope the query to one poem, e.g. 'kurunthokai'."
    )
    limit: int = Field(default=10, ge=1, le=50)


class AskRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    session_focus: SessionFocus = Field(
        default="auto",
        description=(
            "Conversation space focus: 'auto' (default), 'agam' (inner life: feelings, "
            "love, family, stress, mental wellness), or 'puram' (outer life: work, goals, "
            "friendship, society, daily decisions)."
        ),
    )
    workflow: Workflow | None = Field(
        default=None,
        description="Explicit workflow: qa, search, reimagine, scenario, imagery, or general. Omit so Nakkirar receives the message first.",
    )
    pulavar: str | None = Field(
        default=None,
        description="Direct target pulavar: nakkirar, avvaiyar, kapilar, tholkappiyar, paranar, or swarm",
    )
    poet: str | None = Field(
        default=None,
        description="Alias for pulavar (backwards compatibility).",
    )
    session_id: str | None = Field(
        default=None,
        description="Reuse a prior response's session_id to continue that conversation.",
    )
    user_id: str | None = Field(
        default=None, description="Caller-supplied id used to scope sessions; defaults to anonymous."
    )
    strict: bool | None = Field(
        default=None,
        description=(
            "Optional override for strict scholarly citation/scope/purity gating. "
            "Defaults to AVAI_STRICT_MODE (false = lenient personal Agam/Puram mode)."
        ),
    )
    context: AskContext = Field(default_factory=AskContext)


class Citation(BaseModel):
    verse_id: str
    poem: str | None = None
    tinai: str | None = None
    poet: str | None = None
    pulavar: str | None = None
    citation_id: str | None = None
    quote: str | None = None
    verified: bool = True
    is_valid: bool = True


class AskMetadata(BaseModel):
    model: str
    elapsed_ms: int
    timestamp: str
    workflow: str | None = None
    routed_pulavar: str | None = None
    routing_reason: str | None = None
    mode: Literal["personal", "scholar"] = "personal"
    session_focus: SessionFocus = "auto"
    token_in: int = 0
    token_out: int = 0
    cost_usd: float = 0.0
    cost_inr: float = 0.0


class MuppalGateVerdict(BaseModel):
    gate: str
    passed: bool
    score: float = 0.0
    reasons: list[str] = Field(default_factory=list)
    evidence: dict = Field(default_factory=dict)


class MuppalVerdict(BaseModel):
    overall: bool
    failed_gates: list[str] = Field(default_factory=list)
    gates: dict[str, MuppalGateVerdict] = Field(default_factory=dict)


class AskResponse(BaseModel):
    session_id: str
    workflow: Workflow
    pulavar: str
    poet: str | None = None
    routing_reason: str | None = None
    response_text: str
    citations: list[Citation]
    metadata: AskMetadata
    # Extended Pulavar Answer Contract (Source-grounded & verifiable)
    claims: list[PulavarClaim] = Field(default_factory=list)
    is_abstained: bool = False
    abstention_reason: AbstentionReason = "none"
    evidence_status: EvidenceStatus = "verified"
    pulavar_answer: Optional[PulavarAnswer] = None
    # Track D முப்பால் verdict. Present on every answer so a caller can see
    # whether the same harness the ADK door enforces accepted the output.
    muppal: Optional[MuppalVerdict] = None


DiscussionPulavar = Literal["avvaiyar", "kapilar", "paranar", "tholkappiyar"]


class DiscussRequest(BaseModel):
    """Put a topic to the அவை: நக்கீரர் convenes, the pulavars argue, he sums up."""

    topic: str = Field(..., min_length=1, max_length=500)
    rounds: int = Field(
        default=2,
        ge=1,
        le=3,
        description="1 = opening statements only; each extra round is one challenge round.",
    )
    participants: list[DiscussionPulavar] | None = Field(
        default=None,
        min_length=2,
        description="Defaults to avvaiyar, kapilar, paranar, tholkappiyar.",
    )
    strict: bool | None = Field(
        default=None,
        description=(
            "Optional override for strict own-poem citation enforcement. "
            "Defaults to AVAI_STRICT_MODE (false = lenient wellness/discussion mode)."
        ),
    )


class DiscussMetadata(BaseModel):
    model: str
    elapsed_ms: int
    timestamp: str
    mode: Literal["personal", "scholar"] = "personal"
    model_calls: int = 0
    token_in: int = 0
    token_out: int = 0
    cost_usd: float = 0.0
    cost_inr: float = 0.0


class DiscussResponse(BaseModel):
    discussion: AvaiDiscussion
    metadata: DiscussMetadata


class AnnotationRequest(BaseModel):
    """A researcher note on a research record, one of its turns, or a cited verse."""

    note: str = Field(..., min_length=1, max_length=4000)
    author: str | None = Field(default=None, max_length=128)
    turn: int | None = Field(default=None, ge=1, description="1-based turn number.")
    verse_id: str | None = Field(
        default=None, max_length=64, description="Must be a verse cited in the record."
    )


class ErrorResponse(BaseModel):
    message: str


__all__ = [
    "AnnotationRequest",
    "Workflow",
    "SessionFocus",
    "AskContext",
    "AskRequest",
    "Citation",
    "AskMetadata",
    "AskResponse",
    "MuppalGateVerdict",
    "MuppalVerdict",
    "DiscussRequest",
    "DiscussMetadata",
    "DiscussResponse",
    "ErrorResponse",
    "EvidenceStatus",
    "AbstentionReason",
    "PulavarSourceMetadata",
    "PulavarCitation",
    "PulavarClaim",
    "PulavarAnswer",
]

