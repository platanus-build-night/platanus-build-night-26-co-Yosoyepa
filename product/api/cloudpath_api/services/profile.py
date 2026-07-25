"""Deterministic learner profile and initial route.

The cloud path (Claude) is an enrichment, never a requirement: when it is
absent, times out, or returns something invalid, this module builds the same
`LearnerProfile` + `RouteState` pair from the written interview answers alone.
Answers arrive as free text from the interview UI, so every value is parsed
defensively — anything unparseable falls back to the safe default instead of
failing the request.
"""

from __future__ import annotations

from cloudpath_api.models import (
    ExperienceLevel,
    LearnerProfile,
    LearningFormat,
    ProfileRequest,
    ProfileResponse,
    RouteState,
)
from cloudpath_api.store import load_demo_profile, load_demo_route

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


def build_profile_response(request: ProfileRequest) -> ProfileResponse:
    """The deterministic `/profile` answer: same shape as the cloud path."""
    profile = deterministic_profile(request)
    return ProfileResponse(
        profile=profile,
        route=deterministic_route(profile),
        degraded=True,
        source="deterministic",
    )
