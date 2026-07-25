"""`POST /api/voice/token`: mint the browser's ephemeral Gemini Live token.

This route is the only place the Gemini API key is used, and it never leaves the
process: the browser receives a short-lived, use-limited, configuration-locked
token and opens the audio connection itself, which removes a network hop from
the latency budget.
"""

from __future__ import annotations

from datetime import UTC, datetime

from fastapi import APIRouter

from cloudpath_api.deps import BudgetDep, SessionIdDep, SettingsDep, spend_or_429
from cloudpath_api.models import VoiceTokenResponse
from cloudpath_api.providers import gemini
from cloudpath_api.session import BudgetKind

router = APIRouter(tags=["voice"])

# A value no client can mistake for a credential. The frontend must branch on
# `degraded`, but if some code path ever tries to connect with this, Gemini will
# reject it immediately rather than doing something surprising.
DEGRADED_TOKEN = "voice-unavailable"


@router.post(
    "/voice/token",
    response_model=VoiceTokenResponse,
    summary="Mint an ephemeral Gemini Live token for the browser",
)
async def create_voice_token(
    settings: SettingsDep,
    budget: BudgetDep,
    session_id: SessionIdDep,
) -> VoiceTokenResponse:
    """Return a usable voice token, or a degraded response the frontend can act on.

    Always HTTP 200 unless the session budget is exhausted. When Gemini is
    unconfigured, down, or slow this returns `degraded=true` with an unusable
    token and an already-expired `expiresAt`, and the frontend switches to the
    written interview. A 5xx here would read as a CloudPath outage and would
    stall the judged path, when in fact the product is designed to keep working
    without voice at all: the failure is expected, so it is modelled in the
    response body rather than in the status code.

    One `interview_question` budget unit is spent per mint, before the call, so
    a session cannot exceed six interview turns and a retry storm against a
    failing Gemini cannot bypass the cap.
    """
    spend_or_429(budget, session_id, BudgetKind.INTERVIEW_QUESTION)

    outcome = await gemini.mint_voice_token(settings)
    if outcome.value is not None:
        minted = outcome.value
        return VoiceTokenResponse(
            token=minted.token,
            expires_at=minted.expires_at,
            model=minted.model,
            max_uses=minted.max_uses,
            degraded=False,
        )

    return VoiceTokenResponse(
        token=DEGRADED_TOKEN,
        # Expires now: nothing may treat this as a live credential.
        expires_at=datetime.now(tz=UTC),
        # Still report the configured model so the UI can say which voice
        # interview was unavailable.
        model=settings.gemini_live_model,
        # 1 is the model's floor; the token is unusable regardless.
        max_uses=1,
        degraded=True,
    )
