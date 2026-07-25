"""Strict Claude route hydration and one-shot provider tests."""

from __future__ import annotations

import asyncio
from types import SimpleNamespace

import pytest

from cloudpath_api.config import ProviderTimeouts, Settings
from cloudpath_api.models import ProfileRequest
from cloudpath_api.providers import claude
from cloudpath_api.providers.claude import generate_claude_route_plan
from cloudpath_api.services.claude_route import (
    ClaudeRoutePlan,
    InvalidClaudeRoutePlan,
    hydrate_claude_route,
)
from cloudpath_api.services.profile import deterministic_profile
from cloudpath_api.store import load_blueprint, load_source_catalog


def _plan(ids: list[str] | None = None) -> ClaudeRoutePlan:
    nodes = load_blueprint().nodes[:6]
    return ClaudeRoutePlan(
        goal_summary="Aprobar CLF-C02",
        strengths=[],
        gaps=["security_and_compliance"],
        ordered_node_ids=ids or [node.id for node in nodes],
        preferred_format_by_node={},
    )


def test_hydrates_six_known_unique_nodes() -> None:
    plan = _plan()
    route = hydrate_claude_route(
        plan,
        deterministic_profile(ProfileRequest()),
        load_blueprint(),
        load_source_catalog(),
    )
    assert [node.id for node in route.nodes] == plan.ordered_node_ids
    assert route.active_node_id == plan.ordered_node_ids[0]
    assert route.nodes[0].status.value == "in_progress"


@pytest.mark.parametrize(
    "ids",
    [
        ["unknown-node"] * 6,
        ["cloud-value-proposition"] * 6,
    ],
)
def test_rejects_unknown_or_duplicate_nodes(ids: list[str]) -> None:
    with pytest.raises(InvalidClaudeRoutePlan):
        hydrate_claude_route(
            _plan(ids),
            deterministic_profile(ProfileRequest()),
            load_blueprint(),
            load_source_catalog(),
        )


def test_rejects_missing_prerequisite() -> None:
    ids = [node.id for node in load_blueprint().nodes[1:7]]
    with pytest.raises(InvalidClaudeRoutePlan, match="prerequisite"):
        hydrate_claude_route(
            _plan(ids),
            deterministic_profile(ProfileRequest()),
            load_blueprint(),
            load_source_catalog(),
        )


class FakeMessages:
    def __init__(self, plan: ClaudeRoutePlan) -> None:
        self.plan = plan
        self.calls: list[dict] = []

    async def create(self, **kwargs):
        self.calls.append(kwargs)
        return SimpleNamespace(
            content=[
                SimpleNamespace(
                    type="tool_use",
                    name=claude.SUBMIT_ROUTE_PLAN_TOOL,
                    input=self.plan.model_dump(mode="json"),
                )
            ]
        )


async def test_provider_uses_one_structured_request(
    live_settings: Settings,
) -> None:
    messages = FakeMessages(_plan())
    client = SimpleNamespace(messages=messages)
    outcome = await generate_claude_route_plan(
        live_settings,
        ProfileRequest(),
        load_blueprint(),
        client=client,
    )
    assert outcome.value == _plan()
    assert outcome.attempts == 1
    assert len(messages.calls) == 1
    call = messages.calls[0]
    assert call["tools"][0]["input_schema"] == ClaudeRoutePlan.model_json_schema()
    assert call["tool_choice"] == {
        "type": "tool",
        "name": "submit_route_plan",
        "disable_parallel_tool_use": True,
    }


async def test_provider_timeout_is_not_retried(live_settings: Settings) -> None:
    calls = 0

    class SlowMessages:
        async def create(self, **kwargs):
            nonlocal calls
            calls += 1
            await asyncio.sleep(1)

    settings = live_settings.model_copy(
        update={
            "timeouts": ProviderTimeouts(
                claude_warn_s=0.01,
                claude_hard_s=0.02,
            )
        }
    )
    outcome = await generate_claude_route_plan(
        settings,
        ProfileRequest(),
        load_blueprint(),
        client=SimpleNamespace(messages=SlowMessages()),
    )
    assert outcome.value is None
    assert outcome.attempts == 1
    assert calls == 1
