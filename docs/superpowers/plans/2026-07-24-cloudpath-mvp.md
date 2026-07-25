# CloudPath MVP Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use
> `superpowers:subagent-driven-development` (recommended) or
> `superpowers:executing-plans` to implement this plan task-by-task. Steps use
> checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ship an open-source, deployed CloudPath demo that interviews an AWS
Cloud Practitioner learner, renders a personalized learning graph, and visibly
recalibrates it after a high-confidence wrong answer.

**Architecture:** The Vite/React frontend owns session state, the deterministic
adaptation under 300 ms, and the judged visual experience. The stateless
FastAPI service protects provider credentials and returns schema-validated
profile, lesson, adaptation, health, and Gemini token responses. Checked-in
fixtures keep the complete two-minute path operational without Gemini, Claude,
or AWS Knowledge MCP.

**Tech Stack:** Python 3.12, FastAPI, Pydantic 2, Anthropic Python SDK, MCP
Streamable HTTP, Vite 8, React 19, TypeScript, Tailwind CSS 4,
`@xyflow/react`, Motion, Zustand, Google Gen AI JavaScript SDK, Vitest,
Testing Library, and Playwright.

## Global Constraints

- The only certification is AWS Certified Cloud Practitioner (CLF-C02).
- The interview has at most six questions and always offers a written fallback.
- The initial route contains 6–10 nodes; the judged intervention is
  `security-iam-vs-kms`.
- The immediate graph response completes locally in less than 300 ms.
- The deterministic path makes no outbound provider calls.
- Gemini, Claude, and AWS MCP hard limits are 10, 16, and 8 seconds.
- Never log audio, transcripts, prompts, provider bodies, credentials, or
  ephemeral tokens.
- Keep all long-lived credentials in the backend; the browser receives only a
  short-lived Gemini token.
- Keep the total provider budget within the already authorized USD 10. Do not
  deploy or incur spend without a separate approval at the release checkpoint.
- Frontend repository:
  `../platanus-build-night-26-co-Yosoyepa`.
- Backend and contract repository: the repository containing this plan.
- Fields are camelCase on the wire and snake_case in Python.
- User-facing copy is Spanish. Code identifiers and wire enums remain English.
- HyperFrames produces only a frozen background asset; React Flow and Motion
  own interactive product animation.
- No login, database, other certifications, real AWS resources, Jupyter,
  sandbox IDE, payments, community, or analytics.

---

## File Structure

### Backend and contracts repository

- `product/api/cloudpath_api/middleware.py`: bounded request-body middleware.
- `product/api/cloudpath_api/origin.py`: voice-token `Origin` validation.
- `product/api/cloudpath_api/services/profile.py`: deterministic profile and
  route generation.
- `product/api/cloudpath_api/services/lesson.py`: local lesson and normalized
  source selection.
- `product/api/cloudpath_api/services/adapt.py`: deterministic/cloud decision
  orchestration.
- `product/api/cloudpath_api/providers/anthropic.py`: structured Claude calls.
- `product/api/cloudpath_api/providers/aws_knowledge.py`: read-only MCP lookup.
- `product/api/cloudpath_api/routes/health.py`: provider configuration state.
- `product/api/cloudpath_api/routes/profile.py`: `/api/profile`.
- `product/api/cloudpath_api/routes/lesson.py`: `/api/lesson`.
- `product/api/cloudpath_api/routes/adapt.py`: `/api/adapt`.
- `product/api/cloudpath_api/routes/voice.py`: hardened `/api/voice/token`.
- `product/api/tests/test_app.py`: mounted-route and middleware tests.
- `product/api/tests/test_profile.py`: profile and route tests.
- `product/api/tests/test_lesson.py`: MCP fallback and source tests.
- `product/api/tests/test_adapt_route.py`: endpoint and stale-patch tests.
- `product/api/tests/test_providers.py`: provider timeout/invalid-output tests.
- `scripts/smoke.mjs`: deterministic HTTP smoke path.

### Frontend repository

- `package.json`, `vite.config.ts`, `tsconfig*.json`: Vite project and commands.
- `scripts/sync-contracts.mjs`: vendored, pinned contract copy.
- `src/contracts/vendor/`: copied schemas, fixtures, matrix, and source catalog.
- `src/contracts/types.ts`: TypeScript wire types matching the frozen schemas.
- `src/contracts/validate.ts`: Ajv validation at the HTTP boundary.
- `src/lib/api.ts`: typed FastAPI client with timeout and fallback behavior.
- `src/lib/adaptation.ts`: deterministic matrix and patch application.
- `src/lib/voice.ts`: Gemini Live connection and audio/transcript lifecycle.
- `src/store/session.ts`: Zustand session state and persisted safe subset.
- `src/components/interview/VoiceInterview.tsx`: voice/text interview state.
- `src/components/map/LearningMap.tsx`: React Flow canvas and viewport.
- `src/components/map/LearningNodeCard.tsx`: accessible custom node.
- `src/components/lesson/LessonPanel.tsx`: lesson, assessment, confidence.
- `src/components/adaptation/AdaptationNotice.tsx`: explanation and source.
- `src/components/status/ProviderStatus.tsx`: explicit degraded states.
- `src/App.tsx`: single-page demo state machine.
- `src/index.css`: Mission Control tokens and responsive layout.
- `public/media/mission-control-loop.webm`: optional frozen HyperFrames asset.
- `tests/demo.spec.ts`: deterministic Playwright demo.

