"""MiniMax-M3 fallback micro-lesson generation."""

from __future__ import annotations

from typing import Any, cast

from anthropic import AsyncAnthropic

from cloudpath_api.config import Settings
from cloudpath_api.models import LearnerProfile, ProviderName, SourceRef
from cloudpath_api.providers.base import (
    ProviderOutcome,
    ProviderResponseRejected,
    bounded_call,
    not_configured,
)
from cloudpath_api.providers.claude_lesson import (
    LessonDraft,
    SUBMIT_LESSON_TOOL,
    SYSTEM_PROMPT,
    _extract,
    _prompt,
    _tool,
)
from cloudpath_api.store import BlueprintNode


async def _create(
    client: Any,
    settings: Settings,
    node: BlueprintNode,
    refs: list[SourceRef],
    profile: LearnerProfile,
) -> LessonDraft:
    response = await client.messages.create(
        model=settings.minimax_model,
        max_tokens=900,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": _prompt(node, refs, profile)}],
        tools=[_tool()],
        tool_choice={
            "type": "tool",
            "name": SUBMIT_LESSON_TOOL,
            "disable_parallel_tool_use": True,
        },
    )
    return _extract(response)


async def generate_minimax_lesson(
    settings: Settings,
    node: BlueprintNode,
    refs: list[SourceRef],
    profile: LearnerProfile,
    *,
    client: Any | None = None,
) -> ProviderOutcome[LessonDraft]:
    if not settings.minimax_configured:
        return cast(
            "ProviderOutcome[LessonDraft]",
            not_configured(ProviderName.MINIMAX.value),
        )

    async def operation() -> LessonDraft:
        if client is not None:
            return await _create(client, settings, node, refs, profile)
        async with AsyncAnthropic(
            api_key=cast(str, settings.minimax_api_key),
            base_url=settings.minimax_base_url,
            max_retries=0,
        ) as owned_client:
            return await _create(owned_client, settings, node, refs, profile)

    return await bounded_call(
        operation,
        provider=ProviderName.MINIMAX.value,
        warn_s=settings.timeouts.minimax_lesson_warn_s,
        hard_s=settings.timeouts.minimax_lesson_hard_s,
        retry=True,
        retry_for=(ProviderResponseRejected,),
    )
