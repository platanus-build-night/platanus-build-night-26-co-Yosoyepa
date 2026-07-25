# CloudPath Frontend Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Construir un frontend transportable y verificable que demuestre entrevista, mapa personalizado, evaluación y recalibración IAM/KMS en menos de dos minutos.

**Architecture:** La aplicación vive completamente en `product/web/`, consume snapshots generados de los contratos y mantiene la sesión en un reducer local. SVG + Motion implementan el hero `Route Ignition`; React Flow se carga de forma diferida para el mapa funcional; Gemini Live es un adaptador opcional detrás del mismo flujo escrito determinista.

**Tech Stack:** Node 24, pnpm 10.13.1, Vite 8.1.5, React 19.2.8, TypeScript 7.0.2, Tailwind CSS 4.3.3, Motion 12.42.2, React Flow 12.11.2, Google Gen AI SDK 2.13.0, Vitest 4.1.10 y Playwright 1.62.0.

## Global Constraints

- El frontend completo debe vivir en `product/web/`; en runtime no importa archivos externos.
- Solo se implementa AWS Certified Cloud Practitioner.
- El camino juzgado debe funcionar sin Gemini, Claude ni AWS MCP.
- El mapa local reacciona en menos de `300ms`; la recalibración visual dura como máximo `900ms`.
- Gemini avisa a `5s` y abandona a `10s`; Claude a `8s/16s`; AWS MCP a `4s/8s`.
- No se almacena audio, token efímero, secreto ni transcript completo.
- `localStorage` persiste únicamente perfil reducido, ruta, intentos y versión de esquema.
- Route Ignition usa una única escena sticky, sin scroll-jacking, y conserva un CTA en el primer viewport.
- `prefers-reduced-motion` y `save-data` deben conservar todo el contenido y el recorrido.
- Paleta: canvas `#070B18`, superficie `#0F172A`, elevada `#111C33`, borde `#25324A`, texto `#F8FAFC`, muted `#94A3B8`, cyan `#22D3EE`, violeta `#8B5CF6`, naranja `#FB923C`, verde `#34D399`.
- Tipografías: Space Grotesk, Inter y JetBrains Mono, servidas localmente.
- Presupuestos comprimidos: landing JS `≤180KB`, mapa diferido `≤220KB`, CSS `≤60KB`, medios iniciales `≤1.5MB`, medios totales `≤3MB`.
- `Web-Prototype/` es referencia inmutable; producción no importa desde esa carpeta.
- Ningún gasto, despliegue o cambio cloud forma parte de este plan.

---

## File Map

```text
product/web/
├── index.html
├── package.json
├── pnpm-lock.yaml
├── tsconfig.json
├── vite.config.ts
├── vitest.config.ts
├── playwright.config.ts
├── vercel.json
├── scripts/sync-contracts.mjs
├── public/
│   ├── brand/cloudpath-mark.svg
│   └── audio/pcm-capture-worklet.js
├── src/
│   ├── main.tsx
│   ├── app/{App.tsx,AppShell.tsx,router.tsx}
│   ├── api/{client.ts,cloudpath.ts,errors.ts}
│   ├── components/{ErrorBoundary.tsx,ProviderNotice.tsx,SkipLink.tsx,SourceCard.tsx}
│   ├── content/{copy.ts,interviewQuestions.ts}
│   ├── contracts/generated/{contracts.ts,manifest.json,schemas/*.json,fixtures/*.json}
│   ├── features/
│   │   ├── landing/{RouteIgnition.tsx,routeIgnition.css,routeIgnitionModel.ts}
│   │   ├── interview/{InterviewPanel.tsx,VoiceOrb.tsx,interviewMachine.ts,useVoiceSession.ts}
│   │   ├── interview/audio/{capture.ts,playback.ts,pcm.ts}
│   │   ├── route/{LearningMap.tsx,AdaptiveMapNode.tsx,LearningEdge.tsx,routeLayout.ts,applyAdaptation.ts}
│   │   ├── lesson/{LessonView.tsx,lessonFallback.ts}
│   │   └── assessment/{AssessmentForm.tsx,evaluateAttempt.ts}
│   ├── pages/{LandingPage.tsx,InterviewPage.tsx,RoutePage.tsx,LessonPage.tsx,AssessmentPage.tsx,RecalibratedPage.tsx}
│   ├── state/{SessionProvider.tsx,persistence.ts,sessionReducer.ts,sessionTypes.ts}
│   └── styles/{base.css,theme.css,react-flow.css}
└── tests/
    ├── setup.ts
    ├── unit/
    └── e2e/cloudpath-smoke.spec.ts
```

Shared files owned only by the lead after Task 3:

```text
product/web/package.json
product/web/vite.config.ts
product/web/src/app/**
product/web/src/state/**
product/web/src/contracts/generated/**
product/web/src/styles/theme.css
package.json
pnpm-lock.yaml
```

## Execution Schedule

| Wave | Worker | Ownership |
| --- | --- | --- |
| 0 | Lead | Tasks 1–3 and shared files |
| 1 | Kimi A | Task 4, `features/landing`, `LandingPage` |
| 1 | Codex slice builder | Task 5, `features/interview`, `InterviewPage`, audio worklet |
| 2 | Kimi B | Task 6, `features/route`, `RoutePage`, `react-flow.css` |
| 2 | Codex slice builder | Task 7, lesson/assessment features and pages |
| 3 | Lead | Task 8 integration and state wiring |
| 4 | Codex verifier + demo reviewer | Task 9 read-only review and evidence |

MiniMax receives only bounded, low-impact jobs after Waves 1 and 2: compare
visible copy against `COPY_DECK.md`, summarize test failures and scan generated
reports for formatting inconsistencies. Its output never modifies shared files
without lead inspection.

---

### Task 1: Align the IAM Fundamentals Lesson with the Judged Narrative

**Owner:** Lead.

**Files:**
- Create: `product/contracts/fixtures/iam-fundamentals-lesson.json`
- Modify: `product/api/cloudpath_api/store.py`
- Modify: `product/api/cloudpath_api/services/lesson.py`
- Modify: `product/api/tests/test_lesson.py`
- Modify: `product/api/tests/test_contracts.py`