---

### Task 1: Freeze and Vendor the Cross-Repository Contracts

**Files:**

- Modify: `product/contracts/README.md`
- Create: `../platanus-build-night-26-co-Yosoyepa/scripts/sync-contracts.mjs`
- Create: `../platanus-build-night-26-co-Yosoyepa/src/contracts/types.ts`
- Create: `../platanus-build-night-26-co-Yosoyepa/src/contracts/vendor/**`
- Test: `../platanus-build-night-26-co-Yosoyepa/src/contracts/contracts.test.ts`

**Interfaces:**

- Consumes: the 15 JSON Schemas and curated JSON in `product/contracts`.
- Produces: `ProfileResponse`, `LessonResponse`, `AdaptResponse`,
  `VoiceTokenResponse`, and `HealthResponse` TypeScript types plus a pinned
  local copy that Vercel can build without the backend repository.

- [ ] **Step 1: Prove the backend contracts are internally synchronized**

Run:

```bash
pnpm verify -- pnpm contracts:check
```

Expected: `15 schemas are synchronized` and exit code 0.

- [ ] **Step 2: Add a deterministic contract synchronization script**

Create `scripts/sync-contracts.mjs` in the frontend repository:

```js
import { cpSync, mkdirSync, rmSync } from "node:fs";
import { resolve } from "node:path";
import { fileURLToPath } from "node:url";

const frontendRoot = resolve(fileURLToPath(new URL("..", import.meta.url)));
const defaultSource = resolve(
  frontendRoot,
  "../agentic-dev-hackathon-setup/product/contracts",
);
const source = resolve(process.env.CLOUDPATH_CONTRACTS_DIR ?? defaultSource);
const target = resolve(frontendRoot, "src/contracts/vendor");

rmSync(target, { recursive: true, force: true });
mkdirSync(target, { recursive: true });
for (const entry of [
  "schemas",
  "fixtures",
  "catalog",
  "adaptation-matrix.json",
  "blueprint.json",
]) {
  cpSync(resolve(source, entry), resolve(target, entry), { recursive: true });
}
console.log(`CloudPath contracts synchronized from ${source}`);
```

- [ ] **Step 3: Define the frozen frontend wire types**

Create `src/contracts/types.ts` with the exact camelCase properties from the
checked-in schemas. The central union must be:

```ts
export type Confidence = "low" | "high";
export type LearningFormat = "video" | "text" | "practice" | "oral_explanation";
export type NodeStatus =
  | "locked"
  | "available"
  | "in_progress"
  | "mastered"
  | "needs_review";

export type AdaptationOperation =
  | { type: "insert_node"; node: LearningNode; afterNodeId: string }
  | { type: "reinforce_node"; nodeId: string; masteryDelta: number }
  | { type: "unlock_node"; nodeId: string }
  | { type: "reorder_after"; nodeId: string; afterNodeId: string }
  | { type: "replace_format"; nodeId: string; format: LearningFormat };

export interface AdaptResponse {
  decision: {
    requestRouteVersion: number;
    diagnosis: string;
    rationale: string;
    operations: AdaptationOperation[];
    sourceRefs: SourceRef[];
  };
  degraded: boolean;
  source: "claude" | "deterministic";
}
```

Define the remaining properties by reading the corresponding schemas rather
than inventing optional fields.

- [ ] **Step 4: Write the contract fixture test**

Create `src/contracts/contracts.test.ts`:

```ts
import { describe, expect, it } from "vitest";
import route from "./vendor/fixtures/demo-route.json";
import lesson from "./vendor/fixtures/iam-vs-kms-lesson.json";

describe("vendored CloudPath contracts", () => {
  it("keeps the intervention out of the initial route", () => {
    expect(route.nodes).toHaveLength(8);
    expect(route.nodes.some((node) => node.id === "security-iam-vs-kms")).toBe(false);
    expect(route.routeVersion).toBe(1);
  });

  it("ships a sourced IAM versus KMS lesson", () => {
    expect(lesson.nodeId).toBe("security-iam-vs-kms");
    expect(lesson.sourceRefs.length).toBeGreaterThan(0);
    expect(lesson.sourceRefs.every((ref) => new URL(ref.url).hostname.endsWith("amazon.com"))).toBe(true);
  });
});
```

- [ ] **Step 5: Synchronize and commit the frozen boundary**

