"""Strict Claude and MiniMax adaptation draft adapter tests."""

from __future__ import annotations

import asyncio
from types import SimpleNamespace
from typing import Any

import pytest

from cloudpath_api.config import ProviderTimeouts, Settings
from cloudpath_api.models import AdaptRequest, ProviderState
from cloudpath_api.providers import claude_adapt, minimax_adapt
from cloudpath_api.providers.base import ProviderOutcome
from cloudpath_api.providers.claude_adapt import (
    AdaptationDraft,
    ReinforceNodeDraft,
    SUBMIT_ADAPTATION_TOOL,
    _extract,
)
from cloudpath_api.store import (
    load_blueprint,
    load_demo_attempt,
    load_demo_profile,
    load_demo_route,
    load_source_catalog,
)


def _request() -> AdaptRequest:
    route = load_demo_route()
    return AdaptRequest(
        profile=load_demo_profile(),
        route_version=route.route_version,
        node_ids=[node.id for node in route.nodes],
        attempts=[load_demo_attempt()],
    )


def _draft() -> AdaptationDraft:
    return AdaptationDraft(
        diagnosis="La respuesta requiere reforzar el modelo mental.",
        rationale="La confianza alta vuelve prioritaria una corrección breve.",
        operations=[
            ReinforceNodeDraft(
                type="reinforce_node",
                node_id="security-iam-fundamentals",
                mastery_delta=-12,
            )
        ],
    )


def _tool_block(
    *,
    name: str = claude_adapt.SUBMIT_ADAPTATION_TOOL,
    input: Any | None = None,
) -> SimpleNamespace:
    return SimpleNamespace(
        type="tool_use",
        name=name,
        input=_draft().model_dump(mode="json") if input is None else input,
    )


class FakeMessages:
    def __init__(self, content: list[Any] | None = None) -> None:
        self.content = content if content is not None else [_tool_block()]
        self.calls: list[dict[str, Any]] = []

    async def create(self, **kwargs: Any) -> SimpleNamespace:
        self.calls.append(kwargs)
        return SimpleNamespace(content=self.content)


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


async def test_claude_forces_id_only_tool_and_prompt_omits_source_urls() -> None:
    settings = Settings(
        _env_file=None,
        demo_mode=False,
        anthropic_api_key="test-only-not-a-real-key",
    )
    messages = FakeMessages()
    outcome = await claude_adapt.generate_claude_adaptation(
        settings,
        _request(),
        load_blueprint(),
        load_source_catalog(),
        client=SimpleNamespace(messages=messages),
    )

    assert outcome.value == _draft()
    assert outcome.state is ProviderState.READY
    assert outcome.attempts == 1
    call = messages.calls[0]
    assert call["max_tokens"] == 900
    assert call["tools"][0]["input_schema"] == AdaptationDraft.model_json_schema()
    assert call["tool_choice"] == {
        "type": "tool",
        "name": "submit_adaptation_draft",
        "disable_parallel_tool_use": True,
    }
    schema_text = str(call["tools"][0]["input_schema"])
    assert "source_refs" not in schema_text
    assert "'node':" not in schema_text
    prompt = call["messages"][0]["content"]
    assert "security-iam-fundamentals" in prompt
    assert "source_titles" in prompt
    assert "https://" not in prompt


