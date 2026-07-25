"""Foundation tests: health route, streaming body cap, and configuration.

`main.py` is owned by the lead, so these tests build a local FastAPI app
around the owned routers and middleware exactly as `create_app` mounts them
(same `/api` prefix, same dependency overrides).
"""

from __future__ import annotations

import asyncio
import json
from typing import Any

import httpx
import pytest
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient

from cloudpath_api.config import Settings
from cloudpath_api.deps import install_app_state
from cloudpath_api.middleware import BoundedBodyMiddleware
from cloudpath_api.routes import health

ALLOWED_ORIGIN = "http://localhost:5173"


def build_app(settings: Settings) -> FastAPI:
    app = FastAPI()
    app.add_middleware(BoundedBodyMiddleware, max_bytes=settings.max_body_bytes)
    app.include_router(health.router, prefix="/api")

    @app.post("/api/echo")
    async def echo(request: Request) -> dict[str, int]:
        body = await request.body()
        return {"size": len(body)}

    install_app_state(app, settings)
    return app


# --- configuration defaults -------------------------------------------------


def test_current_model_defaults() -> None:
    settings = Settings(_env_file=None)
    assert settings.anthropic_model == "claude-sonnet-5"
    assert settings.minimax_model == "MiniMax-M3"
    assert settings.minimax_base_url == "https://api.minimax.io/anthropic"
    assert settings.gemini_live_model == "gemini-3.1-flash-live-preview"
    assert settings.budget.max_voice_sessions == 1
    assert settings.budget.max_voice_tokens_global == 25
    assert settings.budget.max_claude_profile_calls == 1
    assert settings.budget.max_claude_profile_calls_global == 25
    assert settings.budget.max_minimax_profile_calls == 1
    assert settings.budget.max_minimax_profile_calls_global == 25