Run in the frontend repository:

```bash
node scripts/sync-contracts.mjs
pnpm test -- --run src/contracts/contracts.test.ts
git add scripts src/contracts
git commit -m "chore: freeze CloudPath integration contracts"
```

Expected: two contract tests pass.

---

### Task 2: Harden and Mount the FastAPI Foundation

**Files:**

- Modify: `product/api/cloudpath_api/config.py`
- Modify: `product/api/cloudpath_api/session.py`
- Modify: `product/api/cloudpath_api/deps.py`
- Modify: `product/api/cloudpath_api/providers/gemini.py`
- Modify: `product/api/cloudpath_api/routes/voice.py`
- Modify: `product/api/cloudpath_api/main.py`
- Create: `product/api/cloudpath_api/middleware.py`
- Create: `product/api/cloudpath_api/origin.py`
- Create: `product/api/cloudpath_api/routes/health.py`
- Test: `product/api/tests/test_app.py`
- Modify: `product/api/tests/test_voice.py`

**Interfaces:**

- Consumes: `Settings`, `SessionBudgetTracker`, and `VoiceTokenResponse`.
- Produces: mounted `/api/health` and `/api/voice/token`, body cap,
  `Cache-Control: no-store`, per-session voice cap, and process-wide token cap.

- [ ] **Step 1: Write failing application-surface tests**

Add tests that exercise `create_app`, not an isolated router:

```py
def test_real_app_mounts_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] in {"ok", "degraded"}


def test_chunked_body_over_limit_is_rejected(client):
    response = client.post(
        "/api/profile",
        content=b"x" * 65_000,
        headers={"content-type": "application/json"},
    )
    assert response.status_code == 413


def test_voice_token_rejects_unknown_origin(client):
    response = client.post(
        "/api/voice/token",
        headers={
            "origin": "https://attacker.example",
            "x-cloudpath-session": "demo-session",
        },
    )
    assert response.status_code == 403
```

Run:

```bash
pnpm api:test -- tests/test_app.py -q
```

Expected: failures because the routes and streaming body cap do not exist.

- [ ] **Step 2: Correct provider and budget configuration**

Change the defaults in `config.py`:

```py
class SessionBudget(BaseModel):
    max_interview_questions: int = 6
    max_voice_sessions: int = 1
    max_voice_tokens_global: int = 25
    max_claude_calls: int = 3
    max_mcp_queries: int = 2
    ttl_seconds: int = 3600


class Settings(BaseSettings):
    anthropic_model: str = "claude-sonnet-5"
    gemini_live_model: str = "gemini-3.1-flash-live-preview"
```

Add `VOICE_SESSION` to `BudgetKind`, map it to `max_voice_sessions`, and add a
thread-safe `GlobalVoiceBudget.spend()` whose process-wide limit is
`max_voice_tokens_global`.

- [ ] **Step 3: Replace the legacy Gemini constraint payload**

Keep the short expiry and two-use reconnection policy, but build the current
request shape:

```py
return {
    "uses": TOKEN_MAX_USES,
    "expireTime": _rfc3339(now + SESSION_LIFETIME),
    "newSessionExpireTime": _rfc3339(now + NEW_SESSION_WINDOW),
    "liveConnectConstraints": {
        "model": f"models/{settings.gemini_live_model}",
        "config": {
            "responseModalities": ["AUDIO"],
            "systemInstruction": {
                "parts": [{"text": INTERVIEW_SYSTEM_INSTRUCTION}]
            },
            "inputAudioTranscription": {},
            "outputAudioTranscription": {},
        },
    },
}
```

Update the transport URL/API version only after checking the current official
guide at
`https://ai.google.dev/gemini-api/docs/live-api/ephemeral-tokens`.

- [ ] **Step 4: Implement the bounded body middleware**

Create an ASGI middleware that buffers at most `max_body_bytes`, returns a JSON
413 before calling the route, and replays the buffered `http.request` messages
to FastAPI. Test both `Content-Length` and multiple `more_body=True` messages;
do not rely only on the header.

- [ ] **Step 5: Harden the token route**

The route must spend `BudgetKind.VOICE_SESSION`, spend the global voice budget,
require an allowed `Origin`, and set:

```py
response.headers["Cache-Control"] = "no-store"
response.headers["Pragma"] = "no-cache"
```

An absent or invalid origin returns 403. Exhausted session/global budgets return
429. Provider failure still returns HTTP 200 with `degraded=true`.

- [ ] **Step 6: Mount health and voice in the real application**

Implement:

```py
from cloudpath_api.routes import health, voice


def feature_routers() -> Sequence[APIRouter]:
    return (health.router, voice.router)
```

`GET /api/health` derives provider state from configuration and performs no
outbound calls.

- [ ] **Step 7: Run and record the backend foundation checks**

Run:

```bash
pnpm verify -- pnpm api:test
pnpm verify -- pnpm contracts:check
git add product/api .env.example
git commit -m "feat: harden and mount CloudPath API foundation"
```