**Interfaces:**
- Consumes: existing `Lesson`, `LessonResponse`, `load_source_catalog()`.
- Produces: `load_lesson(node_id: str) -> Lesson | None` supporting `security-iam-fundamentals` and `security-iam-vs-kms`.

- [ ] **Step 1: Add a failing route test for the initial lesson**

```python
def test_iam_fundamentals_precedes_the_corrective_lesson() -> None:
    response = _client().post(
        "/api/lesson",
        json={"profile": _demo_profile_json(), "nodeId": "security-iam-fundamentals"},
    )
    assert response.status_code == 200
    lesson = response.json()["lesson"]
    assert lesson["nodeId"] == "security-iam-fundamentals"
    assert "usuarios" in lesson["content"].lower()
    assert "kms" not in lesson["title"].lower()
    assert lesson["question"]["correctOptionIndex"] == 1
```

- [ ] **Step 2: Prove the test fails before adding content**

Run:

```bash
pnpm verify -- pnpm api:test -- tests/test_lesson.py -q
```

Expected: the new case receives `404`.

- [ ] **Step 3: Add the curated IAM fundamentals fixture**

The fixture must satisfy `Lesson.json` and use this assessment:

```json
{
  "nodeId": "security-iam-fundamentals",
  "title": "Fundamentos de IAM: quién puede hacer qué",
  "format": "practice",
  "content": "IAM administra identidades y permisos en AWS. Los usuarios representan personas o aplicaciones permanentes; los roles entregan credenciales temporales; las políticas declaran acciones permitidas o denegadas sobre recursos. El principio de mínimo privilegio concede solo lo necesario.",
  "activity": "Clasifica tres casos como usuario, rol o política y explica qué permiso mínimo requiere cada uno.",
  "question": {
    "id": "iam-fundamentals-q1",
    "prompt": "Una aplicación en Amazon EC2 necesita leer objetos de un bucket S3 sin guardar claves permanentes. ¿Qué opción es la adecuada?",
    "options": [
      "Crear un usuario IAM y copiar sus claves a la instancia",
      "Asociar a la instancia un rol IAM con permiso mínimo de lectura",
      "Cifrar el bucket con AWS KMS",
      "Abrir el bucket mediante una política pública"
    ],
    "correctOptionIndex": 1,
    "explanation": "Un rol IAM entrega credenciales temporales a la instancia y evita secretos permanentes. La política del rol debe limitarse a la lectura necesaria."
  },
  "sourceRefs": [
    {
      "title": "What is IAM?",
      "url": "https://docs.aws.amazon.com/IAM/latest/UserGuide/introduction.html",
      "provider": "AWS Documentation",
      "retrievedAt": "2026-07-24T09:00:00Z",
      "cached": true
    }
  ]
}
```

- [ ] **Step 4: Replace the single fixture loader with a keyed loader**

```python
LESSON_FIXTURES = {
    "security-iam-fundamentals": "iam-fundamentals-lesson.json",
    "security-iam-vs-kms": "iam-vs-kms-lesson.json",
}

@lru_cache(maxsize=2)
def load_lesson(node_id: str) -> Lesson | None:
    filename = LESSON_FIXTURES.get(node_id)
    if filename is None:
        return None
    return _load(FIXTURES_DIR / filename, TypeAdapter(Lesson))
```

Update `load_all()` to validate every value in `LESSON_FIXTURES`.

- [ ] **Step 5: Make the service generic**

```python
def build_lesson(node_id: str) -> Lesson | None:
    lesson = load_lesson(node_id)
    if lesson is None:
        return None
    result = lesson.model_copy(deep=True)
    result.source_refs = _merged_source_refs(result)
    return result
```

- [ ] **Step 6: Run narrow and full backend checks**

```bash
pnpm verify -- pnpm api:test -- tests/test_lesson.py tests/test_contracts.py -q
pnpm verify -- pnpm api:test
pnpm verify -- pnpm contracts:check
```

Expected: all commands pass and no test performs an outbound call.

- [ ] **Step 7: Commit the narrative prerequisite**

```bash
git add product/contracts/fixtures/iam-fundamentals-lesson.json product/api/cloudpath_api/store.py product/api/cloudpath_api/services/lesson.py product/api/tests/test_lesson.py product/api/tests/test_contracts.py
git commit -m "feat: add IAM fundamentals lesson"
```

---

### Task 2: Create the Transportable Frontend Foundation

**Owner:** Lead.

**Files:**
- Create: `product/web/package.json`
- Create: `product/web/pnpm-lock.yaml`
- Create: `product/web/index.html`
- Create: `product/web/tsconfig.json`
- Create: `product/web/vite.config.ts`
- Create: `product/web/vitest.config.ts`
- Create: `product/web/vercel.json`
- Create: `product/web/scripts/sync-contracts.mjs`
- Create: `product/web/src/contracts/generated/**`
- Create: `product/web/src/main.tsx`
- Create: `product/web/src/app/App.tsx`
- Create: `product/web/src/app/AppShell.tsx`
- Create: `product/web/src/app/router.tsx`
- Create: `product/web/src/styles/theme.css`
- Create: `product/web/src/styles/base.css`
- Create: `product/web/tests/setup.ts`
- Create: `scripts/dev-product.mjs`
- Modify: `package.json`
- Modify: `pnpm-lock.yaml`

**Interfaces:**
- Consumes: `product/contracts/schemas/*.json`, selected fixtures and brand SVG.
- Produces: `contracts:sync`, `contracts:check`, `typecheck`, `test`, `build`, `dev`; lazy public routes and a self-contained deployable directory.

- [ ] **Step 1: Write the package manifest with exact dependencies**

