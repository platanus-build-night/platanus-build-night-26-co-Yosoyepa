"""Provider-enriched learner profile and initial route.

Claude and MiniMax are optional enrichments, never requirements. Claude gets
the first attempt; MiniMax gets one attempt only when Claude did not yield a
usable hydrated route. The deterministic path remains the final fallback.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable

from cloudpath_api.config import Settings
from cloudpath_api.models import (
    ExperienceLevel,
    LearnerProfile,
    LearningFormat,
    ProfileRequest,
    ProfileResponse,
    ProviderName,
    RouteState,
)
from cloudpath_api.providers.base import ProviderOutcome
from cloudpath_api.providers.claude import generate_claude_route_plan
from cloudpath_api.providers.minimax import generate_minimax_route_plan
from cloudpath_api.services.claude_route import (
    ClaudeRoutePlan,
    InvalidClaudeRoutePlan,
    hydrate_claude_route,
)
from cloudpath_api.store import (
    Blueprint,
    load_blueprint,
    load_demo_profile,
    load_demo_route,
    load_source_catalog,
)

# Bounds mirror `LearnerProfile.weekly_minutes` (ge=30, le=1200); the model
# re-validates the result, so an out-of-range answer can never 500 the route.
MIN_WEEKLY_MINUTES = 30
MAX_WEEKLY_MINUTES = 1200
DEFAULT_WEEKLY_MINUTES = 120

DEFAULT_GOAL = "Aprobar AWS Cloud Practitioner"
DEFAULT_FORMATS = [LearningFormat.VIDEO, LearningFormat.PRACTICE]


def _parse_weekly_minutes(raw: str | None) -> int:
    try:
        minutes = int(str(raw).strip()) if raw is not None else DEFAULT_WEEKLY_MINUTES
    except ValueError:
        minutes = DEFAULT_WEEKLY_MINUTES
    return max(MIN_WEEKLY_MINUTES, min(MAX_WEEKLY_MINUTES, minutes))


def _parse_experience_level(raw: str | None) -> ExperienceLevel:
    try:
        return ExperienceLevel(str(raw).strip().lower())
    except ValueError:
        return ExperienceLevel.BEGINNER


def _parse_formats(raw: str | None) -> list[LearningFormat]:
    candidates = (str(raw).split(",") if raw else []) or []
    formats = [
        LearningFormat(value.strip().lower())
        for value in candidates
        if value.strip().lower() in set(LearningFormat)
    ]
    return formats or list(DEFAULT_FORMATS)


def deterministic_profile(request: ProfileRequest) -> LearnerProfile:
    """Build the profile from explicit written answers, or the demo fixture.

    No answers means the caller wants the rehearsed demo path, so the curated
    profile is returned verbatim (as a copy: the loader cache is shared).
    """
    if not request.answers:
        return load_demo_profile().model_copy(deep=True)

    values = {answer.question_id: answer.answer for answer in request.answers}
    return LearnerProfile(
        goal=(values.get("goal") or DEFAULT_GOAL).strip()[:300] or DEFAULT_GOAL,
        weekly_minutes=_parse_weekly_minutes(values.get("weekly_minutes")),
        experience_level=_parse_experience_level(values.get("experience_level")),
        preferred_formats=_parse_formats(values.get("preferred_formats")),
        strengths=[],
        gaps=["security_and_compliance"],
    )


def deterministic_route(profile: LearnerProfile) -> RouteState:
    """Personalize the curated demo route without changing its structure.

    The only adaptation allowed here is a format swap: when the learner's first
    preference is video or practice, every node is delivered in that format.
    Node count, order, prerequisites, and sources stay exactly as curated so
    the initial route always satisfies the 6-10 node invariant.
    """
    route = load_demo_route().model_copy(deep=True)
    preferred = profile.preferred_formats[0]
    if preferred in {LearningFormat.VIDEO, LearningFormat.PRACTICE}:
        for node in route.nodes:
            node.format = preferred
    return route


RoutePlanner = Callable[
    [Settings, ProfileRequest, Blueprint],
    Awaitable[ProviderOutcome[ClaudeRoutePlan]],
]
ProviderAllowance = Callable[[], bool]


def _deny_provider() -> bool:
    return False


def _hydrate_provider_plan(
    plan: ClaudeRoutePlan,
    profile: LearnerProfile,
    blueprint: Blueprint,
    *,
    source: ProviderName,
) -> ProfileResponse | None:
    """Hydrate one provider plan, returning None when it is locally invalid."""
    try:
        enriched_profile = profile.model_copy(
            update={
                "goal": plan.goal_summary,
                "strengths": plan.strengths,
                "gaps": plan.gaps,
            }
        )
        route = hydrate_claude_route(
            plan,
            enriched_profile,
            blueprint,
            load_source_catalog(),
        )
    except InvalidClaudeRoutePlan:
        return None
    return ProfileResponse(
        profile=enriched_profile,
        route=route,
        degraded=False,
        source=source.value,
    )


async def build_profile_response(
    request: ProfileRequest,
    *,
    settings: Settings,
    allow_claude: bool,
    allow_minimax: ProviderAllowance = _deny_provider,
    claude_planner: RoutePlanner = generate_claude_route_plan,
    minimax_planner: RoutePlanner = generate_minimax_route_plan,
) -> ProfileResponse:
    """Return the first usable provider route or the deterministic fallback."""
    profile = deterministic_profile(request)
    fallback = ProfileResponse(
        profile=profile,
        route=deterministic_route(profile),
        degraded=True,
        source="deterministic",
    )

    blueprint = load_blueprint()
    if allow_claude and settings.claude_configured:
        claude_outcome = await claude_planner(settings, request, blueprint)
        if claude_outcome.value is not None:
            response = _hydrate_provider_plan(
                claude_outcome.value,
                profile,
                blueprint,
                source=ProviderName.CLAUDE,
            )
            if response is not None:
                return response

    if settings.minimax_configured and allow_minimax():
        minimax_outcome = await minimax_planner(settings, request, blueprint)
        if minimax_outcome.value is not None:
            response = _hydrate_provider_plan(
                minimax_outcome.value,
                profile,
                blueprint,
                source=ProviderName.MINIMAX,
            )
            if response is not None:
                return response

    return fallback
