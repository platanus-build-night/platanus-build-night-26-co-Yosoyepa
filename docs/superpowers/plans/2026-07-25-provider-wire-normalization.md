# Provider Wire Normalization Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Recover safe Claude and MiniMax tool responses despite aliases, extra fields, partial invalid operations, or an invalid optional question, while preserving CloudPath's strict canonical and public contracts.

**Architecture:** Each provider adapter keeps presenting the existing strict tool schema, but parses returned payloads through a private tolerant Pydantic wire model. Wire payloads are normalized into the existing strict drafts; route hydration and public response validation remain unchanged.

**Tech Stack:** Python 3.12, Pydantic 2, Anthropic-compatible tool use, FastAPI, pytest.

## Global Constraints

- Accept recoverable `snake_case` and `camelCase` provider fields.
- Ignore provider-only extra fields.
- Never allow wire models to modify a route directly.
- Keep canonical ID, source, URL, format, prerequisite, and public-contract validation strict.
- Never log provider payloads, prompts, learner text, validation details, or credentials.
- Do not change provider budgets, timeouts, rate limits, or the 15 public JSON schemas.

---

### Task 1: Tolerant adaptation wire model

**Files:**
- Modify: `product/api/cloudpath_api/providers/claude_adapt.py`
- Test: `product/api/tests/test_adapt_provider.py`

**Interfaces:**
- Consumes: Anthropic-compatible responses whose `content` contains zero or more blocks.
- Produces: `_extract(response: Any) -> AdaptationDraft`.
- Preserves: `AdaptationDraft`, `ReinforceNodeDraft`, and `InsertNodeDraft` imports used by the service and tests.

- [ ] **Step 1: Write failing tests for aliases and extra fields**

Add a response fixture containing one `submit_adaptation_draft` tool block with
`nodeId`, `masteryDelta`, `afterNodeId`, `preferredFormat`, and irrelevant extra
fields. Assert `_extract` returns canonical `snake_case` draft models and ignores
the extra fields.

```python
def test_extract_normalizes_adaptation_aliases_and_extra_fields() -> None:
    response = SimpleNamespace(
        content=[
            SimpleNamespace(
                type="tool_use",
                name=SUBMIT_ADAPTATION_TOOL,
                input={
                    "diagnosis": "Confusión entre acceso y cifrado.",
                    "rationale": "Conviene reforzar el concepto.",
                    "ignored": "provider-only",
                    "operations": [
                        {
                            "type": "reinforceNode",
                            "nodeId": "security-iam-fundamentals",
                            "masteryDelta": -10,
                            "ignored": True,
                        }
                    ],
                },
            )
        ]
    )

    draft = _extract(response)

    assert draft.operations[0].type == "reinforce_node"
    assert draft.operations[0].node_id == "security-iam-fundamentals"
```

- [ ] **Step 2: Write failing tests for partial recovery and block selection**

Provide multiple content blocks: text, an invalid expected tool call, an unknown
tool, and a valid expected tool call. Assert the extractor selects the first
recoverable expected tool payload and retains only valid operations.

```python
def test_extract_uses_first_recoverable_expected_tool() -> None:
    response = SimpleNamespace(
        content=[
            SimpleNamespace(type="text", text="Explicación adicional"),
            SimpleNamespace(
                type="tool_use",
                name=SUBMIT_ADAPTATION_TOOL,
                input={"operations": [{"type": "unknown"}]},
            ),
            SimpleNamespace(
                type="tool_use",
                name=SUBMIT_ADAPTATION_TOOL,
                input={
                    "operations": [
                        {"type": "unknown"},
                        {
                            "type": "reinforce_node",
                            "node_id": "cloud-value-proposition",
                            "mastery_delta": -15,
                        },
                    ]
                },
            ),
        ]
    )

    draft = _extract(response)

    assert [operation.type for operation in draft.operations] == [
        "reinforce_node"
    ]
```

- [ ] **Step 3: Run adaptation provider tests and confirm failure**

Run:

```bash
uv run --directory product/api pytest tests/test_adapt_provider.py -q
```

