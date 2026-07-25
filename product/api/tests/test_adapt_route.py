"""Tests for the deterministic `POST /api/adapt` route and the demo path.

The app under test mounts only the three deterministic routers owned by this
slice (`main.py` is lead-owned). The full judged path — profile, lesson, then
adaptation after a high-confidence wrong answer — must run end to end with no
credentials and no outbound calls.
"""

from __future__ import annotations

import logging
from collections.abc import Callable

from fastapi import FastAPI
from fastapi.testclient import TestClient

from cloudpath_api.config import SessionBudget, Settings
from cloudpath_api.deps import install_app_state
from cloudpath_api.models import ProviderState
from cloudpath_api.providers.base import ProviderOutcome
from cloudpath_api.providers.claude_adapt import (
    AdaptationDraft,
    InsertNodeDraft,
    ReinforceNodeDraft,
)
from cloudpath_api.routes import adapt as adapt_route_module
from cloudpath_api.routes.lesson import router as lesson_router
from cloudpath_api.routes.profile import router as profile_router
from cloudpath_api.store import (
    load_blueprint,
    load_demo_attempt,
    load_demo_profile,
    load_demo_route,
)


def _client(
    settings: Settings | None = None,
    claude_planner: Callable | None = None,
    minimax_planner: Callable | None = None,
) -> TestClient:
    app = FastAPI()
    install_app_state(
        app,
        settings or Settings(_env_file=None, demo_mode=True),
    )
    for router in (profile_router, lesson_router, adapt_route_module.router):
        app.include_router(router, prefix="/api")
    if claude_planner is not None:
        app.dependency_overrides[
            adapt_route_module.get_claude_adaptation_planner
        ] = lambda: claude_planner
    if minimax_planner is not None:
        app.dependency_overrides[
            adapt_route_module.get_minimax_adaptation_planner
        ] = lambda: minimax_planner
    return TestClient(app)


def _adapt_payload() -> dict:
    route = load_demo_route()
    return {
        "profile": load_demo_profile().model_dump(mode="json", by_alias=True),
        "routeVersion": route.route_version,
        "nodeIds": [node.id for node in route.nodes],
        "attempts": [
            load_demo_attempt().model_dump(mode="json", by_alias=True)
        ],
    }


def _draft() -> AdaptationDraft:
    return AdaptationDraft(
        diagnosis="Conviene reforzar identidad y cumplimiento.",
        rationale="La evidencia muestra una confusión conceptual específica.",
        operations=[
            ReinforceNodeDraft(
                type="reinforce_node",
                node_id="security-iam-fundamentals",
                mastery_delta=-10,
            ),
            InsertNodeDraft(
                type="insert_node",
                node_id="security-compliance-artifact",
                after_node_id="security-iam-fundamentals",
                preferred_format="text",
            ),
        ],
    )


def _outcome(value: AdaptationDraft | None) -> ProviderOutcome[AdaptationDraft]:
    return ProviderOutcome(
        value=value,
        state=ProviderState.READY if value is not None else ProviderState.UNAVAILABLE,
        duration_s=0.01,
        attempts=1,
    )


def test_demo_path_returns_profile_lesson_and_intervention() -> None:
    client = _client()

    profile = client.post("/api/profile", json={"transcript": "", "answers": []})
    assert profile.status_code == 200
    assert 6 <= len(profile.json()["route"]["nodes"]) <= 10
    assert profile.json()["source"] == "deterministic"

    lesson = client.post(
        "/api/lesson",
        json={
            "profile": profile.json()["profile"],
            "nodeId": "security-iam-vs-kms",
        },
    )
    assert lesson.status_code == 200
    assert lesson.json()["lesson"]["sourceRefs"]

    attempt = load_demo_attempt().model_dump(mode="json", by_alias=True)
    adapted = client.post(
        "/api/adapt",
        json={
            "profile": profile.json()["profile"],
            "routeVersion": 1,
            "nodeIds": [node["id"] for node in profile.json()["route"]["nodes"]],
            "attempts": [attempt],
        },
    )
    assert adapted.status_code == 200
    body = adapted.json()
    assert body["source"] == "deterministic"
    assert body["degraded"] is True
    assert body["decision"]["requestRouteVersion"] == 1

    operations = body["decision"]["operations"]
    operation_types = [operation["type"] for operation in operations]
    assert "insert_node" in operation_types
    assert "reinforce_node" in operation_types
    inserted = next(op for op in operations if op["type"] == "insert_node")
    assert inserted["node"]["id"] == "security-iam-vs-kms"
    assert inserted["afterNodeId"] == attempt["nodeId"]
    # The judged case is a wrong answer with high confidence: -15 mastery.
    reinforced = next(op for op in operations if op["type"] == "reinforce_node")
    assert reinforced["masteryDelta"] == -15
    # The explanation must carry an official AWS source.
    hosts = {
        ref["url"].split("/")[2] for ref in body["decision"]["sourceRefs"]
    }
    assert hosts and all(host.endswith("amazon.com") for host in hosts)


