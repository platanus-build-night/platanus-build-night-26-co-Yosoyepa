# Agentic Dev Hackathon Setup

A Windows-first, tool-portable control plane for shipping an end-to-end project
in 12 hours with Codex or Claude Code.

The bootstrap stays deliberately small, but it does not impose tomorrow's
architecture. A ten-minute intake scans the brief and repository, discovers
capabilities as inert metadata, generates competing workflow/architecture/team
hypotheses, scores them, and emits the evidence needed for a discriminator
decision.

## Five-minute start

```powershell
corepack enable
pnpm install
pnpm env:doctor
pnpm run setup
pnpm intake
pnpm status
```

Then ask either agent:

```text
Use the hackathon intake and orchestration skills. Review the generated
capability hypotheses, challenge their evidence, record the discriminator
decision, and propose the smallest end-to-end slice.
```

Codex invokes skills as `$hackathon-intake`, `$hackathon-orchestrate`,
`$hackathon-verify`, and `$hackathon-demo`. Claude exposes their mirrored
versions under `.claude/skills`.

The generated architecture list is open: the discriminator can record a new
challenger hypothesis when repository evidence disproves every initial option.
No install, MCP connection, hook enablement, or repository script is executed
by intake.

## What is included

- `AGENTS.md` plus a Windows-safe `CLAUDE.md` import.
- Four portable core skills and risk-selected surface-specific agents.
- A zero-runtime-dependency Node harness for intake, metadata discovery,
  capability scoring, competing hypotheses, phase tracking, gates, decisions,
  and verification receipts.
- Context7 as the only default MCP, available for version-sensitive docs.
- An optional MCP catalog for browser, GitHub, AWS, Figma, and database work.
- Opt-in local hooks that prevent a final success claim without a fresh
  verification receipt.
- Conditional Spec Kit and AI-DLC hypotheses without installing either.

## Core commands

| Command | Purpose |
| --- | --- |
| `pnpm env:doctor` | Check required and optional local tools. |
| `pnpm run setup` | Initialize shared hackathon artifacts without touching credentials. `pnpm setup` is a built-in pnpm command, so the `run` is required. |
| `pnpm intake` | Interview, scan metadata, and generate capability hypotheses. |
| `pnpm discover` | Refresh discovery after the repository changes. |
| `pnpm hackathon decide --input <file>` | Record the winning architecture hypothesis and evidence. |
| `pnpm hackathon gate scope` | Validate the brief before broad implementation. |
| `pnpm verify -- <command>` | Run and bind a verification receipt to the current capability plan. |
| `pnpm hackathon phase demo` | Move to demo only after the ship gate passes. |
| `pnpm status` | Show phase, framework, selected tools, and receipts. |
| `pnpm check` | Validate this setup repository itself. |

## Operating model

The lead agent is the judge and single integration owner. Specialists work from
bounded contracts; parallel writes require separate ownership or worktrees.
Every result is reviewed and rerun by the lead.

See [the universal bootstrap](docs/UNIVERSAL_BOOTSTRAP.md),
[the 12-hour playbook](docs/HACKATHON_PLAYBOOK.md), [the discriminator
decision](docs/DISCRIMINATOR_DECISION.md), and
[optional profiles](docs/OPTIONAL_PROFILES.md).
