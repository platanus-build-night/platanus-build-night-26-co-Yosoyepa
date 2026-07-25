"""`POST /api/lesson`: the judged `IAM vs KMS` micro-lesson.

Served entirely from checked-in fixtures and the curated AWS source catalog —
the AWS Knowledge MCP enrichment is a later slice and never required. An
unknown node is a normal client outcome, so it returns a structured 404 rather
than an error page or a 5xx.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, status

from cloudpath_api.models import LessonRequest, LessonResponse
from cloudpath_api.services import lesson as lesson_service

router = APIRouter(tags=["lesson"])


@router.post(
    "/lesson",
    response_model=LessonResponse,
    summary="Return the micro-lesson for a route node with official AWS sources",
)
def get_lesson(request: LessonRequest) -> LessonResponse:
    response = lesson_service.build_lesson_response(request.node_id)
    if response is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "lesson_not_found", "nodeId": request.node_id},
        )
    return response
