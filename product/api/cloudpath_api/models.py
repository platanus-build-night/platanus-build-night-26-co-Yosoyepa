"""Contract models for CloudPath.

These pydantic models are the single source of truth for the integration
boundary. `cloudpath_api.contracts` exports them as JSON Schema into
`product/contracts/schemas/`, which the frontend repository consumes. A test
fails if the checked-in schemas drift from these definitions.

Field names are snake_case in Python and camelCase on the wire, matching the
data model in `docs/superpowers/specs/2026-07-24-cloudpath-design.md`.
"""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl
from pydantic.alias_generators import to_camel

# The MVP covers exactly one certification. Domains follow the AWS Certified
# Cloud Practitioner (CLF-C02) exam guide.
CERTIFICATION = "aws-certified-cloud-practitioner"

MIN_ROUTE_NODES = 6
MAX_ROUTE_NODES = 10


class Contract(BaseModel):
    """Base class fixing the wire shape for every contract model."""

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        extra="forbid",
        use_enum_values=False,
    )


class Domain(StrEnum):
    CLOUD_CONCEPTS = "cloud_concepts"
    SECURITY_AND_COMPLIANCE = "security_and_compliance"
    CLOUD_TECHNOLOGY_AND_SERVICES = "cloud_technology_and_services"
    BILLING_PRICING_AND_SUPPORT = "billing_pricing_and_support"


class LearningFormat(StrEnum):
    VIDEO = "video"
    TEXT = "text"
    PRACTICE = "practice"
    ORAL_EXPLANATION = "oral_explanation"


class ExperienceLevel(StrEnum):
    NONE = "none"
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"


class NodeStatus(StrEnum):
    LOCKED = "locked"
    AVAILABLE = "available"
    IN_PROGRESS = "in_progress"
    MASTERED = "mastered"
    NEEDS_REVIEW = "needs_review"


class Confidence(StrEnum):
    """Only two levels exist so the deterministic matrix stays exhaustive."""

    LOW = "low"
    HIGH = "high"


class ProviderName(StrEnum):
    GEMINI_LIVE = "gemini_live"
    CLAUDE = "claude"
    MINIMAX = "minimax"
    AWS_KNOWLEDGE_MCP = "aws_knowledge_mcp"


class ProviderState(StrEnum):
    READY = "ready"
    DEGRADED = "degraded"
    UNAVAILABLE = "unavailable"
    NOT_CONFIGURED = "not_configured"


class SourceRef(Contract):
    title: str = Field(min_length=1, max_length=200)
    url: HttpUrl
    provider: str = Field(min_length=1, max_length=80)
    retrieved_at: datetime
    cached: bool


class LearnerProfile(Contract):
    goal: str = Field(min_length=1, max_length=300)
    exam_date: datetime | None = None
    weekly_minutes: int = Field(ge=30, le=1200)
    experience_level: ExperienceLevel
    preferred_formats: list[LearningFormat] = Field(min_length=1, max_length=4)
    strengths: list[Domain] = Field(default_factory=list, max_length=4)
    gaps: list[Domain] = Field(default_factory=list, max_length=4)


class LearningNode(Contract):
    id: str = Field(min_length=1, max_length=64, pattern=r"^[a-z0-9][a-z0-9-]*$")
    domain: Domain
    title: str = Field(min_length=1, max_length=120)
    format: LearningFormat
    duration_minutes: int = Field(ge=3, le=45)
    mastery: int = Field(ge=0, le=100)
    status: NodeStatus
    prerequisites: list[str] = Field(default_factory=list, max_length=6)
    source_refs: list[SourceRef] = Field(default_factory=list, max_length=5)


class LearningEdge(Contract):
    source: str = Field(min_length=1, max_length=64)
    target: str = Field(min_length=1, max_length=64)


class RouteState(Contract):
    route_version: int = Field(ge=1)
    nodes: list[LearningNode] = Field(min_length=1, max_length=24)
    edges: list[LearningEdge] = Field(default_factory=list, max_length=48)
    active_node_id: str | None = None


class Attempt(Contract):
    node_id: str = Field(min_length=1, max_length=64)
    answer: str = Field(min_length=1, max_length=500)
    correct: bool
    confidence: Confidence
    response_time_ms: int = Field(ge=0, le=600_000)
    hints_used: int = Field(ge=0, le=10)
    created_at: datetime


class AssessmentQuestion(Contract):
    id: str = Field(min_length=1, max_length=64)
    prompt: str = Field(min_length=1, max_length=500)
    options: list[str] = Field(min_length=2, max_length=5)
    correct_option_index: int = Field(ge=0, le=4)
    explanation: str = Field(min_length=1, max_length=800)


