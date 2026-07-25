"""`POST /api/profile`: interview signals -> validated initial route.

Claude may choose one prerequisite-closed subset of the curated blueprint.
Missing configuration, exhausted budgets, provider failures, or invalid plans
all return the deterministic schema-valid route instead.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from cloudpath_api.deps import (
    BudgetDep,
    GlobalClaudeProfileBudgetDep,
    SessionIdDep,
    SettingsDep,
)
from cloudpath_api.models import ProfileRequest, ProfileResponse
from cloudpath_api.providers.claude import generate_claude_route_plan
from cloudpath_api.services import profile as profile_service
from cloudpath_api.services.profile import RoutePlanner
from cloudpath_api.session import (
    BudgetExceeded,
    BudgetKind,
    GlobalClaudeProfileBudgetExceeded,
)

router = APIRouter(tags=["profile"])


def get_route_planner() -> RoutePlanner:
    """FastAPI seam for a fake one-shot planner in endpoint tests."""
    return generate_claude_route_plan


PlannerDep = Annotated[RoutePlanner, Depends(get_route_planner)]


@router.post(
    "/profile",
    response_model=ProfileResponse,
    summary="Build the learner profile and initial route from the interview",
)
async def create_profile(
    request: ProfileRequest,
    settings: SettingsDep,
    budget: BudgetDep,
    global_budget: GlobalClaudeProfileBudgetDep,
    session_id: SessionIdDep,
    planner: PlannerDep,
) -> ProfileResponse:
    allow_claude = False
    if settings.claude_configured:
        try:
            budget.spend(session_id, BudgetKind.CLAUDE_PROFILE)
            global_budget.spend()
        except (BudgetExceeded, GlobalClaudeProfileBudgetExceeded):
            pass
        else:
            allow_claude = True
    return await profile_service.build_profile_response(
        request,
        settings=settings,
        allow_claude=allow_claude,
        planner=planner,
    )
