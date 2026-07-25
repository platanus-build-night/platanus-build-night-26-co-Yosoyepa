"""Strict one-shot lesson provider adapter tests."""

from __future__ import annotations

import asyncio
from types import SimpleNamespace
from typing import Any

import pytest

from cloudpath_api.config import ProviderTimeouts, Settings
from cloudpath_api.models import AssessmentQuestion, ProviderState
from cloudpath_api.providers import claude_lesson, minimax_lesson
from cloudpath_api.providers.base import ProviderOutcome
from cloudpath_api.providers.claude_lesson import LessonDraft
from cloudpath_api.store import (
    load_blueprint,
    load_demo_profile,
    load_source_catalog,
)


def _draft() -> LessonDraft:
    return LessonDraft(
        content="Distingue el propósito del servicio y su caso de uso.",
        activity="Resume el servicio con un ejemplo.",
        question=AssessmentQuestion(
            id="lesson-provider-check",
            prompt="¿Cuál opción demuestra comprensión?",
            options=["Elegir según el caso de uso", "Compartir credenciales"],
            correct_option_index=0,
            explanation="La elección debe responder al caso de uso.",
        ),
    )


def _tool_block(
    *,
    name: str = claude_lesson.SUBMIT_LESSON_TOOL,
    input: Any | None = None,
) -> SimpleNamespace:
    return SimpleNamespace(
        type="tool_use",
        name=name,
        input=(
            _draft().model_dump(mode="json", by_alias=True)
            if input is None
            else input
        ),
    )


class FakeMessages:
    def __init__(self, content: list[Any] | None = None) -> None:
        self.content = content if content is not None else [_tool_block()]
        self.calls: list[dict[str, Any]] = []

    async def create(self, **kwargs: Any) -> SimpleNamespace:
        self.calls.append(kwargs)
        return SimpleNamespace(content=self.content)


def _inputs():
    node = load_blueprint().nodes[0]
    return (
        node,
        load_source_catalog().for_node(node.id),
        load_demo_profile(),
    )


def _minimax_settings(**updates: Any) -> Settings:
    values: dict[str, Any] = {
        "_env_file": None,
        "demo_mode": False,
        "anthropic_api_key": None,
        "minimax_api_key": "test-only-not-a-real-key",
        "minimax_base_url": "https://api.minimax.io/anthropic",
        "minimax_model": "MiniMax-M3",
    }
    values.update(updates)
    return Settings(**values)


async def test_claude_request_forces_strict_tool_and_omits_urls(
    live_settings: Settings,
) -> None:
    node, refs, profile = _inputs()
    messages = FakeMessages()
    outcome = await claude_lesson.generate_claude_lesson(
        live_settings,
        node,
        refs,
        profile,
        client=SimpleNamespace(messages=messages),
    )

    assert outcome.value == _draft()
    assert outcome.state is ProviderState.READY
    assert outcome.attempts == 1
    assert len(messages.calls) == 1
    call = messages.calls[0]
    assert call["model"] == live_settings.anthropic_model
    assert call["max_tokens"] == 900
    assert call["tools"][0]["input_schema"] == LessonDraft.model_json_schema()
    assert call["tool_choice"] == {
        "type": "tool",
        "name": "submit_lesson",
        "disable_parallel_tool_use": True,
    }
    prompt = call["messages"][0]["content"]
    assert node.id in prompt
    assert refs[0].title in prompt
    assert "https://" not in prompt


@pytest.mark.parametrize(
    "content",
    [
        [],
        [_tool_block(), _tool_block()],
        [_tool_block(name="unknown_tool")],
        [_tool_block(input={"content": "incomplete"})],
        [
            _tool_block(
                input={
                    **_draft().model_dump(mode="json", by_alias=True),
                    "url": "https://attacker.example",
                }
            )
        ],
        [
            _tool_block(
                input={
                    **_draft().model_dump(mode="json", by_alias=True),
                    "content": "Consulta https://attacker.example",
                }
            )
        ],
    ],
    ids=[
        "missing",
        "duplicate",
        "wrong-name",
        "invalid",
        "extra-url-field",
        "url-in-prose",
    ],
)
async def test_invalid_claude_tool_output_degrades(content: list[Any]) -> None:
    node, refs, profile = _inputs()
    settings = Settings(
        _env_file=None,
        demo_mode=False,
        anthropic_api_key="test-only-not-a-real-key",
    )
    outcome = await claude_lesson.generate_claude_lesson(
        settings,
        node,
        refs,
        profile,
        client=SimpleNamespace(messages=FakeMessages(content)),
    )

    assert outcome.value is None
    assert outcome.state is ProviderState.UNAVAILABLE
    assert outcome.attempts == 2


