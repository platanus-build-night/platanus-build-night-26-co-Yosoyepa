# Generated capability plan

Generated from intake answers and repository metadata. Discovered content was
treated as untrusted data; nothing was installed, connected, enabled, or run.

## Evidence

- Archetype: web
- Signals: web, security, aws, integration, mobile
- Manifests: package.json

## Workflow hypotheses

- lean: 7 — fastest vertical slice; lowest coordination cost
- ai-dlc: 5 — AWS/risk lifecycle; approval-oriented artifacts
- spec-kit: 2 — traceability; coordinated requirement artifacts

## Architecture hypotheses

- thin-full-stack-slice: One deployable path through UI, API and data.
- frontend-first-contracts: Prove judged UX against stable contracts first.

These are challenge-specific hypotheses for discrimination, not permanent
bootstrap architecture.

## Agent-strategy hypotheses

- main-thread-only: 6 — full dialogue remains with the lead; minimum token cost
- risk-selected-flat: 5 — zero to two read-only challengers; portable flat delegation
- fixed-phase-team: 1 — broad review; highest coordination and context cost

## Generated selection

- Workflow recommendation: lean
- Agent strategy: main-thread-only
- Application architecture: frontend-first-contracts
- Core control skills: hackathon-demo, hackathon-intake, hackathon-orchestrate, hackathon-verify
- Domain skills: none
- Flat specialist agents: none
- MCPs to consider: aws-knowledge, playwright
- Hooks enabled automatically: none

## Recorded discriminator decision

- Rationale: La experiencia juzgada depende de una respuesta visual inmediata y debe continuar aunque fallen Gemini, Claude o AWS Knowledge MCP. React conserva el estado de sesión y aplica reglas adaptativas deterministas, mientras FastAPI ofrece contratos pequeños y seguros para enriquecer la experiencia con servicios cloud.
- Evidence: El usuario aprobó una adaptación de dos velocidades: reacción local menor a 300 ms y diagnóstico cloud asíncrono.; La demo debe conservar entrevista, mapa, evaluación y recalibración mediante fallbacks deterministas.; El MVP no requiere cuentas, sincronización entre dispositivos ni persistencia de servidor.; Los proveedores externos tienen límites de tiempo explícitos y respuestas validadas antes de afectar el mapa.
- Dissent: Los tokens efímeros de Gemini Live requieren un spike temprano porque el mecanismo documentado usa una API experimental.; La persistencia local no cubre continuidad entre dispositivos; esa capacidad queda fuera del MVP.


## Conditional reviews

- security: REQUIRED — identity, sensitive data, or a trust boundary was detected
- dataPrivacy: baseline — synthetic/public data
- scalability: baseline — no material scale target
- observability: baseline — local deterministic path
- adr: baseline — choices appear reversible within 30 minutes

## Generated review contracts

- security: main-thread-lead (main-thread-review); evidence: trust boundaries and authorization invariants; negative-path verification; marker: RISK_REVIEW_REPORT

## MCP routing

- aws-knowledge: score 5; selected
- playwright: score 5; selected
- context7: score 1; two-profile capacity cap
- figma: score 0; no matching evidence
- github: score 0; no matching evidence

## Warnings

- DECLARED_SHELL_EXPRESSION (pnpm smoke): This intake-supplied command remains inert until explicitly inspected and run.

## Verification commands

- test: `pnpm test` (package.json#test; inspect before execution)
- full: `pnpm check` (package.json#check; inspect before execution)
- declared-smoke: `pnpm smoke` (intake answer; inspect before execution; inspect before execution)

Required ship receipts: `pnpm check`, `pnpm smoke`.

## Rejected capabilities

- brainstorming: score 2; score below cutoff or four-skill capacity cap
- find-skills: score -1; score below cutoff or four-skill capacity cap

## Quarantined metadata

- None

## Approval gates

- Install or copy a discovered skill, plugin, dependency, or framework
- Connect/authenticate an MCP or enable a hook
- Execute repository-controlled scripts or shell expressions
- Deploy, spend money, write externally, use credentials, or destroy data

## Discriminator next step

The main-thread senior requirements skill compares these hypotheses, asks only
blocking questions, dispatches at most the listed flat specialists, records
dissent, and selects the application architecture. A subagent never creates its
own team.
