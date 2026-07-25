# MiniMax Profile Fallback Implementation Plan

> **For Codex:** Execute this plan with flat parallel ownership. Inspect every
> result and rerun fresh verification before claiming completion.

**Goal:** Make `/api/profile` use Claude first, MiniMax M3 after any unusable
Claude result, and the existing deterministic planner only when neither AI
provider returns a valid route.

**Architecture:** Both providers produce the existing `ClaudeRoutePlan`
contract. Claude keeps structured parsing; MiniMax uses its
Anthropic-compatible endpoint with a forced `submit_route_plan` tool. A shared
local hydrator remains the only code allowed to turn either provider plan into
the public learning-route response.

**Tech Stack:** FastAPI, Pydantic Settings, Anthropic Python SDK, pytest,
React/TypeScript generated contracts.

---

## Task 1: Provider contract and configuration

**Files:**

- Create: `product/api/cloudpath_api/providers/minimax.py`
- Create: `product/api/tests/test_minimax_route.py`
- Modify: `product/api/cloudpath_api/config.py`
- Modify: `.env.example`
- Test: `product/api/tests/test_foundation.py`

**Acceptance:**

- `CLAUDE_API_KEY` configures the existing Claude client without removing
  support for `CLOUDPATH_ANTHROPIC_API_KEY`.
- `MINI_MAX_API_KEY` configures MiniMax, with model `MiniMax-M3` and base URL
  `https://api.minimax.io/anthropic`.
- MiniMax makes one bounded, non-retried Anthropic-compatible request.
- The request forces a `submit_route_plan` tool whose schema is
  `ClaudeRoutePlan.model_json_schema()`.
- Missing, duplicate, or invalid tool input returns a no-value provider outcome
  and never escapes as an unhandled exception.

**Verification:**

```bash
pnpm verify -- uv run --directory product/api pytest tests/test_minimax_route.py tests/test_foundation.py -q
```

## Task 2: Public contracts, health, and budgets

**Files:**

- Modify: `product/api/cloudpath_api/models.py`
- Modify: `product/api/cloudpath_api/session.py`
- Modify: `product/api/cloudpath_api/deps.py`
- Modify: `product/api/cloudpath_api/routes/health.py`
- Modify: `product/api/cloudpath_api/main.py`
- Modify: `product/web/src/state/sessionTypes.ts`
- Regenerate: `product/web/src/generated/api.ts`
- Regenerate: `product/web/src/generated/api-schema.json`
- Test: relevant API contract, health, and budget tests

**Acceptance:**

- `ProfileResponse.source` accepts `claude`, `minimax`, and `deterministic`.
- Health reports only configured state, never keys.
- MiniMax receives separate per-session and global profile-call caps.
- Generated frontend contracts match the API schema.

**Verification:**

```bash
pnpm verify -- pnpm contracts:check
```

## Task 3: Profile orchestration

**Files:**

- Modify: `product/api/cloudpath_api/services/profile.py`
- Modify: `product/api/cloudpath_api/routes/profile.py`
- Modify: `product/api/tests/test_profile.py`

**Acceptance:**

- A usable Claude plan returns immediately and MiniMax is not invoked.
- Claude timeout, quota failure, unavailable state, malformed response, or
  hydration failure advances to MiniMax.
- A usable MiniMax plan is hydrated locally and returned with
  `source="minimax"`.
- If neither provider produces a valid plan, the existing deterministic route
  is returned.
- No automatic provider retry is introduced.

**Verification:**

```bash
pnpm verify -- uv run --directory product/api pytest tests/test_profile.py -q
```

## Task 4: Integration and demo evidence

**Files:**

- Modify only if necessary: smoke scripts or demo evidence files already
  selected by the capability plan.

**Steps:**

1. Run narrow provider and profile tests.
2. Run the full API suite.
3. Synchronize/check contracts and run the web test/build.
4. Run the user-visible smoke path twice.
5. With fake tests green, make at most one bounded real request to Claude and
   one to MiniMax. Print only provider, success/state, attempt count, and route
   node count.
6. Inspect the final diff and ensure `.env`, tokens, unrelated skills, and
   `Web-Prototype/` are not staged.

**Verification:**

```bash
pnpm verify -- uv run --directory product/api pytest -q
pnpm verify -- pnpm --dir product/web test -- --run
pnpm verify -- pnpm --dir product/web build
pnpm verify -- pnpm smoke
pnpm status
```