def test_adapt_is_stateless_and_repeatable() -> None:
    client = _client()
    profile = client.post("/api/profile", json={"transcript": "", "answers": []})
    attempt = load_demo_attempt().model_dump(mode="json", by_alias=True)
    payload = {
        "profile": profile.json()["profile"],
        "routeVersion": 1,
        "nodeIds": [node["id"] for node in profile.json()["route"]["nodes"]],
        "attempts": [attempt],
    }

    first = client.post("/api/adapt", json=payload)
    second = client.post("/api/adapt", json=payload)

    assert first.status_code == 200
    assert first.json() == second.json()


def test_attempt_outside_the_declared_route_is_rejected() -> None:
    client = _client()
    profile = client.post("/api/profile", json={"transcript": "", "answers": []})
    attempt = load_demo_attempt().model_dump(mode="json", by_alias=True)
    # The attempt targets a node the caller did not include in `nodeIds`.
    response = client.post(
        "/api/adapt",
        json={
            "profile": profile.json()["profile"],
            "routeVersion": 1,
            "nodeIds": ["cloud-value-proposition"],
            "attempts": [attempt],
        },
    )

    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "unknown_node_id"


def test_claude_draft_is_hydrated_from_blueprint_and_catalog() -> None:
    async def planner(*args):
        return _outcome(_draft())

    settings = Settings(
        _env_file=None,
        demo_mode=False,
        anthropic_api_key="test-only-not-a-real-key",
        minimax_api_key=None,
    )
    response = _client(settings, planner).post(
        "/api/adapt",
        headers={"x-cloudpath-session": "adapt-session"},
        json=_adapt_payload(),
    )

    assert response.status_code == 200
    body = response.json()
    assert body["source"] == "claude"
    assert body["degraded"] is False
    inserted = next(
        operation
        for operation in body["decision"]["operations"]
        if operation["type"] == "insert_node"
    )
    canonical = next(
        node
        for node in load_blueprint().nodes
        if node.id == "security-compliance-artifact"
    )
    assert inserted["node"]["title"] == canonical.title
    assert inserted["node"]["durationMinutes"] == canonical.duration_minutes
    assert inserted["node"]["mastery"] == 0
    assert inserted["node"]["sourceRefs"]
    assert body["decision"]["sourceRefs"]


def test_invalid_claude_draft_falls_back_to_minimax() -> None:
    calls: list[str] = []
    invalid = _draft().model_copy(
        update={
            "operations": [
                InsertNodeDraft(
                    type="insert_node",
                    node_id="security-iam-fundamentals",
                    after_node_id="security-iam-fundamentals",
                )
            ]
        }
    )

    async def claude_planner(*args):
        calls.append("claude")
        return _outcome(invalid)

    async def minimax_planner(*args):
        calls.append("minimax")
        return _outcome(_draft())

    settings = Settings(
        _env_file=None,
        demo_mode=False,
        anthropic_api_key="test-only-not-a-real-key",
        minimax_api_key="test-only-not-a-real-key",
    )
    body = _client(settings, claude_planner, minimax_planner).post(
        "/api/adapt",
        headers={"x-cloudpath-session": "adapt-session"},
        json=_adapt_payload(),
    ).json()

    assert calls == ["claude", "minimax"]
    assert body["source"] == "minimax"
    assert body["degraded"] is False


def test_partially_invalid_claude_draft_keeps_safe_operation(caplog) -> None:
    sensitive = "SECRETO-del-aprendiz-no-debe-aparecer"
    discarded_node_id = "security-compliance-artifact"
    partial = AdaptationDraft(
        diagnosis=sensitive,
        rationale="Otra explicación sensible que tampoco debe registrarse.",
        operations=[
            ReinforceNodeDraft(
                type="reinforce_node",
                node_id="security-iam-fundamentals",
                mastery_delta=-10,
            ),
            ReinforceNodeDraft(
                type="reinforce_node",
                # This canonical node is not part of the declared route.
                node_id=discarded_node_id,
                mastery_delta=-7,
            ),
        ],
    )

    async def planner(*args):
        return _outcome(partial)

    settings = Settings(
        _env_file=None,
        demo_mode=False,
        anthropic_api_key="test-only-not-a-real-key",
    )
    with caplog.at_level(logging.WARNING, logger="cloudpath.adapt"):
        response = _client(settings, planner).post(
            "/api/adapt",
            headers={"x-cloudpath-session": "adapt-partial-session"},
            json=_adapt_payload(),
        )

    assert response.status_code == 200
    body = response.json()
    assert body["source"] == "claude"
    assert body["degraded"] is False
    assert body["decision"]["operations"] == [
        {
            "type": "reinforce_node",
            "nodeId": "security-iam-fundamentals",
            "masteryDelta": -10,
        }
    ]
    assert sensitive not in body["decision"]["diagnosis"]
    assert partial.rationale not in body["decision"]["rationale"]
    assert load_demo_attempt().node_id in body["decision"]["diagnosis"]
    assert "security-iam-fundamentals" in body["decision"]["rationale"]
    assert discarded_node_id not in body["decision"]["diagnosis"]
    assert discarded_node_id not in body["decision"]["rationale"]
    assert "provider=claude" in caplog.text
    assert "category=reinforce_unknown_node" in caplog.text
    assert (
        "category=invalid_operations_discarded accepted=1 rejected=1"
        in caplog.text
    )
    assert sensitive not in caplog.text
    assert partial.rationale not in caplog.text
    assert discarded_node_id not in caplog.text


