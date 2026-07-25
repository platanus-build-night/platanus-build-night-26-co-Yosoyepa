# CloudPath API

Stateless FastAPI boundary for CloudPath. It protects credentials, normalizes
providers, and rejects any provider output that does not validate — the browser
holds the learning state and applies the deterministic adaptation rules.

The frontend lives in a separate repository and deploys to Vercel. This service
exposes only `/api`; the allowed origin is configuration
(`CLOUDPATH_ALLOWED_ORIGINS`), validated locally against the Vite dev server.

## Endpoints

| Route | Purpose | Degraded path |
| --- | --- | --- |
| `POST /api/voice/token` | Single-use, short-lived Gemini Live `v1beta` token restricted to the current model and audio configuration | Text interview |
| `POST /api/profile` | Transcript and answers to one validated route built only from curated blueprint IDs | Claude → MiniMax → deterministic |
| `POST /api/lesson` | Micro-lesson with official AWS `SourceRef[]` | Curated local catalog |
| `POST /api/adapt` | Pedagogical `AdaptationDecision` limited to five operations | Deterministic matrix only |
| `GET /api/health` | Availability and per-provider state | Always answers |

The provisioning adapter uses `bidiGenerateContentSetup`, which the real Free
Tier `v1beta/auth_tokens` service currently accepts for a fully constrained
token. Google's newer `liveConnectConstraints` guide shape returned
`INVALID_ARGUMENT` during the 2026-07-24 smoke and is not attempted on every
mint. `@google/genai` 2.13.0 exposes `liveConnectConstraints` to SDK callers
but converts it to this same `bidiGenerateContentSetup` wire field for the
Gemini Developer API. This MVP uses one uninterrupted voice connection and
falls back to the written interview if it drops; resumable sessions remain a
later partial `fieldMask` WebSocket spike.

## Railway

The repository-root `Dockerfile` is the API deployment boundary. It copies
both `product/api` and `product/contracts`, installs the frozen runtime with
`uv`, and starts Uvicorn on Railway's `$PORT` without syncing dependencies at
startup. `railway.json` selects that Dockerfile and checks `/api/health`.

Configure these values on the Railway service:

```text
CLOUDPATH_ENVIRONMENT=production
CLOUDPATH_GEMINI_API_KEY=<secret>
CLAUDE_API_KEY=<secret>
MINI_MAX_API_KEY=<secret>
CLOUDPATH_ALLOWED_ORIGINS=["https://<frontend-domain>.vercel.app"]
```

Configure `VITE_API_BASE_URL=https://<api-domain>.up.railway.app` in Vercel,
not Railway. Never place either provider key in a `VITE_` variable.

## Commands

```bash
uv sync --extra dev
uv run uvicorn cloudpath_api.main:app --reload --port 8000
uv run pytest
uv run cloudpath-contracts --check
```

## Contracts

`cloudpath_api/models.py` is the single source of truth. `uv run
cloudpath-contracts --write` exports JSON Schema into
`../contracts/schemas/`, which the frontend repository consumes. A test fails
when the checked-in schemas drift.

## Safety

No accounts, no payments, no audio storage. Secrets exist only in backend
environment variables and are never logged or returned. Transcripts, prompts,
and response bodies are never logged — telemetry records provider, duration,
outcome, and whether a fallback was used.

The token route requires an allowlisted `Origin`, returns `Cache-Control:
no-store`, allows one mint per browser session, and has an atomic process-wide
cap. Those are demo-scale defenses, not authentication or a durable monetary
limit: deploy with one worker and a provider-side spend cap. The configured
session budget permits one Claude profile route and one separately capped
MiniMax fallback route, while the three-call Claude allowance remains reserved
for later adaptive features. AWS Knowledge MCP remains capped at two queries.