def test_extract_normalizes_adaptation_aliases_and_extra_fields() -> None:
    response = SimpleNamespace(
        content=[
            SimpleNamespace(
                type="tool_use",
                name=SUBMIT_ADAPTATION_TOOL,
                input={
                    "diagnosis": "Confusión entre acceso y cifrado.",
                    "rationale": "Conviene reforzar el concepto.",
                    "ignored": "provider-only",
                    "operations": [
                        {
                            "type": "reinforceNode",
                            "nodeId": "security-iam-fundamentals",
                            "masteryDelta": -10,
                            "ignored": True,
                        },
                        {
                            "type": "insertNode",
                            "nodeId": "security-compliance-artifact",
                            "afterNodeId": "security-iam-fundamentals",
                            "preferredFormat": "text",
                            "extra": "ignored",
                        },
                    ],
                },
            )
        ]
    )

    draft = _extract(response)

    assert draft.operations[0].type == "reinforce_node"
    assert draft.operations[0].node_id == "security-iam-fundamentals"
    assert draft.operations[0].mastery_delta == -10
    assert draft.operations[1].type == "insert_node"
    assert draft.operations[1].node_id == "security-compliance-artifact"
    assert draft.operations[1].after_node_id == "security-iam-fundamentals"
    assert draft.operations[1].preferred_format == "text"
    assert draft.model_dump() == {
        "diagnosis": "Confusión entre acceso y cifrado.",
        "rationale": "Conviene reforzar el concepto.",
        "operations": [
            {
                "type": "reinforce_node",
                "node_id": "security-iam-fundamentals",
                "mastery_delta": -10,
            },
            {
                "type": "insert_node",
                "node_id": "security-compliance-artifact",
                "after_node_id": "security-iam-fundamentals",
                "preferred_format": "text",
            },
        ],
    }


def test_extract_uses_first_recoverable_expected_tool() -> None:
    response = SimpleNamespace(
        content=[
            SimpleNamespace(type="text", text="Explicación adicional"),
            _tool_block(input={"operations": [{"type": "unknown"}]}),
            _tool_block(name="unknown_tool"),
            _tool_block(
                input={
                    "operations": [
                        {"type": "unknown"},
                        {
                            "type": "reinforce_node",
                            "node_id": "cloud-value-proposition",
                            "mastery_delta": -15,
                        },
                    ]
                }
            ),
            _tool_block(),
        ]
    )

    draft = _extract(response)

    assert [operation.type for operation in draft.operations] == [
        "reinforce_node"
    ]
    assert draft.operations[0].node_id == "cloud-value-proposition"
    assert draft.diagnosis
    assert draft.rationale


def test_extract_replaces_missing_or_unsafe_prose_with_safe_copy() -> None:
    sensitive_url = "https://attacker.example/private-response"
    response = SimpleNamespace(
        content=[
            _tool_block(
                input={
                    "rationale": f"Consulta {sensitive_url}",
                    "operations": [
                        {
                            "type": "reinforce_node",
                            "node_id": "cloud-value-proposition",
                            "mastery_delta": -15,
                        }
                    ],
                    "source_refs": [sensitive_url],
                }
            )
        ]
    )

    draft = _extract(response)

    assert draft.diagnosis
    assert draft.rationale
    assert "http" not in draft.diagnosis.lower()
    assert "http" not in draft.rationale.lower()
    assert sensitive_url not in draft.model_dump_json()


def test_extract_recovers_from_non_string_prose_and_discards_boolean_delta(
    caplog: pytest.LogCaptureFixture,
) -> None:
    response = SimpleNamespace(
        content=[
            _tool_block(
                input={
                    "diagnosis": {"unexpected": "shape"},
                    "rationale": ["unexpected", "shape"],
                    "operations": [
                        {
                            "type": "reinforce_node",
                            "node_id": "cloud-value-proposition",
                            "mastery_delta": True,
                        },
                        {
                            "type": "reinforce_node",
                            "node_id": "security-iam-fundamentals",
                            "mastery_delta": -10,
                        },
                    ],
                }
            )
        ]
    )

    draft = _extract(response)

    assert len(draft.operations) == 1
    assert draft.operations[0].node_id == "security-iam-fundamentals"
    assert draft.diagnosis
    assert draft.rationale
    assert "category=operation_discarded" in caplog.text


def test_extract_treats_none_content_as_response_rejection() -> None:
    with pytest.raises(claude_adapt.ProviderResponseRejected):
        _extract(SimpleNamespace(content=None))