class Lesson(Contract):
    node_id: str = Field(min_length=1, max_length=64)
    title: str = Field(min_length=1, max_length=120)
    format: LearningFormat
    content: str = Field(min_length=1, max_length=4000)
    activity: str = Field(min_length=1, max_length=1000)
    question: AssessmentQuestion
    source_refs: list[SourceRef] = Field(min_length=1, max_length=5)


# --- Adaptation operations ------------------------------------------------
#
# The cloud diagnosis may only request these five operations. Anything else is
# rejected before it can reach the frontend, so Claude can never mutate the map
# in an unmodelled way.


class InsertNodeOperation(Contract):
    type: Literal["insert_node"]
    node: LearningNode
    after_node_id: str = Field(min_length=1, max_length=64)


class ReinforceNodeOperation(Contract):
    type: Literal["reinforce_node"]
    node_id: str = Field(min_length=1, max_length=64)
    mastery_delta: int = Field(ge=-30, le=30)


class UnlockNodeOperation(Contract):
    type: Literal["unlock_node"]
    node_id: str = Field(min_length=1, max_length=64)


class ReorderAfterOperation(Contract):
    type: Literal["reorder_after"]
    node_id: str = Field(min_length=1, max_length=64)
    after_node_id: str = Field(min_length=1, max_length=64)


class ReplaceFormatOperation(Contract):
    type: Literal["replace_format"]
    node_id: str = Field(min_length=1, max_length=64)
    format: LearningFormat


AdaptationOperation = Annotated[
    InsertNodeOperation
    | ReinforceNodeOperation
    | UnlockNodeOperation
    | ReorderAfterOperation
    | ReplaceFormatOperation,
    Field(discriminator="type"),
]

ALLOWED_OPERATIONS: frozenset[str] = frozenset(
    {
        "insert_node",
        "reinforce_node",
        "unlock_node",
        "reorder_after",
        "replace_format",
    }
)


class AdaptationDecision(Contract):
    request_route_version: int = Field(ge=1)
    diagnosis: str = Field(min_length=1, max_length=400)
    rationale: str = Field(min_length=1, max_length=800)
    operations: list[AdaptationOperation] = Field(max_length=4)
    source_refs: list[SourceRef] = Field(default_factory=list, max_length=5)


# --- Request and response envelopes --------------------------------------


class InterviewAnswer(Contract):
    question_id: str = Field(min_length=1, max_length=64)
    answer: str = Field(min_length=1, max_length=500)


class ProfileRequest(Contract):
    transcript: str = Field(default="", max_length=8000)
    answers: list[InterviewAnswer] = Field(default_factory=list, max_length=6)


class ProfileResponse(Contract):
    profile: LearnerProfile
    route: RouteState
    degraded: bool
    source: Literal["claude", "minimax", "deterministic"]


class VoiceTokenResponse(Contract):
    token: str
    expires_at: datetime
    model: str
    max_uses: int = Field(ge=1, le=2)
    degraded: bool


class LessonRequest(Contract):
    profile: LearnerProfile
    node_id: str = Field(min_length=1, max_length=64)


class LessonResponse(Contract):
    lesson: Lesson
    degraded: bool
    source: Literal["claude", "minimax", "aws_knowledge_mcp", "local_catalog"]


class AdaptRequest(Contract):
    profile: LearnerProfile
    route_version: int = Field(ge=1)
    node_ids: list[str] = Field(min_length=1, max_length=24)
    attempts: list[Attempt] = Field(min_length=1, max_length=6)


class AdaptResponse(Contract):
    decision: AdaptationDecision
    degraded: bool
    source: Literal["claude", "minimax", "deterministic"]


class ProviderStatus(Contract):
    provider: ProviderName
    state: ProviderState


class HealthResponse(Contract):
    status: Literal["ok", "degraded"]
    version: str
    certification: str
    providers: list[ProviderStatus]


CONTRACT_MODELS: dict[str, type[BaseModel]] = {
    "LearnerProfile": LearnerProfile,
    "RouteState": RouteState,
    "LearningNode": LearningNode,
    "Attempt": Attempt,
    "Lesson": Lesson,
    "AdaptationDecision": AdaptationDecision,
    "SourceRef": SourceRef,
    "ProfileRequest": ProfileRequest,
    "ProfileResponse": ProfileResponse,
    "LessonRequest": LessonRequest,
    "LessonResponse": LessonResponse,
    "AdaptRequest": AdaptRequest,
    "AdaptResponse": AdaptResponse,
    "VoiceTokenResponse": VoiceTokenResponse,
    "HealthResponse": HealthResponse,
}
