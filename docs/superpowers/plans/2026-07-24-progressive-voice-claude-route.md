# Progressive Voice to Claude Route Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Convert confirmed Gemini Live interview signals into an animated provisional AWS Cloud Practitioner route and automatically replace it with one server-validated Claude route when the intake is complete.

**Architecture:** Gemini Live emits synchronous structured tool calls; the browser normalizes them, projects a provisional route from canonical blueprint IDs, and acknowledges each call immediately. Completion triggers one asynchronous `/api/profile` request; FastAPI asks Claude for a compact selection of blueprint IDs, hydrates and validates it locally, and returns the existing deterministic route envelope on every provider or validation failure.

**Tech Stack:** React 19, TypeScript, Vite, Motion, `@google/genai` 2.13, Vitest, FastAPI, Pydantic 2, Anthropic Python SDK 0.120, pytest, Railway, Vercel

## Global Constraints

- The certification is exactly AWS Certified Cloud Practitioner (`aws-certified-cloud-practitioner`, CLF-C02).
- Gemini Live model remains `gemini-3.1-flash-live-preview`.
- Claude model remains `claude-sonnet-5`.
- A successful interview spends one Gemini voice token, one Gemini Live session, and at most one Claude Messages request.
- `complete_learning_intake` is the only automatic completion trigger; spoken phrases such as “perfecto” never complete the intake.
- The manual “Terminar y crear mi ruta” action remains available until automatic completion begins.
- Claude has a hard deadline of at most 16 seconds and no automatic retry.
- Claude may select only 6–10 unique IDs from `product/contracts/blueprint.json`.
- Unknown IDs, duplicate IDs, invalid formats, missing prerequisites, cycles, provider errors, exhausted budget, missing configuration, and malformed output all return the deterministic route.
- Progressive node discovery lasts 520 ms; relationship drawing lasts 820 ms.
- Reduced-motion mode uses opacity-only node changes and static edges.
- Provider tokens, raw errors, prompts, transcripts, and response bodies are never logged.
- Frontend deployment targets Vercel; FastAPI deployment targets Railway.
- Do not modify Kimi-owned landing files `product/web/src/features/landing/RouteIgnition.tsx` or `product/web/src/features/landing/routeIgnition.css`.
- Do not deploy, activate billing, or change provider dashboards without explicit human authorization.

---

## File and Responsibility Map

### Backend

- `product/api/cloudpath_api/providers/gemini.py`: locked Gemini Live setup, tool declarations, and interview system instruction.
- `product/api/cloudpath_api/providers/claude.py`: one bounded Anthropic structured-output request; no public route construction.
- `product/api/cloudpath_api/services/claude_route.py`: internal Claude schema, prompt input, blueprint validation, DAG validation, and canonical route hydration.
- `product/api/cloudpath_api/services/profile.py`: deterministic profile/route behavior and Claude-or-deterministic orchestration.
- `product/api/cloudpath_api/routes/profile.py`: async HTTP boundary, anonymous session budget, and dependency wiring.
- `product/api/cloudpath_api/config.py`: dedicated one-call profile-route budget.
- `product/api/cloudpath_api/session.py`: atomic `CLAUDE_PROFILE` accounting.
- `product/api/tests/test_voice.py`: Gemini token payload and locked tool contract.
- `product/api/tests/test_claude_provider.py`: exact one-shot Anthropic adapter behavior.
- `product/api/tests/test_claude_route.py`: Claude plan validation and hydration.
- `product/api/tests/test_profile.py`: endpoint source/degraded behavior and deterministic fallbacks.

### Frontend

- `product/web/src/features/interview/interviewSignals.ts`: tool argument parsing, normalization, idempotent signal merge, and `ProfileRequest` answer conversion.
- `product/web/src/features/interview/interviewRoutePreview.ts`: pure provisional node/edge projection using canonical IDs.
- `product/web/src/features/interview/useVoiceSession.ts`: Live function-call response, completion guard, and post-turn handoff.
- `product/web/src/features/interview/audio/playback.ts`: bounded queue drain so the final Gemini handoff sentence is not truncated.
- `product/web/src/features/interview/interviewMachine.ts`: explicit `building-route` state.
- `product/web/src/features/interview/VoiceOrb.tsx`: exhaustive label for the new building state.
- `product/web/src/features/interview/ProgressiveRoutePreview.tsx`: accessible visual projection.
- `product/web/src/features/interview/progressiveRoutePreview.css`: motion timings and reduced-motion override.
- `product/web/src/features/interview/InterviewPanel.tsx`: narrow preview integration and automatic-building copy.
- `product/web/src/pages/InterviewPage.tsx`: collected signal state and the single profile creation path.
- `product/web/tests/unit/interviewSignals.test.ts`: normalized tool payload and written answer mapping.
- `product/web/tests/unit/interviewRoutePreview.test.ts`: deterministic progressive projection.
- `product/web/tests/unit/useVoiceSession.test.tsx`: tool acknowledgment and exactly-once automatic completion.
- `product/web/tests/unit/ProgressiveRoutePreview.test.tsx`: accessible preview and stable keyed nodes.
- `product/web/tests/unit/InterviewPanel.test.tsx`: manual fallback and building state.

### Deployment

- `Dockerfile`: explicit Python/uv image that copies both nested API and contracts.
- `railway.json`: root Dockerfile/health configuration.
- `.env.example`: correct Anthropic ownership and production origin examples.
- `product/api/README.md`: Railway runtime and environment-variable instructions.

---

### Task 1: Lock the Gemini Live structured interview contract

**Files:**
- Modify: `product/api/cloudpath_api/providers/gemini.py`
- Modify: `product/api/tests/test_voice.py`

**Interfaces:**
- Consumes: `Settings.gemini_live_model` and the existing `_build_auth_token_request(settings, now)`.
- Produces: `RECORD_SIGNAL_TOOL`, `COMPLETE_INTAKE_TOOL`, and a locked `bidiGenerateContentSetup.tools[0].functionDeclarations` array.

- [ ] **Step 1: Write failing tests for both declarations and completion policy**

Add assertions to `product/api/tests/test_voice.py`:

```python
def test_auth_token_locks_structured_interview_tools(
    live_settings: Settings,
) -> None:
    payload = gemini._build_auth_token_request(
        live_settings, datetime(2026, 7, 24, 12, 0, tzinfo=UTC)
    )
    setup = payload["bidiGenerateContentSetup"]
    declarations = setup["tools"][0]["functionDeclarations"]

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
    assert "complete_learning_intake" in gemini.INTERVIEW_SYSTEM_INSTRUCTION
    assert "exactamente una vez" in gemini.INTERVIEW_SYSTEM_INSTRUCTION
    assert "no significa que la entrevista termino" in (
        gemini.INTERVIEW_SYSTEM_INSTRUCTION.lower()
    )
```

- [ ] **Step 2: Run the focused test and confirm it fails**

Run:

```bash
pnpm verify -- uv run --directory product/api pytest tests/test_voice.py -q
```

Expected: failure because the setup has no `tools` member and the instruction does not name the completion tool.

- [ ] **Step 3: Add exact function declarations and update the Spanish system instruction**

Add module-level constants in `gemini.py`:

```python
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
```

Replace the final instruction with explicit behavior:

```python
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
```

Add to the locked setup:

```python
"tools": [{"functionDeclarations": INTERVIEW_TOOL_DECLARATIONS}],
```

- [ ] **Step 4: Run the voice contract tests**

Run:

```bash
pnpm verify -- uv run --directory product/api pytest tests/test_voice.py -q
```

Expected: all voice tests pass and the receipt is recorded.

- [ ] **Step 5: Commit the Gemini contract**

```bash
git add product/api/cloudpath_api/providers/gemini.py product/api/tests/test_voice.py
git commit -m "feat: add structured Gemini intake tools"
```

---

### Task 2: Build normalized learning signals and a pure provisional route

