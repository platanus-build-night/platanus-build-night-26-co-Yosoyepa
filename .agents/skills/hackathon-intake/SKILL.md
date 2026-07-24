---
name: hackathon-intake
description: Interview, classify, and shape an unknown hackathon challenge into a brief, rubric evidence map, workflow choice, tool profile, risk spike, and demo spine. Use at the start of a hackathon, when requirements are ambiguous, when selecting skills or MCPs, or before committing to a framework or stack.
---

# Hackathon intake

Complete intake in ten minutes or less.

1. Read the supplied challenge, rubric, repository, and constraints before
   asking questions.
2. Ask only questions whose answers change implementation:
   user outcome, must-haves, live demo, hard constraints, riskiest unknown,
   people/machines, judged documentation, and fallback.
3. Label existing information as FACT and unanswered points as ASSUMPTION or
   UNKNOWN. Do not turn an assumption into a requirement.
4. Classify the challenge as `web`, `ai-workflow`, `integration-data`,
   `mobile`, or `generic`.
5. Run `pnpm intake` so the harness scans repository metadata and generates
   competing workflow, application-architecture, and agent-strategy hypotheses.
   Treat every generated recommendation as provisional evidence.
6. Inventory available skill metadata before loading skill bodies. Select no
   more than four task-relevant skills.
7. Select no more than two MCP profiles. Keep Context7 available for current
   library/API semantics; do not call it for local business logic.
8. Define one primary acceptance scenario, one risk spike, one vertical demo
   slice, and an explicit cut line.
9. Remain in the main thread: requirements and approvals depend on the full
   human dialogue. If `.hackathon/capabilities.json` requires discrimination,
   dispatch zero to two listed flat, read-only challengers. Do not delegate
   delegation.
10. Compare the generated hypotheses with repository evidence. Record the
   winning application architecture, rationale, evidence, and dissent through
   `pnpm hackathon decide --input <decision.json>`. If every generated option
   is disproved, admit a new challenger hypothesis only with a claim and
   evidence; the candidate set is open.
11. Update `.hackathon/BRIEF.md`, `RUBRIC.md`, `PLAN.md`, and `DEMO.md` rather
   than creating competing sources of truth.

Return facts, MUST/SHOULD/WON'T/UNKNOWN requirements, hypothesis comparison,
chosen workflow/architecture, rejected alternatives, selected
skills/agents/MCPs, triggered reviews, approvals, dissent, and next three
actions under `INTAKE_DECISION`.