```json
{
  "name": "cloudpath-web",
  "version": "0.1.0",
  "private": true,
  "type": "module",
  "packageManager": "pnpm@10.13.1",
  "engines": {"node": ">=24"},
  "scripts": {
    "dev": "vite --port 5173",
    "build": "tsc --noEmit && vite build",
    "preview": "vite preview --port 4173",
    "typecheck": "tsc --noEmit",
    "test": "vitest run",
    "contracts:sync": "node scripts/sync-contracts.mjs --write",
    "contracts:check": "node scripts/sync-contracts.mjs --check"
  },
  "dependencies": {
    "@fontsource-variable/inter": "5.3.0",
    "@fontsource-variable/jetbrains-mono": "5.3.0",
    "@fontsource-variable/space-grotesk": "5.3.0",
    "@google/genai": "2.13.0",
    "@xyflow/react": "12.11.2",
    "ajv": "8.20.0",
    "lucide-react": "1.26.0",
    "motion": "12.42.2",
    "react": "19.2.8",
    "react-dom": "19.2.8",
    "react-router-dom": "7.18.1"
  },
  "devDependencies": {
    "@playwright/test": "1.62.0",
    "@tailwindcss/vite": "4.3.3",
    "@testing-library/jest-dom": "7.0.0",
    "@testing-library/react": "16.3.2",
    "@testing-library/user-event": "14.6.1",
    "@types/node": "26.1.1",
    "@types/react": "19.2.17",
    "@types/react-dom": "19.2.3",
    "@vitejs/plugin-react": "6.0.4",
    "jsdom": "29.1.1",
    "json-schema-to-typescript": "15.0.4",
    "tailwindcss": "4.3.3",
    "typescript": "7.0.2",
    "vite": "8.1.5",
    "vitest": "4.1.10"
  }
}
```

- [ ] **Step 2: Install within the portable directory**

```bash
pnpm --dir product/web install
```

Expected: `product/web/pnpm-lock.yaml` is created and root dependencies remain isolated.

- [ ] **Step 3: Configure Vite and Tailwind v4**

```ts
// product/web/vite.config.ts
import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: { port: 5173, strictPort: true },
  preview: { port: 4173, strictPort: true },
  build: { sourcemap: true },
});
```

`theme.css` starts with `@import "tailwindcss";` and declares the approved
tokens through `@theme`, including `--font-display`, `--font-sans`,
`--font-mono`, colors and breakpoints.

- [ ] **Step 4: Build the contract snapshot command**

`sync-contracts.mjs` must:

1. resolve `--source`, then `CLOUDPATH_CONTRACTS_DIR`, then `../../contracts`;
2. copy schemas and only the five demo fixtures required by the frontend;
3. compile each top-level schema to TypeScript;
4. write a stable `manifest.json` with SHA-256 per source file;
5. in `--check`, regenerate into a temporary directory and compare bytes;
6. never execute scripts from the source directory.

Core signature:

```js
async function buildSnapshot({ sourceDir, outputDir }) {
  return {
    manifest: { schemaVersion: 1, files: await hashSelectedFiles(sourceDir) },
    declarations: await compileSelectedSchemas(sourceDir),
  };
}
```

- [ ] **Step 5: Sync and prove the snapshot is stable**

```bash
pnpm --dir product/web contracts:sync
pnpm --dir product/web contracts:check
```

Expected: both succeed; the second command produces no diff.

- [ ] **Step 6: Add the app shell and lazy routes**

```tsx
const InterviewPage = lazy(() => import("../pages/InterviewPage"));
const RoutePage = lazy(() => import("../pages/RoutePage"));
const LessonPage = lazy(() => import("../pages/LessonPage"));
const AssessmentPage = lazy(() => import("../pages/AssessmentPage"));
const RecalibratedPage = lazy(() => import("../pages/RecalibratedPage"));
```

The landing remains in the initial chunk. Every suspense fallback is a labelled
status block, never a full-screen spinner.

Use this SPA routing rule:

```json
{
  "rewrites": [{"source": "/(.*)", "destination": "/index.html"}]
}
```

`vitest.config.ts` uses `environment: "jsdom"` and loads
`tests/setup.ts`, which imports `@testing-library/jest-dom/vitest`.

- [ ] **Step 7: Make root commands canonical**

Add:

```json
{
  "scripts": {
    "dev": "node scripts/dev-product.mjs",
    "dev:api": "uv run --directory product/api uvicorn cloudpath_api.main:app --reload --port 8000",
    "dev:web": "pnpm --dir product/web dev",
    "web:contracts:check": "pnpm --dir product/web contracts:check",
    "web:typecheck": "pnpm --dir product/web typecheck",
    "web:test": "pnpm --dir product/web test",
    "web:build": "pnpm --dir product/web build"
  }
}
```

`dev-product.mjs` spawns `pnpm dev:api` and `pnpm dev:web`, forwards
`SIGINT/SIGTERM`, and exits non-zero if either child fails.

- [ ] **Step 8: Add a foundation test**

```tsx
it("renders the product name and primary navigation", () => {
  render(<App />);
  expect(screen.getByRole("link", { name: /cloudpath/i })).toBeVisible();
  expect(screen.getByRole("link", { name: /crear mi ruta/i })).toBeVisible();
});
```

- [ ] **Step 9: Run foundation checks**

```bash
pnpm verify -- pnpm web:contracts:check
pnpm verify -- pnpm web:typecheck
pnpm verify -- pnpm web:test
pnpm verify -- pnpm web:build
```

- [ ] **Step 10: Commit the foundation**

```bash
git add package.json pnpm-lock.yaml scripts/dev-product.mjs product/web
git commit -m "feat: scaffold CloudPath web app"
```

---

### Task 3: Implement Session State, Persistence and the API Boundary

**Owner:** Lead.

**Files:**
- Create: `product/web/src/state/sessionTypes.ts`
- Create: `product/web/src/state/sessionReducer.ts`
- Create: `product/web/src/state/persistence.ts`
- Create: `product/web/src/state/SessionProvider.tsx`
- Create: `product/web/src/api/errors.ts`
- Create: `product/web/src/api/client.ts`
- Create: `product/web/src/api/cloudpath.ts`
- Create: `product/web/tests/unit/sessionReducer.test.ts`
- Create: `product/web/tests/unit/persistence.test.ts`
- Create: `product/web/tests/unit/client.test.ts`
- Modify: `product/web/src/app/App.tsx`

