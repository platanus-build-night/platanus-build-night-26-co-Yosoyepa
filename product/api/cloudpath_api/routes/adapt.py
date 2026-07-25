"""`POST /api/adapt`: validated deterministic adaptation for the last attempt.

The response always comes from the checked-in matrix in this slice and is
gated by the same `validate_decision` a Claude proposal must pass. It is
stateless: nothing is stored, so the judged path can be rehearsed and replayed
with identical results. An incoherent request (an attempt on a node outside
the declared route) gets a structured 422, not a silent no-op.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, status

from cloudpath_api.adaptation import AdaptationRejected
from cloudpath_api.models import AdaptRequest, AdaptResponse
from cloudpath_api.services import adapt as adapt_service

router = APIRouter(tags=["adapt"])


@router.post(
    "/adapt",
    response_model=AdaptResponse,
    summary="Decide how the route recalibrates after an attempt",
)
def adapt_route(request: AdaptRequest) -> AdaptResponse:
    try:
        return adapt_service.build_adapt_response(request)
    except AdaptationRejected as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={"code": error.code, "reason": error.reason},
        ) from error
