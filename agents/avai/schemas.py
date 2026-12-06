from typing import List, Literal, Optional
from pydantic import BaseModel, Field

class KaruElements(BaseModel):
    flora: List[str] = Field(description="Plants, trees, or flowers mentioned in the verse")
    fauna: List[str] = Field(description="Animals, birds, or insects mentioned in the verse")
    landscape: List[str] = Field(description="Geographical features like mountains, rivers, or fields")

class MupporulSource(BaseModel):
    source_id: str = Field(description="Stable source id, e.g. a Tolkappiyam sutra or a named edition")
    title: Optional[str] = Field(default=None, description="Source title")
    url: Optional[str] = Field(default=None, description="Source URL when available")
    quote: Optional[str] = Field(default=None, description="Exact line or table entry used for this value")
    retrieved: Optional[str] = Field(default=None, description="Date the source was read, ISO-8601")
    source_type: str = Field(default="secondary", description="primary, secondary, corpus_verse, or secondary_blog")
    transcription_checked: bool = Field(
        default=False, description="True when the value was transcribed from the named source"
    )
    source_reviewed: bool = Field(
        default=False,
        description="True only after a scholar has checked the value against a primary edition (Tolkappiyam)",
    )
    verification_note: Optional[str] = Field(default=None, description="What has and has not been checked")

class MudhalPorul(BaseModel):
    nilam: str = Field(description="Landscape of the tiṇai")
    perumpozhudhu: List[str] = Field(default_factory=list, description="Season(s) belonging to the tiṇai")
    sirupozhudhu: List[str] = Field(default_factory=list, description="Time(s) of day belonging to the tiṇai")
    sources: List[MupporulSource] = Field(default_factory=list)

class MupporulKaru(BaseModel):
    deity: List[str] = Field(default_factory=list)
    people: List[str] = Field(default_factory=list)
    food: List[str] = Field(default_factory=list)
    village: List[str] = Field(default_factory=list)
    water: List[str] = Field(default_factory=list)
    tree: List[str] = Field(default_factory=list)
    flower: List[str] = Field(default_factory=list)
    bird: List[str] = Field(default_factory=list)
    animal: List[str] = Field(default_factory=list)
    drum: List[str] = Field(default_factory=list)
    yazh: List[str] = Field(default_factory=list)
    pan: List[str] = Field(default_factory=list)
    work: List[str] = Field(default_factory=list)
    sources: List[MupporulSource] = Field(default_factory=list)

class Urpporul(BaseModel):
    ta: str = Field(description="The emotional situation / uripporul in Tamil")
    sources: List[MupporulSource] = Field(default_factory=list)

class Mupporul(BaseModel):
    mudhalporul: MudhalPorul
    karupporul: MupporulKaru
    uripporul: Urpporul

class Scenario(BaseModel):
    speaker: str = Field(description="The persona speaking the verse (e.g., Thalaivi, Thozhi, Thalaivan)")
    addressee: str = Field(description="The person being spoken to")
    tinai: str = Field(description="The classical landscape or situation (Kurinji, Mullai, Marutam, Neytal, Palai, or Puram tinais)")
    uripporul: str = Field(description="The core emotional theme (e.g., union, separation, waiting)")
    karu: KaruElements = Field(description="The regional elements that form the backdrop of the poem")
    mudhalporul: Optional[MudhalPorul] = Field(
        default=None,
        description="Tolkappiyam முதற்பொருள்: நிலம் and பொழுது for this verse's tiṇai",
    )
    dramaticSituation: str = Field(description="A concise summary of the dramatic context")
    evidenceLines: List[int] = Field(description="The specific line numbers that provide the strongest evidence for this extraction")

class ImageResult(BaseModel):
    prompt: str = Field(description="The prompt used to generate the image")
    aspect_ratio: str = Field(description="The aspect ratio used")
    image_data_uri: Optional[str] = Field(default=None, description="The generated image as a data URI")
    disclaimer: str = Field(
        default="AI-recreated imagery — not a historical depiction.",
        description="Mandatory disclaimer for all generated images."
    )

EvidenceStatus = Literal["verified", "partially_verified", "unsupported", "conflicting", "abstained"]

AbstentionReason = Literal[
    "insufficient_evidence",
    "fabricated_reference",
    "incorrect_attribution",
    "conflicting_evidence",
    "out_of_scope",
    "unicode_corruption",
    "prompt_injection",
    "harness_rejected",
    "none"
]

class PulavarSourceMetadata(BaseModel):
    source_id: str = Field(description="Normalized verse or source identifier, e.g. 'kurunthokai_100'")
    poem: Optional[str] = Field(default=None, description="Poem or anthology name, e.g. 'kurunthokai'")
    verse_number: Optional[int] = Field(default=None, description="Verse number if applicable")
    poet: Optional[str] = Field(default=None, description="Attributed poet / author")
    tinai: Optional[str] = Field(default=None, description="Classical tiṇai")
    matched_quote: Optional[str] = Field(default=None, description="Quoted original Tamil line or phrase verified in source")
    line_numbers: List[int] = Field(default_factory=list, description="Verified line numbers in source")
    source_type: str = Field(default="corpus_verse", description="Type of source: corpus_verse, grammar_rule, colophon")
    verified: bool = Field(default=False, description="True if verified against primary corpus data")