def test_provider_key_aliases_load_with_env_files_disabled(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("CLOUDPATH_ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("CLOUDPATH_MINIMAX_API_KEY", raising=False)
    monkeypatch.setenv("CLAUDE_API_KEY", "claude-alias-test-key")
    monkeypatch.setenv("MINI_MAX_API_KEY", "minimax-alias-test-key")

    settings = Settings(_env_file=None, demo_mode=False)

    assert settings.anthropic_api_key == "claude-alias-test-key"
    assert settings.minimax_api_key == "minimax-alias-test-key"
    assert settings.claude_configured is True
    assert settings.minimax_configured is True


def test_blank_cloudpath_keys_do_not_mask_provider_aliases(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("CLOUDPATH_ANTHROPIC_API_KEY", "")
    monkeypatch.setenv("CLOUDPATH_MINIMAX_API_KEY", "")
    monkeypatch.setenv("CLAUDE_API_KEY", "claude-alias-test-key")
    monkeypatch.setenv("MINI_MAX_API_KEY", "minimax-alias-test-key")

    settings = Settings(_env_file=None, demo_mode=False)

    assert settings.anthropic_api_key == "claude-alias-test-key"
    assert settings.minimax_api_key == "minimax-alias-test-key"


def test_cloudpath_provider_key_names_remain_supported(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("CLAUDE_API_KEY", raising=False)
    monkeypatch.delenv("MINI_MAX_API_KEY", raising=False)
    monkeypatch.setenv("CLOUDPATH_ANTHROPIC_API_KEY", "cloudpath-claude-test-key")
    monkeypatch.setenv("CLOUDPATH_MINIMAX_API_KEY", "cloudpath-minimax-test-key")

    settings = Settings(_env_file=None, demo_mode=False)

    assert settings.anthropic_api_key == "cloudpath-claude-test-key"
    assert settings.minimax_api_key == "cloudpath-minimax-test-key"


# --- health -----------------------------------------------------------------


def test_health_reports_configuration_without_outbound_calls(
    demo_settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    def explode(*args: Any, **kwargs: Any) -> None:
        raise AssertionError("health must not open an HTTP client")

    monkeypatch.setattr(httpx, "AsyncClient", explode)

    with TestClient(build_app(demo_settings)) as client:
        response = client.get("/api/health")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] in {"ok", "degraded"}
    assert body["certification"] == "aws-certified-cloud-practitioner"
    states = {p["provider"]: p["state"] for p in body["providers"]}
    assert states == {
        "gemini_live": "not_configured",
        "claude": "not_configured",
        "minimax": "not_configured",
        "aws_knowledge_mcp": "not_configured",
    }


def test_health_reports_ready_when_providers_are_configured(
    live_settings: Settings,
) -> None:
    isolated = live_settings.model_copy(update={"minimax_api_key": None})
    with TestClient(build_app(isolated)) as client:
        response = client.get("/api/health")

    assert response.status_code == 200
    states = {p["provider"]: p["state"] for p in response.json()["providers"]}
    assert states == {
        "gemini_live": "ready",
        "claude": "ready",
        "minimax": "not_configured",
        "aws_knowledge_mcp": "ready",
    }
    assert live_settings.gemini_api_key not in response.text
    assert live_settings.anthropic_api_key not in response.text


def test_health_reports_minimax_ready_without_exposing_its_key() -> None:
    key = "minimax-health-test-key"
    settings = Settings(
        _env_file=None,
        demo_mode=False,
        minimax_api_key=key,
        allowed_origins=[ALLOWED_ORIGIN],
    )

    with TestClient(build_app(settings)) as client:
        response = client.get("/api/health")

    assert response.status_code == 200
    states = {p["provider"]: p["state"] for p in response.json()["providers"]}
    assert states["minimax"] == "ready"
    assert key not in response.text


# --- bounded body middleware -------------------------------------------------


def test_declared_length_over_limit_is_rejected(demo_settings: Settings) -> None:
    settings = demo_settings.model_copy(update={"max_body_bytes": 1024})
    with TestClient(build_app(settings)) as client:
        response = client.post(
            "/api/echo",
            content=b"x" * 2048,
            headers={"content-type": "application/octet-stream"},
        )

    assert response.status_code == 413
    assert response.json()["detail"]["code"] == "body_too_large"


def _run_asgi(
    messages: list[dict[str, Any]], headers: list[tuple[bytes, bytes]]
) -> tuple[int, dict[str, Any]]:
    """Drive an ASGI app with scripted request messages; return the reply."""
    sent: list[dict[str, Any]] = []
    scope = {
        "type": "http",
        "method": "POST",
        "path": "/api/echo",
        "headers": headers,
    }

    async def receive() -> dict[str, Any]:
        return messages.pop(0)

    async def send(message: dict[str, Any]) -> None:
        sent.append(message)

    async def downstream(scope: Any, receive: Any, send: Any) -> None:
        body = bytearray()
        while True:
            message = await receive()
            body.extend(message.get("body", b""))
            if not message.get("more_body", False):
                break
        payload = json.dumps({"size": len(body)}).encode()
        await send(
            {
                "type": "http.response.start",
                "status": 200,
                "headers": [(b"content-type", b"application/json")],
            }
        )
        await send({"type": "http.response.body", "body": payload})

    asyncio.run(BoundedBodyMiddleware(downstream, max_bytes=1024)(scope, receive, send))
    status = next(m["status"] for m in sent if m["type"] == "http.response.start")
    body = b"".join(
        m.get("body", b"") for m in sent if m["type"] == "http.response.body"
    )
    return status, json.loads(body)


def test_chunked_body_over_limit_is_rejected_without_a_length_header() -> None:
    """The cap holds against the stream, not only against `Content-Length`."""
    chunks = [b"x" * 600, b"x" * 600]  # 1200 > 1024, delivered in pieces
    messages = [
        {"type": "http.request", "body": chunks[0], "more_body": True},
        {"type": "http.request", "body": chunks[1], "more_body": False},
    ]

    status, body = _run_asgi(messages, headers=[])

    assert status == 413
    assert body["detail"]["code"] == "body_too_large"


def test_chunked_body_within_limit_reaches_the_route_intact() -> None:
    chunks = [b"a" * 400, b"b" * 400]
    messages = [
        {"type": "http.request", "body": chunks[0], "more_body": True},
        {"type": "http.request", "body": chunks[1], "more_body": False},
    ]

    status, body = _run_asgi(messages, headers=[])

    assert status == 200
    assert body == {"size": 800}


def test_invalid_content_length_is_a_400() -> None:
    messages = [{"type": "http.request", "body": b"", "more_body": False}]

    status, body = _run_asgi(
        messages, headers=[(b"content-length", b"not-a-number")]
    )

    assert status == 400
    assert body["detail"]["code"] == "invalid_content_length"
