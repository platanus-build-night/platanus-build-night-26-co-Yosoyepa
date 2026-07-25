"""Endpoint tests for Claude-enriched profile creation and its fallback."""

from __future__ import annotations

from collections.abc import Callable

from fastapi import FastAPI
from fastapi.testclient import TestClient

from cloudpath_api.config import SessionBudget, Settings
from cloudpath_api.deps import install_app_state
from cloudpath_api.models import ProfileRequest, ProviderState
from cloudpath_api.providers.base import ProviderOutcome
from cloudpath_api.routes import profile as profile_route
from cloudpath_api.services.claude_route import ClaudeRoutePlan
from cloudpath_api.store import load_blueprint, load_demo_profile


def _valid_plan() -> ClaudeRoutePlan:
    nodes = load_blueprint().nodes[:6]
    return ClaudeRoutePlan(
        goal_summary="Aprobar CLF-C02 con práctica",
        strengths=[],
        gaps=["security_and_compliance"],
        ordered_node_ids=[node.id for node in nodes],
        preferred_format_by_node={node.id: node.formats[0] for node in nodes},
    )


def _client(
    settings: Settings | None = None,
    planner: Callable | None = None,
    minimax_planner: Callable | None = None,
) -> TestClient:
    app = FastAPI()
    app.include_router(profile_route.router, prefix="/api")
    install_app_state(
        app,
        settings
        or Settings(
            demo_mode=True,
            anthropic_api_key=None,
            gemini_api_key=None,
        ),
    )
    if planner is not None:
        app.dependency_overrides[profile_route.get_route_planner] = lambda: planner
    if minimax_planner is not None:
        app.dependency_overrides[profile_route.get_minimax_route_planner] = (
            lambda: minimax_planner
        )
    return TestClient(app)


def _post(client: TestClient, *, session_id: str = "profile-session"):
    return client.post(
        "/api/profile",
        headers={"x-cloudpath-session": session_id},
        json={"transcript": "", "answers": []},
    )


def test_no_answers_returns_demo_profile_and_route() -> None:
    response = _post(_client())
    assert response.status_code == 200
    body = response.json()
    assert body["source"] == "deterministic"
    assert body["degraded"] is True
    assert 6 <= len(body["route"]["nodes"]) <= 10
    demo = load_demo_profile()
    assert body["profile"]["goal"] == demo.goal


def test_explicit_written_answers_are_parsed() -> None:
    response = _client().post(
        "/api/profile",
        json={
            "transcript": "",
            "answers": [
                {"questionId": "goal", "answer": "Aprobar el CLF-C02 en agosto"},
                {"questionId": "weekly_minutes", "answer": "240"},
                {"questionId": "experience_level", "answer": "intermediate"},
                {"questionId": "preferred_formats", "answer": "practice,video"},
            ],
        },
    )
    assert response.status_code == 200
    profile = response.json()["profile"]
    assert profile["weeklyMinutes"] == 240
    assert profile["preferredFormats"] == ["practice", "video"]


def test_invalid_answer_values_fall_back_instead_of_failing() -> None:
    response = _client().post(
        "/api/profile",
        json={
            "answers": [
                {"questionId": "weekly_minutes", "answer": "no lo sé"},
                {"questionId": "experience_level", "answer": "expertísimo"},
                {"questionId": "preferred_formats", "answer": "podcast,tiktok"},
            ]
        },
    )
    assert response.status_code == 200
    profile = response.json()["profile"]
    assert profile["weeklyMinutes"] == 120
    assert profile["experienceLevel"] == "beginner"
    assert profile["preferredFormats"] == ["video", "practice"]


def test_weekly_minutes_is_clamped_to_contract_bounds() -> None:
    response = _client().post(
        "/api/profile",
        json={"answers": [{"questionId": "weekly_minutes", "answer": "99999"}]},
    )
    assert response.status_code == 200
    assert response.json()["profile"]["weeklyMinutes"] == 1200


def test_valid_planner_returns_claude_route(live_settings: Settings) -> None:
    async def planner(*args):
        return ProviderOutcome(
            state=ProviderState.READY,
            value=_valid_plan(),
            attempts=1,
            duration_s=0.012,
        )

    body = _post(_client(live_settings, planner)).json()
    assert body["source"] == "claude"
    assert body["degraded"] is False
    assert len(body["route"]["nodes"]) == 6


