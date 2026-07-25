"""Endpoint tests for dynamic lessons and their deterministic fallback."""

from __future__ import annotations

from collections.abc import Callable
from urllib.parse import urlparse

from fastapi import FastAPI
from fastapi.testclient import TestClient

from cloudpath_api.config import SessionBudget, Settings
from cloudpath_api.deps import install_app_state
from cloudpath_api.models import AssessmentQuestion, ProviderState
from cloudpath_api.providers.base import ProviderOutcome
from cloudpath_api.providers.claude_lesson import LessonDraft
from cloudpath_api.routes import lesson as lesson_route
from cloudpath_api.store import (
    load_blueprint,
    load_demo_profile,
    load_source_catalog,
)


def _client(
    settings: Settings | None = None,
    claude_planner: Callable | None = None,
    minimax_planner: Callable | None = None,
) -> TestClient:
    app = FastAPI()
    app.include_router(lesson_route.router, prefix="/api")
    install_app_state(
        app,
        settings
        or Settings(
            _env_file=None,
            demo_mode=True,
            anthropic_api_key=None,
            minimax_api_key=None,
            gemini_api_key=None,
        ),
    )
    if claude_planner is not None:
        app.dependency_overrides[lesson_route.get_claude_lesson_planner] = (
            lambda: claude_planner
        )
    if minimax_planner is not None:
        app.dependency_overrides[lesson_route.get_minimax_lesson_planner] = (
            lambda: minimax_planner
        )
    return TestClient(app)


def _demo_profile_json() -> dict:
    return load_demo_profile().model_dump(mode="json", by_alias=True)


def _post(client: TestClient, node_id: str):
    return client.post(
        "/api/lesson",
        headers={"x-cloudpath-session": "lesson-session"},
        json={"profile": _demo_profile_json(), "nodeId": node_id},
    )


def _draft() -> LessonDraft:
    return LessonDraft(
        content="Contenido personalizado por el proveedor.",
        activity="Explica el concepto con un ejemplo propio.",
        question=AssessmentQuestion(
            id="provider-check",
            prompt="¿Qué valida esta pregunta?",
            options=["La comprensión", "Una credencial real"],
            correct_option_index=0,
            explanation="Valida la comprensión sin ejecutar infraestructura.",
        ),
    )


def _outcome(value: LessonDraft | None) -> ProviderOutcome[LessonDraft]:
    return ProviderOutcome(
        value=value,
        state=ProviderState.READY if value is not None else ProviderState.UNAVAILABLE,
        duration_s=0.01,
        attempts=1,
    )


def test_iam_vs_kms_lesson_returns_official_aws_sources() -> None:
    response = _post(_client(), "security-iam-vs-kms")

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
    urls = [ref["url"] for ref in refs]
    assert len(urls) == len(set(urls))


def test_iam_fundamentals_preserves_curated_corrective_lesson() -> None:
    response = _post(_client(), "security-iam-fundamentals")

    assert response.status_code == 200
    lesson = response.json()["lesson"]
    assert lesson["nodeId"] == "security-iam-fundamentals"
    assert "usuarios" in lesson["content"].lower()
    assert "kms" not in lesson["title"].lower()
    assert lesson["question"]["correctOptionIndex"] == 1


def test_local_catalog_covers_every_blueprint_node() -> None:
    blueprint = load_blueprint()
    catalog = load_source_catalog()
    assert {
        node.id for node in blueprint.nodes if not catalog.for_node(node.id)
    } == set()

    client = _client()
    for node in blueprint.nodes:
        response = _post(client, node.id)
        assert response.status_code == 200, node.id
        body = response.json()
        assert body["lesson"]["nodeId"] == node.id
        assert body["lesson"]["sourceRefs"]
        assert body["source"] == "local_catalog"
        assert body["degraded"] is True


def test_valid_claude_draft_is_hydrated_with_canonical_metadata() -> None:
    calls = 0

    async def planner(*args):
        nonlocal calls
        calls += 1
        return _outcome(_draft())

    settings = Settings(
        _env_file=None,
        demo_mode=False,
        anthropic_api_key="test-only-not-a-real-key",
        minimax_api_key=None,
    )
    node = load_blueprint().nodes[0]
    body = _post(_client(settings, planner), node.id).json()

    assert calls == 1
    assert body["source"] == "claude"
    assert body["degraded"] is False
    assert body["lesson"]["nodeId"] == node.id
    assert body["lesson"]["title"] == node.title
    assert body["lesson"]["content"] == _draft().content
    assert body["lesson"]["sourceRefs"] == [
        ref.model_dump(mode="json", by_alias=True)
        for ref in load_source_catalog().for_node(node.id)
    ]


def test_claude_prose_without_question_uses_safe_local_assessment() -> None:
    async def planner(*args):
        return _outcome(
            LessonDraft(
                content="Contenido personalizado por el proveedor.",
                activity="Explica el concepto con un ejemplo propio.",
            )
        )

    settings = Settings(
        _env_file=None,
        demo_mode=False,
        anthropic_api_key="test-only-not-a-real-key",
        minimax_api_key=None,
    )
    node = load_blueprint().nodes[0]
    body = _post(_client(settings, planner), node.id).json()

    assert body["source"] == "claude"
    assert body["degraded"] is False
    assert body["lesson"]["content"] == "Contenido personalizado por el proveedor."
    assert body["lesson"]["question"]["id"] == f"{node.id}-check"


def test_claude_failure_falls_back_to_minimax() -> None:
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
    )
    node_id = load_blueprint().nodes[0].id
    body = _post(
        _client(settings, claude_planner, minimax_planner),
        node_id,
    ).json()

    assert calls == ["claude", "minimax"]
    assert body["source"] == "minimax"
    assert body["degraded"] is False


def test_exhausted_claude_lesson_budget_does_not_block_minimax() -> None:
    calls: list[str] = []

    async def claude_planner(*args):
        calls.append("claude")
        return _outcome(_draft())

    async def minimax_planner(*args):
        calls.append("minimax")
        return _outcome(_draft())

    settings = Settings(
        _env_file=None,
        demo_mode=False,
        anthropic_api_key="test-only-not-a-real-key",
        minimax_api_key="test-only-not-a-real-key",
        budget=SessionBudget(
            max_claude_lesson_calls=0,
            max_minimax_lesson_calls=1,
        ),
    )
    node_id = load_blueprint().nodes[0].id
    response = _post(
        _client(settings, claude_planner, minimax_planner),
        node_id,
    )

    assert response.status_code == 200
    assert response.json()["source"] == "minimax"
    assert response.json()["degraded"] is False
    assert calls == ["minimax"]


def test_exhausted_provider_budget_returns_local_200() -> None:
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
            max_claude_lesson_calls=0,
            max_minimax_lesson_calls=0,
        ),
    )
    response = _post(_client(settings, planner, planner), load_blueprint().nodes[0].id)

    assert response.status_code == 200
    assert response.json()["source"] == "local_catalog"
    assert response.json()["degraded"] is True
    assert calls == 0


def test_unknown_node_returns_structured_404() -> None:
    response = _post(_client(), "quantum-computing-braket")

    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "lesson_not_found"
    assert response.json()["detail"]["nodeId"] == "quantum-computing-braket"
