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
| `POST /api/profile` | Transcript and answers to a validated `LearnerProfile` plus a starting route | Deterministic profile from the answers |
| `POST /api/lesson` | Micro-lesson with official AWS `SourceRef[]` | Curated local catalog |
| `POST /api/adapt` | Pedagogical `AdaptationDecision` limited to five operations | Deterministic matrix only |
| `GET /api/health` | Availability and per-provider state | Always answers |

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
session budget also reserves at most six interview questions, three Claude
calls, and two AWS Knowledge MCP queries for the later enrichment slice.
