"""Tests for the voice-token slice.

These build a minimal app around `routes.voice` instead of using the shared
`client` fixture: the full app validates curated contract data at startup, and
this slice must be provable on its own.

The contract under test is not "voice works". It is: the API key never reaches
the browser, a broken or unconfigured Gemini degrades with HTTP 200 so the
written interview can take over, the mint is never retried, the token is
single-use with one uninterrupted connection and a written fallback on drop,
one session mints at most one token, the
process-wide cap holds even when the client rotates session ids, and every
app instance carries its own isolated budgets.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from cloudpath_api.config import ProviderTimeouts, Settings
from cloudpath_api.deps import install_app_state
from cloudpath_api.providers import gemini
from cloudpath_api.routes import voice
from cloudpath_api.session import SESSION_HEADER, GlobalVoiceBudget

FAKE_TOKEN = "auth_tokens/fake-ephemeral-token"
ALLOWED_ORIGIN = "http://localhost:5173"


def build_app(
    settings: Settings, global_budget: GlobalVoiceBudget | None = None
) -> FastAPI:
    """Minimal app: this router only, mounted where `main.py` mounts it.

    Every call builds a fresh app with fresh app-scoped state, so tests are
    isolated by construction — there is no module singleton to reset.
    """
    app = FastAPI()
    app.include_router(voice.router, prefix="/api")
    install_app_state(app, settings)
    if global_budget is not None:
        app.state.global_voice_budget = global_budget
    return app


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
    assert body["maxUses"] == 1
    assert datetime.fromisoformat(body["expiresAt"]) > datetime.now(tz=UTC)


def test_request_body_locks_model_via_bidi_generate_content_setup(
    live_settings: Settings,
) -> None:
    """Assert the accepted wire shape, not the SDK's public input vocabulary."""
    payload = gemini._build_auth_token_request(live_settings, datetime.now(tz=UTC))

    assert "fieldMask" not in payload
    assert "liveConnectConstraints" not in payload
    setup = payload["bidiGenerateContentSetup"]
    assert setup["model"] == f"models/{live_settings.gemini_live_model}"
    assert setup["generationConfig"]["responseModalities"] == ["AUDIO"]
    assert "sessionResumption" not in setup
    assert setup["systemInstruction"] == {
        "parts": [{"text": gemini.INTERVIEW_SYSTEM_INSTRUCTION}]
    }
    assert setup["inputAudioTranscription"] == {}
    assert setup["outputAudioTranscription"] == {}
    # Risk-review invariants: single use, short expiry, short open window.
    assert payload["uses"] == 1 == gemini.TOKEN_MAX_USES
    assert payload["newSessionExpireTime"] < payload["expireTime"]


def test_auth_token_locks_structured_interview_tools(
    live_settings: Settings,
) -> None:
    payload = gemini._build_auth_token_request(
        live_settings, datetime(2026, 7, 24, 12, 0, tzinfo=UTC)
    )
    declarations = payload["bidiGenerateContentSetup"]["tools"][0][
        "functionDeclarations"
    ]

    assert [item["name"] for item in declarations] == [
        "record_learning_signal",
        "complete_learning_intake",
    ]
    complete = declarations[1]["parameters"]
    assert complete["required"] == [
        "goal",
        "weekly_minutes",
        "experience_level",
        "preferred_formats",
    ]
    assert complete["properties"]["weekly_minutes"]["type"] == "INTEGER"
    assert complete["properties"]["preferred_formats"]["items"]["enum"] == [
        "video",
        "text",
        "practice",
        "oral_explanation",
    ]


def test_interview_instruction_requires_tool_completion() -> None:
    instruction = gemini.INTERVIEW_SYSTEM_INSTRUCTION.lower()
    assert "complete_learning_intake" in instruction
    assert "exactamente una vez" in instruction
    assert "no significa que la entrevista termino" in instruction


def test_transport_targets_live_api_v1beta() -> None:
    assert "/v1beta/" in gemini.AUTH_TOKENS_URL


async def test_mint_is_never_retried(live_settings: Settings) -> None:
    """Non-idempotent POST: a lost response must not mint a second token."""
    calls = 0

    async def fail_once(**kwargs: Any) -> dict[str, Any]:
        nonlocal calls
        calls += 1
        raise ConnectionError("response lost after the mint reached Gemini")

    outcome = await gemini.mint_voice_token(live_settings, transport=fail_once)

    assert outcome.value is None
    assert outcome.attempts == 1
    assert calls == 1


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


def test_rejected_origin_spends_no_budget(demo_settings: Settings) -> None:
    """Origin is checked first: a 403 must not consume the one allowed mint."""
    app = build_app(demo_settings)
    with TestClient(app) as client:
        assert post_token(client, origin=None).status_code == 403
        assert post_token(client, origin="https://attacker.example").status_code == 403
        # The single session budget unit is still available.
        assert post_token(client).status_code == 200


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
    """One voice session per interview; a dropped connection falls back to text."""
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


def test_app_instances_have_isolated_budgets(demo_settings: Settings) -> None:
    """Spending in one app must be invisible to another app instance."""
    app_one = build_app(demo_settings, GlobalVoiceBudget(limit=1))
    app_two = build_app(demo_settings, GlobalVoiceBudget(limit=1))

    with TestClient(app_one) as client_one:
        assert post_token(client_one).status_code == 200
        # Same session id, same app: session and global caps both trip.
        assert post_token(client_one).status_code == 429
        assert post_token(client_one, session_id="other").status_code == 429

    with TestClient(app_two) as client_two:
        # A fresh app with its own state is unaffected by app_one's spends.
        assert post_token(client_two).status_code == 200


def test_app_instances_have_isolated_settings(
    live_settings: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Routes resolve the settings of *their* app, not a process singleton."""
    monkeypatch.setattr(gemini, "_post_auth_token", _fake_mint)
    demo = live_settings.model_copy(update={"demo_mode": True})

    with TestClient(build_app(demo)) as demo_client:
        demo_body = demo_client.post(
            "/api/voice/token",
            headers={SESSION_HEADER: "s", "origin": ALLOWED_ORIGIN},
        ).json()
    with TestClient(build_app(live_settings)) as live_client:
        live_body = live_client.post(
            "/api/voice/token",
            headers={SESSION_HEADER: "s", "origin": ALLOWED_ORIGIN},
        ).json()

    assert demo_body["degraded"] is True
    assert live_body["degraded"] is False
    assert demo_client.app.state.settings.demo_mode is True
    assert live_client.app.state.settings.demo_mode is False
