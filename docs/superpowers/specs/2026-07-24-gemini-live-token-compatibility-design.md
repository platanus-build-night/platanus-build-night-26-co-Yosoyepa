# Gemini Live token compatibility design

**Date:** 2026-07-24  
**Status:** Approved for planning  
**Scope:** CloudPath backend token provisioning only

## Context

CloudPath provisions a single-use ephemeral Gemini Live token from
`POST /api/voice/token`. The browser later uses that token to connect directly
to Gemini over WebSockets, while the long-lived Google API key remains in the
backend.

The Free Tier key loaded from `CLOUDPATH_GEMINI_API_KEY` is valid: Gemini
reports the provider as configured, and `POST /v1beta/auth_tokens` returns a token for both an
unconstrained request and a request constrained through
`bidiGenerateContentSetup`.

The newer `liveConnectConstraints` shape shown in Google's ephemeral-token
guide currently returns HTTP 400 `INVALID_ARGUMENT` from the real provisioning
service because that field is not yet recognized. This is a provider rollout
inconsistency, not a credential, billing, region, or quota failure.

## Decision

Use `bidiGenerateContentSetup`, the configuration field accepted by the live
service and documented in the Live API reference, as the authoritative setup
for the token.

The request remains:

- `POST https://generativelanguage.googleapis.com/v1beta/auth_tokens`;
- authenticated with `x-goog-api-key`;
- limited to `uses: 1`;
- available to start a new session until 120 seconds after token mint;
- accepted for messages until 10 minutes after token mint.

The full setup is supplied without a field mask. Gemini therefore ignores
the later browser-provided setup values and uses the configuration embedded by
the CloudPath backend:

- model `models/{CLOUDPATH_GEMINI_LIVE_MODEL}`;
- `generationConfig.responseModalities: ["AUDIO"]`;
- the existing `INTERVIEW_SYSTEM_INSTRUCTION` constant;
- input and output audio transcription.

This MVP intentionally does not configure `sessionResumption`. The interview
uses one uninterrupted WebSocket connection; if it drops, the product
continues through the written interview instead of claiming a resume path that
the fully constrained token cannot support.

## Alternatives rejected

### Try the new shape and fall back

Trying `liveConnectConstraints` first would add a known failing request,
latency, provider noise, and branching to every token mint. It also complicates
the no-retry guarantee. CloudPath can migrate once the real service accepts the
new field.

### Mint an unconstrained token

An unconstrained token works, but it lets the browser select the Live model and
session configuration. The short lifetime and single use reduce exposure but
do not replace server-side constraints.

### Partial field mask for resumable sessions

A future version may use a partial `fieldMask` that locks the model, response
modality, instruction and transcriptions while allowing the browser to supply
`sessionResumption.handle`. That migration is deliberately outside this slice:
it requires a real WebSocket test that receives a handle, disconnects, resumes
with the same token and confirms conversational continuity.

## Components and data flow

Only `cloudpath_api.providers.gemini` changes.

1. `/api/voice/token` validates the request origin and spends the per-session
   and process-wide voice budgets.
2. The Gemini adapter builds an `AuthToken` payload containing
   `bidiGenerateContentSetup`.
3. The adapter makes one provisioning request with a 10-second hard timeout,
   no retry and the API key in a header.
4. On success, the route returns only the ephemeral token plus `expiresAt`,
   `model`, `maxUses` and `degraded`.
5. On failure or timeout, the route returns the existing deterministic written
   interview fallback defined by `DEGRADED_TOKEN` in the voice route.
6. If the later browser WebSocket disconnects, the frontend uses the same
   written fallback; it does not request a second token or advertise resumption.

The endpoint contract, response schema, budgets, CORS policy, body limits and
frontend integration boundary do not change.

## Error handling and security

- Token provisioning remains non-idempotent and is never retried.
- API keys, token values, prompts, transcripts and provider response bodies
  remain absent from logs.
- Token responses keep `Cache-Control: no-store`.
- The model, instruction, audio modality and transcription settings remain
  server-controlled. The browser cannot add a dynamic resumption handle in
  this fully constrained MVP.
- The in-memory global cap remains a demo-scale safeguard, not a durable
  production spend limit.
- Production still requires one API worker plus a provider-side budget control.
- No billing or cloud resource change is part of this work.

## Verification

The implementation is accepted when:

1. Unit tests assert the exact `bidiGenerateContentSetup` shape and absence of
   both `liveConnectConstraints` and `sessionResumption`.
2. The negative cases in `product/api/tests/test_voice.py` still prove origin
   rejection, per-session and global limits, deterministic degradation and
   secret-safe responses.
3. `pnpm api:test` passes.
4. `pnpm contracts:check` passes with no schema drift.
5. `pnpm check` passes.
6. A real local HTTP request to `http://127.0.0.1:8000/api/voice/token` returns
   `degraded: false`, the configured model, `maxUses: 1` and a non-empty token,
   while the token value is filtered from captured output.
7. A second smoke uses a new API process and session id, so the configured
   one-mint-per-session budget remains intentional rather than weakened for
   testing.

The browser audio connection is not proven by this compatibility change and
remains a separate frontend slice. That slice must visibly fall back to text
after a dropped connection.

## Implementation boundaries

- Kimi may own the isolated adapter and unit-test patch.
- The lead owns integration, documentation, real-provider smokes and the final
  decision.
- A Codex subagent performs read-only verification of the changed payload,
  secret handling, logs, token cache headers and budget enforcement.
- MiniMax is limited to mechanical formatting, test-output triage and
  placeholder/contradiction scans.
- No agent may read or print `.env`, credentials or token values.