**Interfaces:**
- Consumes: generated `LearnerProfile`, `RouteState`, `Attempt`, `LessonResponse`, `AdaptResponse`, `VoiceTokenResponse`.
- Produces: `SessionState`, `SessionAction`, `useSession()`, `cloudpathApi`.

- [ ] **Step 1: Define the state contract**

```ts
export interface SessionState {
  schemaVersion: 1;
  profile: LearnerProfile | null;
  route: RouteState | null;
  attempts: Attempt[];
  interviewAnswers: InterviewAnswer[];
  transcript: string;
  activeLesson: Lesson | null;
  lastAdaptation: AdaptationDecision | null;
  localSignal: {
    nodeId: string;
    masteryDelta: number;
    kind: "advance" | "reinforce" | "correct_mental_model" | "return_to_prerequisite";
  } | null;
  providerMode: "online" | "degraded" | "demo";
}
```

The persisted shape omits `transcript`, `interviewAnswers`, voice tokens and
provider errors.

- [ ] **Step 2: Write reducer tests for the judged path**

```ts
it("stores profile and route without mutating the previous state", () => {
  const next = sessionReducer(initialSessionState, {
    type: "profile/loaded",
    payload: { profile: demoProfile, route: demoRoute },
  });
  expect(next.route?.routeVersion).toBe(1);
  expect(initialSessionState.route).toBeNull();
});

it("rejects an adaptation for a stale route version", () => {
  const next = sessionReducer(stateWithRouteV2, {
    type: "adaptation/accepted",
    payload: decisionForRouteV1,
  });
  expect(next).toBe(stateWithRouteV2);
});
```

- [ ] **Step 3: Implement the pure reducer**

Actions:

```ts
type SessionAction =
  | { type: "interview/answered"; payload: InterviewAnswer }
  | { type: "interview/transcript"; payload: string }
  | { type: "profile/loaded"; payload: ProfileResponse }
  | { type: "lesson/loaded"; payload: Lesson }
  | { type: "attempt/recorded"; payload: Attempt }
  | {
      type: "route/local-signal";
      payload: NonNullable<SessionState["localSignal"]>;
    }
  | { type: "route/replaced"; payload: RouteState }
  | { type: "adaptation/accepted"; payload: AdaptationDecision }
  | { type: "provider/degraded" }
  | { type: "session/restored"; payload: PersistedSession }
  | { type: "session/reset" };
```

- [ ] **Step 4: Implement versioned persistence**

```ts
export const STORAGE_KEY = "cloudpath.session.v1";

export function toPersistedSession(state: SessionState): PersistedSession {
  return {
    schemaVersion: 1,
    profile: state.profile,
    route: state.route,
    attempts: state.attempts,
  };
}
```

Invalid JSON, unknown versions and schema-invalid snapshots return `null`
without deleting the original value.

- [ ] **Step 5: Write timeout and structured-error tests**

```ts
await expect(
  requestJson("/api/profile", { signal: AbortSignal.timeout(1) }),
).rejects.toMatchObject({ code: "request_timeout" });
```

- [ ] **Step 6: Implement the API boundary**

```ts
export const cloudpathApi = {
  profile: (body: ProfileRequest) =>
    requestJson<ProfileResponse>("/api/profile", { method: "POST", body, timeoutMs: 16_000 }),
  lesson: (body: LessonRequest) =>
    requestJson<LessonResponse>("/api/lesson", { method: "POST", body, timeoutMs: 8_000 }),
  adapt: (body: AdaptRequest) =>
    requestJson<AdaptResponse>("/api/adapt", { method: "POST", body, timeoutMs: 16_000 }),
  voiceToken: (sessionId: string) =>
    requestJson<VoiceTokenResponse>("/api/voice/token", {
      method: "POST",
      headers: { "X-CloudPath-Session": sessionId },
      timeoutMs: 10_000,
    }),
};
```

`VITE_API_BASE_URL` defaults to `http://localhost:8000` in development and is
required for a production build.

- [ ] **Step 7: Wrap the router with `SessionProvider`**

The provider restores once, persists after state changes and exposes
`{state, dispatch, reset}`. It does not perform network calls.

- [ ] **Step 8: Run narrow and full checks**

```bash
pnpm verify -- pnpm --dir product/web test -- tests/unit/sessionReducer.test.ts tests/unit/persistence.test.ts tests/unit/client.test.ts
pnpm verify -- pnpm web:typecheck
pnpm verify -- pnpm web:test
```

- [ ] **Step 9: Commit state and API**

```bash
git add product/web/src/state product/web/src/api product/web/src/app/App.tsx product/web/tests/unit
git commit -m "feat: add frontend session and API boundary"
```

---

### Task 4: Build the Route Ignition Landing

**Owner:** Kimi A, exclusive ownership of files listed below. The worker must
write `KIMI_REPORT: PASS|FAIL` with commands and changed files.

**Files:**
- Create: `product/web/src/features/landing/routeIgnitionModel.ts`
- Create: `product/web/src/features/landing/RouteIgnition.tsx`
- Create: `product/web/src/features/landing/routeIgnition.css`
- Create: `product/web/src/pages/LandingPage.tsx`
- Create: `product/web/tests/unit/RouteIgnition.test.tsx`
- Create: `product/web/public/brand/cloudpath-mark.svg`
- Modify: `product/web/src/content/copy.ts`

**Interfaces:**
- Consumes: theme tokens and `useNavigate()`.
- Produces: `<RouteIgnition />` and default `<LandingPage />`.

- [ ] **Step 1: Write deterministic phase tests**

```ts
expect(routeIgnitionPhase(0.1)).toBe("signal");
expect(routeIgnitionPhase(0.5)).toBe("route");
expect(routeIgnitionPhase(0.7)).toBe("gap");
expect(routeIgnitionPhase(0.86)).toBe("reroute");
expect(routeIgnitionPhase(1)).toBe("mastery");
```

- [ ] **Step 2: Implement phase mapping**

```ts
export type IgnitionPhase = "signal" | "route" | "gap" | "reroute" | "mastery";

export function routeIgnitionPhase(progress: number): IgnitionPhase {
  if (progress < 0.18) return "signal";
  if (progress < 0.62) return "route";
  if (progress < 0.78) return "gap";
  if (progress < 0.94) return "reroute";
  return "mastery";
}
```

