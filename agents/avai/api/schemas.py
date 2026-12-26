from typing import Any, Literal, Optional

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
    """Optional corpus filters forwarded to the agent as a hint, not enforced server-side."""

    tinai: str | None = Field(
        default=None, description="Optional tiṇai hint, e.g. 'kurinji'."
    )
    poem: str | None = Field(
        default=None, description="Optional poem hint, e.g. 'kurunthokai'."
    )
    limit: int = Field(default=10, ge=1, le=50)


class AskRequest(BaseModel):
    message: str = Field(
        ...,
        min_length=1,
        max_length=2000,
        description="User message in Tamil (colloquial pure Tamil recommended), Tanglish, or English.",
    )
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
        description=(
            "Optional explicit workflow: qa, search, reimagine, scenario, imagery, or general. "
            "Omit to let Nakkirar act as the entry point and decide how to respond or delegate."
        ),
    )
    pulavar: str | None = Field(
        default=None,
        description=(
            "Optional direct target pulavar: nakkirar, avvaiyar, kapilar, tholkappiyar, paranar, "
            "or swarm. Omit so Nakkirar receives the message first."
        ),
    )
    poet: str | None = Field(
        default=None,
        description="Alias for pulavar (backwards compatibility).",
    )
    session_id: str | None = Field(
        default=None,
        description="Reuse a prior response's session_id to continue that personal session.",
    )
    user_id: str | None = Field(
        default=None,
        description="Caller-supplied id used to scope sessions; defaults to anonymous.",
    )
    strict: bool | None = Field(
        default=None,
        description=(
            "Optional override for strict scholarly citation/scope/purity gating. "
            "Defaults to AVAI_STRICT_MODE, which is strict (True) unless the operator set "
            "AVAI_STRICT_MODE=0 (personal Agam/Puram mode). True can tighten a deployment. "
            "Literature questions are always strict; false never switches off a gate."
        ),
    )
    context: AskContext = Field(default_factory=AskContext)

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "message": "வணக்கம்! இன்னைக்கு வேலையில ரொம்ப அழுத்தமா இருக்கு, மனசு கொஞ்சம் அமைதியா இருக்கணும்.",
                    "session_focus": "agam",
                },
                {
                    "message": "வேலை மாறலாமா இல்ல இப்போ இருக்கிற இடத்திலேயே தொடரலாமா? கொஞ்சம் யோசிக்க உதவுங்க.",
                    "session_focus": "puram",
                    "session_id": "sess-puram-001",
                },
                {
                    "message": "குறுந்தொகை 100-ஆம் பாடலை எளிய பேச்சுத் தமிழில் சொல்லுங்க.",
                    "pulavar": "avvaiyar",
                    "strict": True,
                },
            ]
        }
    }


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
    evidence: dict[str, Any] = Field(default_factory=dict)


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
    claims: list[PulavarClaim] = Field(default_factory=list)
    is_abstained: bool = False
    abstention_reason: AbstentionReason = "none"
    evidence_status: EvidenceStatus = "verified"
    pulavar_answer: Optional[PulavarAnswer] = None
    # Advisory in personal mode; blocking when strict=true / AVAI_STRICT_MODE=1.
    muppal: Optional[MuppalVerdict] = None
    care_notice: bool = Field(
        default=False,
        description="True when the reply is the fixed helpline message; clients must not save or decorate it.",
    )


DiscussionPulavar = Literal["avvaiyar", "kapilar", "paranar", "tholkappiyar"]


class DiscussRequest(BaseModel):
    """Put a topic to the அவை: நக்கீரர் convenes, the pulavars share perspectives, he sums up."""

    topic: str = Field(
        ...,
        min_length=1,
        max_length=500,
        description="Any Agam, Puram, wellness, life, or Sangam literature topic to discuss in the council.",
    )
    rounds: int = Field(
        default=2,
        ge=1,
        le=3,
        description="1 = opening thoughts only; each extra round lets pulavars respond to each other.",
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
            "Defaults to AVAI_STRICT_MODE, which is strict (True) unless the operator set "
            "AVAI_STRICT_MODE=0 (lenient wellness/discussion mode). True can tighten a deployment. "
            "Literature questions are always strict; false never switches off a gate."
        ),
    )

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "topic": "மன அமைதிக்கும் அன்றாட வேலை அழுத்தத்துக்கும் இடையே சமநிலை",
                    "rounds": 2,
                },
                {
                    "topic": "மலை அருவி",
                    "rounds": 2,
                    "participants": ["avvaiyar", "kapilar", "paranar", "tholkappiyar"],
                    "strict": True,
                },
            ]
        }
    }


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
    care_notice: bool = Field(
        default=False,
        description="True when the summary is the fixed helpline message; clients must not save or decorate it.",
    )


class AnnotationRequest(BaseModel):
    """A personal or researcher note on a session record, one of its turns, or a cited verse."""

    note: str = Field(..., min_length=1, max_length=4000)
    author: str | None = Field(default=None, max_length=128)
    turn: int | None = Field(default=None, ge=1, description="1-based turn number.")
    verse_id: str | None = Field(
        default=None, max_length=64, description="Must be a verse cited in the record."
    )

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "note": "இந்தப் பேச்சு மனசுக்கு நல்ல தெளிவு தந்தது.",
                    "author": "user",
                    "turn": 1,
                },
                {
                    "note": "ஒப்பிடுக: நற்றிணை",
                    "author": "researcher",
                    "verse_id": "kurunthokai_100",
                },
            ]
        }
    }


class HealthStatusResponse(BaseModel):
    status: str = "ok"


class HealthLiveResponse(BaseModel):
    status: str
    service: str
    version: str
    uptime_seconds: int
    timestamp: str


class HealthCheckItem(BaseModel):
    name: str
    ok: bool
    critical: bool = True
    detail: Any = None


class HealthReadyResponse(BaseModel):
    status: str
    service: str
    version: str
    uptime_seconds: int
    timestamp: str
    strict: bool
    checks: list[HealthCheckItem]
    corpus: dict[str, int] | None = None
    knowledge_graph: dict[str, int] | None = None


class InteractionGraphStats(BaseModel):
    nodes: int
    edges: int


class DatasetStatsResponse(BaseModel):
    artifact_count: int
    interaction_graph: InteractionGraphStats


class AnnotationResponse(BaseModel):
    id: int | str | None = None
    note: str
    author: str
    turn: int | None = None
    verse_id: str | None = None
    created_at: str | None = None

    model_config = {"extra": "allow"}


class RecordSummaryResponse(BaseModel):
    record_id: str
    session_id: str
    user_id: str | None = None
    topic: str | None = None
    turns: list[dict[str, Any]] = Field(default_factory=list)
    cited_verses: list[dict[str, Any]] = Field(default_factory=list)
    annotations: list[dict[str, Any]] = Field(default_factory=list)

    model_config = {"extra": "allow"}


class RecordListResponse(BaseModel):
    records: list[RecordSummaryResponse]


class ErrorResponse(BaseModel):
    message: str


__all__ = [
    "AnnotationRequest",
    "AnnotationResponse",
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
    "DatasetStatsResponse",
    "HealthCheckItem",
    "HealthLiveResponse",
    "HealthReadyResponse",
    "HealthStatusResponse",
    "RecordListResponse",
    "RecordSummaryResponse",
    "ErrorResponse",
    "EvidenceStatus",
    "AbstentionReason",
    "PulavarSourceMetadata",
    "PulavarCitation",
    "PulavarClaim",
    "PulavarAnswer",
]