**Files:**
- Create: `product/web/src/features/interview/interviewSignals.ts`
- Create: `product/web/src/features/interview/interviewRoutePreview.ts`
- Create: `product/web/tests/unit/interviewSignals.test.ts`
- Create: `product/web/tests/unit/interviewRoutePreview.test.ts`

**Interfaces:**
- Produces: `LearningSignals`, `parseSignalCall(args)`, `parseCompleteCall(args)`, `writtenAnswerToSignal(questionId, raw)`, `mergeSignal(current, signal)`, `mergeComplete(current, intake)`, `toProfileAnswers(signals)`, and `projectInterviewRoute(signals)`.
- Consumers: Tasks 3 and 4 use only these pure exports; neither reads raw provider payloads.

- [ ] **Step 1: Write failing normalization and idempotency tests**

Create `interviewSignals.test.ts`:

```ts
import {
  mergeComplete,
  mergeSignal,
  parseCompleteCall,
  parseSignalCall,
  toProfileAnswers,
  writtenAnswerToSignal,
} from "../../src/features/interview/interviewSignals";

it("normalizes and replaces a signal by kind", () => {
  const first = parseSignalCall({ kind: "weekly_minutes", value: " 90 " });
  const second = parseSignalCall({ kind: "weekly_minutes", value: "120" });
  expect(first).toEqual({ kind: "weekly_minutes", value: 90 });
  expect(mergeSignal(mergeSignal({}, first!), second!)).toEqual({
    weekly_minutes: 120,
  });
});

it("rejects an incomplete completion payload", () => {
  expect(parseCompleteCall({ goal: "Aprobar" })).toBeNull();
});

it("maps canonical signals to backend answer ids", () => {
  const complete = parseCompleteCall({
    goal: "Aprobar CLF-C02",
    weekly_minutes: 180,
    experience_level: "beginner",
    preferred_formats: ["practice", "video"],
  });
  expect(toProfileAnswers(mergeComplete({}, complete!))).toEqual([
    { questionId: "goal", answer: "Aprobar CLF-C02" },
    { questionId: "weekly_minutes", answer: "180" },
    { questionId: "experience_level", answer: "beginner" },
    { questionId: "preferred_formats", answer: "practice,video" },
  ]);
});

it.each([
  ["goal", "Quiero cambiar de rol", { kind: "goal", value: "Quiero cambiar de rol" }],
  ["weekly-minutes", "150 minutos", { kind: "weekly_minutes", value: 150 }],
  ["experience", "Nunca he usado cloud", { kind: "experience_level", value: "beginner" }],
  ["experience", "Uso S3 y EC2", { kind: "experience_level", value: "intermediate" }],
  ["format", "Practicando y explicando", {
    kind: "preferred_formats",
    value: ["practice", "oral_explanation"],
  }],
  ["deadline", "en ocho semanas", null],
  ["friction", "demasiada teoría", null],
])("normalizes written question %s", (questionId, raw, expected) => {
  expect(writtenAnswerToSignal(questionId, raw)).toEqual(expected);
});
```

- [ ] **Step 2: Write failing progressive projection tests**

Create `interviewRoutePreview.test.ts`:

```ts
import { projectInterviewRoute } from "../../src/features/interview/interviewRoutePreview";

it("grows the same canonical route as signals arrive", () => {
  const goalOnly = projectInterviewRoute({ goal: "Aprobar CLF-C02" });
  const withTime = projectInterviewRoute({
    goal: "Aprobar CLF-C02",
    weekly_minutes: 120,
  });
  const complete = projectInterviewRoute({
    goal: "Aprobar CLF-C02",
    weekly_minutes: 120,
    experience_level: "beginner",
    preferred_formats: ["practice"],
  });

  expect(goalOnly.nodes.map((node) => node.id)).toEqual([
    "cloud-value-proposition",
  ]);
  expect(withTime.nodes.length).toBeGreaterThan(goalOnly.nodes.length);
  expect(complete.nodes.length).toBeGreaterThan(withTime.nodes.length);
  expect(complete.nodes.find((node) => node.id === "cloud-value-proposition")?.format)
    .toBeUndefined();
  expect(complete.nodes.find((node) => node.id === "security-iam-fundamentals")?.format)
    .toBe("practice");
  expect(
    complete.edges.every(
      (edge) =>
        complete.nodes.some((node) => node.id === edge.source) &&
        complete.nodes.some((node) => node.id === edge.target),
    ),
  ).toBe(true);
});
```

- [ ] **Step 3: Run both test files and confirm missing-module failures**

Run:

```bash
pnpm --dir product/web exec vitest run tests/unit/interviewSignals.test.ts tests/unit/interviewRoutePreview.test.ts
```

Expected: both suites fail because their modules do not exist.

- [ ] **Step 4: Implement strict parsing and canonical answer conversion**

Use these public types in `interviewSignals.ts`:

```ts
import type { InterviewAnswer } from "../../contracts/generated/contracts";

export type LearningSignalKind =
  | "goal"
  | "weekly_minutes"
  | "experience_level"
  | "preferred_formats";
export type ExperienceLevel = "beginner" | "intermediate" | "advanced";
export type LearningFormat =
  | "video"
  | "text"
  | "practice"
  | "oral_explanation";

export interface CompleteLearningIntake {
  goal: string;
  weekly_minutes: number;
  experience_level: ExperienceLevel;
  preferred_formats: LearningFormat[];
  exam_date?: string;
}

export type LearningSignals = Partial<CompleteLearningIntake>;
export type LearningSignal =
  | { kind: "goal"; value: string }
  | { kind: "weekly_minutes"; value: number }
  | { kind: "experience_level"; value: ExperienceLevel }
  | { kind: "preferred_formats"; value: LearningFormat[] };

export function mergeSignal(
  current: LearningSignals,
  signal: LearningSignal,
): LearningSignals {
  return { ...current, [signal.kind]: signal.value };
}

export function mergeComplete(
  current: LearningSignals,
  complete: CompleteLearningIntake,
): LearningSignals {
  return { ...current, ...complete };
}

export function toProfileAnswers(signals: LearningSignals): InterviewAnswer[] {
  const values: Array<[LearningSignalKind, string | undefined]> = [
    ["goal", signals.goal],
    ["weekly_minutes", signals.weekly_minutes?.toString()],
    ["experience_level", signals.experience_level],
    ["preferred_formats", signals.preferred_formats?.join(",")],
  ];
  return values
    .filter((entry): entry is [LearningSignalKind, string] => Boolean(entry[1]))
    .map(([questionId, answer]) => ({ questionId, answer }));
}
```

Implement the parsers with `unknown` input and no exceptions:

```ts
const LEVELS = new Set<ExperienceLevel>([
  "beginner",
  "intermediate",
  "advanced",
]);
const FORMATS = new Set<LearningFormat>([
  "video",
  "text",
  "practice",
  "oral_explanation",
]);

function record(value: unknown): Record<string, unknown> | null {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : null;
}

function formats(value: unknown): LearningFormat[] {
  const raw = Array.isArray(value)
    ? value
    : typeof value === "string"
      ? value.split(",")
      : [];
  return [...new Set(
    raw
      .map((item) => String(item).trim().toLowerCase())
      .filter((item): item is LearningFormat =>
        FORMATS.has(item as LearningFormat),
      ),
  )];
}

export function parseSignalCall(args: unknown): LearningSignal | null {
  const input = record(args);
  if (!input || typeof input.kind !== "string") return null;
  const raw = typeof input.value === "string" ? input.value.trim() : input.value;
  if (input.kind === "goal" && typeof raw === "string" && raw) {
    return { kind: "goal", value: raw.slice(0, 300) };
  }
  if (input.kind === "weekly_minutes") {
    const value = Number(raw);
    return Number.isInteger(value)
      ? { kind: "weekly_minutes", value: Math.min(1200, Math.max(30, value)) }
      : null;
  }
  if (
    input.kind === "experience_level" &&
    typeof raw === "string" &&
    LEVELS.has(raw as ExperienceLevel)
  ) {
    return { kind: "experience_level", value: raw as ExperienceLevel };
  }
  if (input.kind === "preferred_formats") {
    const value = formats(raw);
    return value.length ? { kind: "preferred_formats", value } : null;
  }
  return null;
}

export function parseCompleteCall(
  args: unknown,
): CompleteLearningIntake | null {
  const input = record(args);
  if (!input) return null;
  const goal = typeof input.goal === "string" ? input.goal.trim() : "";
  const weeklyMinutes = Number(input.weekly_minutes);
  const experience = String(input.experience_level ?? "").toLowerCase();
  const preferredFormats = formats(input.preferred_formats);
  if (
    !goal ||
    !Number.isInteger(weeklyMinutes) ||
    !LEVELS.has(experience as ExperienceLevel) ||
    !preferredFormats.length
  ) return null;
  const examDate =
    typeof input.exam_date === "string" && input.exam_date.trim()
      ? input.exam_date.trim()
      : undefined;
  return {
    goal: goal.slice(0, 300),
    weekly_minutes: Math.min(1200, Math.max(30, weeklyMinutes)),
    experience_level: experience as ExperienceLevel,
    preferred_formats: preferredFormats,
    ...(examDate ? { exam_date: examDate } : {}),
  };
}

export function writtenAnswerToSignal(
  questionId: string,
  raw: string,
): LearningSignal | null {
  const value = raw.trim();
  const lower = value.toLowerCase();
  if (!value) return null;
  if (questionId === "goal") return { kind: "goal", value: value.slice(0, 300) };
  if (questionId === "weekly-minutes") {
    const match = lower.match(/\d+/);
    return match
      ? {
          kind: "weekly_minutes",
          value: Math.min(1200, Math.max(30, Number(match[0]))),
        }
      : null;
  }
  if (questionId === "experience") {
    const advanced = /\b(producci[oó]n|arquitect|certific|varios años)\b/.test(lower);
    const intermediate = /\b(s3|ec2|aws|cloud|proyecto|trabajo)\b/.test(lower);
    return {
      kind: "experience_level",
      value: advanced ? "advanced" : intermediate ? "intermediate" : "beginner",
    };
  }
  if (questionId === "format") {
    const selected: LearningFormat[] = [];
    if (/\b(video|viendo|visual)\b/.test(lower)) selected.push("video");
    if (/\b(leer|leyendo|texto|documentaci[oó]n)\b/.test(lower)) selected.push("text");
    if (/\b(pr[aá]ctica|practicando|laboratorio|lab)\b/.test(lower)) selected.push("practice");
    if (/\b(explicar|explicando|voz|oral)\b/.test(lower)) selected.push("oral_explanation");
    return selected.length
      ? { kind: "preferred_formats", value: selected }
      : null;
  }
  // deadline and friction remain transcript context; they are not route keys.
  return null;
}
```

- [ ] **Step 5: Implement a canonical, monotonic preview projection**

Use these types and ordered candidates in `interviewRoutePreview.ts`:

```ts
import type {
  LearningFormat,
  LearningSignals,
} from "./interviewSignals";

export interface PreviewNode {
  id: string;
  title: string;
  format?: LearningFormat;
}
export interface PreviewEdge {
  source: string;
  target: string;
}
export interface InterviewRoutePreview {
  nodes: PreviewNode[];
  edges: PreviewEdge[];
}

const CANDIDATES = [
  {
    id: "cloud-value-proposition",
    title: "Valor de la nube",
    formats: ["video", "text", "oral_explanation"],
    prerequisites: [],
  },
  {
    id: "cloud-deployment-models",
    title: "Modelos de despliegue",
    formats: ["video", "text", "practice"],
    prerequisites: ["cloud-value-proposition"],
  },
  {
    id: "cloud-economics-capex-opex",
    title: "Economía cloud",
    formats: ["video", "text"],
    prerequisites: ["cloud-value-proposition"],
  },
  {
    id: "global-infrastructure-regions-az",
    title: "Infraestructura global",
    formats: ["video", "text", "practice"],
    prerequisites: ["cloud-deployment-models"],
  },
  {
    id: "tech-ways-to-interact",
    title: "Consola, CLI, SDK e IaC",
    formats: ["video", "practice", "text"],
    prerequisites: ["global-infrastructure-regions-az"],
  },
  {
    id: "security-shared-responsibility",
    title: "Responsabilidad compartida",
    formats: ["video", "text", "oral_explanation"],
    prerequisites: ["cloud-deployment-models"],
  },
  {
    id: "security-iam-fundamentals",
    title: "Fundamentos de IAM",
    formats: ["practice", "video", "text"],
    prerequisites: ["security-shared-responsibility"],
  },
] as const satisfies readonly {
  id: string;
  title: string;
  formats: readonly LearningFormat[];
  prerequisites: readonly string[];
}[];

export function projectInterviewRoute(
  signals: LearningSignals,
): InterviewRoutePreview {
  const count =
    (signals.goal ? 1 : 0) +
    (signals.weekly_minutes ? 2 : 0) +
    (signals.experience_level ? 2 : 0) +
    (signals.preferred_formats?.length ? 2 : 0);
  const selected = CANDIDATES.slice(0, Math.min(count, CANDIDATES.length));
  const selectedIds = new Set(selected.map((node) => node.id));
  const nodes = selected.map((node) => {
    const preferred = signals.preferred_formats?.find((format) =>
      (node.formats as readonly LearningFormat[]).includes(format),
    );
    return {
      id: node.id,
      title: node.title,
      ...(preferred ? { format: preferred } : {}),
    };
  });
  const edges = selected.flatMap((node) =>
    node.prerequisites
      .filter((source) => selectedIds.has(source))
      .map((source) => ({ source, target: node.id })),
  );
  return { nodes, edges };
}
```

The projection test must also assert that every candidate ID exists in the checked-in blueprint, every prerequisite is present earlier in the selected list, every edge equals a blueprint prerequisite, and every displayed format belongs to that node’s blueprint formats.

- [ ] **Step 6: Run the focused frontend tests**

Run:

```bash
pnpm verify -- pnpm --dir product/web exec vitest run tests/unit/interviewSignals.test.ts tests/unit/interviewRoutePreview.test.ts
```

Expected: both suites pass and the receipt is recorded.

- [ ] **Step 7: Commit the headless signal slice**

```bash
git add product/web/src/features/interview/interviewSignals.ts product/web/src/features/interview/interviewRoutePreview.ts product/web/tests/unit/interviewSignals.test.ts product/web/tests/unit/interviewRoutePreview.test.ts
git commit -m "feat: project interview signals into a route"
```

---

### Task 3: Acknowledge Live tool calls and hand off exactly once

**Files:**
- Modify: `product/web/src/features/interview/useVoiceSession.ts`
- Modify: `product/web/src/features/interview/audio/playback.ts`
- Modify: `product/web/src/features/interview/interviewMachine.ts`
- Modify: `product/web/src/features/interview/VoiceOrb.tsx`
- Modify: `product/web/src/pages/InterviewPage.tsx`
- Modify: `product/web/tests/unit/useVoiceSession.test.tsx`

**Interfaces:**
- Consumes: `parseSignalCall`, `parseCompleteCall`, `mergeComplete`, `mergeSignal`, and `toProfileAnswers` from Task 2.
- Produces: `useVoiceSession({ onTranscript, onFallback, onSignal, onAutoComplete })`; `onAutoComplete` fires after the model turn following a valid completion acknowledgment.

- [ ] **Step 1: Extend the SDK and playback mocks and write failing tool-call tests**

Add `sendToolResponse: vi.fn()` to every mock session, expose `callbacks`, and add `playbackWaitForIdle: vi.fn(async () => undefined)` to the hoisted mocks and as `waitForIdle` on the mocked `PcmPlayback`. Because `LiveServerMessage` has SDK getters, use:

```ts
function liveMessage(
  value: Record<string, unknown>,
): LiveServerMessage {
  return value as unknown as LiveServerMessage;
}
```

