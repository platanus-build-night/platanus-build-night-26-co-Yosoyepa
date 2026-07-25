"""`POST /api/adapt`: provider diagnosis with validated local fallback."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from cloudpath_api.adaptation import AdaptationRejected
from cloudpath_api.deps import BudgetDep, SessionIdDep, SettingsDep
from cloudpath_api.models import AdaptRequest, AdaptResponse
from cloudpath_api.providers.claude_adapt import generate_claude_adaptation
from cloudpath_api.providers.minimax_adapt import generate_minimax_adaptation
from cloudpath_api.services import adapt as adapt_service
from cloudpath_api.services.adapt import AdaptationPlanner
from cloudpath_api.session import BudgetExceeded, BudgetKind

router = APIRouter(tags=["adapt"])


def get_claude_adaptation_planner() -> AdaptationPlanner:
    return generate_claude_adaptation


def get_minimax_adaptation_planner() -> AdaptationPlanner:
    return generate_minimax_adaptation


ClaudeAdaptationPlannerDep = Annotated[
    AdaptationPlanner,
    Depends(get_claude_adaptation_planner),
]
MiniMaxAdaptationPlannerDep = Annotated[
    AdaptationPlanner,
    Depends(get_minimax_adaptation_planner),
]


@router.post(
    "/adapt",
    response_model=AdaptResponse,
    summary="Decide how the route recalibrates after an attempt",
)
async def adapt_route(
    request: AdaptRequest,
    settings: SettingsDep,
    budget: BudgetDep,
    session_id: SessionIdDep,
    claude_planner: ClaudeAdaptationPlannerDep,
    minimax_planner: MiniMaxAdaptationPlannerDep,
) -> AdaptResponse:
    def allow_claude() -> bool:
        try:
            budget.spend(session_id, BudgetKind.CLAUDE_ADAPT)
        except BudgetExceeded:
            return False
        return True

    def allow_minimax() -> bool:
        try:
            budget.spend(session_id, BudgetKind.MINIMAX_ADAPT)
        except BudgetExceeded:
            return False
        return True

    try:
        return await adapt_service.build_adapt_response(
            request,
            settings=settings,
            allow_claude=allow_claude,
            allow_minimax=allow_minimax,
            claude_planner=claude_planner,
            minimax_planner=minimax_planner,
        )
    except AdaptationRejected as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={"code": error.code, "reason": error.reason},
        ) from error