Expected: all backend tests and all 15 schema checks pass.

---

### Task 3: Deliver the Deterministic Backend Demo Path

**Files:**

- Create: `product/api/cloudpath_api/services/__init__.py`
- Create: `product/api/cloudpath_api/services/profile.py`
- Create: `product/api/cloudpath_api/services/lesson.py`
- Create: `product/api/cloudpath_api/services/adapt.py`
- Create: `product/api/cloudpath_api/routes/profile.py`
- Create: `product/api/cloudpath_api/routes/lesson.py`
- Create: `product/api/cloudpath_api/routes/adapt.py`
- Modify: `product/api/cloudpath_api/main.py`
- Test: `product/api/tests/test_profile.py`
- Test: `product/api/tests/test_lesson.py`
- Test: `product/api/tests/test_adapt_route.py`

**Interfaces:**

- Consumes: `ProfileRequest`, `LessonRequest`, `AdaptRequest`, blueprint,
  fixtures, source catalog, and adaptation matrix.
- Produces: all deterministic responses required by the two-minute path.

- [ ] **Step 1: Write the failing deterministic endpoint test**

```py
def test_demo_path_returns_profile_lesson_and_intervention(client):
    profile = client.post("/api/profile", json={"transcript": "", "answers": []})
    assert profile.status_code == 200
    assert 6 <= len(profile.json()["route"]["nodes"]) <= 10
    assert profile.json()["source"] == "deterministic"

    lesson = client.post(
        "/api/lesson",
        json={
            "profile": profile.json()["profile"],
            "nodeId": "security-iam-vs-kms",
        },
    )
    assert lesson.status_code == 200
    assert lesson.json()["lesson"]["sourceRefs"]

    attempt = load_demo_attempt().model_dump(mode="json", by_alias=True)
    adapted = client.post(
        "/api/adapt",
        json={
            "profile": profile.json()["profile"],
            "routeVersion": 1,
            "nodeIds": [node["id"] for node in profile.json()["route"]["nodes"]],
            "attempts": [attempt],
        },
    )
    operation_types = [
        operation["type"] for operation in adapted.json()["decision"]["operations"]
    ]
    assert "insert_node" in operation_types
    assert adapted.json()["source"] == "deterministic"
```

Run and expect 404 for the missing routes.

- [ ] **Step 2: Implement profile and route fallback**

Expose:

```py
def deterministic_profile(request: ProfileRequest) -> LearnerProfile:
    if not request.answers:
        return load_demo_profile()
    values = {answer.question_id: answer.answer for answer in request.answers}
    return LearnerProfile(
        goal=values.get("goal", "Aprobar AWS Cloud Practitioner"),
        weekly_minutes=max(30, min(1200, int(values.get("weekly_minutes", "120")))),
        experience_level=values.get("experience_level", "beginner"),
        preferred_formats=[
            value
            for value in values.get("preferred_formats", "video,practice").split(",")
            if value in {"video", "text", "practice", "oral_explanation"}
        ],
        strengths=[],
        gaps=["security_and_compliance"],
    )


def deterministic_route(profile: LearnerProfile) -> RouteState:
    route = load_demo_route().model_copy(deep=True)
    preferred = profile.preferred_formats[0]
    for node in route.nodes:
        if preferred in {LearningFormat.VIDEO, LearningFormat.PRACTICE}:
            node.format = preferred
    return route
```

Invalid numeric or enum input must fall back to the safe default instead of
raising 500.

- [ ] **Step 3: Implement lesson fallback**

For the MVP, accept only `security-iam-vs-kms`. Return
`load_demo_lesson()` plus catalog sources, deduplicated by URL. An unknown node
returns 404 with `{"detail":{"code":"lesson_not_found"}}`.

- [ ] **Step 4: Implement adaptation fallback**

Use the last attempt, `apply_matrix`, `load_intervention_node`, and
`deterministic_decision`. Validate against `request.node_ids`; then return
`AdaptResponse(source="deterministic", degraded=True)`. Never mutate server
state.

- [ ] **Step 5: Mount all deterministic routes**

`feature_routers()` must now return:

```py
return (
    health.router,
    voice.router,
    profile.router,
    lesson.router,
    adapt.router,
)
```

- [ ] **Step 6: Verify and commit the backend demo path**

Run:

```bash
pnpm verify -- pnpm api:test
pnpm verify -- pnpm contracts:check
git add product/api
git commit -m "feat: add deterministic CloudPath API path"
```

Expected: tests pass through `create_app` and no provider credential is needed.

---

### Task 4: Bootstrap the Mission Control Frontend

**Files:**