Add:

```ts
it("acknowledges a valid signal immediately", async () => {
  const live = setupConnected();
  const onSignal = vi.fn();
  const { result } = renderHook(() =>
    useVoiceSession({
      onTranscript: vi.fn(),
      onFallback: vi.fn(),
      onSignal,
      onAutoComplete: vi.fn(),
    }),
  );
  await act(async () => result.current.start());
  await act(async () => {
    live.callbacks().onmessage?.(liveMessage({
      toolCall: {
        functionCalls: [{
          id: "signal-1",
          name: "record_learning_signal",
          args: { kind: "weekly_minutes", value: "120" },
        }],
      },
    }));
  });
  expect(onSignal).toHaveBeenCalledWith({
    kind: "weekly_minutes",
    value: 120,
  });
  expect(live.session.sendToolResponse).toHaveBeenCalledWith({
    functionResponses: [{
      id: "signal-1",
      name: "record_learning_signal",
      response: { accepted: true },
    }],
  });
});

it("completes once after the next model turn", async () => {
  const live = setupConnected();
  const onAutoComplete = vi.fn();
  const { result } = renderHook(() =>
    useVoiceSession({
      onTranscript: vi.fn(),
      onFallback: vi.fn(),
      onSignal: vi.fn(),
      onAutoComplete,
    }),
  );
  await act(async () => result.current.start());
  const call = {
    toolCall: {
      functionCalls: [{
        id: "complete-1",
        name: "complete_learning_intake",
        args: {
          goal: "Aprobar CLF-C02",
          weekly_minutes: 120,
          experience_level: "beginner",
          preferred_formats: ["practice"],
        },
      }],
    },
  };
  await act(async () => {
    live.callbacks().onmessage?.(liveMessage(call));
    live.callbacks().onmessage?.(liveMessage(call));
  });
  expect(onAutoComplete).not.toHaveBeenCalled();
  await act(async () => {
    live.callbacks().onmessage?.(liveMessage({
      serverContent: { turnComplete: true },
    }));
    await Promise.resolve();
  });
  expect(onAutoComplete).not.toHaveBeenCalled();
  await act(async () => {
    live.callbacks().onmessage?.(liveMessage({
      data: "base64-pcm",
      serverContent: {
        outputTranscription: { text: "Estoy creando tu ruta." },
      },
    }));
    live.callbacks().onmessage?.(liveMessage({
      serverContent: { turnComplete: true },
    }));
    await Promise.resolve();
  });
  expect(onAutoComplete).toHaveBeenCalledOnce();
  expect(mocks.playbackWaitForIdle).toHaveBeenCalledOnce();
  expect(live.session.close).toHaveBeenCalledOnce();
});
```

Keep the existing intentional-finish test as proof that manual fallback survives. Add one transcript-only test that sends “Mentor: Perfecto” and asserts `onAutoComplete` is not called.

Add a setup-race test in which `mocks.connect` invokes `callbacks.onmessage` with a signal tool call before resolving its `Session`; assert that the response is queued and then flushed exactly once immediately after `sessionRef.current` is assigned.

- [ ] **Step 2: Run the focused voice hook tests and confirm failure**

Run:

```bash
pnpm --dir product/web exec vitest run tests/unit/useVoiceSession.test.tsx
```

Expected: failure because the hook has no tool callbacks and the session mock lacks tool responses.

- [ ] **Step 3: Add the explicit building state**

In `interviewMachine.ts`, add `"building-route"` to `InterviewStatus`, add event `{ type: "BUILD_ROUTE" }`, and transition it with:

```ts
case "BUILD_ROUTE":
  return { status: "building-route" };
```

Make the state sticky during the final model sentence:

```ts
case "MODEL_SPEAKING":
  return state.status === "building-route" ? state : { status: "speaking" };
case "MODEL_DONE":
  return state.status === "building-route" ? state : { status: "listening" };
```

Add `"building-route": "Creando ruta"` to the exhaustive label record in `VoiceOrb.tsx`. Add a state-machine assertion that `BUILD_ROUTE → MODEL_SPEAKING → MODEL_DONE` remains `building-route`.

- [ ] **Step 4: Add a bounded audio drain for the final handoff sentence**

Extend `PcmPlayback` without changing enqueue semantics:

```ts
private idleWaiters = new Set<() => void>();
private pendingEnqueues = 0;

private notifyIdle(): void {
  if (this.sources.size || this.pendingEnqueues) return;
  for (const resolve of this.idleWaiters) resolve();
  this.idleWaiters.clear();
}

async waitForIdle(maxWaitMs = 4_000): Promise<void> {
  if (!this.sources.size) return;
  await new Promise<void>((resolve) => {
    let settled = false;
    const finish = () => {
      if (settled) return;
      settled = true;
      this.idleWaiters.delete(finish);
      globalThis.clearTimeout(timeout);
      resolve();
    };
    const timeout = globalThis.setTimeout(finish, maxWaitMs);
    this.idleWaiters.add(finish);
  });
}
```

Increment `pendingEnqueues` synchronously at the first line of `enqueue()`, wrap the existing body in `try/finally`, decrement it in `finally`, and call `notifyIdle()`. Change `source.onended` to delete the source and call `notifyIdle()`. Call `notifyIdle()` after `clear()` empties the set. Add a test or hook-level deferred enqueue mock proving `waitForIdle` does not resolve while enqueue setup is pending.

- [ ] **Step 5: Implement synchronous tool responses and the completion guard**

Extend the options:

```ts
interface VoiceSessionOptions {
  onTranscript: (transcript: string) => void;
  onFallback: (reason: string) => void;
  onSignal: (signal: LearningSignal) => void;
  onAutoComplete: (intake: CompleteLearningIntake) => void;
}
```

Add refs:

```ts
const completionAcceptedRef = useRef(false);
const pendingCompletionRef = useRef<CompleteLearningIntake | null>(null);
const postAckOutputSeenRef = useRef(false);
const pendingToolResponsesRef = useRef<FunctionResponse[]>([]);
const completionFallbackTimerRef = useRef<number>();
```

Declare the same two functions in SDK form and pass them at connect time:

```ts
const LIVE_INTERVIEW_TOOLS: Tool[] = [{
  functionDeclarations: [{
    name: "record_learning_signal",
    description: "Registra una señal de aprendizaje confirmada.",
    parameters: {
      type: Type.OBJECT,
      properties: {
        kind: {
          type: Type.STRING,
          enum: ["goal", "weekly_minutes", "experience_level", "preferred_formats"],
        },
        value: { type: Type.STRING },
      },
      required: ["kind", "value"],
    },
  }, {
    name: "complete_learning_intake",
    description: "Completa la entrevista con sus cuatro señales obligatorias.",
    parameters: {
      type: Type.OBJECT,
      properties: {
        goal: { type: Type.STRING },
        weekly_minutes: { type: Type.INTEGER },
        experience_level: {
          type: Type.STRING,
          enum: ["beginner", "intermediate", "advanced"],
        },
        preferred_formats: {
          type: Type.ARRAY,
          items: {
            type: Type.STRING,
            enum: ["video", "text", "practice", "oral_explanation"],
          },
        },
        exam_date: { type: Type.STRING },
      },
      required: ["goal", "weekly_minutes", "experience_level", "preferred_formats"],
    },
  }],
}];
```

Keep the proven split: token minting remains on the REST `v1beta/auth_tokens` endpoint with locked raw `bidiGenerateContentSetup`; the browser Live SDK remains pinned to `v1alpha`. Pass `tools: LIVE_INTERVIEW_TOOLS` beside `responseModalities` and assert both tool names in the `connect` config test.

Implement `sendOrQueueToolResponse(response)`: if `sessionRef.current` exists, call `sendToolResponse`; otherwise push to `pendingToolResponsesRef`. Immediately after assigning the connected session, drain the queue once in insertion order. Catch a synchronous send failure, clear the queue, and call the existing safe voice degradation path.