- [ ] **Step 3: Implement the sticky SVG scene**

Use `useScroll({target, offset:["start start","end end"]})`,
`useTransform()` for `pathLength`, node opacity and reflow, `LazyMotion` with
`m`, and `useReducedMotion()` to show the final stable composition.

The heading and CTA remain ordinary DOM:

```tsx
<h1>Tu error cambia el camino.</h1>
<p>CloudPath escucha cómo aprendes y recalibra una ruta verificable para AWS Cloud Practitioner.</p>
<Link to="/interview">Construir mi ruta</Link>
```

- [ ] **Step 4: Add semantic evidence inside the visual**

The SVG labels the orange node `Brecha detectada`, the violet node
`Nueva práctica: IAM vs KMS` and the final state `Ruta recalibrada`. Decorative
paths use `aria-hidden`; a visually hidden paragraph describes the same change.

- [ ] **Step 5: Add mobile and reduced-motion assertions**

```tsx
it("keeps the CTA available when reduced motion is enabled", () => {
  mockReducedMotion(true);
  render(<RouteIgnition />);
  expect(screen.getByRole("link", { name: /construir mi ruta/i })).toBeVisible();
  expect(screen.getByText(/ruta recalibrada/i)).toBeInTheDocument();
});
```

- [ ] **Step 6: Verify the slice**

```bash
pnpm --dir product/web test -- tests/unit/RouteIgnition.test.tsx
pnpm --dir product/web typecheck
pnpm --dir product/web build
```

- [ ] **Step 7: Report; do not commit shared files**

Return:

```text
KIMI_REPORT: PASS
FILES: <one path per line>
TESTS: <exact commands and results>
RISKS: <none or concrete residual risk>
```

The lead inspects the diff, reruns the three commands and commits:

```bash
git add product/web/src/features/landing product/web/src/pages/LandingPage.tsx product/web/src/content/copy.ts product/web/tests/unit/RouteIgnition.test.tsx product/web/public/brand/cloudpath-mark.svg
git commit -m "feat: add Route Ignition landing"
```

---

### Task 5: Build the Deterministic Interview and Gemini Live Adapter

**Owner:** Codex slice builder, exclusive ownership of the listed files.

**Files:**
- Create: `product/web/public/audio/pcm-capture-worklet.js`
- Create: `product/web/src/content/interviewQuestions.ts`
- Create: `product/web/src/features/interview/interviewMachine.ts`
- Create: `product/web/src/features/interview/InterviewPanel.tsx`
- Create: `product/web/src/features/interview/VoiceOrb.tsx`
- Create: `product/web/src/features/interview/useVoiceSession.ts`
- Create: `product/web/src/features/interview/audio/pcm.ts`
- Create: `product/web/src/features/interview/audio/capture.ts`
- Create: `product/web/src/features/interview/audio/playback.ts`
- Create: `product/web/src/pages/InterviewPage.tsx`
- Create: `product/web/tests/unit/interviewMachine.test.ts`
- Create: `product/web/tests/unit/pcm.test.ts`
- Create: `product/web/tests/unit/InterviewPanel.test.tsx`

**Interfaces:**
- Consumes: `cloudpathApi.voiceToken()`, `cloudpathApi.profile()`,
  `useSession()`, generated `ProfileRequest`.
- Produces: `useVoiceSession()`, written interview, profile dispatch and
  navigation to `/route`.

- [ ] **Step 1: Define the six-question deterministic interview**

Question ids:

```ts
export const interviewQuestions = [
  { id: "goal", prompt: "¿Qué quieres conseguir con esta certificación?" },
  { id: "experience", prompt: "¿Qué experiencia tienes hoy con AWS o cloud?" },
  { id: "weekly-minutes", prompt: "¿Cuánto tiempo puedes estudiar por semana?" },
  { id: "deadline", prompt: "¿Tienes una fecha objetivo para el examen?" },
  { id: "format", prompt: "¿Aprendes mejor leyendo, viendo, practicando o explicando?" },
  { id: "friction", prompt: "¿Qué suele hacerte abandonar una ruta de estudio?" },
] as const;
```

- [ ] **Step 2: Test state transitions**

```ts
expect(transition({status: "idle"}, {type: "CONSENT"}).status).toBe("requesting-token");
expect(transition({status: "listening"}, {type: "SOCKET_DROPPED"}).status).toBe("text");
expect(transition({status: "requesting-token"}, {type: "DEGRADED"}).status).toBe("text");
```

- [ ] **Step 3: Implement PCM conversion tests and functions**

```ts
it("clamps and converts float samples to little-endian PCM16", () => {
  expect(Array.from(float32ToPcm16(new Float32Array([-2, 0, 2]))))
    .toEqual([-32768, 0, 32767]);
});
```

`capture.ts` uses `getUserMedia({audio:{channelCount:1, echoCancellation:true,
noiseSuppression:true}})`, an `AudioWorklet`, resampling to 16 kHz and
`session.sendRealtimeInput({media: new Blob([pcm], {type:"audio/pcm;rate=16000"})})`.

- [ ] **Step 4: Implement the locked Gemini connection**

```ts
const ai = new GoogleGenAI({
  apiKey: token.token,
  httpOptions: { apiVersion: "v1beta" },
});

const session = await ai.live.connect({
  model: token.model,
  config: { responseModalities: [Modality.AUDIO] },
  callbacks: { onopen, onmessage, onerror, onclose },
});
```

The token is held only in the hook closure. `disconnect()` closes the session,
tracks, audio context and worklet. A socket drop transitions once to text and
never requests a second token.

- [ ] **Step 5: Build explicit consent and equivalent text UI**

Before `getUserMedia`, render:

```text
CloudPath usará el micrófono durante esta entrevista.
No guardamos el audio. Puedes continuar por escrito en cualquier momento.
```

Buttons: `Permitir micrófono` and `Responder por escrito`. Captions remain
visible. Voice status uses local dot pulses for idle, listening, interpreting
and speaking; only one state animates at a time.

- [ ] **Step 6: Submit the profile**