Expected: the new tests fail because the current discriminated union rejects
aliases and `_extract` requires exactly one tool call.

- [ ] **Step 4: Implement private adaptation wire models**

Add private models with `extra="ignore"` and aliases:

```python
class _AdaptationWireOperation(BaseModel):
    model_config = ConfigDict(extra="ignore")

    type: str = ""
    node_id: str | None = Field(
        default=None,
        validation_alias=AliasChoices("node_id", "nodeId"),
    )
    after_node_id: str | None = Field(
        default=None,
        validation_alias=AliasChoices("after_node_id", "afterNodeId"),
    )
    mastery_delta: int | None = Field(
        default=None,
        validation_alias=AliasChoices("mastery_delta", "masteryDelta"),
    )
    preferred_format: str | None = Field(
        default=None,
        validation_alias=AliasChoices(
            "preferred_format",
            "preferredFormat",
        ),
    )


class _AdaptationWireDraft(BaseModel):
    model_config = ConfigDict(extra="ignore")

    diagnosis: str | None = None
    rationale: str | None = None
    operations: list[Any] = Field(default_factory=list)
```

Normalize operation type spellings through an explicit allowlist. Validate each
operation independently into `ReinforceNodeDraft` or `InsertNodeDraft`; discard
unrecoverable operations. Generate bounded generic diagnosis/rationale when
missing or unsafe. Iterate matching tool blocks and return the first payload
that becomes an `AdaptationDraft`; if none succeeds, raise
`ProviderResponseRejected()`.

- [ ] **Step 5: Verify adaptation behavior**

Run:

```bash
uv run --directory product/api pytest tests/test_adapt_provider.py tests/test_adapt_route.py -q
```

Expected: all tests pass, including aliases, partial recovery, canonical
hydration, URL rejection, and safe logs.

- [ ] **Step 6: Commit adaptation normalization**

```bash
git add product/api/cloudpath_api/providers/claude_adapt.py product/api/tests/test_adapt_provider.py
git commit -m "fix: normalize provider adaptation payloads"
```

---

### Task 2: Tolerant lesson wire model

**Files:**
- Modify: `product/api/cloudpath_api/providers/claude_lesson.py`
- Test: `product/api/tests/test_lesson_provider.py`

**Interfaces:**
- Consumes: Anthropic-compatible tool payloads for `submit_lesson`.
- Produces: `_extract(response: Any) -> LessonDraft`.
- Preserves: the strict `LessonDraft` returned to lesson services.

- [ ] **Step 1: Write failing tests for lesson aliases**

Add a tool payload using `lesson` instead of `content`, `exercise` instead of
`activity`, and camelCase question fields. Assert it becomes a canonical
`LessonDraft`.

```python
def test_extract_normalizes_lesson_aliases() -> None:
    response = SimpleNamespace(
        content=[
            SimpleNamespace(
                type="tool_use",
                name=SUBMIT_LESSON_TOOL,
                input={
                    "lesson": "IAM controla acceso; KMS administra claves.",
                    "exercise": "Explica la diferencia con un ejemplo.",
                    "question": {
                        "prompt": "¿Qué servicio administra claves?",
                        "options": ["IAM", "KMS"],
                        "correctOptionIndex": 1,
                        "explanation": "KMS administra claves.",
                    },
                    "extra": "ignored",
                },
            )
        ]
    )

    draft = _extract(response)

    assert draft.content.startswith("IAM")
    assert draft.question is not None
    assert draft.question.correct_option_index == 1
```

- [ ] **Step 2: Write a failing test for optional-question recovery**

Supply valid content and activity with an invalid question index. Assert the
lesson remains usable and `question is None`. Also test missing activity uses
the bounded server default.

- [ ] **Step 3: Run lesson provider tests and confirm failure**

Run:

```bash
uv run --directory product/api pytest tests/test_lesson_provider.py -q
```

Expected: new alias and question-recovery tests fail against the strict direct
validation.

- [ ] **Step 4: Implement private lesson wire models**

