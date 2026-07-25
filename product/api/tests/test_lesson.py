"""Tests for the deterministic `POST /api/lesson` route.

Local app around the lesson router only (`main.py` is lead-owned). The lesson
comes from checked-in fixtures plus the curated AWS source catalog, so these
tests prove the judged micro-lesson works with no credentials and no outbound
calls.
"""

from __future__ import annotations

from urllib.parse import urlparse

from fastapi import FastAPI
from fastapi.testclient import TestClient

from cloudpath_api.routes.lesson import router
from cloudpath_api.store import load_demo_profile


def _client() -> TestClient:
    app = FastAPI()
    app.include_router(router, prefix="/api")
    return TestClient(app)


def _demo_profile_json() -> dict:
    return load_demo_profile().model_dump(mode="json", by_alias=True)


def test_iam_vs_kms_lesson_returns_official_aws_sources() -> None:
    response = _client().post(
        "/api/lesson",
        json={"profile": _demo_profile_json(), "nodeId": "security-iam-vs-kms"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["source"] == "local_catalog"
    assert body["degraded"] is True

    lesson = body["lesson"]
    assert lesson["nodeId"] == "security-iam-vs-kms"
    assert lesson["question"]["options"]
    refs = lesson["sourceRefs"]
    assert refs
    for ref in refs:
        host = urlparse(ref["url"]).hostname or ""
        assert host.endswith("amazon.com")
    # Fixture and catalog overlap; the response must deduplicate by URL.
    urls = [ref["url"] for ref in refs]
    assert len(urls) == len(set(urls))


def test_iam_fundamentals_precedes_the_corrective_lesson() -> None:
    response = _client().post(
        "/api/lesson",
        json={
            "profile": _demo_profile_json(),
            "nodeId": "security-iam-fundamentals",
        },
    )

    assert response.status_code == 200
    lesson = response.json()["lesson"]
    assert lesson["nodeId"] == "security-iam-fundamentals"
    assert "usuarios" in lesson["content"].lower()
    assert "kms" not in lesson["title"].lower()
    assert lesson["question"]["correctOptionIndex"] == 1


def test_unknown_node_returns_structured_404() -> None:
    response = _client().post(
        "/api/lesson",
        json={"profile": _demo_profile_json(), "nodeId": "quantum-computing-braket"},
    )

    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "lesson_not_found"
    assert response.json()["detail"]["nodeId"] == "quantum-computing-braket"