- Create/modify: `../platanus-build-night-26-co-Yosoyepa/package.json`
- Create: `../platanus-build-night-26-co-Yosoyepa/vite.config.ts`
- Create: `../platanus-build-night-26-co-Yosoyepa/src/main.tsx`
- Create: `../platanus-build-night-26-co-Yosoyepa/src/App.tsx`
- Create: `../platanus-build-night-26-co-Yosoyepa/src/index.css`
- Create: `../platanus-build-night-26-co-Yosoyepa/src/components/status/ProviderStatus.tsx`
- Test: `../platanus-build-night-26-co-Yosoyepa/src/App.test.tsx`

**Interfaces:**

- Consumes: the approved design kit in `docs/design/cloudpath`.
- Produces: a responsive, accessible shell that explains CloudPath in under ten
  seconds and hosts interview, map, lesson, and adaptation stages.

- [ ] **Step 1: Scaffold without overwriting the repository metadata**

From the frontend repository:

```bash
cloudpath_scaffold_dir="$(mktemp -d)"
pnpm create vite "$cloudpath_scaffold_dir/web" --template react-ts
rsync -a --ignore-existing --exclude .git "$cloudpath_scaffold_dir/web/" ./
pnpm install
pnpm add @xyflow/react motion zustand @google/genai ajv lucide-react
pnpm add -D tailwindcss @tailwindcss/vite vitest jsdom @testing-library/react @testing-library/jest-dom @playwright/test
```

The existing `README.md`, `build-night-project.json`, and `project-logo.png`
must remain unchanged.

- [ ] **Step 2: Configure Vite, Tailwind, tests, and API proxy**

Use the current Tailwind Vite plugin:

```ts
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    proxy: {
      "/api": "http://127.0.0.1:8000",
    },
  },
  test: {
    environment: "jsdom",
    setupFiles: "./src/test/setup.ts",
  },
});
```

Add scripts: `dev`, `build`, `typecheck`, `test`, `test:e2e`,
`contracts:sync`, and `check` (`typecheck && test -- --run && build`).

- [ ] **Step 3: Define the visual tokens**

Start `src/index.css` with:

```css
@import "tailwindcss";

:root {
  color-scheme: dark;
  --ink-950: #06101f;
  --ink-900: #0a1830;
  --violet: #8b5cf6;
  --cyan: #22d3ee;
  --orange: #fb923c;
  --green: #34d399;
  --text: #eef6ff;
  --muted: #91a4be;
  font-family: Inter, system-ui, sans-serif;
  background: var(--ink-950);
  color: var(--text);
}

body {
  margin: 0;
  min-width: 320px;
  min-height: 100vh;
  background:
    radial-gradient(circle at 20% 10%, rgb(139 92 246 / 18%), transparent 32rem),
    radial-gradient(circle at 80% 30%, rgb(34 211 238 / 12%), transparent 28rem),
    var(--ink-950);
}

@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    transition-duration: 0.01ms !important;
  }
}
```

Use Space Grotesk only for headings and JetBrains Mono only for compact
telemetry labels.

- [ ] **Step 4: Write and satisfy the shell test**

```tsx
it("explains the product and exposes a deterministic start", () => {
  render(<App />);
  expect(screen.getByRole("heading", { name: /tu ruta aws/i })).toBeVisible();
  expect(screen.getByRole("button", { name: /comenzar diagnóstico/i })).toBeEnabled();
  expect(screen.getByText(/modo respaldo disponible/i)).toBeVisible();
});
```

Build the smallest shell that passes. Do not build the map in this task.

- [ ] **Step 5: Verify and commit the shell**

```bash
pnpm check
git add .
git commit -m "feat: bootstrap CloudPath mission control"
```

---

### Task 5: Implement Session State and Local Adaptation

**Files:**

- Create: `../platanus-build-night-26-co-Yosoyepa/src/lib/api.ts`
- Create: `../platanus-build-night-26-co-Yosoyepa/src/lib/adaptation.ts`
- Create: `../platanus-build-night-26-co-Yosoyepa/src/store/session.ts`
- Test: `../platanus-build-night-26-co-Yosoyepa/src/lib/adaptation.test.ts`
- Test: `../platanus-build-night-26-co-Yosoyepa/src/store/session.test.ts`

**Interfaces:**

- Consumes: vendored matrix/fixtures and typed backend envelopes.
- Produces: `useSessionStore`, `applyImmediateAttempt`, `applyCloudDecision`,
  and typed API functions.

- [ ] **Step 1: Write the four-cell adaptation test**

```ts
it.each([
  [true, "high", 12],
  [true, "low", 8],
  [false, "high", -15],
  [false, "low", -8],
] as const)("maps correctness and confidence", (correct, confidence, delta) => {
  expect(getImmediateOutcome({ correct, confidence }).masteryDelta).toBe(delta);
});
```

Also assert that a cloud decision with
`requestRouteVersion !== route.routeVersion` is ignored.

- [ ] **Step 2: Implement pure route operations**

Expose:

