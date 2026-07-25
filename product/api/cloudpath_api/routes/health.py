"""`GET /api/health`: availability and per-provider configuration state.

This route performs no outbound calls. It reports whether each provider is
*configured*, derived from settings — a `ready` state means "credentials are
present and deterministic mode is off", not "the provider answered a probe".
Probing would spend the USD 10 budget and add latency on every poll; the
judged path already degrades deterministically when a provider is down.

The response never contains credentials: only provider names and states.
"""

from __future__ import annotations

from fastapi import APIRouter

from cloudpath_api import __version__
from cloudpath_api.deps import SettingsDep
from cloudpath_api.models import (
    CERTIFICATION,
    HealthResponse,
    ProviderName,
    ProviderState,
    ProviderStatus,
)

router = APIRouter(tags=["health"])


def _state(configured: bool) -> ProviderState:
    return ProviderState.READY if configured else ProviderState.NOT_CONFIGURED


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Service availability and provider configuration state",
)
async def health(settings: SettingsDep) -> HealthResponse:
    # `ok` means the API is serving. Provider detail lives in `providers`;
    # the deterministic fallback keeps the product usable even when every
    # provider is `not_configured`, so that alone is never an outage.
    return HealthResponse(
        status="ok",
        version=__version__,
        certification=CERTIFICATION,
        providers=[
            ProviderStatus(
                provider=ProviderName.GEMINI_LIVE,
                state=_state(settings.gemini_configured),
            ),
            ProviderStatus(
                provider=ProviderName.CLAUDE,
                state=_state(settings.claude_configured),
            ),
            ProviderStatus(
                provider=ProviderName.MINIMAX,
                state=_state(settings.minimax_configured),
            ),
            ProviderStatus(
                provider=ProviderName.AWS_KNOWLEDGE_MCP,
                state=_state(settings.aws_mcp_configured),
            ),
        ],
    )
