# Progressive voice intake and Claude route design

**Date:** 2026-07-24

**Status:** Approved design

**Time constraint:** Less than two hours to implement, verify, and deploy

## Outcome

CloudPath must turn the natural end of the Gemini Live interview into an
automatic product action. While the learner talks, confirmed learning signals
appear and an incomplete route grows visibly. Once Gemini has enough
information, it emits a structured completion event, the UI closes the voice
session naturally, Claude proposes the final route, and the browser navigates
to the completed learning map without requiring the learner to click a finish
button.

The manual finish button and the deterministic route remain complete fallbacks.

## Scope

This slice includes:

- structured Gemini Live function calls for progressive signals and completion;
- a headless progressive-route projection derived from the curated blueprint;
- automatic voice-to-route handoff;
- one Claude structured-output call for the final initial route;
- strict server-side hydration and validation of Claude's proposal;
- deterministic degradation;
- Railway packaging for FastAPI and Vercel configuration for the frontend.

This slice does not add Claude to lessons or post-assessment adaptation. Those
paths keep their deterministic behavior.

## Architecture decision

Use a hybrid path:

1. Gemini Live owns the realtime conversation and signal extraction.
2. The browser renders a provisional route locally with no network wait.
3. Claude receives the final structured signals and transcript once.
4. Claude selects and orders curated blueprint node IDs.
5. FastAPI hydrates the IDs into the canonical `RouteState` and validates it.
6. Any failure returns the current deterministic profile and route envelope.

This is preferable to calling Claude after every turn because it avoids
repeated cost, latency, race conditions, and incomplete route proposals.
Gemini alone is not used for final planning because Claude needs to provide a
visible, judged contribution to the personalized route.

## Gemini Live tools

The constrained Live setup declares two synchronous function tools.

### `record_learning_signal`

Arguments:

```json
{
  "kind": "goal | weekly_minutes | experience_level | preferred_formats",
  "value": "string"
}
```

Gemini calls this after it has confirmed a new signal with the learner. Calls
are idempotent by `kind`: a later value replaces an earlier value. The browser
validates and normalizes values before rendering them. It immediately sends a
tool response so Gemini 3.1 Flash Live can continue the interview.

### `complete_learning_intake`

Arguments:

```json
{
  "goal": "string",
  "weekly_minutes": 120,
  "experience_level": "beginner | intermediate | advanced",
  "preferred_formats": [
    "video | text | practice | oral_explanation"
  ],
  "exam_date": "optional string"
}
```

Gemini may call this exactly once, after goal, weekly time, experience, and at
least one preferred format are known. The browser validates the complete
payload, sends an immediate acknowledgment, and starts final route generation.
The system instruction tells Gemini to say one short transition sentence after
the acknowledgment and ask no more questions.

Completion is triggered only by this structured call. A spoken phrase such as
"perfecto" is not treated as completion.

## Interview state and automatic handoff

The interview controller adds a `building-route` phase and two callbacks:

- `onSignal(signal)` updates the progressive projection;
- `onComplete(signals)` starts final profile creation once.

An idempotency guard prevents duplicate completion calls, navigation, or Claude
requests. After `complete_learning_intake`:

1. the UI announces that the final route is being built;
2. the tool response lets Gemini deliver its short handoff sentence;
3. microphone capture ends after that model turn;
4. `/api/profile` receives the structured signals plus the transcript;
5. the final profile response replaces the preview;
6. the browser navigates to `/route`.

The existing manual action remains visible whenever the voice session has not
completed automatically. It uses the signals collected so far and the
transcript, then follows the same `/api/profile` path.

## Progressive route projection

The preview is real but explicitly provisional. It is computed locally from
the checked-in Cloud Practitioner blueprint so it cannot invent topics or
block on a provider.

- Goal reveals the certification objective and first route segment.
- Weekly time adjusts visible scope and time labels.
- Experience changes how many foundational nodes are revealed.
- Preferred formats update node format indicators.
- Completion stabilizes the projection while Claude produces the final order.

The preview uses the same canonical node IDs as the final route. Replacing it
therefore produces a controlled re-layout instead of an unrelated graph.

Presentation follows the existing motion brief:

- node discovery: 520 ms;
- relationship drawing: 820 ms;
- reduced motion: opacity-only transition with static edges.