```ts
export function applyDecision(
  route: RouteState,
  decision: AdaptationDecision,
): RouteState {
  if (decision.requestRouteVersion !== route.routeVersion) return route;
  const next = structuredClone(route);
  for (const operation of decision.operations) {
    applyAllowedOperation(next, operation);
  }
  next.routeVersion += 1;
  return next;
}
```

Reject unknown node IDs, duplicate inserted IDs, and any operation type outside
the five-member union before changing the clone.

- [ ] **Step 3: Implement the persisted safe state**

The Zustand store persists only profile, route, attempts, current stage, and
written interview answers. It must not persist audio, transcript, provider
tokens, or error bodies.

```ts
export type DemoStage = "welcome" | "interview" | "map" | "lesson" | "adapted";

export interface SessionActions {
  startInterview(): void;
  loadProfile(response: ProfileResponse): void;
  recordAttempt(attempt: Attempt): void;
  applyImmediateAttempt(attempt: Attempt): void;
  applyCloudDecision(response: AdaptResponse): void;
  resetDemo(): void;
}
```

- [ ] **Step 4: Implement the API client**

Use `AbortSignal.timeout` with the exact hard limits. Parse JSON only after
checking `response.ok`; validate the response envelope with Ajv. Return a typed
`{ ok: false; reason: "timeout" | "network" | "invalid" | "http" }` instead of
throwing into components.

- [ ] **Step 5: Verify persistence and commit**

```bash
pnpm test -- --run src/lib/adaptation.test.ts src/store/session.test.ts
pnpm check
git add src
git commit -m "feat: add local adaptive learning state"
```

---

### Task 6: Build the Judged React Flow Experience

**Files:**

- Create: `../platanus-build-night-26-co-Yosoyepa/src/components/map/LearningNodeCard.tsx`
- Create: `../platanus-build-night-26-co-Yosoyepa/src/components/map/LearningMap.tsx`
- Create: `../platanus-build-night-26-co-Yosoyepa/src/components/lesson/LessonPanel.tsx`
- Create: `../platanus-build-night-26-co-Yosoyepa/src/components/adaptation/AdaptationNotice.tsx`
- Modify: `../platanus-build-night-26-co-Yosoyepa/src/App.tsx`
- Test: `../platanus-build-night-26-co-Yosoyepa/src/components/map/LearningMap.test.tsx`

**Interfaces:**

- Consumes: `RouteState`, `Lesson`, `Attempt`, and store actions.
- Produces: the visible map, sourced lesson, confidence assessment, insertion
  animation, and explanation required by the rubric.

- [ ] **Step 1: Write the judged interaction test**

```tsx
it("inserts IAM versus KMS after a high-confidence wrong answer", async () => {
  render(<App initialMode="demo" />);
  await user.click(screen.getByRole("button", { name: /usar perfil demo/i }));
  await user.click(screen.getByRole("button", { name: /abrir fundamentos de iam/i }));
  await user.click(screen.getByLabelText(/política de iam/i));
  await user.click(screen.getByRole("button", { name: /confianza alta/i }));
  await user.click(screen.getByRole("button", { name: /responder/i }));
  expect(await screen.findByText(/iam frente a kms/i)).toBeVisible();
  expect(screen.getByText(/respuesta incorrecta con confianza alta/i)).toBeVisible();
  expect(screen.getByRole("link", { name: /aws key management service/i })).toHaveAttribute(
    "href",
    expect.stringContaining("docs.aws.amazon.com"),
  );
});
```

- [ ] **Step 2: Implement accessible custom nodes**

Define `nodeTypes` outside the component:

```tsx
const nodeTypes = { learning: LearningNodeCard };
```

Each node exposes title, duration, format, mastery, status, and an accessible
button. Color is redundant with icon/text so status remains understandable
without color.

- [ ] **Step 3: Implement the controlled graph**

Use `useNodesState`, `useEdgesState`, `ReactFlowProvider`, and
`useReactFlow().fitView`. Keep layout deterministic with fixed positions from
route order; do not add an automatic layout dependency during the hackathon.
When `security-iam-vs-kms` appears, focus it after the DOM update.

- [ ] **Step 4: Add Motion choreography**

Use Motion for:

1. current-node cyan pulse;
2. incorrect/high-confidence orange shockwave;
3. violet route edge sweep;
4. inserted-node scale/fade from 0.85 to 1;
5. explanation panel slide-in.

All five transitions must settle in at most 1.2 seconds and honor
`prefers-reduced-motion`.

- [ ] **Step 5: Add lesson, assessment, and source evidence**

Render the IAM/KMS lesson in a side panel. The answer flow requires an option
and explicit low/high confidence before enabling `Responder`. Show the source
title, provider, retrieval date, and `cached` badge.

- [ ] **Step 6: Verify and commit the visible slice**

```bash
pnpm test -- --run src/components/map/LearningMap.test.tsx
pnpm check
git add src
git commit -m "feat: build adaptive AWS learning map"
```

---

### Task 7: Complete the Voice Risk Spike

