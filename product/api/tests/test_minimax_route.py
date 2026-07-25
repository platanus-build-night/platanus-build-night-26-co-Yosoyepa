"""MiniMax Anthropic-compatible one-shot route planner tests."""

from __future__ import annotations

import asyncio
from types import SimpleNamespace
from typing import Any

import pytest

from cloudpath_api.config import ProviderTimeouts, Settings
from cloudpath_api.models import ProfileRequest, ProviderState
from cloudpath_api.providers import minimax
from cloudpath_api.services.claude_route import ClaudeRoutePlan
from cloudpath_api.store import load_blueprint


def _settings(**updates: Any) -> Settings:
    values = {
        "demo_mode": False,
        "minimax_api_key": "test-only-not-a-real-key",
        "minimax_base_url": "https://api.minimax.io/anthropic",
        "minimax_model": "MiniMax-M3",
    }
    values.update(updates)
    return Settings(**values)


def _plan() -> ClaudeRoutePlan:
    nodes = load_blueprint().nodes[:6]
    return ClaudeRoutePlan(
        goal_summary="Aprobar CLF-C02",
        strengths=[],
        gaps=["security_and_compliance"],
        ordered_node_ids=[node.id for node in nodes],
        preferred_format_by_node={},
    )


def _tool_block(
    *,
    name: str = minimax.SUBMIT_ROUTE_PLAN_TOOL,
    input: Any | None = None,
) -> SimpleNamespace:
    return SimpleNamespace(
        type="tool_use",
        name=name,
        input=_plan().model_dump(mode="json") if input is None else input,
    )


class FakeMessages:
    def __init__(self, content: list[Any] | None = None) -> None:
        self.content = content if content is not None else [_tool_block()]
        self.calls: list[dict[str, Any]] = []

    async def create(self, **kwargs: Any) -> SimpleNamespace:
        self.calls.append(kwargs)
        return SimpleNamespace(content=self.content)


async def test_request_is_exact_and_success_is_validated() -> None:
    settings = _settings()
    messages = FakeMessages()
    outcome = await minimax.generate_minimax_route_plan(
        settings,
        ProfileRequest(transcript="Quiero practicar", answers=[]),
        load_blueprint(),
        client=SimpleNamespace(messages=messages),
    )

    assert outcome.state is ProviderState.READY
    assert outcome.value == _plan()
    assert outcome.attempts == 1
    assert len(messages.calls) == 1
    call = messages.calls[0]
    assert call["model"] == "MiniMax-M3"
    assert call["max_tokens"] == 1_200
    assert call["system"] == minimax.ROUTE_SYSTEM_PROMPT
    assert call["tool_choice"] == {
        "type": "tool",
        "name": "submit_route_plan",
        "disable_parallel_tool_use": True,
    }
    assert call["tools"] == [
        {
            "name": "submit_route_plan",
            "description": (
                "Entrega una seleccion prerequisite-closed de 6 a 10 nodos "
                "canonicos para la ruta del estudiante."
            ),
            "input_schema": ClaudeRoutePlan.model_json_schema(),
        }
    ]
    assert call["messages"][0]["role"] == "user"
    assert "Quiero practicar" in call["messages"][0]["content"]


@pytest.mark.parametrize(
    "content",
    [
        [],
        [_tool_block(), _tool_block()],
        [_tool_block(name="otra_herramienta")],
        [_tool_block(input={"goal_summary": "incompleto"})],
    ],
    ids=["missing", "duplicate", "wrong-name", "invalid-input"],
)
async def test_invalid_tool_output_degrades(content: list[Any]) -> None:
    outcome = await minimax.generate_minimax_route_plan(
        _settings(),
        ProfileRequest(),
        load_blueprint(),
        client=SimpleNamespace(messages=FakeMessages(content)),
    )
    assert outcome.value is None
    assert outcome.state is ProviderState.UNAVAILABLE
    assert outcome.attempts == 1


async def test_provider_exception_is_not_retried() -> None:
    calls = 0

    class BrokenMessages:
        async def create(self, **kwargs: Any) -> None:
            nonlocal calls
            calls += 1
            raise ConnectionError("sanitized provider failure")

    outcome = await minimax.generate_minimax_route_plan(
        _settings(),
        ProfileRequest(),
        load_blueprint(),
        client=SimpleNamespace(messages=BrokenMessages()),
    )
    assert outcome.value is None
    assert outcome.attempts == 1
    assert calls == 1


async def test_provider_timeout_is_not_retried() -> None:
    calls = 0

    class SlowMessages:
        async def create(self, **kwargs: Any) -> None:
            nonlocal calls
            calls += 1
            await asyncio.sleep(1)

    settings = _settings(
        timeouts=ProviderTimeouts(claude_warn_s=0.01, claude_hard_s=0.02)
    )
    outcome = await minimax.generate_minimax_route_plan(
        settings,
        ProfileRequest(),
        load_blueprint(),
        client=SimpleNamespace(messages=SlowMessages()),
    )
    assert outcome.value is None
    assert outcome.state is ProviderState.DEGRADED
    assert outcome.attempts == 1
    assert calls == 1


async def test_owned_client_uses_base_url_and_is_closed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    created: list[dict[str, Any]] = []
    closed = False

    class FakeOwnedClient:
        def __init__(self, **kwargs: Any) -> None:
            self.messages = FakeMessages()
            created.append(kwargs)

        async def __aenter__(self) -> "FakeOwnedClient":
            return self

        async def __aexit__(self, *args: Any) -> None:
            nonlocal closed
            closed = True

    monkeypatch.setattr(minimax, "AsyncAnthropic", FakeOwnedClient)
    outcome = await minimax.generate_minimax_route_plan(
        _settings(),
        ProfileRequest(),
        load_blueprint(),
    )

    assert outcome.value == _plan()
    assert created == [
        {
            "api_key": "test-only-not-a-real-key",
            "base_url": "https://api.minimax.io/anthropic",
            "max_retries": 0,
        }
    ]
    assert closed is True
