# Gemini Live Token Compatibility Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use
> superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use
> checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make `/api/voice/token` mint a server-constrained Gemini Live
ephemeral token against the currently deployed Free Tier provisioning service.

**Architecture:** Keep the existing FastAPI route, budgets, response contract
and raw `httpx` transport. Replace only the unsupported
`liveConnectConstraints` payload member with the accepted
`bidiGenerateContentSetup` representation, then prove the exact request shape
with unit tests and two sanitized real-provider smokes.

**Tech Stack:** Python 3.12, FastAPI, Pydantic Settings, httpx, pytest, pnpm
verification harness, Gemini Live API `v1beta`.

## Global Constraints

- Use `POST https://generativelanguage.googleapis.com/v1beta/auth_tokens`.
- Send the long-lived API key only in the `x-goog-api-key` header.
- Keep `uses: 1`, a 120-second new-session window and a 10-minute absolute
  token expiry.
- Supply the complete server-controlled setup without `fieldMask`.
- Lock the model, `AUDIO` response modality, interview instruction and
  input/output transcription in `bidiGenerateContentSetup`.
- Omit `sessionResumption` in this fully constrained MVP. A dropped browser
  connection degrades to the written interview.
- Defer resumable sessions to a separate partial-`fieldMask` spike with a real
  WebSocket disconnect/resume test.
- Keep one provider attempt with the existing 10-second hard timeout.
- Never print `.env`, the API key, the minted token or provider response bodies.
- Do not change billing, cloud resources, frontend files or API schemas.
- Kimi owns only the adapter and its unit tests; the lead owns integration and
  mutable shared documentation.
- MiniMax may review formatting and test output only.
- A Codex subagent performs read-only security verification after integration.

---

### Task 1: Change the constrained AuthToken payload

**Owner:** One Kimi Code worker in an isolated worktree.

**Files:**

- Modify: `product/api/tests/test_voice.py`
- Modify: `product/api/cloudpath_api/providers/gemini.py`

**Interfaces:**

- Consumes: `Settings.gemini_live_model: str`,
  `INTERVIEW_SYSTEM_INSTRUCTION: str`, `TOKEN_MAX_USES: int`,
  `SESSION_LIFETIME: timedelta`, and `NEW_SESSION_WINDOW: timedelta`.
- Produces:
  `_build_auth_token_request(settings: Settings, now: datetime) -> dict[str, Any]`
  with an authoritative `bidiGenerateContentSetup`.
- Preserves:
  `mint_voice_token(settings, transport=None) ->
  ProviderOutcome[EphemeralVoiceToken]`.

- [ ] **Step 1: Replace the payload-shape test with the expected compatible contract**

```python
def test_request_body_locks_model_via_bidi_generate_content_setup(
    live_settings: Settings,
) -> None:
    payload = gemini._build_auth_token_request(
        live_settings, datetime.now(tz=UTC)
    )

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
    assert payload["uses"] == 1 == gemini.TOKEN_MAX_USES
    assert payload["newSessionExpireTime"] < payload["expireTime"]
```

- [ ] **Step 2: Run the new test and confirm it fails for the old payload**

Run:

```bash
uv sync --directory product/api --extra dev
uv run --directory product/api pytest \
  tests/test_voice.py::test_request_body_locks_model_via_bidi_generate_content_setup -q
```

Expected: dependencies synchronize successfully, then the test FAILS because
`bidiGenerateContentSetup` is absent.

- [ ] **Step 3: Replace the request setup in `_build_auth_token_request`**

```python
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
        "inputAudioTranscription": {},
        "outputAudioTranscription": {},
    },
}
```

Update the module and function docstrings to record both pieces of evidence:
the July 23 guide documents `liveConnectConstraints`, while a sanitized
2026-07-24 Free Tier smoke returned `INVALID_ARGUMENT` for that field and HTTP
200 for `bidiGenerateContentSetup`. Do not claim that the newer field is
retired.

