"""Gemini Live ephemeral-token adapter.

The browser talks audio straight to Gemini Live, so the only secret-bearing hop
is this one: CloudPath exchanges its long-lived `CLOUDPATH_GEMINI_API_KEY` for a
short-lived, use-limited, configuration-locked token and hands *only that* to
the browser. The API key never crosses the network boundary to the client.

Transport is raw `httpx` on purpose. The project does not depend on the
`google-genai` SDK: the token mint is one POST, the SDK would pull a large
dependency tree into a stateless service, and keeping the call here means the
whole transport can be swapped (or faked in tests) behind one function.

Request shape is VERIFIED against the official guide
`https://ai.google.dev/gemini-api/docs/live-api/ephemeral-tokens`
(last updated 2026-07-23, fetched 2026-07-25) and a real Free Tier smoke:

  - `POST https://generativelanguage.googleapis.com/v1beta/auth_tokens`,
    key in the `x-goog-api-key` header, never in the URL.
  - Request fields `uses`, `expireTime`, `newSessionExpireTime` (RFC 3339).
  - The 2026-07-23 guide documents `liveConnectConstraints`, but a sanitized
    2026-07-24 Free Tier smoke returned HTTP 400 `INVALID_ARGUMENT` for that
    field and HTTP 200 for `bidiGenerateContentSetup`, so the compatible
    `bidiGenerateContentSetup` representation is what we send. The newer
    field is not claimed retired; migration is tracked until the real
    service accepts it. This is also the wire representation emitted by
    `@google/genai` 2.13.0 after its public `liveConnectConstraints` input is
    transformed for the Gemini Developer API.
  - The minted token is the `name` field of the response. `@google/genai`
    2.13.0 currently routes `auth_tokens/*` through its constrained Live
    WebSocket on `v1alpha`, even though minting remains on `v1beta`.

The security-critical detail: the token is locked to the
`bidiGenerateContentSetup` sent here. Model, response modality, system
instruction, and transcription are fixed server-side; a compromised client
cannot repoint the token at another model or replace the interview
instruction. `fieldMask` is deliberately absent so the constraint set below
is authoritative rather than partially overridden.

Nothing here logs or returns a transcript, a prompt, a response body, or the
API key. `bounded_call` logs provider, duration, attempts, and outcome only.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any, cast

import httpx

from cloudpath_api.config import Settings
from cloudpath_api.models import ProviderName
from cloudpath_api.providers.base import (
    ProviderOutcome,
    ProviderUnsafeToRetry,
    bounded_call,
    not_configured,
)

PROVIDER = ProviderName.GEMINI_LIVE.value

AUTH_TOKENS_URL = "https://generativelanguage.googleapis.com/v1beta/auth_tokens"

# One use, not two. A minted token starts exactly one Live session; a failed
# WebSocket handshake does not get a free second attempt on the same
# credential. The interview rides one uninterrupted connection; if it drops,
# the client continues through the written interview instead of resuming.
# Risk-review decision: smaller blast radius for a leaked token.
TOKEN_MAX_USES = 1

# The browser must open the connection within this window, or the token is
# dead. This is the number the frontend must act on, so it is what we report as
# `expiresAt`.
NEW_SESSION_WINDOW = timedelta(seconds=120)

# Once open, the interview session itself may run this long. Six interview
# turns fit comfortably; anything longer is a stuck client, not a candidate.
SESSION_LIFETIME = timedelta(minutes=10)

RECORD_SIGNAL_TOOL = "record_learning_signal"
COMPLETE_INTAKE_TOOL = "complete_learning_intake"

LEARNING_FORMATS = ["video", "text", "practice", "oral_explanation"]
EXPERIENCE_LEVELS = ["beginner", "intermediate", "advanced"]

INTERVIEW_TOOL_DECLARATIONS: list[dict[str, Any]] = [
    {
        "name": RECORD_SIGNAL_TOOL,
        "description": (
            "Registra una señal confirmada por el estudiante. "
            "Una señal posterior del mismo kind reemplaza la anterior."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "kind": {
                    "type": "STRING",
                    "enum": [
                        "goal",
                        "weekly_minutes",
                        "experience_level",
                        "preferred_formats",
                    ],
                },
                "value": {"type": "STRING"},
            },
            "required": ["kind", "value"],
        },
    },
    {
        "name": COMPLETE_INTAKE_TOOL,
        "description": (
            "Completa la entrevista exactamente una vez cuando ya conoces "
            "meta, tiempo semanal, experiencia y al menos un formato."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "goal": {"type": "STRING"},
                "weekly_minutes": {"type": "INTEGER"},
                "experience_level": {
                    "type": "STRING",
                    "enum": EXPERIENCE_LEVELS,
                },
                "preferred_formats": {
                    "type": "ARRAY",
                    "items": {"type": "STRING", "enum": LEARNING_FORMATS},
                },
                "exam_date": {"type": "STRING"},
            },
            "required": [
                "goal",
                "weekly_minutes",
                "experience_level",
                "preferred_formats",
            ],
        },
    },
]

INTERVIEW_SYSTEM_INSTRUCTION = (
    "Eres el mentor de entrevista de CloudPath para AWS Certified Cloud "
    "Practitioner CLF-C02. Habla en espanol y formula como maximo seis "
    "preguntas breves, una a la vez. Confirma meta, fecha si existe, minutos "
    "semanales, experiencia y formatos preferidos. Despues de confirmar una "
    "meta, minutos, experiencia o formatos, llama record_learning_signal. "
    "Decir perfecto o agradecer no significa que la entrevista termino. "
    "Cuando tengas meta, minutos, experiencia y al menos un formato, llama "
    "complete_learning_intake exactamente una vez. Tras recibir su respuesta, "
    "di una sola frase breve indicando que crearas la ruta y no preguntes mas. "
    "No ensenes, no evalues y no hables de otros temas."
)

# (url, api key, json body, socket timeout) -> parsed AuthToken response.
TokenTransport = Callable[..., Awaitable[dict[str, Any]]]


@dataclass(frozen=True, slots=True)
class EphemeralVoiceToken:
    """What the browser needs, and nothing else."""

    token: str
    expires_at: datetime
    model: str
    max_uses: int


def _build_auth_token_request(settings: Settings, now: datetime) -> dict[str, Any]:
    """Build the `auth_tokens.create` request body.

    `fieldMask` is deliberately absent: that is what makes the
    `bidiGenerateContentSetup` below authoritative over whatever the browser
    sends on connect. `sessionResumption` is omitted in this fully
    constrained MVP: the interview uses one uninterrupted connection and a
    drop degrades to the written interview. Resumable sessions are deferred
    to a separate partial-`fieldMask` spike with a real WebSocket
    disconnect/resume test.
    """
    return {
        "uses": TOKEN_MAX_USES,
        "expireTime": _rfc3339(now + SESSION_LIFETIME),
        "newSessionExpireTime": _rfc3339(now + NEW_SESSION_WINDOW),
        "bidiGenerateContentSetup": {
            "model": f"models/{settings.gemini_live_model}",
            "generationConfig": {"responseModalities": ["AUDIO"]},
            "systemInstruction": {
                "parts": [{"text": INTERVIEW_SYSTEM_INSTRUCTION}]
            },
            # The profile step needs the interview as text. Transcription
            # runs in the browser-to-Gemini session; CloudPath never
            # receives, logs, or stores the audio or the transcript.
            "inputAudioTranscription": {},
            "outputAudioTranscription": {},
            "tools": [{"functionDeclarations": INTERVIEW_TOOL_DECLARATIONS}],
        },
    }


def _rfc3339(moment: datetime) -> str:
    return moment.astimezone(UTC).isoformat().replace("+00:00", "Z")


async def _post_auth_token(
    *,
    url: str,
    api_key: str,
    payload: dict[str, Any],
    timeout_s: float,
) -> dict[str, Any]:
    """POST the token request. The key travels in a header, never in the URL.

    `bounded_call` owns the real deadline; the socket timeout is derived from
    the same hard limit so a hung connection cannot outlive it.
    """
    async with httpx.AsyncClient(timeout=timeout_s) as client:
        response = await client.post(
            url,
            json=payload,
            headers={
                "x-goog-api-key": api_key,
                "content-type": "application/json",
            },
        )
    # A rejected key or malformed request will be rejected identically on a
    # second attempt, so do not burn the deadline retrying it.
    if 400 <= response.status_code < 500:
        raise ProviderUnsafeToRetry(f"auth_tokens rejected: {response.status_code}")
    response.raise_for_status()
    body = response.json()
    if not isinstance(body, dict):
        raise ValueError("auth_tokens response was not an object")
    return body


async def mint_voice_token(
    settings: Settings,
    *,
    transport: TokenTransport | None = None,
) -> ProviderOutcome[EphemeralVoiceToken]:
    """Mint one ephemeral Gemini Live token, or report why there is none.

    Never raises. When the outcome carries no value the caller must degrade to
    the written interview: an unconfigured or unreachable Gemini is a normal,
    expected state of this product, not an error.
    """
    if not settings.gemini_configured:
        # Covers both a missing key and deterministic demo mode. No network
        # call is attempted in either case.
        return cast(
            "ProviderOutcome[EphemeralVoiceToken]", not_configured(PROVIDER)
        )

    api_key = cast(str, settings.gemini_api_key)
    hard_s = settings.timeouts.gemini_hard_s

    async def operation() -> EphemeralVoiceToken:
        now = datetime.now(tz=UTC)
        send = transport or _post_auth_token
        body = await send(
            url=AUTH_TOKENS_URL,
            api_key=api_key,
            payload=_build_auth_token_request(settings, now),
            timeout_s=hard_s,
        )
        token = body.get("name")
        if not isinstance(token, str) or not token:
            raise ValueError("auth_tokens response carried no token")
        return EphemeralVoiceToken(
            token=token,
            # Report the window in which the browser may still open a session,
            # which is the earlier and therefore the actionable expiry.
            expires_at=now + NEW_SESSION_WINDOW,
            # Unqualified name: that is what the client-side Live API expects,
            # and it is the same model the token is locked to server-side.
            model=settings.gemini_live_model,
            max_uses=TOKEN_MAX_USES,
        )

    return await bounded_call(
        operation,
        provider=PROVIDER,
        warn_s=settings.timeouts.gemini_warn_s,
        hard_s=hard_s,
        # Minting is not idempotent: if the request reached Gemini but the
        # response was lost, a retry would mint a second token against the
        # same budget unit. Fail instead; the route degrades to the written
        # interview for the remainder of this one-mint study session.
        retry=False,
    )
