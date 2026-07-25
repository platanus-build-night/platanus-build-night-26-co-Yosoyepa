"""MiniMax-M3 fallback for strict adaptation drafts."""

from __future__ import annotations

from typing import Any, cast

from anthropic import AsyncAnthropic

from cloudpath_api.config import Settings
from cloudpath_api.models import AdaptRequest, ProviderName
from cloudpath_api.providers.base import (
    ProviderOutcome,
    ProviderResponseRejected,
    bounded_call,
    not_configured,
)
from cloudpath_api.providers.claude_adapt import (
    ADAPT_SYSTEM_PROMPT,
    SUBMIT_ADAPTATION_TOOL,
    AdaptationDraft,
    _extract,
    _tool,
    build_adaptation_prompt,
)
from cloudpath_api.store import Blueprint, SourceCatalog


async def _create(
    client: Any,
    settings: Settings,
    request: AdaptRequest,
    blueprint: Blueprint,
    catalog: SourceCatalog,
) -> AdaptationDraft:
    response = await client.messages.create(
        model=settings.minimax_model,
        max_tokens=900,
        system=ADAPT_SYSTEM_PROMPT,
        messages=[
            {
                "role": "user",
                "content": build_adaptation_prompt(request, blueprint, catalog),
            }
        ],
        tools=[_tool()],
        tool_choice={
            "type": "tool",
            "name": SUBMIT_ADAPTATION_TOOL,
            "disable_parallel_tool_use": True,
        },
    )
    return _extract(response)


async def generate_minimax_adaptation(
    settings: Settings,
    request: AdaptRequest,
    blueprint: Blueprint,
    catalog: SourceCatalog,
    *,
    client: Any | None = None,
) -> ProviderOutcome[AdaptationDraft]:
    """Return one MiniMax draft after Claude is unavailable or invalid."""
    if not settings.minimax_configured:
        return cast(
            "ProviderOutcome[AdaptationDraft]",
            not_configured(ProviderName.MINIMAX.value),
        )

    async def operation() -> AdaptationDraft:
        if client is not None:
            return await _create(client, settings, request, blueprint, catalog)
        async with AsyncAnthropic(
            api_key=cast(str, settings.minimax_api_key),
            base_url=settings.minimax_base_url,
            max_retries=0,
        ) as owned_client:
            return await _create(
                owned_client,
                settings,
                request,
                blueprint,
                catalog,
            )

    return await bounded_call(
        operation,
        provider=ProviderName.MINIMAX.value,
        warn_s=settings.timeouts.minimax_adapt_warn_s,
        hard_s=settings.timeouts.minimax_adapt_hard_s,
        retry=True,
        retry_for=(ProviderResponseRejected,),
    )
