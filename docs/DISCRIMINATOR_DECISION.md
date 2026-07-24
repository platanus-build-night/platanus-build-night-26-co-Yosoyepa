# Discriminator-panel decision

Four independent expert lenses were used: lifecycle/orchestration,
framework/ecosystem, platform/portability, and adversarial cost/verification.
The lead then cross-examined the proposals on setup time, tokens, Windows
friction, trust, merge ownership, and measurable contribution to a demo.

## Candidate scorecard

Scores are relative estimates for an unknown 12-hour challenge: 5 is best.

| Candidate | First-code speed | Token efficiency | Portability | Traceability | Bootstrap treatment |
| --- | ---: | ---: | ---: | ---: | --- |
| Lean intake + conditional ADR + vertical slices | 5 | 5 | 5 | 3 | Highest-speed hypothesis |
| GitHub Spec Kit core | 3 | 3 | 5 | 5 | Conditional hypothesis |
| AWS AI-DLC | 2 | 2 | 3 | 5 | AWS/risk hypothesis |
| Role-heavy frameworks | 1 | 1 | 3 | 4 | Reject unless new evidence |
| Zero-to-two flat specialists | 4 | 3 | 4 | 3 | Risk-selected hypothesis |
| Large swarm | 1 | 1 | 2 | 2 | Reject unless new evidence |

No row is tomorrow's application architecture. The intake scores candidates
from the challenge and repository, and the judge may add a better
evidence-backed candidate. The hypothesis set is open.

## Cross-examination verdicts

### Why Spec Kit is not the default

Spec Kit supports Codex and Claude and its documented core is
`specify -> plan -> tasks -> implement`. Its full ecosystem is extensible, but
selecting presets, extensions, and artifact policies is itself setup work. Use
it only when ambiguity, coordination, or judged traceability will repay that
cost.

Kill it if approved requirements and executable tasks do not exist within 45
minutes.

### Why Context7 remains available

Version-sensitive library and API questions are common during a hackathon, and
Context7 exposes a small documentation-focused surface. It is configured but
not required. Local types and lockfiles win; Context7 is called only for current
external semantics and is abandoned after two failed calls or 60 seconds.

### Why hooks are opt-in

Codex requires project hook trust and Claude includes hooks in the workspace
trust boundary. A hook also adds recurring latency. The default uses explicit
commands. The optional stop hook is enabled locally only when its deterministic
completion gate is worth that friction.

### Why the swarm is capped

Subagents consume extra tokens and parallel writes create merge overhead.
Default concurrency is two specialists, mainly for read-heavy work. Stop when
speedup is below 25%, coordination exceeds ten minutes, conflict resolution
exceeds five minutes, or tokens exceed roughly twice a solo run.

### Why the senior analyst stays in the main thread

Requirements and approvals depend on the full human dialogue. A nested
"manager agent" would lose that authority, duplicate context, and is not
portable: Claude Code documents that subagents cannot spawn other subagents.
The `hackathon-intake` skill therefore owns senior analysis in the main thread,
while risk-selected challengers remain flat and read-only.

### What the second adversarial audit changed

The final audit tried to refute the bootstrap rather than confirm it. Four
objections were accepted and fixed:

1. Generated architecture options were a closed catalog. The decision command
   now accepts a novel challenger hypothesis only with a valid claim and
   evidence.
2. Security, scale, runtime, and fallback answers were used for scoring but
   lost from the rendered brief. They are now preserved literally.
3. Package verification assumed root pnpm semantics. Commands are now rendered
   for npm, pnpm, and yarn, including nested packages.
4. Skill portability had a constant score. Discovery now inventories the
   actual Codex and Claude hosts and rewards a genuine two-host skill.

The same audit exposed permissive completion gates. Scope now requires a
recorded decision when discrimination is required, and ship/Stop require fresh
receipts for every required command from the current capability-plan
generation. Rediscovery invalidates earlier receipts.

## Acceptance thresholds for extra layers

| Layer | Promote when | Remove when |
| --- | --- | --- |
| Harness | Detects all injected failures and prevents a manual omission. | Misses a failure or disagrees with the underlying command. |
| Context7 | Prevents a version/API error without blocking startup. | Auth/network becomes a blocker or it is unused. |
| Agents | Saves at least 25% wall time on independent work. | Ownership overlaps or coordination dominates. |
| Hooks | Blocks every tested invalid stop with no clean false positive. | Adds repeated friction or duplicates `verify`. |

## Primary references

- [Codex customization manual](https://developers.openai.com/codex/codex-manual.md)
- [Claude Code extension overview](https://code.claude.com/docs/en/features-overview)
- [GitHub Spec Kit](https://github.github.com/spec-kit/)
- [AWS AI-DLC workflows](https://github.com/awslabs/aidlc-workflows)
- [MCP security guidance](https://modelcontextprotocol.io/docs/tutorials/security/security_best_practices)
- [Context7](https://github.com/upstash/context7)
