# Generated capability plan

Generated from intake answers and repository metadata. Discovered content was
treated as untrusted data; nothing was installed, connected, enabled, or run.

## Evidence

- Archetype: web
- Signals: web, security, aws, integration, mobile
- Manifests: package.json, product/api/pyproject.toml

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
- Domain skills: webapp-testing [claude+codex], hyperframes-animation [claude+codex], media-use [claude+codex], frontend-design [claude+codex]
- Flat specialist agents: none
- MCPs to consider: aws-knowledge, playwright
- Hooks enabled automatically: none

## Manual project override — approved 2026-07-24

The generated ranking is retained as evidence, but it overweights HyperFrames
media capabilities and underweights implementation planning and React
performance. The lead and the human approved this project-specific selection:

- Workflow: `lean`.
- Application architecture: `frontend-first-contracts`.
- Agent strategy: `risk-selected-flat`, phased rather than permanently active.
- Domain skills: `writing-plans`, `frontend-design`,
  `vercel-react-best-practices`, and `webapp-testing`.
- Flat specialist roles: `slice_builder` for bounded implementation and
  `quality_verifier` for independent read-only verification.
- MCPs: AWS Knowledge read-only and Playwright; Context7 only on demand for
  current vendor documentation.
- HyperFrames remains available only to produce the background asset already
  approved. It is not a core implementation capability for the React Flow
  product experience.

At most two agents run concurrently. Contracts are frozen first; backend and
frontend then receive exclusive ownership in separate repositories. The lead
owns contracts, integration, approvals, and the required security review.

## Recorded discriminator decision

- Rationale: La experiencia juzgada depende de una respuesta visual inmediata y debe continuar aunque fallen Gemini, Claude o AWS Knowledge MCP. El frontend conserva el estado de sesión y aplica reglas adaptativas deterministas, mientras FastAPI ofrece contratos pequeños y seguros para enriquecer la experiencia con servicios cloud. El frontend vive en un repositorio separado y se despliega en Vercel, así que los esquemas versionados en product/contracts son la frontera de integración y no un detalle interno.
- Evidence: El usuario aprobó una adaptación de dos velocidades: reacción local menor a 300 ms y diagnóstico cloud asíncrono.; La demo debe conservar entrevista, mapa, evaluación y recalibración mediante fallbacks deterministas.; El MVP no requiere cuentas, sincronización entre dispositivos ni persistencia de servidor.; Los proveedores externos tienen límites de tiempo explícitos y respuestas validadas antes de afectar el mapa.; El usuario decidió el 2026-07-24 desplegar el frontend en Vercel desde un repositorio aparte, por lo que los contratos se exportan como JSON Schema desde los modelos pydantic y una prueba falla si divergen.; El blueprint curado, el catálogo AWS y los fixtures del recorrido IAM vs KMS ya están en el repositorio y pasan validación, de modo que el recorrido juzgado no depende de ningún proveedor.
- Dissent: Los tokens efímeros de Gemini Live requieren un spike temprano porque el mecanismo documentado usa una API experimental.; La persistencia local no cubre continuidad entre dispositivos; esa capacidad queda fuera del MVP.; La separación en dos repositorios reintroduce CORS y un segundo health check que la topología de servicio único evitaba. El endpoint de emisión debe validar el origen permitido y aplicar cuotas globales; el esquema AuthToken de Gemini no vincula el token emitido a un origen web.; La frontera de contratos solo se sostiene si el repositorio del frontend consume los esquemas generados; si los copia a mano, la deriva vuelve a ser posible sin que ninguna prueba la detecte.; La petición AuthToken existente fue contrastada con un discovery legado v1alpha, pero la guía oficial vigente usa liveConnectConstraints y Live API v1beta. Además, la experiencia de audio bidireccional no fue probada en un navegador y el modelo configurado durante la preparación quedó retirado.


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
- test: `python -m pytest` (Python manifest; inspect before execution)
- declared-smoke: `pnpm smoke` (intake answer; inspect before execution; inspect before execution)

Required ship receipts: `pnpm check`, `pnpm smoke`.

## Rejected capabilities

- vercel-react-best-practices: score 6; score below cutoff or four-skill capacity cap
- hyperframes-core: score 5; score below cutoff or four-skill capacity cap
- hyperframes-creative: score 5; score below cutoff or four-skill capacity cap
- hyperframes-registry: score 5; score below cutoff or four-skill capacity cap
- brainstorming: score 4; score below cutoff or four-skill capacity cap
- writing-plans: score 4; score below cutoff or four-skill capacity cap
- hyperframes: score 3; score below cutoff or four-skill capacity cap
- hyperframes-cli: score 1; score below cutoff or four-skill capacity cap
- hyperframes-keyframes: score 1; score below cutoff or four-skill capacity cap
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
