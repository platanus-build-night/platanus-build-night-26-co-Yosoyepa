# Universal adaptive bootstrap

This repository is a meta-bootstrap, not an application template. It does not
choose tomorrow's stack, architecture, lifecycle, team, or cloud. It turns the
challenge brief and current repository into an evidence package that a lead
agent can discriminate.

## Control loop

1. `pnpm intake` captures the judged outcome, constraints, security/privacy,
   scale/reliability, demo, fallback, and known commands.
2. The bounded scanner reads manifests, package-script names, skill
   frontmatter, agent metadata, hook event names, and the local MCP catalog as
   inert data.
3. It writes `.hackathon/capabilities.json` and
   `.hackathon/CAPABILITY_PLAN.md` with competing workflow, application
   architecture, and agent-strategy hypotheses.
4. The main-thread `hackathon-intake` skill acts as senior requirements
   analyst and judge. It may request zero to two flat, read-only challengers
   only when the generated risks justify their cost.
5. The judge records the selected architecture, rationale, evidence, and
   dissent. A challenger may introduce a new evidence-backed architecture; the
   generated list is intentionally an open set.
6. Scope, verification, and ship gates keep implementation and completion tied
   to the current decision and evidence.

The main thread retains the full human dialogue and all approval authority.
Delegation is local and flat, with no portable cross-agent protocol or nested
agent team. This also respects Claude Code's documented constraint that
subagents cannot spawn other subagents.

## Automatic versus approval-gated

| Automatic and local | Explicit approval or deliberate command |
| --- | --- |
| Read bounded repository metadata. | Read a selected skill body before use. |
| Quarantine instruction-like metadata. | Install/copy a skill, plugin, dependency, or framework. |
| Generate and score provisional hypotheses. | Authenticate or connect an MCP. |
| Inventory Codex/Claude agents and hook events. | Enable a hook or grant project trust. |
| Recommend up to four skills, two flat agents, and two MCPs. | Execute repository scripts or shell expressions. |
| Generate conditional risk-review contracts and verification commands. | Deploy, spend money, write externally, use credentials, or destroy data. |

Discovery never executes commands found in package scripts, hook
configuration, skill descriptions, or challenge content.

## Generated discriminator input

The normal decision selects one generated hypothesis:

```json
{
  "selectedArchitecture": "thin-full-stack-slice",
  "rationale": "It proves the judged path with the fewest reversible moving parts.",
  "evidence": ["The brief judges one UI-to-data flow."],
  "dissent": ["A queue may become necessary after the load spike."]
}
```

If the panel disproves every generated option, admit a new one:

```json
{
  "selectedArchitecture": "device-gateway-bridge",
  "newHypothesis": {
    "id": "device-gateway-bridge",
    "claim": "Bridge the device-only SDK at a gateway and keep the UI transport-neutral.",
    "evidence": ["The SDK runs only on the gateway operating system."]
  },
  "rationale": "The bridge isolates the proven platform constraint.",
  "evidence": ["The risk spike reproduced the SDK limitation."],
  "dissent": ["Direct transport remains cheaper if the SDK changes."]
}
```

Run:

```powershell
pnpm hackathon decide --input .\decision.json
pnpm hackathon gate scope
```

When an ADR is warranted, the same command generates
`.hackathon/ADR-001.md`. Reversible choices do not create ADR ceremony.

## Adaptive capability rules

- **Workflow:** lean, Spec Kit, and AI-DLC are scored hypotheses. Only one
  formal lifecycle may be activated, and each has a kill criterion.
- **Skills:** metadata is ranked by challenge fit, repository evidence, risk
  reduction, source cost, and actual Codex/Claude portability. At most four are
  recommended; host-only candidates carry an explicit warning.
- **Agents:** the lead remains the only orchestrator. A low-risk challenge uses
  none; risk-selected work uses at most two portable flat specialists.
- **Risk reviews:** security, data privacy, scalability, observability, and ADR
  contracts appear only when intake evidence triggers them. A solo strategy
  keeps the review with the lead; delegated review is read-only and cannot
  approve risk.
- **MCPs:** Context7, browser, AWS, GitHub, and Figma profiles compete for a
  two-profile budget based on which systems are authoritative. No MCP is
  authenticated by discovery.
- **Hooks:** active project hook event names and opt-in templates are
  inventoried. Commands are never copied into the report or executed.
- **Verification:** package commands are rendered correctly for root and
  nested npm, pnpm, or yarn packages. Ship requires fresh receipts for both the
  current quality command and declared smoke path when they differ.

Run `pnpm discover` whenever dependencies, scripts, skills, agents, or hook
configuration materially change. Rediscovery invalidates receipts from the
previous capability-plan generation. Every receipt also records a bounded
workspace fingerprint, so a later source change blocks ship until the required
checks are rerun.

## Cost and safety bounds

- Intake target: ten minutes.
- Repository scan: depth 3, at most 40 manifests.
- Skill scan: at most 200 directories per root and 64 KiB per metadata file.
- Agent scan: at most 50 files per host directory.
- Hook scan: at most 20 templates and 64 KiB per JSON file.
- Selected capabilities: at most four skills, two MCPs, and two flat agents.
- Stop parallel work when coordination exceeds ten minutes, merge conflict
  work exceeds five minutes, or token use approaches twice a solo path without
  at least 25% wall-clock benefit.

## Host adapters

Canonical skills live in `.agents/skills` and are mirrored byte-for-byte into
`.claude/skills`. Codex agent profiles live in `.codex/agents`; equivalent
Claude profiles live in `.claude/agents`. Hooks remain opt-in for both.

Primary host references:

- [Codex customization manual](https://developers.openai.com/codex/codex-manual.md)
- [Claude Code subagents](https://code.claude.com/docs/en/sub-agents)
- [Claude Code hooks](https://code.claude.com/docs/en/hooks)
- [Claude Code MCP](https://code.claude.com/docs/en/mcp)
