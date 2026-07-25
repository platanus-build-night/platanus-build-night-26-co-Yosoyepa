# Gemini Live browser recovery design

**Date:** 2026-07-24  
**Status:** Approved design, pending implementation plan  
**Scope:** CloudPath voice startup, failure diagnosis, and unsupported lesson navigation

## Context

The local API reports Gemini Live as configured and `POST /api/voice/token`
returns HTTP 200. The browser nevertheless enters written fallback immediately
after microphone permission. A later token request returns HTTP 429 because
CloudPath intentionally permits one minted voice token per anonymous study
session.

The current implementation cannot distinguish these cases in the browser:

- token provisioning returned `degraded: true`;
- microphone permission or audio initialization failed;
- Gemini rejected the WebSocket setup;
- the Live socket opened and then closed.

`useVoiceSession` maps all non-permission exceptions to one generic sentence
and discards the `ErrorEvent` and `CloseEvent` metadata. The backend also uses
the compatibility-era `bidiGenerateContentSetup` token field. The current
Gemini documentation specifies `liveConnectConstraints` for constrained
ephemeral tokens. Token minting remains on `v1beta`; the installed
`@google/genai` 2.13.0 browser client must connect through its constrained
`v1alpha` WebSocket path.

The isolated `POST /api/lesson` 404 is separate: the visual map currently lets
the learner open route nodes for which the MVP has no lesson fixture.

## Decision

Implement one secure, single-attempt voice startup pipeline:

1. Request microphone permission and initialize capture.
2. Mint one ephemeral token only after the microphone is available.
3. Stop capture immediately if provisioning degrades or fails.
4. Connect through `@google/genai` with Live API `v1beta`.
5. Keep the configured model
   `gemini-3.1-flash-live-preview`.
6. Provision the token with the currently documented
   `liveConnectConstraints` shape.
7. Preserve the one-use token and one-session budget. Do not add an automatic
   token retry.
8. Record a sanitized local diagnostic when the socket fails, while presenting
   concise Spanish recovery copy to the learner.
9. Restrict lesson navigation to the two MVP lessons:
   `security-iam-fundamentals` and `security-iam-vs-kms`.

The written interview remains the reliable fallback. A failed Live connection
must never block profile creation.

## Token constraint shape

The provisioning request uses:

```json
{
  "uses": 1,
  "expireTime": "<RFC3339>",
  "newSessionExpireTime": "<RFC3339>",
  "liveConnectConstraints": {
    "model": "models/gemini-3.1-flash-live-preview",
    "config": {
      "responseModalities": ["AUDIO"],
      "systemInstruction": {
        "parts": [
          {
            "text": "<CloudPath interview instruction>"
          }
        ]
      },
      "inputAudioTranscription": {},
      "outputAudioTranscription": {}
    }
  }
}
```

`fieldMask` and `sessionResumption` remain absent. The MVP still uses one
uninterrupted session and falls back to text if it drops.

The browser supplies the same model and response modality during
`ai.live.connect`. The ephemeral token remains the only credential in the
browser; the long-lived API key never crosses the FastAPI boundary.

## Frontend state and data flow

`useVoiceSession.start` becomes an explicit pipeline:

```text
idle
  → requesting microphone
  → requesting token
  → connecting socket
  → listening / speaking
```

Failure behavior:

| Failure | User-visible result | Diagnostic code |
|---|---|---|
| Permission rejected | Continue by text | `microphone_denied` |
| Audio worklet/init failed | Continue by text | `microphone_setup_failed` |
| Token response degraded | Continue by text | `token_unavailable` |
| Token request 403/429/network failure | Continue by text | structured API code |
| Live `onerror` | Preserve answers, continue by text | `live_socket_error` |
| Unexpected Live `onclose` | Preserve answers, continue by text | `live_socket_closed` |

The diagnostic object contains only:

- stable CloudPath code;
- WebSocket close code when available;
- a bounded and redacted close reason;
- current state name;
- elapsed startup milliseconds.

It must not contain the ephemeral token, API key, transcript, audio, request
URL query parameters, or raw provider payload. Production UI shows only the
recovery sentence. Development may emit the sanitized object with
`console.warn`.

Only one terminal fallback transition may run. Concurrent `onerror`,
`onclose`, and `catch` callbacks must be deduplicated so cleanup and copy are
stable.

## Session and retry behavior

The 429 remains intentional. A token that reached provisioning spends the
one-session unit even when the subsequent WebSocket handshake fails. This
prevents a failing browser from creating a token storm and preserves the
authorized budget.

For local retesting after a failed token, use a new browser tab or restart the
API process. The product does not rotate session identifiers automatically to
bypass the per-session limit.

The start action must be idempotent in the browser:

- disable the consent button while permission, token, or connection startup is
  in progress;
- ignore a second invocation while startup is active;
- never issue two token requests for one click;
- React Strict Mode cleanup must not create or repeat a token request.

## Unsupported lesson navigation

The React Flow map may display all route nodes, but only nodes backed by an MVP
lesson are actionable. Other nodes retain their status, mastery, prerequisites,
and visual treatment while exposing non-actionable copy such as
`Contenido próximamente`.

This prevents `POST /api/lesson` requests for unknown nodes and removes the
observed 404 from normal map interaction. Direct requests to an unknown lesson
continue returning the structured backend 404; that contract is correct.

## Security and privacy

- The long-lived Gemini key remains backend-only.
- Ephemeral token responses remain `Cache-Control: no-store`.
- Tokens remain single-use and short-lived.
- No audio is persisted.
- Transcripts remain in React memory only and are removed from persisted
  session state.
- Diagnostic logging is allowlisted and redacted.
- Origin checks and global token limits remain unchanged.
- No billing, deployment, or cloud resource mutation is part of this fix.

## Verification

### Narrow tests

Backend tests prove:

- exact `liveConnectConstraints` structure;
- absence of `bidiGenerateContentSetup`, `fieldMask`, and
  `sessionResumption`;
- one-use and expiry invariants;
- 403, 429, timeout, no-store, and secret non-disclosure behavior.

Frontend tests prove:

- microphone capture starts before token provisioning;
- permission denial spends no token;
- degraded provisioning stops microphone capture;
- a double click emits one token request;
- `onerror` and `onclose` collapse into one fallback;
- diagnostics contain no token or transcript;
- only supported lesson nodes are actionable.

### Live spike

After all local tests pass:

1. Start a fresh API process and a fresh browser context.
2. Request one real ephemeral token without printing its value.
3. Open one real Gemini Live WebSocket.
4. Confirm `onopen` and a stable connected state for at least three seconds.
5. Confirm microphone audio can be sent and input transcription is received.
6. Close the session intentionally and confirm it does not display failure
   copy.

This spike consumes at most one token and stays within the previously
authorized free-tier/USD 10 budget.

### Regression checks

- `pnpm api:test`
- `pnpm contracts:check`
- `pnpm web:test`
- `pnpm web:build`
- `pnpm smoke`

The repository-wide `pnpm check` remains separately affected by the existing
unmirrored Remotion/UI-UX skills and is not weakened to make this slice pass.

## Acceptance criteria

The fix is accepted when:

1. One click produces at most one token request.
2. Denying microphone permission produces zero token requests.
3. A valid token opens a Live connection instead of entering fallback.
4. Live failure displays a useful written fallback and a sanitized diagnostic.
5. A second automatic token request never occurs.
6. The real microphone-to-transcription spike passes once.
7. Clicking any normal route node no longer produces an unsupported lesson
   404.
8. All narrow regression commands pass, with the pre-existing skill-mirror
   gate reported separately.
