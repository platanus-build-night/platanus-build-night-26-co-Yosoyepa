"""Tests for the voice-token slice.

These build a minimal app around `routes.voice` instead of using the shared
`client` fixture: the full app validates curated contract data at startup, and
this slice must be provable on its own.

The contract under test is not "voice works". It is: the API key never reaches
the browser, a broken or unconfigured Gemini degrades with HTTP 200 so the
written interview can take over, one session mints at most one token, and the
process-wide cap holds even when the client rotates session ids.
"""

from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any

import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from cloudpath_api.config import ProviderTimeouts, Settings, get_settings
from cloudpath_api.deps import get_global_voice_budget, reset_budget_tracker
from cloudpath_api.providers import gemini
from cloudpath_api.routes import voice
from cloudpath_api.session import SESSION_HEADER, GlobalVoiceBudget

FAKE_TOKEN = "auth_tokens/fake-ephemeral-token"
ALLOWED_ORIGIN = "http://localhost:5173"


def build_app(
    settings: Settings, global_budget: GlobalVoiceBudget | None = None
) -> FastAPI:
    """Minimal app: this router only, mounted where `main.py` mounts it."""
    app = FastAPI()
    app.include_router(voice.router, prefix="/api")
    app.dependency_overrides[get_settings] = lambda: settings
    if global_budget is not None:
        app.dependency_overrides[get_global_voice_budget] = lambda: global_budget
    return app


@pytest.fixture(autouse=True)
def _clean_budget() -> Iterator[None]:
    reset_budget_tracker()
    yield
    reset_budget_tracker()


def post_token(
    client: TestClient,
    session_id: str = "session-a",
    origin: str | None = ALLOWED_ORIGIN,
) -> httpx.Response:
    headers = {SESSION_HEADER: session_id}
    if origin is not None:
        headers["origin"] = origin
    return client.post("/api/voice/token", headers=headers)


async def _fake_mint(**kwargs: Any) -> dict[str, Any]:
    """Stand-in for the `auth_tokens.create` transport."""
    return {"name": FAKE_TOKEN}


def test_demo_mode_degrades_without_touching_the_network(
    demo_settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    def explode(*args: Any, **kwargs: Any) -> None:
        raise AssertionError("demo mode must not open an HTTP client")

    monkeypatch.setattr(httpx, "AsyncClient", explode)

    with TestClient(build_app(demo_settings)) as client:
        response = post_token(client)

    assert response.status_code == 200
    body = response.json()
    assert body["degraded"] is True
    assert body["token"] == voice.DEGRADED_TOKEN
    assert body["maxUses"] == 1
    # Immediate expiry: nothing may treat the placeholder as a credential.
    expires_at = datetime.fromisoformat(body["expiresAt"])
    assert expires_at <= datetime.now(tz=UTC)


def test_successful_mint_returns_locked_model_and_future_expiry(
    live_settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(gemini, "_post_auth_token", _fake_mint)

    with TestClient(build_app(live_settings)) as client:
        response = post_token(client)

    assert response.status_code == 200
    body = response.json()
    assert body["degraded"] is False
    assert body["token"] == FAKE_TOKEN
    assert body["model"] == live_settings.gemini_live_model
    assert 1 <= body["maxUses"] <= 2
    assert datetime.fromisoformat(body["expiresAt"]) > datetime.now(tz=UTC)


def test_request_body_locks_model_via_live_connect_constraints(
    live_settings: Settings,
) -> None:
    """Current `v1beta` shape: constraints lock the session server-side."""
    payload = gemini._build_auth_token_request(live_settings, datetime.now(tz=UTC))

    assert "fieldMask" not in payload
    assert "bidiGenerateContentSetup" not in payload
    constraints = payload["liveConnectConstraints"]
    assert constraints["model"] == f"models/{live_settings.gemini_live_model}"
    config = constraints["config"]
    assert config["responseModalities"] == ["AUDIO"]
    assert config["inputAudioTranscription"] == {}
    assert config["outputAudioTranscription"] == {}
    assert payload["uses"] == gemini.TOKEN_MAX_USES
    # Short expiry, short window to open a session, at most two uses.
    assert payload["newSessionExpireTime"] < payload["expireTime"]


def test_transport_targets_live_api_v1beta() -> None:
    assert "/v1beta/" in gemini.AUTH_TOKENS_URL


def test_response_never_carries_the_api_key(
    live_settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(gemini, "_post_auth_token", _fake_mint)

    with TestClient(build_app(live_settings)) as client:
        response = post_token(client)

    assert live_settings.gemini_api_key is not None
    assert live_settings.gemini_api_key not in response.text


def test_token_response_is_not_storeable(
    live_settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(gemini, "_post_auth_token", _fake_mint)

    with TestClient(build_app(live_settings)) as client:
        response = post_token(client)

    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["pragma"] == "no-cache"


def test_missing_origin_is_rejected(demo_settings: Settings) -> None:
    with TestClient(build_app(demo_settings)) as client:
        response = post_token(client, origin=None)

    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "origin_required"


def test_unknown_origin_is_rejected(demo_settings: Settings) -> None:
    with TestClient(build_app(demo_settings)) as client:
        response = post_token(client, origin="https://attacker.example")

    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "origin_not_allowed"


def test_provider_timeout_degrades_instead_of_failing(
    live_settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    import asyncio

    async def hang(**kwargs: Any) -> dict[str, Any]:
        await asyncio.sleep(5)
        raise AssertionError("the hard limit should have cancelled this call")

    monkeypatch.setattr(gemini, "_post_auth_token", hang)
    # Same policy as production, compressed so the test does not wait 10s.
    impatient = live_settings.model_copy(
        update={"timeouts": ProviderTimeouts(gemini_warn_s=0.02, gemini_hard_s=0.05)}
    )

    with TestClient(build_app(impatient)) as client:
        response = post_token(client)

    assert response.status_code == 200
    assert response.json()["degraded"] is True


def test_second_token_request_in_a_session_is_rejected(
    demo_settings: Settings,
) -> None:
    """One voice session per interview; a reconnect reuses the token's 2 uses."""
    with TestClient(build_app(demo_settings)) as client:
        assert post_token(client).status_code == 200
        response = post_token(client)

    assert response.status_code == 429
    detail = response.json()["detail"]
    assert detail["code"] == "session_budget_exhausted"
    assert detail["kind"] == "voice_session"


def test_sessions_have_independent_budgets(demo_settings: Settings) -> None:
    with TestClient(build_app(demo_settings)) as client:
        post_token(client, session_id="session-a")

        assert post_token(client, session_id="session-a").status_code == 429
        assert post_token(client, session_id="session-b").status_code == 200


def test_global_cap_holds_when_session_ids_rotate(demo_settings: Settings) -> None:
    """A client minting under fresh session ids still hits the process cap."""
    global_budget = GlobalVoiceBudget(limit=2)
    with TestClient(build_app(demo_settings, global_budget)) as client:
        assert post_token(client, session_id="rotating-1").status_code == 200
        assert post_token(client, session_id="rotating-2").status_code == 200
        response = post_token(client, session_id="rotating-3")

    assert response.status_code == 429
    assert response.json()["detail"]["code"] == "global_voice_budget_exhausted"