**Files:**

- Create: `../platanus-build-night-26-co-Yosoyepa/src/lib/voice.ts`
- Create: `../platanus-build-night-26-co-Yosoyepa/src/components/interview/VoiceInterview.tsx`
- Modify: `../platanus-build-night-26-co-Yosoyepa/src/App.tsx`
- Test: `../platanus-build-night-26-co-Yosoyepa/src/components/interview/VoiceInterview.test.tsx`
- Create: `../platanus-build-night-26-co-Yosoyepa/tests/voice-spike.spec.ts`

**Interfaces:**

- Consumes: `/api/voice/token`, `@google/genai`, microphone permission, and the
  six-question written form.
- Produces: audible conversation, input/output transcript, clean session close,
  and automatic written fallback after five seconds or any permission failure.

- [ ] **Step 1: Write the fallback component test**

```tsx
it("switches to text when microphone permission is denied", async () => {
  vi.spyOn(navigator.mediaDevices, "getUserMedia").mockRejectedValue(
    new DOMException("denied", "NotAllowedError"),
  );
  render(<VoiceInterview onComplete={vi.fn()} />);
  await user.click(screen.getByRole("button", { name: /activar micrófono/i }));
  expect(await screen.findByRole("form", { name: /entrevista escrita/i })).toBeVisible();
  expect(screen.getByText(/tu ruta funciona también sin voz/i)).toBeVisible();
});
```

- [ ] **Step 2: Implement the explicit voice state machine**

Use:

```ts
export type VoiceState =
  | "idle"
  | "requesting_permission"
  | "connecting"
  | "listening"
  | "speaking"
  | "complete"
  | "fallback";
```

No state can display an indefinite spinner. `connecting` starts a five-second
timer that exposes `Continuar por texto`; ten seconds forces fallback.

- [ ] **Step 3: Connect with the ephemeral token**

Construct `GoogleGenAI({ apiKey: token.token })`, connect to
`gemini-3.1-flash-live-preview`, process every part in each server-content event,
append input/output transcription, play returned PCM audio, and call
`session.close()` plus `MediaStreamTrack.stop()` on completion/unmount.

The client must not send a different system instruction or model; those values
are locked by the backend token constraints.

- [ ] **Step 4: Run the 45-minute kill criterion**

With a real key supplied only through backend environment:

```bash
pnpm dev
pnpm test:e2e -- tests/voice-spike.spec.ts --headed
```

Pass only if a human hears both sides, sees the transcript, completes the
interview, and no credential appears in browser source/network payloads other
than the ephemeral token. If it fails at 45 minutes, mark voice as bonus and
use the written interview in the main demo.

- [ ] **Step 5: Commit the proven outcome**

Commit the live path only if it passes. Otherwise commit the tested fallback
and document the voice limitation:

```bash
git add src tests README.md
git commit -m "feat: add resilient voice interview"
```

---

### Task 8: Add Claude and AWS Knowledge Enrichment Behind Fallbacks

**Files:**

- Create: `product/api/cloudpath_api/providers/anthropic.py`
- Create: `product/api/cloudpath_api/providers/aws_knowledge.py`
- Modify: `product/api/cloudpath_api/services/profile.py`
- Modify: `product/api/cloudpath_api/services/lesson.py`
- Modify: `product/api/cloudpath_api/services/adapt.py`
- Test: `product/api/tests/test_providers.py`
- Test: `product/api/tests/test_profile.py`
- Test: `product/api/tests/test_lesson.py`
- Test: `product/api/tests/test_adapt_route.py`

**Interfaces:**

- Consumes: Claude Sonnet 5 structured output and AWS Knowledge MCP read-only
  search/read tools.
- Produces: validated enrichment with deterministic fallback on missing config,
  timeout, refusal, invalid schema, stale version, or MCP failure.

- [ ] **Step 1: Write provider failure tests**

Test missing credentials, timeout, Claude refusal, invalid JSON, non-AWS URL,
MCP timeout, and stale route version. Every case returns HTTP 200 with a
deterministic response and `degraded=true`; no case mutates route state.

- [ ] **Step 2: Implement Claude structured responses**

Use `claude-sonnet-5`, `thinking={"type": "disabled"}`, no temperature, and a
small `max_tokens`. Parse the response into the existing Pydantic models before
returning it. Do not log request or response content.

- [ ] **Step 3: Implement read-only AWS MCP lookup**

The gateway may call only the selected read-only knowledge tools over
Streamable HTTP. Normalize each result to `SourceRef`; accept only HTTPS hosts
equal to or ending in `amazon.com`; deduplicate by normalized URL; cap at five
references.

- [ ] **Step 4: Preserve the deterministic-first route behavior**

The frontend receives the local result immediately. Cloud enrichment may
replace explanations or sources only when the response is valid and still
targets the current `routeVersion`.

- [ ] **Step 5: Verify cost and commit**