def test_valid_claude_route_never_calls_minimax(live_settings: Settings) -> None:
    calls = {"claude": 0, "minimax": 0}

    async def claude_planner(*args):
        calls["claude"] += 1
        return ProviderOutcome(
            state=ProviderState.READY,
            value=_valid_plan(),
            attempts=1,
            duration_s=0.01,
        )

    async def minimax_planner(*args):
        calls["minimax"] += 1
        raise AssertionError("MiniMax must not run after a usable Claude plan")

    settings = live_settings.model_copy(
        update={"minimax_api_key": "test-only-not-a-real-key"}
    )
    body = _post(_client(settings, claude_planner, minimax_planner)).json()

    assert body["source"] == "claude"
    assert calls == {"claude": 1, "minimax": 0}


def test_claude_failure_uses_minimax(live_settings: Settings) -> None:
    async def claude_planner(*args):
        return ProviderOutcome(
            state=ProviderState.UNAVAILABLE,
            value=None,
            attempts=1,
            duration_s=0.01,
            reason="error:RateLimitError",
        )

    async def minimax_planner(*args):
        return ProviderOutcome(
            state=ProviderState.READY,
            value=_valid_plan(),
            attempts=1,
            duration_s=0.01,
        )

    settings = live_settings.model_copy(
        update={"minimax_api_key": "test-only-not-a-real-key"}
    )
    body = _post(_client(settings, claude_planner, minimax_planner)).json()

    assert body["source"] == "minimax"
    assert body["degraded"] is False
    assert len(body["route"]["nodes"]) == 6


def test_invalid_claude_hydration_uses_minimax(live_settings: Settings) -> None:
    invalid = _valid_plan().model_copy(
        update={"ordered_node_ids": ["cloud-value-proposition"] * 6}
    )

    async def claude_planner(*args):
        return ProviderOutcome(
            state=ProviderState.READY,
            value=invalid,
            attempts=1,
            duration_s=0.01,
        )

    async def minimax_planner(*args):
        return ProviderOutcome(
            state=ProviderState.READY,
            value=_valid_plan(),
            attempts=1,
            duration_s=0.01,
        )

    settings = live_settings.model_copy(
        update={"minimax_api_key": "test-only-not-a-real-key"}
    )
    body = _post(_client(settings, claude_planner, minimax_planner)).json()

    assert body["source"] == "minimax"


def test_both_provider_failures_use_deterministic_route(
    live_settings: Settings,
) -> None:
    calls = {"claude": 0, "minimax": 0}

    async def failed(provider: str):
        calls[provider] += 1
        return ProviderOutcome(
            state=ProviderState.UNAVAILABLE,
            value=None,
            attempts=1,
            duration_s=0.01,
            reason="error:ProviderError",
        )

    async def claude_planner(*args):
        return await failed("claude")

    async def minimax_planner(*args):
        return await failed("minimax")

    settings = live_settings.model_copy(
        update={"minimax_api_key": "test-only-not-a-real-key"}
    )
    body = _post(_client(settings, claude_planner, minimax_planner)).json()

    assert body["source"] == "deterministic"
    assert body["degraded"] is True
    assert calls == {"claude": 1, "minimax": 1}


def test_invalid_minimax_hydration_uses_deterministic_route(
    live_settings: Settings,
) -> None:
    invalid = _valid_plan().model_copy(
        update={"ordered_node_ids": ["cloud-value-proposition"] * 6}
    )

    async def claude_planner(*args):
        return ProviderOutcome(
            state=ProviderState.UNAVAILABLE,
            value=None,
            attempts=1,
            duration_s=0.01,
        )

    async def minimax_planner(*args):
        return ProviderOutcome(
            state=ProviderState.READY,
            value=invalid,
            attempts=1,
            duration_s=0.01,
        )

    settings = live_settings.model_copy(
        update={"minimax_api_key": "test-only-not-a-real-key"}
    )
    body = _post(_client(settings, claude_planner, minimax_planner)).json()

    assert body["source"] == "deterministic"
    assert body["degraded"] is True