In `onMessage`, process `message.toolCall?.functionCalls ?? []`. For each known call, parse `call.args`, send or queue one response with the same `id` and `name`, and use `{ accepted: false }` for invalid data. For a valid completion:

```ts
if (!completionAcceptedRef.current) {
  completionAcceptedRef.current = true;
  pendingCompletionRef.current = complete;
  postAckOutputSeenRef.current = false;
  completionFallbackTimerRef.current = window.setTimeout(
    () => beginCompletionHandoff(),
    6_000,
  );
  move({ type: "BUILD_ROUTE" });
}
sessionRef.current?.sendToolResponse({
  functionResponses: [{
    id: call.id,
    name: call.name,
    response: {
      accepted: true,
      duplicate: pendingCompletionRef.current !== complete,
    },
  }],
});
```

Use a local `wasDuplicate` boolean instead of object identity when implementing the final expression. Implement `beginCompletionHandoff()` as the only function that copies and clears `pendingCompletionRef.current`; it also clears `completionFallbackTimerRef`, so timer and message cannot duplicate side effects. After acknowledgment, set `postAckOutputSeenRef.current = true` only when a later message carries `message.data`, `serverContent.outputTranscription`, or `serverContent.modelTurn`. Ignore a `turnComplete` until this evidence exists, then call `beginCompletionHandoff()`. The 6-second timer invokes the same function if Gemini never produces the promised post-tool sentence. Its body is:

```ts
if (complete) {
  void (async () => {
    await playbackRef.current.waitForIdle(4_000);
    await stop();
    onAutoComplete(complete);
  })();
}
```

This preserves the short final Gemini sentence but caps the wait. Do not wait to acknowledge a tool call. Do not call completion from transcript text.

Use fake timers to assert that a tool-boundary `turnComplete` does not finish immediately, post-ack output plus `turnComplete` does finish once, and absence of post-ack output finishes once at 6 seconds.

- [ ] **Step 6: Route voice and written intake through one profile function**

In `InterviewPage.tsx` add:

```ts
const [signals, setSignals] = useState<LearningSignals>({});
const completionStartedRef = useRef(false);

async function createProfileOnce(
  finalSignals: LearningSignals,
  transcript: string,
) {
  if (completionStartedRef.current) return;
  completionStartedRef.current = true;
  await createProfile(toProfileAnswers(finalSignals), transcript);
}
```

Supply callbacks:

```ts
onSignal: (signal) => setSignals((current) => {
  const next = mergeSignal(current, signal);
  signalsRef.current = next;
  return next;
}),
onAutoComplete: (complete) => {
  const finalSignals = mergeComplete(signalsRef.current, complete);
  signalsRef.current = finalSignals;
  setSignals(finalSignals);
  void createProfileOnce(finalSignals, transcriptRef.current);
},
```

Update `transcriptRef.current` inside the `onTranscript` callback before dispatching. In `submitWrittenAnswer`, append `Tú (<question id>): <clean answer>` to `transcriptRef.current`, call `writtenAnswerToSignal(currentQuestion.id, clean)`, and, when non-null, update both state and `signalsRef.current` in the same setter. Manual finish calls `voice.finish()` and then `createProfileOnce(signalsRef.current, transcriptRef.current)`. This explicitly normalizes current UI IDs and Spanish free text into backend keys; `deadline` and `friction` remain bounded transcript context for Claude rather than route keys.

On profile failure, reset `completionStartedRef.current = false` so the visible retry can run.

- [ ] **Step 7: Run the voice and TypeScript checks**

Run:

```bash
pnpm verify -- pnpm --dir product/web exec vitest run tests/unit/useVoiceSession.test.tsx
pnpm verify -- pnpm web:typecheck
```

Expected: the voice suite and typecheck pass.

- [ ] **Step 8: Commit the automatic handoff**

```bash
git add product/web/src/features/interview/useVoiceSession.ts product/web/src/features/interview/audio/playback.ts product/web/src/features/interview/interviewMachine.ts product/web/src/features/interview/VoiceOrb.tsx product/web/src/pages/InterviewPage.tsx product/web/tests/unit/useVoiceSession.test.tsx
git commit -m "feat: auto-complete voice intake"
```

---

### Task 4: Render the animated provisional route without touching landing design

**Files:**
- Create: `product/web/src/features/interview/ProgressiveRoutePreview.tsx`
- Create: `product/web/src/features/interview/progressiveRoutePreview.css`
- Create: `product/web/tests/unit/ProgressiveRoutePreview.test.tsx`
- Modify: `product/web/src/features/interview/InterviewPanel.tsx`
- Modify: `product/web/src/pages/InterviewPage.tsx`
- Modify: `product/web/tests/unit/InterviewPanel.test.tsx`

**Interfaces:**
- Consumes: `InterviewRoutePreview` and `projectInterviewRoute(signals)` from Task 2.
- Produces: `<ProgressiveRoutePreview preview={preview} building={boolean} />`.

- [ ] **Step 1: Write the failing accessible preview test**

Create `ProgressiveRoutePreview.test.tsx`:

```tsx
import { render, screen } from "@testing-library/react";
import { ProgressiveRoutePreview } from "../../src/features/interview/ProgressiveRoutePreview";

it("renders canonical nodes and a provisional label", () => {
  render(
    <ProgressiveRoutePreview
      building={false}
      preview={{
        nodes: [
          { id: "cloud-value-proposition", title: "Valor de la nube" },
          { id: "cloud-deployment-models", title: "Modelos de despliegue" },
        ],
        edges: [{
          source: "cloud-value-proposition",
          target: "cloud-deployment-models",
        }],
      }}
    />,
  );
  expect(screen.getByText("Ruta provisional")).toBeInTheDocument();
  expect(screen.getByText("Valor de la nube")).toBeInTheDocument();
  expect(screen.getByText("Modelos de despliegue")).toBeInTheDocument();
});
```

- [ ] **Step 2: Run the preview test and confirm missing-component failure**

Run:

```bash
pnpm --dir product/web exec vitest run tests/unit/ProgressiveRoutePreview.test.tsx
```

Expected: failure because the component does not exist.

- [ ] **Step 3: Implement the small route projection**

Use Motion only for node entry; use SVG for deterministic connectors:

```tsx
import { AnimatePresence, motion, useReducedMotion } from "motion/react";
import type { InterviewRoutePreview } from "./interviewRoutePreview";
import "./progressiveRoutePreview.css";

export function ProgressiveRoutePreview({
  preview,
  building,
}: {
  preview: InterviewRoutePreview;
  building: boolean;
}) {
  const reduceMotion = useReducedMotion();
  return (
    <section className="progressive-route" aria-label="Ruta provisional">
      <div className="progressive-route__heading">
        <span>Ruta provisional</span>
        <span>{building ? "Estabilizando…" : `${preview.nodes.length} señales`}</span>
      </div>
      <ol className="progressive-route__nodes">
        <AnimatePresence initial={false}>
          {preview.nodes.map((node, index) => (
            <motion.li
              key={node.id}
              data-node-id={node.id}
              initial={{ opacity: 0, y: reduceMotion ? 0 : 12, scale: reduceMotion ? 1 : 0.96 }}
              animate={{ opacity: 1, y: 0, scale: 1 }}
              transition={{ duration: reduceMotion ? 0.12 : 0.52, ease: [0.22, 1, 0.36, 1] }}
            >
              <span>{String(index + 1).padStart(2, "0")}</span>
              <strong>{node.title}</strong>
              {node.format ? <small>{node.format.replace("_", " ")}</small> : null}
            </motion.li>
          ))}
        </AnimatePresence>
      </ol>
    </section>
  );
}
```

In CSS, connect items with an exact `820ms` relationship transition:

```css
.progressive-route__nodes {
  display: grid;
  gap: 0.75rem;
  list-style: none;
  margin: 0;
  padding: 0;
}

.progressive-route__nodes li {
  position: relative;
  display: grid;
  grid-template-columns: auto 1fr auto;
  gap: 0.75rem;
  align-items: center;
  transition: opacity 520ms cubic-bezier(0.22, 1, 0.36, 1);
}

.progressive-route__nodes li:not(:last-child)::after {
  content: "";
  position: absolute;
  left: 0.65rem;
  top: calc(100% + 0.1rem);
  width: 1px;
  height: 0.65rem;
  background: currentColor;
  transform: scaleY(0);
  transform-origin: top;
  animation: draw-preview-edge 820ms cubic-bezier(0.22, 1, 0.36, 1) forwards;
}

@keyframes draw-preview-edge {
  to {
    transform: scaleY(1);
  }
}

@media (prefers-reduced-motion: reduce) {
  .progressive-route__nodes li {
    transition: opacity 120ms linear;
  }
  .progressive-route__nodes li::after {
    animation: none;
    transform: scaleY(1);
  }
}
```

- [ ] **Step 4: Replace only the static signal strip**

Add `preview: InterviewRoutePreview` to `InterviewPanelProps`. Replace the four hard-coded `signal-strip` labels with:

```tsx
<ProgressiveRoutePreview
  preview={preview}
  building={status === "building-route" || status === "submitting"}
/>
```

For `building-route`, render copy “Ya tengo lo necesario. Estoy ordenando tu ruta personalizada.” Disable both “Terminar y crear mi ruta” and “Continuar por escrito” during `building-route` and `submitting` so no second stop/profile path can race the automatic handoff.

In `InterviewPage.tsx`:

```ts
const preview = useMemo(() => projectInterviewRoute(signals), [signals]);
```

Pass `preview` to `InterviewPanel`.

- [ ] **Step 5: Update panel tests for manual fallback and building state**

Add assertions that:

```tsx
expect(screen.getByRole("button", {
  name: /terminar y crear mi ruta/i,
})).toBeEnabled();
```

while listening, and that the same button is disabled plus the “ordenando tu ruta” status is visible in `building-route`.

- [ ] **Step 6: Run presentation checks**

Run:

```bash
pnpm verify -- pnpm --dir product/web exec vitest run tests/unit/ProgressiveRoutePreview.test.tsx tests/unit/InterviewPanel.test.tsx
pnpm verify -- pnpm web:typecheck
```

Expected: both suites and typecheck pass.

- [ ] **Step 7: Commit the isolated presentation slice**

```bash
git add product/web/src/features/interview/ProgressiveRoutePreview.tsx product/web/src/features/interview/progressiveRoutePreview.css product/web/src/features/interview/InterviewPanel.tsx product/web/src/pages/InterviewPage.tsx product/web/tests/unit/ProgressiveRoutePreview.test.tsx product/web/tests/unit/InterviewPanel.test.tsx
git commit -m "feat: animate the provisional learning route"
```

---

### Task 5: Generate one Claude plan and hydrate it into a safe canonical route

**Files:**
- Create: `product/api/cloudpath_api/providers/claude.py`
- Create: `product/api/cloudpath_api/services/claude_route.py`
- Create: `product/api/tests/test_claude_provider.py`
- Create: `product/api/tests/test_claude_route.py`
- Modify: `product/api/cloudpath_api/config.py`
- Modify: `product/api/cloudpath_api/session.py`
- Modify: `product/api/cloudpath_api/services/profile.py`
- Modify: `product/api/cloudpath_api/routes/profile.py`
- Modify: `product/api/tests/test_profile.py`

**Interfaces:**
- Produces: `ClaudeRoutePlan`, `generate_claude_route_plan(settings, request, blueprint) -> ProviderOutcome[ClaudeRoutePlan]`, `hydrate_claude_route(plan, profile, blueprint, catalog) -> RouteState`, `PlannerDep`, and `build_profile_response(...) -> Awaitable[ProfileResponse]`.
- Consumes: `load_blueprint()`, `load_source_catalog()`, `bounded_call`, `SessionBudgetTracker`, and the existing public `ProfileResponse`.

- [ ] **Step 1: Write failing hydration tests**

Create `test_claude_route.py`:

```python
import pytest
from pydantic import ValidationError

from cloudpath_api.models import LearningFormat
from cloudpath_api.services.claude_route import (
    ClaudeRoutePlan,
    InvalidClaudeRoutePlan,
    hydrate_claude_route,
)
from cloudpath_api.services.profile import deterministic_profile
from cloudpath_api.models import ProfileRequest
from cloudpath_api.store import load_blueprint, load_source_catalog


def _valid_ids() -> list[str]:
    return [node.id for node in load_blueprint().nodes[:6]]


def test_hydrates_six_known_unique_nodes() -> None:
    blueprint = load_blueprint()
    ids = _valid_ids()
    chosen = {
        node.id: node.formats[0]
        for node in blueprint.nodes[:6]
    }
    plan = ClaudeRoutePlan(
        goal_summary="Aprobar CLF-C02 con práctica",
        strengths=[],
        gaps=["security_and_compliance"],
        ordered_node_ids=ids,
        preferred_format_by_node=chosen,
    )
    route = hydrate_claude_route(
        plan,
        deterministic_profile(ProfileRequest(answers=[])),
        blueprint,
        load_source_catalog(),
    )
    assert [node.id for node in route.nodes] == ids
    assert route.active_node_id == ids[0]
    assert route.nodes[0].status.value == "in_progress"
    assert [node.format for node in route.nodes] == [
        chosen[node_id] for node_id in ids
    ]


@pytest.mark.parametrize(
    "ids",
    [
        ["unknown-node"] * 6,
        ["cloud-value-proposition"] * 6,
    ],
)
def test_rejects_unknown_or_duplicate_nodes(ids: list[str]) -> None:
    plan = ClaudeRoutePlan(
        goal_summary="Aprobar",
        strengths=[],
        gaps=[],
        ordered_node_ids=ids,
        preferred_format_by_node={},
    )
    with pytest.raises(InvalidClaudeRoutePlan):
        hydrate_claude_route(
            plan,
            deterministic_profile(ProfileRequest(answers=[])),
            load_blueprint(),
            load_source_catalog(),
        )
```

Add separate cases for a known node without its prerequisite, a prerequisite appearing after its child, a format-map key outside the selection, and an unsupported format. Assert Pydantic rejects 5-node and 11-node plans. Empty `source_refs` are allowed for catalog nodes without references; they remain canonical local content.

- [ ] **Step 2: Write failing endpoint tests for Claude success and fallback**

Refactor `_client()` in `test_profile.py` to call `install_app_state(app, explicit_settings)` with a fresh tracker, so tests never read `.env`. Override `get_route_planner` through `app.dependency_overrides`. Inject a fake planner:

```python
async def valid_planner(*args, **kwargs):
    return ProviderOutcome(
        state=ProviderState.READY,
        value=_valid_plan(),
        attempts=1,
        duration_s=0.012,
    )
```

Assert a valid outcome returns `source == "claude"` and `degraded is False`. Parameterize no key, timeout outcome, malformed plan, unknown ID, duplicate ID, and missing prerequisite; each must return HTTP 200 with `source == "deterministic"` and `degraded is True`.

Add a budget test that makes two profile requests with a configured planner and a one-call tracker; assert the planner is called once while both HTTP responses remain 200.

- [ ] **Step 3: Write focused one-shot provider tests**

Create `test_claude_provider.py` with an injected fake async client whose `messages.parse` records kwargs. Assert:

```python
outcome = await generate_claude_route_plan(
    live_settings,
    ProfileRequest(
        transcript="Tú: quiero practicar",
        answers=[InterviewAnswer(question_id="goal", answer="Aprobar")],
    ),
    load_blueprint(),
    client=fake_client,
)

assert outcome.ok
assert fake_client.messages.parse.await_count == 1
kwargs = fake_client.messages.parse.await_args.kwargs
assert kwargs["model"] == "claude-sonnet-5"
assert kwargs["output_format"] is ClaudeRoutePlan
assert kwargs["max_tokens"] == 1_200
```