async def test_claude_retries_one_invalid_tool_output_then_accepts_valid() -> None:
    calls = 0

    class RecoveringMessages:
        async def create(self, **kwargs: Any) -> SimpleNamespace:
            nonlocal calls
            calls += 1
            return SimpleNamespace(content=[] if calls == 1 else [_tool_block()])

    node, refs, profile = _inputs()
    settings = Settings(
        _env_file=None,
        demo_mode=False,
        anthropic_api_key="test-only-not-a-real-key",
    )
    outcome = await claude_lesson.generate_claude_lesson(
        settings,
        node,
        refs,
        profile,
        client=SimpleNamespace(messages=RecoveringMessages()),
    )

    assert outcome.value == _draft()
    assert outcome.state is ProviderState.READY
    assert outcome.attempts == 2
    assert calls == 2


async def test_claude_timeout_is_not_retried() -> None:
    calls = 0

    class SlowMessages:
        async def create(self, **kwargs: Any) -> None:
            nonlocal calls
            calls += 1
            await asyncio.sleep(1)

    node, refs, profile = _inputs()
    settings = Settings(
        _env_file=None,
        demo_mode=False,
        anthropic_api_key="test-only-not-a-real-key",
        timeouts=ProviderTimeouts(
            claude_lesson_warn_s=0.01,
            claude_lesson_hard_s=0.02,
        ),
    )
    outcome = await claude_lesson.generate_claude_lesson(
        settings,
        node,
        refs,
        profile,
        client=SimpleNamespace(messages=SlowMessages()),
    )

    assert outcome.value is None
    assert outcome.state is ProviderState.DEGRADED
    assert outcome.attempts == 1
    assert calls == 1


async def test_minimax_owned_client_uses_base_url_and_closes(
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

    monkeypatch.setattr(minimax_lesson, "AsyncAnthropic", FakeOwnedClient)
    node, refs, profile = _inputs()
    outcome = await minimax_lesson.generate_minimax_lesson(
        _minimax_settings(),
        node,
        refs,
        profile,
    )

    assert outcome.value == _draft()
    assert created == [
        {
            "api_key": "test-only-not-a-real-key",
            "base_url": "https://api.minimax.io/anthropic",
            "max_retries": 0,
        }
    ]
    assert closed is True


async def test_personalized_lesson_deadlines_fit_frontend_window(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: list[dict[str, Any]] = []

    async def capture(operation, **kwargs):
        captured.append(kwargs)
        return ProviderOutcome(
            value=await operation(),
            state=ProviderState.READY,
            duration_s=0.01,
            attempts=1,
        )

    monkeypatch.setattr(claude_lesson, "bounded_call", capture)
    monkeypatch.setattr(minimax_lesson, "bounded_call", capture)
    node, refs, profile = _inputs()
    client = SimpleNamespace(messages=FakeMessages())

    await claude_lesson.generate_claude_lesson(
        Settings(
            _env_file=None,
            demo_mode=False,
            anthropic_api_key="test-only-not-a-real-key",
        ),
        node,
        refs,
        profile,
        client=client,
    )
    await minimax_lesson.generate_minimax_lesson(
        _minimax_settings(),
        node,
        refs,
        profile,
        client=client,
    )

    assert [
        (
            call["warn_s"],
            call["hard_s"],
            call["retry"],
            call["retry_for"],
        )
        for call in captured
    ] == [
        (5.0, 25.0, True, (claude_lesson.ProviderResponseRejected,)),
        (4.0, 25.0, True, (minimax_lesson.ProviderResponseRejected,)),
    ]
