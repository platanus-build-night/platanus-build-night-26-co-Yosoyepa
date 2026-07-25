"""`POST /api/lesson`: safe provider enrichment with local fallback."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from cloudpath_api.deps import BudgetDep, SessionIdDep, SettingsDep
from cloudpath_api.models import LessonRequest, LessonResponse
from cloudpath_api.providers.claude_lesson import generate_claude_lesson
from cloudpath_api.providers.minimax_lesson import generate_minimax_lesson
from cloudpath_api.services import lesson as lesson_service
from cloudpath_api.services.lesson import LessonPlanner
from cloudpath_api.session import BudgetExceeded, BudgetKind

router = APIRouter(tags=["lesson"])


def get_claude_lesson_planner() -> LessonPlanner:
    return generate_claude_lesson


def get_minimax_lesson_planner() -> LessonPlanner:
    return generate_minimax_lesson


ClaudeLessonPlannerDep = Annotated[
    LessonPlanner,
    Depends(get_claude_lesson_planner),
]
MiniMaxLessonPlannerDep = Annotated[
    LessonPlanner,
    Depends(get_minimax_lesson_planner),
]


@router.post(
    "/lesson",
    response_model=LessonResponse,
    summary="Return a sourced micro-lesson for a known route node",
)
async def get_lesson(
    request: LessonRequest,
    settings: SettingsDep,
    budget: BudgetDep,
    session_id: SessionIdDep,
    claude_planner: ClaudeLessonPlannerDep,
    minimax_planner: MiniMaxLessonPlannerDep,
) -> LessonResponse:
    def allow_claude() -> bool:
        try:
            budget.spend(session_id, BudgetKind.CLAUDE_LESSON)
        except BudgetExceeded:
            return False
        return True

    def allow_minimax() -> bool:
        try:
            budget.spend(session_id, BudgetKind.MINIMAX_LESSON)
        except BudgetExceeded:
            return False
        return True

    response = await lesson_service.build_lesson_response(
        request,
        settings=settings,
        allow_claude=allow_claude,
        allow_minimax=allow_minimax,
        claude_planner=claude_planner,
        minimax_planner=minimax_planner,
    )
    if response is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "lesson_not_found", "nodeId": request.node_id},
        )
    return response