Add cases where `parsed_output` is `None`, `messages.parse` raises, and the call exceeds an injected `ProviderTimeouts(claude_hard_s=0.01)`; each returns an outcome without a value and never retries. Patch the internally-created `AsyncAnthropic` factory in one test and assert `max_retries=0` plus async-context exit.

- [ ] **Step 4: Run backend profile tests and confirm missing-module failures**

Run:

```bash
uv run --directory product/api pytest tests/test_claude_provider.py tests/test_claude_route.py tests/test_profile.py -q
```

Expected: failure because the Claude provider and hydration service do not exist.

- [ ] **Step 5: Define the internal Pydantic plan and strict hydrator**

In `claude_route.py`:

```python
class ClaudeRoutePlan(BaseModel):
    model_config = ConfigDict(extra="forbid")
    goal_summary: str = Field(min_length=1, max_length=300)
    strengths: list[Domain] = Field(max_length=4)
    gaps: list[Domain] = Field(max_length=4)
    ordered_node_ids: list[str] = Field(
        min_length=MIN_ROUTE_NODES,
        max_length=MAX_ROUTE_NODES,
    )
    preferred_format_by_node: dict[str, LearningFormat] = Field(
        default_factory=dict,
        max_length=MAX_ROUTE_NODES,
    )


class InvalidClaudeRoutePlan(ValueError):
    pass
```

Implement hydration around a checked index:

```python
def hydrate_claude_route(
    plan: ClaudeRoutePlan,
    profile: LearnerProfile,
    blueprint: Blueprint,
    catalog: SourceCatalog,
) -> RouteState:
    selected = plan.ordered_node_ids
    if len(selected) != len(set(selected)):
        raise InvalidClaudeRoutePlan("duplicate node")
    by_id = {node.id: node for node in blueprint.nodes}
    if any(node_id not in by_id for node_id in selected):
        raise InvalidClaudeRoutePlan("unknown node")
    positions = {node_id: index for index, node_id in enumerate(selected)}
    if any(node_id not in positions for node_id in plan.preferred_format_by_node):
        raise InvalidClaudeRoutePlan("format key outside selection")

    nodes: list[LearningNode] = []
    edges: list[LearningEdge] = []
    for index, node_id in enumerate(selected):
        candidate = by_id[node_id]
        for prerequisite in candidate.prerequisites:
            if prerequisite not in positions or positions[prerequisite] >= index:
                raise InvalidClaudeRoutePlan("missing or late prerequisite")
            edges.append(LearningEdge(source=prerequisite, target=node_id))
        requested = plan.preferred_format_by_node.get(node_id)
        fallback = next(
            (
                preferred
                for preferred in profile.preferred_formats
                if preferred in candidate.formats
            ),
            candidate.formats[0],
        )
        chosen = requested or fallback
        if chosen not in candidate.formats:
            raise InvalidClaudeRoutePlan("unsupported format")
        nodes.append(
            LearningNode(
                id=candidate.id,
                domain=candidate.domain,
                title=candidate.title,
                format=chosen,
                duration_minutes=candidate.duration_minutes,
                mastery=0,
                status=(
                    NodeStatus.IN_PROGRESS if index == 0 else NodeStatus.LOCKED
                ),
                prerequisites=list(candidate.prerequisites),
                source_refs=catalog.for_node(candidate.id),
            )
        )

    _assert_acyclic(selected, edges)
    return RouteState(
        route_version=1,
        nodes=nodes,
        edges=edges,
        active_node_id=selected[0],
    )
```

Implement `_assert_acyclic(node_ids, edges)` with Kahn’s algorithm: initialize every selected node’s indegree, increment each target, consume zero-indegree nodes, and raise `InvalidClaudeRoutePlan("cycle")` unless the consumed count equals `len(node_ids)`.

- [ ] **Step 6: Implement one structured Anthropic call**

In `providers/claude.py`, create a narrow injectable client factory and:

```python
async def generate_claude_route_plan(
    settings: Settings,
    request: ProfileRequest,
    blueprint: Blueprint,
    *,
    client: AsyncAnthropic | None = None,
) -> ProviderOutcome[ClaudeRoutePlan]:
    if not settings.claude_configured:
        return cast(
            ProviderOutcome[ClaudeRoutePlan],
            not_configured(ProviderName.CLAUDE.value),
        )

    async def parse_with(anthropic: AsyncAnthropic) -> ClaudeRoutePlan:
        response = await anthropic.messages.parse(
            model=settings.anthropic_model,
            max_tokens=1_200,
            system=ROUTE_SYSTEM_PROMPT,
            messages=[{
                "role": "user",
                "content": build_route_prompt(request, blueprint),
            }],
            output_format=ClaudeRoutePlan,
        )
        if response.parsed_output is None:
            raise ValueError("Claude returned no parsed route plan")
        return response.parsed_output

    async def operation() -> ClaudeRoutePlan:
        if client is not None:
            return await parse_with(client)
        async with AsyncAnthropic(
            api_key=cast(str, settings.anthropic_api_key),
            max_retries=0,
        ) as anthropic:
            return await parse_with(anthropic)

    return await bounded_call(
        operation,
        provider=ProviderName.CLAUDE.value,
        warn_s=settings.timeouts.claude_warn_s,
        hard_s=min(settings.timeouts.claude_hard_s, 16.0),
        retry=False,
    )
```

`build_route_prompt` serializes normalized answers, at most the existing 8,000-character transcript, and each allowed blueprint node’s ID, domain, formats, duration, prerequisites, and priority. Its instruction says to return a prerequisite-closed ordered selection of 6–10 IDs and never create content.

- [ ] **Step 7: Make profile orchestration async and always degradable**

Add a dedicated cap without changing the three-call budget reserved for later adaptive features:

```python
# config.py
max_claude_profile_calls: int = 1

# session.py
class BudgetKind(StrEnum):
    # keep the existing members
    CLAUDE_PROFILE = "claude_profile"

# SessionBudgetTracker._limit
BudgetKind.CLAUDE_PROFILE: self._budget.max_claude_profile_calls,
```

Change the service signature to:

```python
async def build_profile_response(
    request: ProfileRequest,
    *,
    settings: Settings,
    allow_claude: bool,
    planner: RoutePlanner,
) -> ProfileResponse:
```

Build the deterministic profile first. If `allow_claude` is false or Claude is not configured, return the existing deterministic response. Otherwise call the planner once. Only a ready outcome with a fully hydrated route returns:

```python
ProfileResponse(
    profile=profile.model_copy(update={
        "goal": plan.goal_summary,
        "strengths": plan.strengths,
        "gaps": plan.gaps,
    }),
    route=route,
    degraded=False,
    source=ProviderName.CLAUDE,
)
```

Catch `InvalidClaudeRoutePlan`, Pydantic validation failure, and provider outcomes without a value; return `deterministic_route(profile)` with `degraded=True` and `source="deterministic"`. Log only provider name and safe state.

Create an explicit FastAPI seam:

```python
RoutePlanner = Callable[..., Awaitable[ProviderOutcome[ClaudeRoutePlan]]]

def get_route_planner() -> RoutePlanner:
    return generate_claude_route_plan

PlannerDep = Annotated[RoutePlanner, Depends(get_route_planner)]
```

The async route explicitly accepts `settings: SettingsDep`, `budget: BudgetDep`, `session_id: SessionIdDep`, and `planner: PlannerDep`. Spend atomically and degrade on a concurrent race:

```python
allow_claude = settings.claude_configured
if allow_claude:
    try:
        budget.spend(session_id, BudgetKind.CLAUDE_PROFILE)
    except BudgetExceeded:
        allow_claude = False
return await build_profile_response(
    request,
    settings=settings,
    allow_claude=allow_claude,
    planner=planner,
)
```

Use the existing anonymous session dependency. Budget exhaustion is degradation, never HTTP 429, because the deterministic profile endpoint must remain usable.

- [ ] **Step 8: Run focused and complete backend verification**

Run:

```bash
pnpm verify -- uv run --directory product/api pytest tests/test_claude_provider.py tests/test_claude_route.py tests/test_profile.py -q
pnpm verify -- pnpm api:test
pnpm verify -- pnpm contracts:check
```

Expected: focused tests, full API suite, and contract drift check pass.

- [ ] **Step 9: Commit the Claude route slice**

```bash
git add product/api/cloudpath_api/providers/claude.py product/api/cloudpath_api/services/claude_route.py product/api/cloudpath_api/config.py product/api/cloudpath_api/session.py product/api/cloudpath_api/services/profile.py product/api/cloudpath_api/routes/profile.py product/api/tests/test_claude_provider.py product/api/tests/test_claude_route.py product/api/tests/test_profile.py
git commit -m "feat: generate validated routes with Claude"
```

---

### Task 6: Package, integrate, and rehearse the judged path

**Files:**
- Create: `Dockerfile`
- Create: `railway.json`
- Modify: `.env.example`
- Modify: `product/api/README.md`
- Modify: `product/web/tests/e2e/smoke.spec.ts`
- Verify: all files from Tasks 1–5

**Interfaces:**
- Consumes: the complete browser-to-Gemini-to-Claude route.
- Produces: one Railway-ready API, one Vercel-ready frontend, current verification receipts, and explicit fallback evidence.

- [ ] **Step 1: Add an explicit Python/uv container**

Create root `Dockerfile` so Railway cannot mis-detect the Node control plane as the API runtime:

```dockerfile
FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim

WORKDIR /app
ENV UV_COMPILE_BYTECODE=1
ENV UV_LINK_MODE=copy

COPY product/api/pyproject.toml product/api/uv.lock ./product/api/
RUN uv sync --directory product/api --frozen --no-dev

COPY product/api ./product/api
COPY product/contracts ./product/contracts

CMD ["sh", "-c", "uv run --directory product/api --no-sync uvicorn cloudpath_api.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
```

Build and check health locally when a Docker-compatible runtime is available. Docker is optional in the current environment, so absence is recorded rather than worked around by changing production packaging.

- [ ] **Step 2: Add Railway root configuration**

Create `railway.json`:

```json
{
  "$schema": "https://railway.com/railway.schema.json",
  "build": {
    "builder": "DOCKERFILE",
    "dockerfilePath": "Dockerfile"
  },
  "deploy": {
    "healthcheckPath": "/api/health",
    "healthcheckTimeout": 60,
    "restartPolicyType": "ON_FAILURE",
    "restartPolicyMaxRetries": 3
  }
}
```

Validate the exact Railway schema before deployment. Railway’s current config-as-code contract accepts `builder: "DOCKERFILE"` and `dockerfilePath`; the image `CMD` owns `$PORT` and starts with `uv --no-sync`.

- [ ] **Step 3: Correct environment documentation**

Document:

```text
CLOUDPATH_ENVIRONMENT=production
CLOUDPATH_GEMINI_API_KEY=<entered in Railway>
CLOUDPATH_ANTHROPIC_API_KEY=<entered in Railway>
CLOUDPATH_ALLOWED_ORIGINS=["https://<frontend-domain>.vercel.app"]
VITE_API_BASE_URL=https://<api-domain>.up.railway.app
```

State that `CLOUDPATH_*` values belong to the Railway service and `VITE_API_BASE_URL` belongs to the Vercel build environment. Anthropic is used only by `POST /api/profile` in this slice. Keep all secrets as dashboard values and out of git.

- [ ] **Step 4: Add an unseeded written-intake E2E**

Keep the existing seeded assessment smoke. Add `runWrittenIntake(browser, run)` that opens a clean context at `/interview`, chooses “Responder por escrito”, answers all six visible questions with deterministic text, intercepts or reaches the local demo-mode `POST /api/profile`, and asserts navigation to the “Tu ruta Cloud Practitioner” heading. Execute it twice with fresh contexts in the same smoke test; do not seed profile or route local storage for this path.

The submitted answers must include “Aprobar CLF-C02”, “He usado S3 y EC2”, “150 minutos”, “en ocho semanas”, “practicando y explicando”, and “demasiada teoría”. Assert the request carries canonical IDs `weekly_minutes`, `experience_level`, and `preferred_formats`.

- [ ] **Step 5: Run the narrow frontend regression suite**

Run:

```bash
pnpm verify -- pnpm web:test
pnpm verify -- pnpm web:typecheck
```

Expected: all frontend tests and TypeScript checks pass.

- [ ] **Step 6: Run production builds and contract checks**

Run:

```bash
pnpm verify -- pnpm contracts:check
pnpm verify -- pnpm web:contracts:check
pnpm verify -- pnpm web:build
```

Expected: contracts are unchanged or regenerated intentionally, and the Vite production build passes.

- [ ] **Step 7: Exercise the deterministic end-to-end fallback twice**

Start `CLOUDPATH_DEMO_MODE=true pnpm dev`, run the unseeded written intake twice in fresh browser contexts, then keep the seeded lesson/assessment smoke. Run:

```bash
pnpm verify -- pnpm smoke
```

Expected: both unseeded interview runs call `/api/profile` and reach `/route`; the seeded lesson smoke also passes; no provider is required.

- [ ] **Step 8: Exercise the real provider path once with approved credentials**

With the user’s already configured free-tier keys, perform one voice interview and verify:

1. At least two distinct signal calls visibly grow the provisional route.
2. Four required signals lead to `complete_learning_intake`.
3. The final Gemini handoff sentence plays.
4. The UI enters `building-route` without a manual click.
5. `/api/profile` returns either a validated `source="claude"` route or the complete deterministic fallback.
6. Browser console and API output contain no tokens, transcript, provider response body, or raw provider error.

If Gemini tools fail, use the manual button with accumulated signals. If Claude fails, keep the auto-completion and deterministic response. Do not expand scope.

- [ ] **Step 9: Review the Kimi landing diff before integration**

Inspect only:

```bash
git -C /home/jandradeu/Documentos/hackathon/cloudpath-kimi-landing diff -- product/web/src/features/landing/RouteIgnition.tsx product/web/src/features/landing/routeIgnition.css
```

Accept it only if `pnpm web:test`, `pnpm web:typecheck`, and `pnpm web:build` remain green after applying it. The interview preview files remain authoritative for this slice.

- [ ] **Step 10: Commit deployment packaging**

```bash
git add Dockerfile railway.json .env.example product/api/README.md product/web/tests/e2e/smoke.spec.ts
git commit -m "chore: package CloudPath API for Railway"
```

- [ ] **Step 11: Deploy only after explicit authorization**

After the human approves external mutations:

1. Create or connect the Railway service from repository root.
2. Enter backend environment variables in Railway.
3. Verify `GET https://<api-domain>/api/health`.
4. Set `VITE_API_BASE_URL` in Vercel.
5. Set the exact Vercel production origin in `CLOUDPATH_ALLOWED_ORIGINS`.
6. Deploy the saved frontend source state.
7. Run the deployed voice-to-route path once and the deterministic path twice.

Expected: production health is 200, browser CORS succeeds, and both the live and fallback demo paths reach `/route`.

---

## Cut Line and Demo Acceptance

Stop adding features once Tasks 1–5 and the local checks in Task 6 pass.

The judged two-minute path is accepted when:

1. The learner permits the microphone and speaks naturally.
2. Confirmed signals reveal at least two visible route changes.
3. Gemini emits structured completion and the browser proceeds without a finish click.
4. The final map contains 6–10 canonical AWS nodes and identifies Claude or deterministic source correctly.
5. Manual written intake produces a usable route with both providers unavailable.
6. The same fallback succeeds twice.

Residual demo recovery:

- Gemini Live unavailable: switch to written mode.
- Gemini speaks but omits completion: click manual finish.
- Claude unavailable or invalid: show deterministic route.
- Railway unavailable: run `pnpm dev` locally.
- Live voice unreliable at presentation time: use the rehearsed local written path and backup capture.
