# MiniMax profile fallback design

**Status:** Approved

**Outcome:** CloudPath generates the initial route with Claude first, MiniMax
second on any Claude failure, and the deterministic builder last.

## Configuration

- `CLAUDE_API_KEY` is accepted as an alias for the existing Anthropic key.
- `MINI_MAX_API_KEY` configures MiniMax.
- The existing `CLOUDPATH_ANTHROPIC_API_KEY` remains supported.
- MiniMax defaults to `MiniMax-M3`.
- MiniMax uses `https://api.minimax.io/anthropic`, the official
  Anthropic-compatible endpoint.
- Secrets remain backend-only and are never logged or returned.

## Provider chain

`POST /api/profile` reserves at most one Claude attempt and one MiniMax attempt
for the anonymous session. It executes:

1. Claude structured output.
2. If Claude is missing, unavailable, rate limited, timed out, malformed, or
   produces an invalid route, one MiniMax request.
3. If MiniMax also fails validation, the deterministic profile and route.

Claude success never calls MiniMax. Neither provider retries automatically.
Both share the existing hard deadline ceiling of 16 seconds per call.

## MiniMax contract

MiniMax uses the installed Anthropic SDK with its official compatible base URL.
It receives the same bounded intake and blueprint prompt as Claude. A forced
`submit_route_plan` tool carries the JSON Schema of `ClaudeRoutePlan`; the tool
input is validated by Pydantic before hydration.

MiniMax never returns a public `RouteState`. The existing local hydrator still
enforces known unique IDs, supported formats, prerequisite closure, DAG order,
canonical sources, statuses, and active node.

## Response and budgets

`ProfileResponse.source` becomes:

```text
claude | minimax | deterministic
```

MiniMax receives one per-session attempt and a process-wide cap independent of
Claude. Exhausted budgets degrade with HTTP 200 and do not call a provider.
Provider dashboard spending caps remain the durable USD 18 protection.

## Verification

- configuration aliases load without reading or exposing `.env`;
- Claude success does not call MiniMax;
- every Claude failure category permits one MiniMax attempt;
- valid MiniMax tool input returns `source="minimax"`;
- missing tool use, invalid input, timeout, SDK error, exhausted budget, or
  invalid hydrated route returns deterministic output;
- generated contracts, API tests, frontend tests, build, and smoke pass.

No real provider call is made until fake-transport tests pass. A single bounded
real smoke for each provider may then be run using the configured keys.
