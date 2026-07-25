"""`POST /api/profile`: interview signals -> validated initial route.

Claude may choose one prerequisite-closed subset of the curated blueprint.
MiniMax gets a separately-budgeted attempt only after an unusable Claude
result. Missing configuration, exhausted budgets, or two provider failures
return the deterministic schema-valid route.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from cloudpath_api.deps import (
    BudgetDep,
    GlobalClaudeProfileBudgetDep,
    GlobalMiniMaxProfileBudgetDep,
    SessionIdDep,
    SettingsDep,
)
from cloudpath_api.models import ProfileRequest, ProfileResponse
from cloudpath_api.providers.claude import generate_claude_route_plan
from cloudpath_api.providers.minimax import generate_minimax_route_plan
from cloudpath_api.services import profile as profile_service
from cloudpath_api.services.profile import RoutePlanner
from cloudpath_api.session import (
    BudgetExceeded,
    BudgetKind,
    GlobalClaudeProfileBudgetExceeded,
    GlobalMiniMaxProfileBudgetExceeded,
)

router = APIRouter(tags=["profile"])


def get_route_planner() -> RoutePlanner:
    """FastAPI seam for a fake one-shot planner in endpoint tests."""
    return generate_claude_route_plan


def get_minimax_route_planner() -> RoutePlanner:
    """FastAPI seam for a fake MiniMax planner in endpoint tests."""
    return generate_minimax_route_plan


ClaudePlannerDep = Annotated[RoutePlanner, Depends(get_route_planner)]
MiniMaxPlannerDep = Annotated[RoutePlanner, Depends(get_minimax_route_planner)]


@router.post(
    "/profile",
    response_model=ProfileResponse,
    summary="Build the learner profile and initial route from the interview",
)
async def create_profile(
    request: ProfileRequest,
    settings: SettingsDep,
    budget: BudgetDep,
    global_claude_budget: GlobalClaudeProfileBudgetDep,
    global_minimax_budget: GlobalMiniMaxProfileBudgetDep,
    session_id: SessionIdDep,
    claude_planner: ClaudePlannerDep,
    minimax_planner: MiniMaxPlannerDep,
) -> ProfileResponse:
    allow_claude = False
    if settings.claude_configured:
        try:
            budget.spend(session_id, BudgetKind.CLAUDE_PROFILE)
            global_claude_budget.spend()
        except (BudgetExceeded, GlobalClaudeProfileBudgetExceeded):
            pass
        else:
            allow_claude = True

    def allow_minimax() -> bool:
        """Reserve MiniMax budget lazily, only after Claude is unusable."""
        if not settings.minimax_configured:
            return False
        try:
            budget.spend(session_id, BudgetKind.MINIMAX_PROFILE)
            global_minimax_budget.spend()
        except (BudgetExceeded, GlobalMiniMaxProfileBudgetExceeded):
            return False
        return True

    return await profile_service.build_profile_response(
        request,
        settings=settings,
        allow_claude=allow_claude,
        allow_minimax=allow_minimax,
        claude_planner=claude_planner,
        minimax_planner=minimax_planner,
    )
