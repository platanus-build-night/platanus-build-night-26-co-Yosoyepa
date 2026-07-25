"""Integration tests for the real five-route CloudPath application."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient

from cloudpath_api.config import SessionBudget, Settings
from cloudpath_api.main import create_app
from cloudpath_api.session import (
    BudgetExceeded,
    BudgetKind,
    GlobalClaudeProfileBudget,
    GlobalClaudeProfileBudgetExceeded,
    GlobalMiniMaxProfileBudget,
    GlobalMiniMaxProfileBudgetExceeded,
    SESSION_HEADER,
    GlobalBudgetExceeded,
    GlobalVoiceBudget,
    SessionBudgetTracker,
)
from cloudpath_api.store import load_demo_attempt

ALLOWED_ORIGIN = "http://localhost:5173"
EXPECTED_PATHS = {
    "/api/health",
    "/api/voice/token",
    "/api/profile",
    "/api/lesson",
    "/api/adapt",
}


def test_openapi_contains_exactly_the_five_mvp_paths(client: TestClient) -> None:
    response = client.get("/openapi.json")

    assert response.status_code == 200
    assert set(response.json()["paths"]) == EXPECTED_PATHS


def test_real_app_runs_the_deterministic_judged_path(client: TestClient) -> None:
    profile = client.post("/api/profile", json={"transcript": "", "answers": []})
    assert profile.status_code == 200

    profile_body = profile.json()
    lesson = client.post(
        "/api/lesson",
        json={
            "profile": profile_body["profile"],
            "nodeId": "security-iam-vs-kms",
        },
    )
    assert lesson.status_code == 200

    attempt = load_demo_attempt().model_dump(mode="json", by_alias=True)
    adapted = client.post(
        "/api/adapt",
        json={
            "profile": profile_body["profile"],
            "routeVersion": profile_body["route"]["routeVersion"],
            "nodeIds": [node["id"] for node in profile_body["route"]["nodes"]],
            "attempts": [attempt],
        },
    )

    assert adapted.status_code == 200
    assert adapted.json()["decision"]["operations"]


def test_deterministic_routes_never_open_an_http_client(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    def explode(*args: Any, **kwargs: Any) -> None:
        raise AssertionError("the deterministic path must not open an HTTP client")

    monkeypatch.setattr(httpx, "AsyncClient", explode)

    assert client.get("/api/health").status_code == 200
    profile = client.post("/api/profile", json={"transcript": "", "answers": []})
    assert profile.status_code == 200
    assert (
        client.post(
            "/api/lesson",
            json={
                "profile": profile.json()["profile"],
                "nodeId": "security-iam-vs-kms",
            },
        ).status_code
        == 200
    )


def test_body_limit_counts_bytes_and_preserves_cors() -> None:
    settings = Settings(
        demo_mode=True,
        allowed_origins=[ALLOWED_ORIGIN],
        max_body_bytes=32,
    )
    app = create_app(settings)

    with TestClient(app) as client:
        response = client.post(
            "/api/profile",
            content=b"x" * 33,
            headers={
                "content-type": "application/json",
                "origin": ALLOWED_ORIGIN,
            },
        )

    assert response.status_code == 413
    assert response.json()["detail"]["code"] == "body_too_large"
    assert response.headers["access-control-allow-origin"] == ALLOWED_ORIGIN


def test_two_app_instances_do_not_share_voice_budgets() -> None:
    budget = SessionBudget(max_voice_sessions=1, max_voice_tokens_global=1)
    settings = Settings(
        demo_mode=True,
        allowed_origins=[ALLOWED_ORIGIN],
        budget=budget,
    )
    app_a = create_app(settings)
    app_b = create_app(settings)
    headers = {
        "origin": ALLOWED_ORIGIN,
        SESSION_HEADER: "same-browser-session",
    }

    with TestClient(app_a) as client_a, TestClient(app_b) as client_b:
        assert client_a.post("/api/voice/token", headers=headers).status_code == 200
        assert client_a.post("/api/voice/token", headers=headers).status_code == 429
        assert client_b.post("/api/voice/token", headers=headers).status_code == 200


def test_global_voice_cap_is_atomic_under_concurrency() -> None:
    budget = GlobalVoiceBudget(limit=7)

    def try_spend(_: int) -> bool:
        try:
            budget.spend()
        except GlobalBudgetExceeded:
            return False
        return True

    with ThreadPoolExecutor(max_workers=20) as pool:
        accepted = list(pool.map(try_spend, range(100)))

    assert sum(accepted) == 7
    assert budget.remaining() == 0


def test_same_session_claude_profile_cap_is_atomic_under_concurrency() -> None:
    tracker = SessionBudgetTracker(
        SessionBudget(max_claude_profile_calls=1)
    )

    def try_spend(_: int) -> bool:
        try:
            tracker.spend("same-session", BudgetKind.CLAUDE_PROFILE)
        except BudgetExceeded:
            return False
        return True

    with ThreadPoolExecutor(max_workers=20) as pool:
        accepted = list(pool.map(try_spend, range(100)))

    assert sum(accepted) == 1
    assert tracker.remaining("same-session", BudgetKind.CLAUDE_PROFILE) == 0


def test_global_claude_profile_cap_is_atomic_under_concurrency() -> None:
    budget = GlobalClaudeProfileBudget(limit=7)

    def try_spend(_: int) -> bool:
        try:
            budget.spend()
        except GlobalClaudeProfileBudgetExceeded:
            return False
        return True

    with ThreadPoolExecutor(max_workers=20) as pool:
        accepted = list(pool.map(try_spend, range(100)))

    assert sum(accepted) == 7
    assert budget.remaining() == 0


def test_same_session_minimax_profile_cap_is_atomic_under_concurrency() -> None:
    tracker = SessionBudgetTracker(SessionBudget(max_minimax_profile_calls=1))

    def try_spend(_: int) -> bool:
        try:
            tracker.spend("same-session", BudgetKind.MINIMAX_PROFILE)
        except BudgetExceeded:
            return False
        return True

    with ThreadPoolExecutor(max_workers=20) as pool:
        accepted = list(pool.map(try_spend, range(100)))

    assert sum(accepted) == 1
    assert tracker.remaining("same-session", BudgetKind.MINIMAX_PROFILE) == 0


def test_global_minimax_profile_cap_is_atomic_under_concurrency() -> None:
    budget = GlobalMiniMaxProfileBudget(limit=7)

    def try_spend(_: int) -> bool:
        try:
            budget.spend()
        except GlobalMiniMaxProfileBudgetExceeded:
            return False
        return True

    with ThreadPoolExecutor(max_workers=20) as pool:
        accepted = list(pool.map(try_spend, range(100)))

    assert sum(accepted) == 7
    assert budget.remaining() == 0


def test_existing_intervention_returns_a_stable_error(client: TestClient) -> None:
    profile = client.post("/api/profile", json={"transcript": "", "answers": []})
    attempt = load_demo_attempt().model_dump(mode="json", by_alias=True)
    node_ids = [node["id"] for node in profile.json()["route"]["nodes"]]
    node_ids.append("security-iam-vs-kms")

    response = client.post(
        "/api/adapt",
        json={
            "profile": profile.json()["profile"],
            "routeVersion": 2,
            "nodeIds": node_ids,
            "attempts": [attempt],
        },
    )

    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "duplicate_insert_node_id"
