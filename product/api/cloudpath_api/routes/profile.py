"""`POST /api/profile`: written interview answers -> profile + initial route.

Deterministic only in this slice: the Claude enrichment lands behind the same
envelope later, and the deterministic answer remains the fallback. No provider
is called, no credential is needed, and the answer is always schema-valid.
"""

from __future__ import annotations

from fastapi import APIRouter

from cloudpath_api.models import ProfileRequest, ProfileResponse
from cloudpath_api.services import profile as profile_service

router = APIRouter(tags=["profile"])


@router.post(
    "/profile",
    response_model=ProfileResponse,
    summary="Build the learner profile and initial route from the interview",
)
def create_profile(request: ProfileRequest) -> ProfileResponse:
    return profile_service.build_profile_response(request)
