"""Tests for the deterministic `POST /api/profile` route.

The app under test is a local FastAPI instance mounting only the profile
router: `main.py` and `feature_routers()` belong to the lead, so these tests
must not depend on them. Everything runs without credentials or outbound
calls — the deterministic path is the demo fallback and must never break.
"""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.testclient import TestClient

from cloudpath_api.routes.profile import router
from cloudpath_api.store import load_demo_profile


def _client() -> TestClient:
    app = FastAPI()
    app.include_router(router, prefix="/api")
    return TestClient(app)


def test_no_answers_returns_demo_profile_and_route() -> None:
    response = _client().post("/api/profile", json={"transcript": "", "answers": []})

    assert response.status_code == 200
    body = response.json()
    assert body["source"] == "deterministic"
    assert body["degraded"] is True
    assert 6 <= len(body["route"]["nodes"]) <= 10
    assert body["route"]["routeVersion"] == 1
    demo = load_demo_profile()
    assert body["profile"]["goal"] == demo.goal
    assert body["profile"]["weeklyMinutes"] == demo.weekly_minutes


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
    assert profile["goal"] == "Aprobar el CLF-C02 en agosto"
    assert profile["weeklyMinutes"] == 240
    assert profile["experienceLevel"] == "intermediate"
    assert profile["preferredFormats"] == ["practice", "video"]
    # The first preferred format personalizes every node's delivery format.
    assert {node["format"] for node in response.json()["route"]["nodes"]} == {"practice"}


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
