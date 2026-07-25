# CloudPath contracts

This directory is the integration boundary between the two CloudPath
repositories. The FastAPI service in `product/api` and the separate frontend
repository (Vite + React, deployed to Vercel) both read from here, so a change
in this directory is a change to the wire format.

It holds two kinds of files:

- **Generated** — `schemas/`, exported from the pydantic models.
- **Curated** — the blueprint, the adaptation matrix, the offline AWS source
  catalog, and the demo fixtures. These are checked-in product data, not
  generated content, and they are why the judged path runs with no external
  provider.

`product/api/cloudpath_api/store.py` is the only reader on the backend side and
validates every curated file against the contract models at startup, so a
malformed fixture fails loudly instead of mid-demo.

## Files

| Path | Purpose |
| --- | --- |
| `schemas/` | JSON Schema for every contract model. Generated — never hand-edit. |
| `blueprint.json` | The curated CLF-C02 study graph: 25 candidate nodes across the four exam domains, with the alternative `formats` a `replace_format` operation may pick, durations, prerequisites, and a priority that defines the default learning order. Route generation draws from this file. |
| `adaptation-matrix.json` | The deterministic two-speed matrix: the four `(correct, confidence)` cells with their mastery delta and intervention slug. This is what runs locally in under 300 ms before any cloud diagnosis. |
| `catalog/aws-sources.json` | Official AWS references keyed by blueprint node id. The offline fallback when the AWS Knowledge MCP is slow or unavailable. Every URL is official AWS documentation (`docs.aws.amazon.com` or `aws.amazon.com`); nothing here is invented, and `cached` is `true` because these are curated rather than live lookups. |
| `fixtures/demo-profile.json` | The rehearsed demo learner: beginner, 150 minutes a week, prefers video and practice, strong in cloud concepts, gap in security and compliance. |
| `fixtures/demo-transcript.json` | The Spanish voice-interview transcript (six mentor questions) that produces `demo-profile.json`. Exactly one key, `transcript`. |
| `fixtures/demo-route.json` | The starting `RouteState`: 8 nodes and their edges, `routeVersion` 1, active node `security-iam-fundamentals`. It deliberately does **not** contain `security-iam-vs-kms`. |
| `fixtures/high-confidence-wrong-attempt.json` | The `Attempt` that drives the demo: wrong answer, `confidence: high`, conflating an IAM policy with encryption. |
| `fixtures/iam-vs-kms-intervention.json` | The `LearningNode` the adaptation inserts after that attempt, with low mastery and its AWS sources. |
| `fixtures/iam-vs-kms-lesson.json` | The demonstrable micro-lesson: Spanish content contrasting access control with encryption, an activity, the assessment question a learner plausibly fails with high confidence, and its official `SourceRef[]`. |

## Schemas are generated

`product/api/cloudpath_api/models.py` is the single source of truth. Regenerate
after any model change:

```bash
cd product/api
uv run cloudpath-contracts --write   # regenerate schemas/
uv run cloudpath-contracts --check   # fail if they drifted
```

Never hand-edit anything under `schemas/`. `product/api/tests/test_contracts.py`
fails when the checked-in schemas differ from the models, so hand edits are
reverted by the next generation and caught by the test.

Field names are snake_case in Python and **camelCase on the wire**. Every model
sets `extra="forbid"`, so an unexpected key is a hard validation failure on both
sides of the boundary. Enum values are the lowercase snake_case strings defined
in `models.py`.

## The fixtures back deterministic demo mode

With `CLOUDPATH_DEMO_MODE=true` the API contacts no provider — not Gemini Live,
not Claude, not the AWS Knowledge MCP — and serves the fixtures above. That path
is the two-minute demo and the fallback if any provider degrades on stage:

1. `demo-transcript.json` stands in for the voice interview.
2. `demo-profile.json` is the inferred profile.
3. `demo-route.json` is the generated map, 6–10 nodes as the success criteria
   require.
4. `iam-vs-kms-lesson.json` is the micro-lesson, with at least one official AWS
   reference visible in the UI.
5. `high-confidence-wrong-attempt.json` is the failed answer with declared high
   confidence.
6. `adaptation-matrix.json` applies `-15` locally, and
   `iam-vs-kms-intervention.json` is inserted before the retry, bumping
   `routeVersion` to 2.

Because the intervention node is absent from `demo-route.json`, the recalibration
is visible rather than staged: the map genuinely gains a node it did not have.

## Changing curated data

- Blueprint node ids are kebab-case and must be unique; every `prerequisites`
  entry must exist in the same file.
- Every key in `catalog/aws-sources.json` must be a blueprint node id.
- Keep `security-iam-vs-kms` out of `demo-route.json`.
- User-facing copy (titles, transcript, lesson content, question) is Spanish.
  JSON keys and enum values stay as defined by the models.
- Run `uv run pytest tests/test_contracts.py` from `product/api` after editing.
