---
name: hackathon-orchestrate
description: Decompose a generated hackathon capability plan into bounded lead, scout, builder, verifier, and review contracts while controlling flat concurrency, file ownership, merge risk, and token cost. Use when the intake selected specialist agents, when splitting vertical slices, using worktrees, or deciding whether parallelism is worthwhile.
---

# Hackathon orchestration

Keep the lead agent responsible for requirements, decisions, integration, and
the final claim.

1. Read `.hackathon/BRIEF.md`, `RUBRIC.md`, and `PLAN.md`.
2. Build a dependency graph. Parallelize only tasks with no unresolved shared
   input or mutable file overlap.
3. Use at most two concurrent subagents by default. Prefer read-only discovery,
   research, test execution, and review.
4. Give every agent:
   - one goal and explicit non-goals;
   - exclusive owned paths or a read-only scope;
   - inputs and dependencies;
   - acceptance criteria and exact verification command;
   - timebox, stop condition, and final report marker.
5. Tell write agents they are not alone in the repository and must preserve
   unrelated changes.
6. Use separate branches or worktrees for parallel write-heavy slices. Do not
   ask two agents to edit shared control, schema, routing, or lock files.
7. Stop parallelism if coordination exceeds ten minutes, conflict resolution
   exceeds five minutes, the first result duplicates lead work, or token use is
   roughly twice a solo approach without a 25% wall-time gain.
8. Keep delegation flat. The main thread is the only orchestrator; specialists
   do not spawn or coordinate other specialists.
9. Have the lead inspect every diff and rerun evidence. Never merge from a
   summary alone.

Return a small task table with dependencies, ownership, timeboxes, verification
commands, and merge order under `ORCHESTRATION_PLAN`.