def test_fully_invalid_draft_logs_safe_category_and_tries_minimax(
    caplog,
) -> None:
    sensitive = "RESPUESTA-PRIVADA-NO-REGISTRAR"
    invalid = AdaptationDraft(
        diagnosis=sensitive,
        rationale="Texto privado de razonamiento.",
        operations=[
            ReinforceNodeDraft(
                type="reinforce_node",
                node_id="security-compliance-artifact",
                mastery_delta=-10,
            )
        ],
    )
    calls: list[str] = []

    async def claude_planner(*args):
        calls.append("claude")
        return _outcome(invalid)

    async def minimax_planner(*args):
        calls.append("minimax")
        return _outcome(_draft())

    settings = Settings(
        _env_file=None,
        demo_mode=False,
        anthropic_api_key="test-only-not-a-real-key",
        minimax_api_key="test-only-not-a-real-key",
    )
    with caplog.at_level(logging.WARNING, logger="cloudpath.adapt"):
        response = _client(settings, claude_planner, minimax_planner).post(
            "/api/adapt",
            headers={"x-cloudpath-session": "adapt-invalid-session"},
            json=_adapt_payload(),
        )

    assert response.status_code == 200
    assert calls == ["claude", "minimax"]
    assert response.json()["source"] == "minimax"
    assert response.json()["degraded"] is False
    assert "provider=claude" in caplog.text
    assert "category=reinforce_unknown_node" in caplog.text
    assert "category=no_valid_operations" in caplog.text
    assert sensitive not in caplog.text
    assert invalid.rationale not in caplog.text


def test_exhausted_adaptation_budget_returns_deterministic_200() -> None:
    calls = 0

    async def planner(*args):
        nonlocal calls
        calls += 1
        return _outcome(_draft())

    settings = Settings(
        _env_file=None,
        demo_mode=False,
        anthropic_api_key="test-only-not-a-real-key",
        minimax_api_key="test-only-not-a-real-key",
        budget=SessionBudget(
            max_claude_adapt_calls=0,
            max_minimax_adapt_calls=0,
        ),
    )
    response = _client(settings, planner, planner).post(
        "/api/adapt",
        headers={"x-cloudpath-session": "adapt-session"},
        json=_adapt_payload(),
    )

    assert response.status_code == 200
    assert response.json()["source"] == "deterministic"
    assert response.json()["degraded"] is True
    assert calls == 0


def test_exhausted_claude_adapt_budget_still_tries_minimax() -> None:
    calls: list[str] = []

    async def claude_planner(*args):
        calls.append("claude")
        return _outcome(None)

    async def minimax_planner(*args):
        calls.append("minimax")
        return _outcome(_draft())

    settings = Settings(
        _env_file=None,
        demo_mode=False,
        anthropic_api_key="test-only-not-a-real-key",
        minimax_api_key="test-only-not-a-real-key",
        budget=SessionBudget(
            max_claude_adapt_calls=0,
            max_minimax_adapt_calls=1,
        ),
    )
    response = _client(settings, claude_planner, minimax_planner).post(
        "/api/adapt",
        headers={"x-cloudpath-session": "adapt-session"},
        json=_adapt_payload(),
    )

    assert response.status_code == 200
    assert response.json()["source"] == "minimax"
    assert response.json()["degraded"] is False
    assert calls == ["minimax"]


def test_live_provider_can_adapt_when_fixed_fallback_node_already_exists() -> None:
    async def planner(*args):
        return _outcome(
            AdaptationDraft(
                diagnosis="El nodo ya existe y solo necesita refuerzo.",
                rationale="La adaptación evita insertar contenido duplicado.",
                operations=[
                    ReinforceNodeDraft(
                        type="reinforce_node",
                        node_id="security-iam-fundamentals",
                        mastery_delta=-8,
                    )
                ],
            )
        )

    payload = _adapt_payload()
    payload["nodeIds"].append("security-iam-vs-kms")
    settings = Settings(
        _env_file=None,
        demo_mode=False,
        anthropic_api_key="test-only-not-a-real-key",
    )
    response = _client(settings, planner).post(
        "/api/adapt",
        headers={"x-cloudpath-session": "adapt-existing-session"},
        json=payload,
    )

    assert response.status_code == 200
    assert response.json()["source"] == "claude"