@pytest.mark.parametrize(
    "content",
    [
        [],
        [_tool_block(name="unknown_tool")],
        [_tool_block(input={"diagnosis": "incomplete"})],
    ],
    ids=[
        "missing",
        "wrong-name",
        "invalid",
    ],
)
async def test_invalid_claude_output_degrades(content: list[Any]) -> None:
    settings = Settings(
        _env_file=None,
        demo_mode=False,
        anthropic_api_key="test-only-not-a-real-key",
    )
    outcome = await claude_adapt.generate_claude_adaptation(
        settings,
        _request(),
        load_blueprint(),
        load_source_catalog(),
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

    settings = Settings(
        _env_file=None,
        demo_mode=False,
        anthropic_api_key="test-only-not-a-real-key",
    )
    outcome = await claude_adapt.generate_claude_adaptation(
        settings,
        _request(),
        load_blueprint(),
        load_source_catalog(),
        client=SimpleNamespace(messages=RecoveringMessages()),
    )

    assert outcome.value == _draft()
    assert outcome.state is ProviderState.READY
    assert outcome.attempts == 2
    assert calls == 2


async def test_claude_does_not_retry_raw_client_value_error() -> None:
    calls = 0

    class BrokenMessages:
        async def create(self, **kwargs: Any) -> SimpleNamespace:
            nonlocal calls
            calls += 1
            raise ValueError("client-side failure is not a response rejection")

    settings = Settings(
        _env_file=None,
        demo_mode=False,
        anthropic_api_key="test-only-not-a-real-key",
    )
    outcome = await claude_adapt.generate_claude_adaptation(
        settings,
        _request(),
        load_blueprint(),
        load_source_catalog(),
        client=SimpleNamespace(messages=BrokenMessages()),
    )

    assert outcome.value is None
    assert outcome.reason == "error:ValueError"
    assert outcome.attempts == 1
    assert calls == 1


async def test_claude_timeout_is_not_retried() -> None:
    calls = 0

    class SlowMessages:
        async def create(self, **kwargs: Any) -> None:
            nonlocal calls
            calls += 1
            await asyncio.sleep(1)

    settings = Settings(
        _env_file=None,
        demo_mode=False,
        anthropic_api_key="test-only-not-a-real-key",
        timeouts=ProviderTimeouts(
            claude_adapt_warn_s=0.01,
            claude_adapt_hard_s=0.02,
        ),
    )
    outcome = await claude_adapt.generate_claude_adaptation(
        settings,
        _request(),
        load_blueprint(),
        load_source_catalog(),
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

    monkeypatch.setattr(minimax_adapt, "AsyncAnthropic", FakeOwnedClient)
    outcome = await minimax_adapt.generate_minimax_adaptation(
        _minimax_settings(),
        _request(),
        load_blueprint(),
        load_source_catalog(),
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


async def test_minimax_request_uses_compact_output_budget() -> None:
    messages = FakeMessages()
    outcome = await minimax_adapt.generate_minimax_adaptation(
        _minimax_settings(),
        _request(),
        load_blueprint(),
        load_source_catalog(),
        client=SimpleNamespace(messages=messages),
    )

    assert outcome.value == _draft()
    assert messages.calls[0]["max_tokens"] == 900


async def test_provider_deadline_caps_fit_frontend_window(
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

    monkeypatch.setattr(claude_adapt, "bounded_call", capture)
    monkeypatch.setattr(minimax_adapt, "bounded_call", capture)
    inputs = (_request(), load_blueprint(), load_source_catalog())
    messages = SimpleNamespace(messages=FakeMessages())

    await claude_adapt.generate_claude_adaptation(
        Settings(
            _env_file=None,
            demo_mode=False,
            anthropic_api_key="test-only-not-a-real-key",
        ),
        *inputs,
        client=messages,
    )
    await minimax_adapt.generate_minimax_adaptation(
        _minimax_settings(),
        *inputs,
        client=messages,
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
        (6.0, 25.0, True, (claude_adapt.ProviderResponseRejected,)),
        (5.0, 25.0, True, (minimax_adapt.ProviderResponseRejected,)),
    ]