Run provider tests with fakes first. Then execute at most one live Claude call
and one live MCP query after confirming the test budget counter is reset:

```bash
pnpm verify -- pnpm api:test
git add product/api
git commit -m "feat: enrich CloudPath with bounded providers"
```

---

### Task 9: Integrate, Smoke, and Prepare the Release

**Files:**

- Create: `scripts/smoke.mjs`
- Modify: `package.json`
- Create: `../platanus-build-night-26-co-Yosoyepa/playwright.config.ts`
- Create: `../platanus-build-night-26-co-Yosoyepa/tests/demo.spec.ts`
- Modify: `README.md`
- Modify: `../platanus-build-night-26-co-Yosoyepa/README.md`
- Modify: `.hackathon/DEMO.md`
- Modify: `.hackathon/RUBRIC.md`

**Interfaces:**

- Consumes: both local services and deterministic fixtures.
- Produces: `pnpm smoke`, Playwright evidence, startup instructions, public URL
  slots filled only after approved deployment, and a two-minute fallback asset.

- [ ] **Step 1: Add the backend HTTP smoke**

`scripts/smoke.mjs` must call health → profile → lesson → adapt against
`CLOUDPATH_API_URL ?? "http://127.0.0.1:8000"`, assert route size 6–10, at least
one AWS source, an `insert_node` operation, and zero 5xx responses.

Add:

```json
"smoke": "node scripts/smoke.mjs"
```

- [ ] **Step 2: Add the deterministic browser smoke**

Playwright opens the frontend with demo mode, chooses the demo profile, opens
IAM, answers wrong with high confidence, and asserts:

```ts
await expect(page.getByText("IAM frente a KMS")).toBeVisible();
await expect(page.getByText(/confianza alta/i)).toBeVisible();
await expect(page.getByRole("link", { name: /key management service/i })).toBeVisible();
```

Capture a screenshot after the inserted node settles.

- [ ] **Step 3: Run the narrow-to-full verification sequence**

```bash
pnpm verify -- pnpm contracts:check
pnpm verify -- pnpm api:test
pnpm verify -- pnpm check
pnpm verify -- pnpm smoke
```

In the frontend repository:

```bash
pnpm check
pnpm test:e2e -- tests/demo.spec.ts
pnpm test:e2e -- tests/demo.spec.ts
```

Expected: the visible smoke passes twice from a reset local session.

- [ ] **Step 4: Perform the main-thread security review**

Verify:

- no secrets in either bundle or Git diff;
- token endpoint rejects missing/foreign origin;
- token response is `no-store`;
- per-session and global caps return 429;
- chunked oversized bodies return 413;
- no transcript/audio/prompt/provider body is logged;
- MCP accepts only read-only operations and official AWS HTTPS references.

Record `RISK_REVIEW_REPORT` in `.hackathon/RUBRIC.md`.

- [ ] **Step 5: Rehearse and freeze the two-minute demo**

Run the seven beats in `.hackathon/DEMO.md` twice under two minutes. Record a
local fallback video or screenshot sequence, the exact startup commands, and
the last known-good commit SHA.

- [ ] **Step 6: Request deployment approval**

Stop before creating cloud resources, deploying, or spending. Present the
verified local evidence, estimated provider spend, API host choice, Vercel
project, and environment-variable list for explicit human approval.

- [ ] **Step 7: After approval, deploy and rerun the same evidence**

Set the API allowlist to the exact Vercel origin, deploy both immutable commits,
run HTTPS health and the browser smoke twice, then update both READMEs and
`.hackathon/RUBRIC.md` with the public URLs and evidence timestamps.

---

## Execution Order and Ownership

1. Lead freezes Task 1 contracts.
2. One `slice_builder` owns Tasks 2–3 under `product/api`; a second
   `slice_builder` owns Tasks 4–6 in the frontend repository. They may run in
   parallel only after Task 1.
3. The lead integrates Tasks 7–9 and owns all shared artifacts and approvals.
4. `quality_verifier` performs read-only verification after integration.
5. The lead reruns every claimed command and performs the security review.

Backend and frontend workers must not edit each other's repositories. If a
contract change is needed after Task 1, both workers stop and return the change
request to the lead.

## Current Vendor References

- Gemini ephemeral tokens:
  <https://ai.google.dev/gemini-api/docs/live-api/ephemeral-tokens>
- Gemini 3.1 Flash Live:
  <https://ai.google.dev/gemini-api/docs/models/gemini-3.1-flash-live-preview>
- React Flow hooks and custom nodes: <https://reactflow.dev/api-reference>
- Tailwind CSS Vite plugin:
  <https://tailwindcss.com/docs/installation/using-vite>
- Claude Sonnet 5:
  <https://platform.claude.com/docs/en/about-claude/models/whats-new-sonnet-5>
- AWS Knowledge MCP:
  <https://awslabs.github.io/mcp/servers/aws-knowledge-mcp-server>
