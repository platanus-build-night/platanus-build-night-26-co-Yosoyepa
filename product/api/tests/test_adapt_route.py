"""Tests for the deterministic `POST /api/adapt` route and the demo path.

The app under test mounts only the three deterministic routers owned by this
slice (`main.py` is lead-owned). The full judged path — profile, lesson, then
adaptation after a high-confidence wrong answer — must run end to end with no
credentials and no outbound calls.
"""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.testclient import TestClient

from cloudpath_api.config import Settings
from cloudpath_api.deps import install_app_state
from cloudpath_api.routes.adapt import router as adapt_router
from cloudpath_api.routes.lesson import router as lesson_router
from cloudpath_api.routes.profile import router as profile_router
from cloudpath_api.store import load_demo_attempt


def _client() -> TestClient:
    app = FastAPI()
    install_app_state(app, Settings(_env_file=None, demo_mode=True))
    for router in (profile_router, lesson_router, adapt_router):
        app.include_router(router, prefix="/api")
    return TestClient(app)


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