- [ ] **Step 4: Run the narrow voice suite**

Run:

```bash
uv run --directory product/api pytest tests/test_voice.py -q
```

Expected: all voice tests PASS, including the one-attempt assertion and budget
tests.

- [ ] **Step 5: Inspect the owned diff**

Run:

```bash
git diff --check
git diff -- product/api/cloudpath_api/providers/gemini.py \
  product/api/tests/test_voice.py
```

Expected: no whitespace errors; no key, token, `.env` value or unrelated file.

- [ ] **Step 6: Commit the isolated slice**

```bash
git add product/api/cloudpath_api/providers/gemini.py \
  product/api/tests/test_voice.py
git commit -m "fix(api): use compatible Gemini Live token constraints"
```

Required report marker:

```text
KIMI_SLICE_REPORT
commit: <sha>
tests: <exact command and result>
files: product/api/cloudpath_api/providers/gemini.py, product/api/tests/test_voice.py
risks: <none or concise list>
```

### Task 2: Integrate and align current architecture documentation

**Owner:** Lead only, after inspecting the Kimi commit.

**Files:**

- Modify: `.hackathon/PLAN.md`
- Modify: `product/api/README.md`
- Modify: `product/api/cloudpath_api/routes/voice.py` (documentation only)
- Do not modify: `.hackathon/capabilities.json`,
  `.hackathon/CAPABILITY_PLAN.md`, or `.hackathon/architecture-decision.json`;
  those retain the historical discriminator evidence.

**Interfaces:**

- Consumes: Task 1's committed `_build_auth_token_request` behavior.
- Produces: current-state documentation that distinguishes the deployed
  compatibility shape from the newer guide.

- [ ] **Step 1: Inspect the worker commit before integration**

```bash
git show --stat --oneline <kimi-commit>
git show --check <kimi-commit>
git diff main...<kimi-branch> -- \
  product/api/cloudpath_api/providers/gemini.py \
  product/api/tests/test_voice.py
```

Expected: exactly the two owned files and the approved payload change.

- [ ] **Step 2: Integrate the worker commit**

```bash
git cherry-pick <kimi-commit>
```

Expected: clean cherry-pick with no frontend or generated-contract changes.

- [ ] **Step 3: Update the current plan wording**

Replace current-state claims that provisioning uses
`liveConnectConstraints` with:

```text
Gemini Live v1beta provisions the single-use token through the currently
accepted bidiGenerateContentSetup compatibility field. The model, AUDIO
modality, interview instruction and both transcriptions remain locked by the
backend. The MVP uses one uninterrupted connection and falls back to text if it
drops. Resumption is deferred to a partial-fieldMask WebSocket spike. The newer
liveConnectConstraints guide shape is tracked for migration after the real
service accepts it.
```

- [ ] **Step 4: Add the compatibility note to the API README**

Add this paragraph under the voice endpoint or safety section:

```text
The provisioning adapter uses `bidiGenerateContentSetup`, which the real
Free Tier `v1beta/auth_tokens` service currently accepts for a fully
constrained token. Google's newer `liveConnectConstraints` guide shape returned
`INVALID_ARGUMENT` during the 2026-07-24 smoke and is not attempted on every
mint.
```

- [ ] **Step 5: Remove the obsolete resumption promise from the voice route**

Replace the module comment with:

```text
One single-use token per interview; the six questions live inside one
uninterrupted Gemini Live connection. If it drops, the client continues through
the written interview.
```

- [ ] **Step 6: Run documentation and diff checks**

```bash
rg -n "liveConnectConstraints|bidiGenerateContentSetup" \
  .hackathon/PLAN.md product/api/README.md \
  product/api/cloudpath_api/providers/gemini.py \
  product/api/cloudpath_api/routes/voice.py product/api/tests/test_voice.py
git diff --check
```