When six answers exist, send:

```ts
await cloudpathApi.profile({
  transcript: voiceMode ? transcript : "",
  answers: answers.map(({id, answer}) => ({questionId: id, answer})),
});
```

Dispatch `profile/loaded`, clear the transcript from component memory, then
navigate to `/route`.

- [ ] **Step 7: Test permission rejection and degraded token**

```tsx
it.each(["permission-denied", "degraded-token", "socket-close"])(
  "keeps all answers and switches to text on %s",
  async (failure) => {
    renderInterview({ failure });
    expect(await screen.findByRole("textbox")).toBeVisible();
    expect(screen.getByText(/conservamos tus respuestas/i)).toBeVisible();
  },
);
```

- [ ] **Step 8: Verify and report**

```bash
pnpm --dir product/web test -- tests/unit/interviewMachine.test.ts tests/unit/pcm.test.ts tests/unit/InterviewPanel.test.tsx
pnpm --dir product/web typecheck
pnpm --dir product/web build
```

Return `CODEX_SLICE_REPORT: PASS|FAIL`, files, commands and residual risks. The
lead reruns the commands and commits:

```bash
git add product/web/public/audio product/web/src/content/interviewQuestions.ts product/web/src/features/interview product/web/src/pages/InterviewPage.tsx product/web/tests/unit
git commit -m "feat: add adaptive voice interview"
```

---

### Task 6: Build the Functional React Flow Learning Map

**Owner:** Kimi B, exclusive ownership of listed files. Required report marker:
`KIMI_REPORT: PASS|FAIL`.

**Files:**
- Create: `product/web/src/features/route/routeLayout.ts`
- Create: `product/web/src/features/route/AdaptiveMapNode.tsx`
- Create: `product/web/src/features/route/LearningEdge.tsx`
- Create: `product/web/src/features/route/LearningMap.tsx`
- Create: `product/web/src/features/route/routeTextView.tsx`
- Create: `product/web/src/pages/RoutePage.tsx`
- Create: `product/web/src/styles/react-flow.css`
- Create: `product/web/tests/unit/routeLayout.test.ts`
- Create: `product/web/tests/unit/LearningMap.test.tsx`

**Interfaces:**
- Consumes: `RouteState`, `LearningNode`, `useSession()`.
- Produces: `layoutRoute(route: RouteState): PositionedRoute`,
  `<LearningMap route onOpenNode />`.

- [ ] **Step 1: Test deterministic layout**

```ts
it("places prerequisites before dependants and keeps output stable", () => {
  const first = layoutRoute(demoRoute);
  const second = layoutRoute(structuredClone(demoRoute));
  expect(second).toEqual(first);
  expect(first.byId["security-shared-responsibility"].x)
    .toBeLessThan(first.byId["security-iam-fundamentals"].x);
});
```

- [ ] **Step 2: Implement a bounded layered layout**

Assign depth from prerequisites, sort same-depth nodes by domain then id, and
place them on a fixed `260×132` grid. Unknown prerequisites are ignored but
reported through the returned `warnings: string[]`. Do not add Dagre.

- [ ] **Step 3: Implement memoized node and edge types**

```tsx
const nodeTypes = { adaptive: AdaptiveMapNode };
const edgeTypes = { learning: LearningEdge };

<ReactFlow
  nodes={nodes}
  edges={edges}
  nodeTypes={nodeTypes}
  edgeTypes={edgeTypes}
  nodesDraggable={false}
  nodesConnectable={false}
  nodesFocusable
  edgesFocusable
  disableKeyboardA11y={false}
  autoPanOnNodeFocus
  fitView
/>
```

Node outer transforms belong only to React Flow. Motion may animate inner
opacity, border, halo and content.

- [ ] **Step 4: Add semantic states and textual equivalent**

Each node exposes title, status, duration, format and mastery. The fallback list
uses prerequisite order and links active/available lessons. It is reachable by
a `Ver ruta como lista` control and remains visible to screen readers.

- [ ] **Step 5: Test keyboard and active-node navigation**

```tsx
it("opens the active lesson from keyboard interaction", async () => {
  renderMap(demoRoute);
  await user.tab();
  await user.keyboard("{Enter}");
  expect(mockNavigate).toHaveBeenCalledWith("/lesson/security-iam-fundamentals");
});
```

- [ ] **Step 6: Verify and report**

```bash
pnpm --dir product/web test -- tests/unit/routeLayout.test.ts tests/unit/LearningMap.test.tsx
pnpm --dir product/web typecheck
pnpm --dir product/web build
```

The lead inspects and commits only owned files:

```bash
git add product/web/src/features/route product/web/src/pages/RoutePage.tsx product/web/src/styles/react-flow.css product/web/tests/unit
git commit -m "feat: add adaptive learning map"
```

---

### Task 7: Build Lesson and Confidence-Aware Assessment

**Owner:** Codex slice builder, exclusive ownership of listed files.

**Files:**
- Create: `product/web/src/features/lesson/lessonFallback.ts`
- Create: `product/web/src/features/lesson/LessonView.tsx`
- Create: `product/web/src/features/assessment/evaluateAttempt.ts`
- Create: `product/web/src/features/assessment/AssessmentForm.tsx`
- Create: `product/web/src/components/SourceCard.tsx`
- Create: `product/web/src/pages/LessonPage.tsx`
- Create: `product/web/src/pages/AssessmentPage.tsx`
- Create: `product/web/tests/unit/evaluateAttempt.test.ts`
- Create: `product/web/tests/unit/AssessmentForm.test.tsx`
- Create: `product/web/tests/unit/LessonView.test.tsx`

**Interfaces:**
- Consumes: `cloudpathApi.lesson()`, `Lesson`, `Attempt`, `useSession()`.
- Produces: `evaluateAttempt()`, `AssessmentForm` callback with a complete
  `Attempt`, lesson-to-assessment navigation.

- [ ] **Step 1: Test all four local outcomes**

