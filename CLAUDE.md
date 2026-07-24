@AGENTS.md

## Claude Code adapter

- Canonical skills live in `.agents/skills`; `.claude/skills` is a generated
  mirror. Run `pnpm check:skills` before relying on it.
- Project subagents live in `.claude/agents`.
- Project hooks are not active by default. Run `pnpm setup:hooks` only when the
  deterministic stop gate is worth the trust and latency cost.
- Use `/memory`, `/agents`, `/skills`, `/hooks`, and `/mcp` to inspect the
  active Claude Code configuration.
