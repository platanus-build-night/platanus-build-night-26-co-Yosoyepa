"""`POST /api/voice/token`: mint the browser's ephemeral Gemini Live token.

This route is the only place the Gemini API key is used, and it never leaves the
process: the browser receives a short-lived, use-limited, configuration-locked
token and opens the audio connection itself, which removes a network hop from
the latency budget.

Hardening, in request order:

1. `Origin` must be present and allowlisted (403 otherwise). CORS alone does
   not bind the minted token to an origin — see `cloudpath_api.origin`.
2. One `voice_session` budget unit per session (429 when exhausted). One
   single-use token per interview; the six questions live inside one
   uninterrupted Gemini Live connection. If it drops, the client continues
   through the written interview.
3. One process-wide global voice unit (429 when exhausted), so rotating the
   browser-chosen session id cannot bypass the USD 10 budget.

Every token response is `Cache-Control: no-store`: it is a credential-shaped
secret and must never sit in a shared or browser cache.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Response

from cloudpath_api.deps import (
    BudgetDep,
    GlobalBudgetDep,
    SessionIdDep,
    SettingsDep,
    spend_global_voice_or_429,
    spend_or_429,
)
from cloudpath_api.models import VoiceTokenResponse
from cloudpath_api.origin import require_allowed_origin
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
    response: Response,
    settings: SettingsDep,
    budget: BudgetDep,
    global_budget: GlobalBudgetDep,
    session_id: SessionIdDep,
    _: Annotated[None, Depends(require_allowed_origin)],
) -> VoiceTokenResponse:
    """Return a usable voice token, or a degraded response the frontend can act on.

    Always HTTP 200 unless the origin is rejected (403) or a budget is
    exhausted (429). When Gemini is unconfigured, down, or slow this returns
    `degraded=true` with an unusable token and an already-expired `expiresAt`,
    and the frontend switches to the written interview. A 5xx here would read
    as a CloudPath outage and would stall the judged path, when in fact the
    product is designed to keep working without voice at all: the failure is
    expected, so it is modelled in the response body rather than in the
    status code.

    Both budget units are spent before the provider call, so a retry storm
    against a failing Gemini cannot bypass either cap.
    """
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"

    spend_or_429(budget, session_id, BudgetKind.VOICE_SESSION)
    spend_global_voice_or_429(global_budget)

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