Expected: current files describe the accepted shape without rewriting
historical generated evidence.

- [ ] **Step 7: Commit current-state documentation**

```bash
git add .hackathon/PLAN.md product/api/README.md \
  product/api/cloudpath_api/routes/voice.py
git commit -m "docs: record Gemini token provisioning compatibility"
```

### Task 3: Verify local, security and real-provider behavior

**Owner:** Lead executes commands; Codex quality verifier independently reviews
the final diff and evidence. MiniMax may categorize warnings only.

**Files:**

- Modify after successful commands: `.hackathon/state.json`
- Read only: all source, tests and documentation

**Interfaces:**

- Consumes: integrated Tasks 1 and 2.
- Produces: fresh receipts and a
  `HACKATHON_VERIFICATION_REPORT`.

- [ ] **Step 1: Run the narrow and full local checks**

```bash
pnpm api:test
pnpm contracts:check
pnpm check
```

Expected: 69 tests or more PASS, 15 schemas PASS, setup/skill checks and all
harness tests PASS.

- [ ] **Step 2: Start one local API process**

```bash
uv run --directory product/api uvicorn cloudpath_api.main:app \
  --host 127.0.0.1 --port 8000
```

Expected: application startup completes. Never enable verbose HTTP/provider
body logging.

- [ ] **Step 3: Run the first sanitized provider smoke**

Call `POST http://127.0.0.1:8000/api/voice/token` with:

```text
Origin: http://localhost:5173
x-cloudpath-session: live-provider-smoke-a
```

Filter the JSON before printing it to exactly:

```json
{
  "degraded": false,
  "model": "gemini-3.1-flash-live-preview",
  "maxUses": 1,
  "token_present": true
}
```

The filter must evaluate token length in memory and must never emit the token.

- [ ] **Step 4: Restart the API and repeat the sanitized smoke**

Stop the first process, start a fresh process with the same command and use
session `live-provider-smoke-b`.

Expected: the same sanitized result. A fresh process proves reproducibility
without weakening the intentional one-session and process-wide counters.

- [ ] **Step 5: Run failure and security checks**

```bash
git diff --check
rg -n --hidden \
  "(AIza[0-9A-Za-z_-]{20,}|GEMINI_API_KEY=.+|auth_tokens/.+token)" \
  --glob '!.env' --glob '!product/api/.venv/**' .
```

Also call `/api/voice/token` without `Origin` and confirm HTTP 403 without a
provider call. Expected: no credential match in tracked artifacts and the
negative request is rejected.

- [ ] **Step 6: Obtain independent Codex verification**

The read-only verifier must inspect:

- exact payload and absence of `liveConnectConstraints`;
- server control of model, instruction, modality and transcription;
- absence of `sessionResumption` and truthful text fallback on disconnect;
- one attempt, timeout, cache headers, origin order and budgets;
- no secrets in diff or command output;
- evidence from both real smokes.

Required report marker:

```text
HACKATHON_VERIFICATION_REPORT
Commands run: <commands and outcomes>
Requirement evidence: <mapping>
Failures or gaps: <browser audio and any other unverified requirement>
Residual risk: <Free Tier, provider rollout, in-memory cap>
Verdict: PASS or FAIL for this backend compatibility slice
```

- [ ] **Step 7: Record canonical receipts sequentially**

```bash
pnpm verify -- pnpm api:test
pnpm verify -- pnpm contracts:check
pnpm verify -- pnpm check
```

Expected: three successful receipt timestamps. Run sequentially because each
command writes `.hackathon/state.json`.

- [ ] **Step 8: Commit receipts and confirm a clean worktree**

```bash
git add .hackathon/state.json
git commit -m "chore(verify): record Gemini Live compatibility evidence"
git status --short
pnpm status
```

Expected: clean worktree and phase `verify`. Do not claim phase `demo` until the
browser audio path, deployment, fallback artifact and rehearsal are complete.
