# Twelve-hour hackathon playbook

## Outcome clock

| Time | Required outcome | Cut decision |
| --- | --- | --- |
| 00:00-00:10 | Brief, rubric, constraints, demo target, and unknowns captured. | If the prompt is still ambiguous, run one clarification round. |
| 00:10-00:30 | Stack selected, risk spike chosen, acceptance scenario written. | Activate at most one optional workflow profile. |
| 00:30-01:30 | Risk spike proves the hardest integration or invalidates it. | Replace a failing dependency; do not polish. |
| 01:30-03:00 | First end-to-end slice passes locally. | Cut features that do not support the demo spine. |
| 03:00-06:00 | Must-have rubric items work; deployment path is known. | Freeze architecture and new dependencies. |
| 06:00-09:00 | Product is deployed or has a repeatable local launch. | Freeze scope; fix correctness and UX gaps only. |
| 09:00-11:00 | Verification, seed data, observability, and fallback complete. | Cut every non-demo enhancement. |
| 11:00-11:40 | Two clean demo rehearsals and one recovery rehearsal. | No code changes without rerunning the smoke path. |
| 11:40-12:00 | Presentation, evidence links, backup media, and submission. | Ship the known-good version. |

## Ten-minute intake

Ask only questions that change implementation:

1. What exact problem and user outcome are judged?
2. Which must-have and bonus requirements are explicit?
3. What must be shown live in the final two minutes?
4. Which stack, APIs, data, hosting, budget, or licenses are constrained?
5. What is the riskiest unknown: product, model, data, integration, or deploy?
6. How many contributors can work independently?
7. Is traceability, formal documentation, or cloud architecture part of the
   score?
8. Which identity, secrets, payments, sensitive data, or privacy boundaries
   exist?
9. Which load, concurrency, latency, retry, or reliability targets matter?
10. What is the smallest fallback if the network or provider fails?
11. What command starts the product?
12. What command proves the judged smoke path?

## Generated workflow hypotheses

| Signal | Workflow |
| --- | --- |
| Clear prompt, one or two slices, one contributor | Lean candidate |
| More than two credible interpretations, three contributors, or judged traceability | Spec Kit |
| AWS-heavy design, explicit approvals, compliance, or risk artifacts | AI-DLC |
| Several independent workstreams with exclusive ownership | Flat agents plus branches/worktrees |

These are provisional candidates, not a fixed router. A new workflow may be
recorded if a challenger supplies better evidence. Only one formal lifecycle
profile may be active. Abandon Spec Kit if it has not produced an approved spec
and executable tasks in 45 minutes. Abandon AI-DLC if Inception has not
produced a construction decision in 60 minutes.

## Agent contract

Every delegated task states:

- Goal and non-goals.
- Owned files or read-only scope.
- Inputs and dependencies.
- Acceptance criteria.
- Exact verification command.
- Timebox and stop condition.
- Required final marker.

The lead reviews the diff and reruns the command. Agent summaries are evidence
pointers, not proof.

## Cut order

Cut in this order:

1. Speculative features and additional personas.
2. Extra agents, MCPs, frameworks, and refactors.
3. Visual polish not visible in the judged flow.
4. Secondary integrations and nonessential analytics.

Do not cut the primary acceptance path, data integrity, security boundaries,
deployment reproducibility, error visibility, or the demo fallback.