class PulavarCitation(BaseModel):
    citation_id: str = Field(description="Unique reference marker, e.g. '[^1]' or 'c1'")
    source_id: str = Field(description="Target source identifier, e.g. 'kurunthokai_100'")
    source: Optional[PulavarSourceMetadata] = Field(default=None, description="Resolved source metadata")
    quote: Optional[str] = Field(default=None, description="Exact or normalized quote from source supporting claim")
    is_valid: bool = Field(default=False, description="Whether Python validator confirmed this citation")
    validation_notes: Optional[str] = Field(default=None, description="Validator check details or mismatch notes")

class PulavarClaim(BaseModel):
    claim_id: str = Field(description="Claim index or id, e.g. 'claim_1'")
    claim_text: str = Field(description="Individual factual assertion made in the response")
    claim_text_ta: Optional[str] = Field(default=None, description="Tamil rendition of the factual claim")
    citation_ids: List[str] = Field(default_factory=list, description="Associated citation IDs supporting this claim")
    citations: List[PulavarCitation] = Field(default_factory=list, description="Full verified citation objects")
    evidence_status: EvidenceStatus = Field(default="unsupported", description="Verification status of this specific claim")
    is_supported: bool = Field(default=False, description="True only if supported by verified citations")

class PulavarAnswer(BaseModel):
    answer_text: str = Field(description="Final answer text in Tamil / English")
    answer_text_ta: Optional[str] = Field(default=None, description="Tamil-first response text")
    claims: List[PulavarClaim] = Field(default_factory=list, description="Decomposed factual claims")
    citations: List[PulavarCitation] = Field(default_factory=list, description="All verified source citations")
    mupporul: Optional[Mupporul] = Field(
        default=None,
        description="Tolkappiyam முப்பொருள்: முதல், கரு, உரி — each with a source",
    )
    evidence_status: EvidenceStatus = Field(default="verified", description="Overall evidence status")
    is_abstained: bool = Field(default=False, description="True if Pulavar abstains from answering")
    abstention_reason: AbstentionReason = Field(default="none", description="Reason for abstention")
    abstention_message_ta: Optional[str] = Field(default=None, description="Tamil explanation for abstention")
    confidence_score: float = Field(default=1.0, description="Deterministic confidence score between 0.0 and 1.0")



# --------------------------------------------------------------------------- #
# அவை discussion mode (discussion.py). The convener நக்கீரர் puts a topic to
# the council; each pulavar answers from their own poems, they challenge each
# other over rounds, and நக்கீரர் closes with a summary. Every turn is a
# PulavarAnswer that went through the same validator and முப்பால் harness as
# POST /avai/ask.
# --------------------------------------------------------------------------- #

DiscussionStage = Literal["opening", "challenge", "summary"]

# Why a turn was not accepted. "none" means the turn stands.
TurnRejection = Literal[
    "none",
    "no_own_evidence",  # retrieval found nothing in this pulavar's own poems
    "abstained",  # the validator abstained (fabricated source, injection, ...)
    "harness_rejected",  # the முப்பால் harness failed a non-abstained answer
    "not_own_poems",  # cited no verse of their own, or a verse not yet in the avai
    "speaker_error",  # the model call failed
]


class DiscussionEvidence(BaseModel):
    """One retrieved corpus line put in front of a pulavar for this turn."""

    source_id: str = Field(description="'<verse_id>:<line>' or '<verse_id>:urai'")
    verse_id: str
    poem: Optional[str] = None
    poet: Optional[str] = None
    tinai: Optional[str] = None
    text: str


class DiscussionTurn(BaseModel):
    round: int = Field(description="1 for the opening round; the summary is rounds + 1")
    stage: DiscussionStage
    pulavar: str
    responds_to: Optional[str] = Field(
        default=None, description="The pulavar whose earlier turn this one challenges"
    )
    answer: PulavarAnswer = Field(
        description="The public answer: the validated text, or a safe abstention when rejected"
    )
    accepted: bool
    rejection: TurnRejection = "none"
    cited_verse_ids: List[str] = Field(
        default_factory=list, description="Valid verse ids this turn cites (empty when rejected)"
    )
    evidence: List[DiscussionEvidence] = Field(default_factory=list)
    muppal: Optional[dict] = Field(
        default=None, description="HarnessResult.to_dict() for the turn, when it reached the harness"
    )


class AvaiDiscussion(BaseModel):
    topic: str
    convener: str = "nakkirar"
    participants: List[str]
    rounds: int
    turns: List[DiscussionTurn] = Field(default_factory=list)
    summary: DiscussionTurn
    cited_verse_ids: List[str] = Field(
        default_factory=list, description="Every verse cited by an accepted turn, in first-cited order"
    )
    is_abstained: bool = Field(
        default=False, description="True when no turn and no summary could be accepted"
    )