```ts
expect(evaluateAttempt({correct: true, confidence: "high"}).masteryDelta).toBe(12);
expect(evaluateAttempt({correct: true, confidence: "low"}).masteryDelta).toBe(8);
expect(evaluateAttempt({correct: false, confidence: "high"}).masteryDelta).toBe(-15);
expect(evaluateAttempt({correct: false, confidence: "low"}).masteryDelta).toBe(-8);
```

- [ ] **Step 2: Implement the exact local matrix**

```ts
export function evaluateAttempt(input: {
  correct: boolean;
  confidence: "low" | "high";
}): LocalOutcome {
  if (input.correct && input.confidence === "high") return {masteryDelta: 12, intervention: "advance"};
  if (input.correct) return {masteryDelta: 8, intervention: "reinforce"};
  if (input.confidence === "high") return {masteryDelta: -15, intervention: "correct_mental_model"};
  return {masteryDelta: -8, intervention: "return_to_prerequisite"};
}
```

- [ ] **Step 3: Build the lesson with trusted sources**

The page loads by `nodeId`, uses the local IAM fundamentals fallback after the
8-second hard limit, and renders each source with title, provider, retrieval
date and `Fuente cacheada` when `cached === true`.

- [ ] **Step 4: Build semantic assessment controls**

Answers are a `<fieldset>` of radios. Confidence is another required
`<fieldset>` with `Baja` and `Alta`. Submit stays enabled so validation can
move focus to the first missing group and announce the error inline.

- [ ] **Step 5: Produce a complete attempt**

```ts
const attempt: Attempt = {
  nodeId: lesson.nodeId,
  answer: lesson.question.options[selectedIndex],
  correct: selectedIndex === lesson.question.correctOptionIndex,
  confidence,
  responseTimeMs: performance.now() - startedAt,
  hintsUsed: 0,
  createdAt: new Date().toISOString(),
};
```

Dispatch `attempt/recorded`, show the immediate local signal, then navigate to
`/route/recalibrated`.

- [ ] **Step 6: Test required confidence and source output**

```tsx
await user.click(screen.getByRole("button", {name: /evaluar respuesta/i}));
expect(screen.getByText(/indica tu confianza/i)).toBeVisible();
expect(screen.getByRole("radiogroup", {name: /confianza/i})).toHaveFocus();
expect(screen.getByRole("link", {name: /what is iam/i})).toHaveAttribute("href", expect.stringMatching(/^https:/));
```

- [ ] **Step 7: Verify and report**

```bash
pnpm --dir product/web test -- tests/unit/evaluateAttempt.test.ts tests/unit/AssessmentForm.test.tsx tests/unit/LessonView.test.tsx
pnpm --dir product/web typecheck
pnpm --dir product/web build
```

The lead reruns and commits:

```bash
git add product/web/src/features/lesson product/web/src/features/assessment product/web/src/components/SourceCard.tsx product/web/src/pages/LessonPage.tsx product/web/src/pages/AssessmentPage.tsx product/web/tests/unit
git commit -m "feat: add lesson and confidence assessment"
```

---

### Task 8: Integrate Immediate and Cloud Adaptation

**Owner:** Lead.

**Files:**
- Create: `product/web/src/features/route/applyAdaptation.ts`
- Create: `product/web/src/pages/RecalibratedPage.tsx`
- Create: `product/web/tests/unit/applyAdaptation.test.ts`
- Create: `product/web/tests/unit/RecalibratedPage.test.tsx`
- Modify: `product/web/src/state/sessionReducer.ts`
- Modify: `product/web/src/pages/AssessmentPage.tsx`
- Modify: `product/web/src/pages/RoutePage.tsx`
- Modify: `product/web/src/app/router.tsx`

**Interfaces:**
- Consumes: latest `Attempt`, `RouteState`, `AdaptationDecision`,
  `cloudpathApi.adapt()`.
- Produces: `applyAdaptation(route, decision): RouteState`, before/after UI and
  the complete judged flow.

- [ ] **Step 1: Test version and operation validation**

```ts
it("inserts IAM vs KMS exactly once and increments the route version", () => {
  const next = applyAdaptation(demoRoute, iamVsKmsDecision);
  expect(next.routeVersion).toBe(2);
  expect(next.nodes.filter((node) => node.id === "security-iam-vs-kms")).toHaveLength(1);
});

it("returns the same route for a stale decision", () => {
  expect(applyAdaptation(routeV2, decisionForV1)).toBe(routeV2);
});
```

- [ ] **Step 2: Implement only allowlisted operations**

Handle `insert_node`, `reinforce_node`, `unlock_node`, `reorder_after` and
`replace_format`. Reject missing ids, duplicates, self-prerequisites and more
than four operations. Clamp mastery to `0–100`.

- [ ] **Step 3: Apply immediate evidence before the request**

The assessment creates a provisional state in the same event loop:

```ts
dispatch({type: "attempt/recorded", payload: attempt});
dispatch({
  type: "route/local-signal",
  payload: {nodeId: attempt.nodeId, masteryDelta: -15, kind: "correct_mental_model"},
});
```

Render `Detectamos alta confianza en una respuesta incorrecta` immediately.

- [ ] **Step 4: Request and validate cloud adaptation**

```ts
const response = await cloudpathApi.adapt({
  profile,
  routeVersion: route.routeVersion,
  nodeIds: route.nodes.map(({id}) => id),
  attempts: [attempt],
});
```

If the request fails or times out, apply the generated deterministic
`iam-vs-kms` fixture from the frontend snapshot. Both paths show their source:
`Diagnóstico personalizado` or `Modo respaldo`.

- [ ] **Step 5: Build the before/after explanation**

The page shows:

```text
Antes: IAM fundamentals → reintento
Evidencia: respuesta incorrecta + confianza alta
Ahora: IAM fundamentals → IAM vs KMS → reintento
```

At animation end or immediately under reduced motion, focus an `aria-live`
summary. The inserted node animates violet; the gap pulses orange once; the
new route settles within `900ms`.

- [ ] **Step 6: Test fallback and focus**

```tsx
it("renders the deterministic correction when /adapt fails", async () => {
  server.use(adaptNetworkError);
  renderRecalibrated();
  expect(await screen.findByText(/iam frente a kms/i)).toBeVisible();
  expect(screen.getByText(/modo respaldo/i)).toBeVisible();
  expect(screen.getByRole("status")).toHaveFocus();
});
```