State projection and presentation are separate modules. New headless state and
projection files avoid conflicts with Kimi's visual refinement; only a narrow
integration point is added to the interview screen after the design work is
merged.

## Claude route generation

`POST /api/profile` becomes asynchronous. When Claude is configured and the
session has budget, it calls the current async Anthropic SDK once with
`claude-sonnet-5`, a hard timeout no greater than 16 seconds, and Pydantic
structured output.

Claude returns a compact `ClaudeRoutePlan`:

```text
goal_summary
strengths[]
gaps[]
ordered_node_ids[6..10]
preferred_format_by_node
```

The prompt contains:

- the normalized learner signals;
- the bounded interview transcript;
- the allowed blueprint node IDs and metadata;
- instructions to choose rather than invent content.

Claude does not return the public `RouteState` directly. FastAPI hydrates the
proposal from the local blueprint and enforces:

- six to ten unique known node IDs;
- valid formats for each selected blueprint node;
- coherent prerequisites and an acyclic graph;
- one valid active node;
- contract-valid durations, statuses, mastery, edges, and route version.

Only a fully valid proposal produces `source="claude"` and `degraded=false`.
Partial proposals are never applied.

## Failure behavior

- Invalid partial tool call: send a rejected response and continue voice.
- Gemini finishes speaking without the completion tool: retain manual finish.
- Duplicate completion tool: acknowledge but do not repeat side effects.
- Voice disconnect: preserve transcript and captured signals, then offer text.
- Claude absent, timed out, rate limited, or malformed: deterministic route.
- Unknown, duplicate, or incoherent Claude nodes: deterministic route.
- Route generation exceeds eight seconds: show the existing slow warning while
  waiting until the hard deadline.
- Preview rendering fails: voice, transcript, and manual finish stay usable.

Provider errors never expose raw provider bodies, tokens, prompts, or
transcripts in logs.

## Budget

The happy path spends:

- one Gemini ephemeral voice token;
- one Gemini Live session;
- one Claude Messages request;
- zero Claude requests for progressive preview.

The existing per-session Claude budget remains the hard cap. Only one Claude
call is needed by this slice; unused allowance is not consumed speculatively.

## Deployment

### Frontend

Deploy the Vite build to Vercel and configure:

```text
VITE_API_BASE_URL=https://<api-domain>.up.railway.app
```

### Backend

Railway is the primary backend target because it can run the current FastAPI
repository without moving `product/contracts`.

A root `railway.json` will define:

- build/install command for `product/api`;
- Uvicorn start command with `--app-dir product/api`;
- `$PORT` binding;
- `/api/health` health check;
- restart policy suitable for the demo.

Required Railway variables:

```text
CLOUDPATH_ENVIRONMENT=production
CLOUDPATH_GEMINI_API_KEY=<secret>
CLOUDPATH_ANTHROPIC_API_KEY=<secret>
CLOUDPATH_ALLOWED_ORIGINS=["https://<frontend-domain>.vercel.app"]
```

Secrets are entered only in provider dashboards. They are never committed.

Vercel Python Functions remain the second option, but require contract-data
repackaging and use a Beta Python runtime. Render Free is the emergency option;
its idle spin-down is unacceptable for the primary live demo.

Deployment, paid resource activation, and provider dashboard mutations require
explicit user authorization.

## Verification

Narrow checks:

- signal normalization and idempotent merge;
- progressive node projection for each signal;
- one-shot completion guard;
- valid Claude structured output;
- unknown node, duplicate node, invalid prerequisite, timeout, and no-key
  fallback;
- manual finish with partial signals.

Integrated checks:

- simulated Live tool sequence produces at least two visible map changes;
- four required signals trigger automatic `/api/profile`;
- Gemini handoff closes voice without showing fallback;
- validated Claude plan navigates to `/route`;
- deterministic path still runs twice.

Live receipts:

- one real Gemini Live session emits a signal and completion tool call;
- one real Claude request returns a validated route;
- deployed `/api/health` is reachable;
- the Vercel origin completes the judged route against Railway;
- a local fallback recording remains available before the demo freeze.

## Cut line

If Gemini tool calling cannot be made reliable inside the time box, retain the
same UI and derive progressive signals from confirmed transcript turns, while
the manual finish button triggers Claude. If Claude cannot be validated,
retain automatic completion and serve the deterministic final route.

The primary ship criterion is a reliable automatic handoff with visible route
growth; provider sophistication never blocks the judged path.