def test_minimax_can_run_when_claude_is_not_configured(
    live_settings: Settings,
) -> None:
    calls = 0

    async def minimax_planner(*args):
        nonlocal calls
        calls += 1
        return ProviderOutcome(
            state=ProviderState.READY,
            value=_valid_plan(),
            attempts=1,
            duration_s=0.01,
        )

    settings = live_settings.model_copy(
        update={
            "anthropic_api_key": None,
            "minimax_api_key": "test-only-not-a-real-key",
        }
    )
    body = _post(_client(settings, minimax_planner=minimax_planner)).json()

    assert body["source"] == "minimax"
    assert calls == 1


def test_invalid_plan_degrades(live_settings: Settings) -> None:
    invalid = _valid_plan().model_copy(
        update={"ordered_node_ids": ["cloud-value-proposition"] * 6}
    )

    async def planner(*args):
        return ProviderOutcome(
            state=ProviderState.READY,
            value=invalid,
            attempts=1,
            duration_s=0.01,
        )

    body = _post(_client(live_settings, planner)).json()
    assert body["source"] == "deterministic"
    assert body["degraded"] is True


def test_profile_claude_budget_is_exactly_once_and_degrades(
    live_settings: Settings,
) -> None:
    calls = 0

    async def planner(*args):
        nonlocal calls
        calls += 1
        return ProviderOutcome(
            state=ProviderState.READY,
            value=_valid_plan(),
            attempts=1,
            duration_s=0.01,
        )

    settings = live_settings.model_copy(
        update={"budget": SessionBudget(max_claude_profile_calls=1)}
    )
    client = _client(settings, planner)
    first = _post(client)
    second = _post(client)

    assert first.json()["source"] == "claude"
    assert second.status_code == 200
    assert second.json()["source"] == "deterministic"
    assert calls == 1


def test_profile_minimax_budget_is_exactly_once_and_degrades(
    live_settings: Settings,
) -> None:
    calls = 0

    async def minimax_planner(*args):
        nonlocal calls
        calls += 1
        return ProviderOutcome(
            state=ProviderState.READY,
            value=_valid_plan(),
            attempts=1,
            duration_s=0.01,
        )

    settings = live_settings.model_copy(
        update={
            "anthropic_api_key": None,
            "minimax_api_key": "test-only-not-a-real-key",
            "budget": SessionBudget(max_minimax_profile_calls=1),
        }
    )
    client = _client(settings, minimax_planner=minimax_planner)

    first = _post(client)
    second = _post(client)

    assert first.json()["source"] == "minimax"
    assert second.status_code == 200
    assert second.json()["source"] == "deterministic"
    assert calls == 1


def test_global_profile_budget_holds_when_session_ids_rotate(
    live_settings: Settings,
) -> None:
    calls = 0

    async def planner(*args):
        nonlocal calls
        calls += 1
        return ProviderOutcome(
            state=ProviderState.READY,
            value=_valid_plan(),
            attempts=1,
            duration_s=0.01,
        )

    settings = live_settings.model_copy(
        update={
            "budget": SessionBudget(
                max_claude_profile_calls=1,
                max_claude_profile_calls_global=1,
            )
        }
    )
    client = _client(settings, planner)

    first = _post(client, session_id="rotating-a")
    second = _post(client, session_id="rotating-b")

    assert first.json()["source"] == "claude"
    assert second.status_code == 200
    assert second.json()["source"] == "deterministic"
    assert calls == 1


def test_global_minimax_budget_holds_when_session_ids_rotate(
    live_settings: Settings,
) -> None:
    calls = 0

    async def minimax_planner(*args):
        nonlocal calls
        calls += 1
        return ProviderOutcome(
            state=ProviderState.READY,
            value=_valid_plan(),
            attempts=1,
            duration_s=0.01,
        )

    settings = live_settings.model_copy(
        update={
            "anthropic_api_key": None,
            "minimax_api_key": "test-only-not-a-real-key",
            "budget": SessionBudget(
                max_minimax_profile_calls=1,
                max_minimax_profile_calls_global=1,
            ),
        }
    )
    client = _client(settings, minimax_planner=minimax_planner)

    first = _post(client, session_id="minimax-rotating-a")
    second = _post(client, session_id="minimax-rotating-b")

    assert first.json()["source"] == "minimax"
    assert second.status_code == 200
    assert second.json()["source"] == "deterministic"
    assert calls == 1