- [ ] **Step 7: Run the integrated unit suite**

```bash
pnpm verify -- pnpm --dir product/web test -- tests/unit/applyAdaptation.test.ts tests/unit/RecalibratedPage.test.tsx
pnpm verify -- pnpm web:typecheck
pnpm verify -- pnpm web:test
pnpm verify -- pnpm web:build
```

- [ ] **Step 8: Commit the judged path**

```bash
git add product/web/src/features/route/applyAdaptation.ts product/web/src/pages product/web/src/state/sessionReducer.ts product/web/src/app/router.tsx product/web/tests/unit
git commit -m "feat: integrate adaptive study route"
```

---

### Task 9: Prove Accessibility, Responsive Behavior and the Demo Path

**Owner:** Lead for changes; Codex quality verifier and demo reviewer are
read-only challengers.

**Files:**
- Create: `product/web/playwright.config.ts`
- Create: `product/web/tests/e2e/cloudpath-smoke.spec.ts`
- Create: `product/web/tests/e2e/accessibility.spec.ts`
- Create: `product/web/tests/e2e/responsive.spec.ts`
- Create: `product/web/scripts/check-budgets.mjs`
- Create: `product/web/scripts/check-dist-secrets.mjs`
- Create: `product/web/tests/fixtures/network.ts`
- Modify: `product/web/package.json`
- Modify: `package.json`
- Modify: `.hackathon/DEMO.md`
- Modify: `.hackathon/PLAN.md`

**Interfaces:**
- Consumes: complete frontend and local API.
- Produces: `web:e2e`, `web:visual`, `web:budgets`, `smoke` and fresh receipts.

- [ ] **Step 1: Configure Playwright with both local services**

```ts
export default defineConfig({
  testDir: "./tests/e2e",
  use: { baseURL: "http://127.0.0.1:5173", trace: "retain-on-failure" },
  webServer: [
    { command: "pnpm dev --host 127.0.0.1", url: "http://127.0.0.1:5173", reuseExistingServer: true },
    {
      command: "uv run --directory ../api uvicorn cloudpath_api.main:app --port 8000",
      url: "http://127.0.0.1:8000/api/health",
      reuseExistingServer: true,
      env: { CLOUDPATH_DEMO_MODE: "true", CLOUDPATH_ALLOWED_ORIGINS: "[\"http://127.0.0.1:5173\"]" }
    }
  ]
});
```

- [ ] **Step 2: Write the exact smoke path**

```ts
test("CloudPath adapts IAM after a high-confidence error", async ({page}) => {
  await page.goto("/");
  await page.getByRole("link", {name: /construir mi ruta/i}).click();
  await page.getByRole("button", {name: /responder por escrito/i}).click();
  for (const answer of demoAnswers) {
    await page.getByRole("textbox").fill(answer);
    await page.getByRole("button", {name: /continuar/i}).click();
  }
  await expect(page.getByText(/fundamentos de iam/i)).toBeVisible();
  await page.getByRole("link", {name: /fundamentos de iam/i}).click();
  await page.getByRole("link", {name: /evaluación/i}).click();
  await page.getByLabel(/kms/i).check();
  await page.getByLabel(/confianza alta/i).check();
  await page.getByRole("button", {name: /evaluar respuesta/i}).click();
  await expect(page.getByText(/iam frente a kms/i)).toBeVisible();
  await expect(page.getByRole("link", {name: /aws/i})).toBeVisible();
});
```

- [ ] **Step 3: Add mobile, keyboard and reduced-motion cases**

Run the judged path at `390×844`, verify no horizontal overflow, show the new
node without opening another tab, emulate `reducedMotion: "reduce"` and complete
the interview/assessment with keyboard only.

- [ ] **Step 4: Add budget checks**

`check-budgets.mjs` reads Vite manifest and gzip sizes, failing above the global
budgets. `check-dist-secrets.mjs` scans `dist/` for the names
`CLOUDPATH_GEMINI_API_KEY`, `CLOUDPATH_ANTHROPIC_API_KEY`, known token prefixes
and values supplied through a test-only canary environment variable.

- [ ] **Step 5: Add canonical scripts**

```json
{
  "scripts": {
    "web:e2e": "pnpm --dir product/web e2e",
    "web:visual": "pnpm --dir product/web visual",
    "web:budgets": "pnpm --dir product/web budgets",
    "smoke": "pnpm --dir product/web e2e -- --grep \"CloudPath adapts IAM\""
  }
}
```

- [ ] **Step 6: Run narrow visual checks**

```bash
pnpm verify -- pnpm web:build
pnpm verify -- pnpm web:budgets
pnpm verify -- pnpm web:e2e
pnpm verify -- pnpm web:visual
```

- [ ] **Step 7: Run the smoke path twice**

```bash
pnpm verify -- pnpm smoke
pnpm verify -- pnpm smoke
```

Both executions must start from a clean browser context and finish at the AWS
source without provider credentials.

- [ ] **Step 8: Run full repository verification**

```bash
pnpm verify -- pnpm contracts:check
pnpm verify -- pnpm api:test
pnpm verify -- pnpm check
```

- [ ] **Step 9: Perform independent read-only reviews**

Quality verifier checks requirement-to-evidence mapping, accessibility,
security and budgets. Demo reviewer checks the two-minute path, recovery
language, seed data and mobile screenshot. The lead fixes concrete findings and
reruns the affected command.

- [ ] **Step 10: Update demo artifacts and commit**

`.hackathon/DEMO.md` must contain startup, smoke, exact clicks, fallback and
evidence paths. `.hackathon/PLAN.md` maps each must-have to the receipt produced
above.

```bash
git add product/web package.json pnpm-lock.yaml .hackathon/DEMO.md .hackathon/PLAN.md
git commit -m "test: prove CloudPath frontend demo path"
```

- [ ] **Step 11: Confirm frontend handoff readiness**

```bash
pnpm status
git status --short
```

Expected: status reaches `demo`; only the user's pre-existing untracked
prototype and skill changes remain outside committed frontend work.