Create `_LessonWireDraft` and `_QuestionWireDraft` with `extra="ignore"` and
`AliasChoices`. Require recoverable bounded content, use a fixed server activity
when absent, and validate the optional question separately:

```python
DEFAULT_ACTIVITY = (
    "Explica el concepto con tus propias palabras y contrástalo con una "
    "alternativa."
)
```

Discard a malformed or unsafe optional question without discarding valid lesson
content. Reject payloads with no recoverable content or with a URL in required
content. Iterate matching tool blocks and return the first recoverable draft.

- [ ] **Step 5: Verify lesson behavior**

Run:

```bash
uv run --directory product/api pytest tests/test_lesson_provider.py tests/test_lesson.py -q
```

Expected: all tests pass; lesson content remains canonical and server-owned
source references are unchanged.

- [ ] **Step 6: Commit lesson normalization**

```bash
git add product/api/cloudpath_api/providers/claude_lesson.py product/api/tests/test_lesson_provider.py
git commit -m "fix: normalize provider lesson payloads"
```

---

### Task 3: Provider-boundary regression verification

**Files:**
- Modify only if a regression test exposes a defect:
  `product/api/cloudpath_api/providers/base.py`
- Test: `product/api/tests/test_provider_base.py`
- Test: `product/api/tests/test_adapt_provider.py`
- Test: `product/api/tests/test_lesson_provider.py`

**Interfaces:**
- Consumes: `ProviderResponseRejected` from normalization.
- Produces: at most one retry for rejected format responses.
- Preserves: no retry for raw SDK `ValueError`, authentication, rate limit,
  network, deadline, timeout, or `ProviderUnsafeToRetry`.

- [ ] **Step 1: Add regression tests for retry boundaries**

Make a fake client raise a raw `ValueError` before any provider response exists.
Assert the adapter records one attempt, proving only
`ProviderResponseRejected` is allowlisted. Preserve the existing two-attempt
test for a malformed tool payload.

- [ ] **Step 2: Run boundary tests**

Run:

```bash
uv run --directory product/api pytest tests/test_provider_base.py tests/test_adapt_provider.py tests/test_lesson_provider.py -q
```

Expected: all retry-boundary and safe-log tests pass.

- [ ] **Step 3: Commit regression coverage**

```bash
git add product/api/tests/test_provider_base.py product/api/tests/test_adapt_provider.py product/api/tests/test_lesson_provider.py
git commit -m "test: lock provider normalization boundaries"
```

---

### Task 4: Full verification and production smoke

**Files:**
- Verify: `product/contracts/schemas/*.json`
- Verify: `product/api/tests/`
- Verify: `product/web/tests/e2e/smoke.spec.ts`

**Interfaces:**
- Consumes: normalized canonical drafts.
- Produces: unchanged public contracts and a production route recalibration
  with `degraded: false`.

- [ ] **Step 1: Run full backend tests**

```bash
pnpm verify -- pnpm api:test
```

Expected: all backend tests pass.

- [ ] **Step 2: Verify public contracts are unchanged**

```bash
pnpm verify -- pnpm contracts:check
```

Expected: `Contracts: PASS (15 schemas)`.

- [ ] **Step 3: Run repository and browser checks**

```bash
pnpm verify -- pnpm check
pnpm verify -- pnpm smoke
```

Expected: harness checks and both Playwright smoke tests pass.

- [ ] **Step 4: Push and wait for Railway success**

```bash
git push origin main
```

Confirm the deployment commit matches local `HEAD`, status is `SUCCESS`, and
`GET /api/health` reports Claude and MiniMax ready.

- [ ] **Step 5: Exercise the production judged path**

POST a synthetic interview to `/api/profile`, retain its profile and route, and
then POST one incorrect high-confidence attempt to `/api/adapt`. Assert:

```text
profile HTTP 200
adapt HTTP 200
adapt.degraded == false
adapt.source in {"claude", "minimax"}
adapt.decision.operations is not empty
```

Inspect Railway logs for safe categories and verify that no local deterministic
fallback was used.
