# Optional profiles

Nothing in this file is a default dependency. Activate a profile only after
intake names the authoritative system or lifecycle need.

## Spec Kit

Use for material ambiguity, three or more coordinated slices, or judged
traceability.

```powershell
uv tool install specify-cli --from git+https://github.com/github/spec-kit.git
specify init . --integration codex --integration-options="--skills"
```

For Claude Code, use the `claude` integration in a separate branch or worktree.
Only one Spec Kit integration is active at a time. Keep the lean artifacts as
the source of the judging rubric.

## AWS AI-DLC

Use when AWS architecture, risk analysis, approvals, or formal lifecycle
artifacts are part of the score. Follow the current release instructions from
[awslabs/aidlc-workflows](https://github.com/awslabs/aidlc-workflows).

Do not combine AI-DLC and Spec Kit in a 12-hour event.

## MCP catalog

The machine-readable catalog is in `profiles/mcp/catalog.json`.

- **Context7:** registered documentation candidate for current semantics.
- **Playwright:** web UI and end-to-end browser smoke testing.
- **GitHub:** repository, issue, PR, and action context; start read-only.
- **AWS Knowledge:** AWS documentation and architecture guidance; no cloud
  mutation.
- **Figma:** only when a Figma file is the authoritative design input.

Do not load every vendor server. Large tool catalogs consume context and make
tool selection less reliable. Intake scores the catalog and spends at most two
profile slots on the most authoritative systems. Prefer allow-listed tools and
read-only mode.

## Flat multiagent work

Use native Codex or Claude delegation only after discovery identifies
independent evidence or implementation lanes. Keep the main thread as the
requirements authority and integration judge, cap concurrent specialists at
two, and use branches or worktrees for write-heavy lanes. Do not allow nested
delegation or shared mutable ownership.

## Strict completion hook

Run `pnpm setup:hooks` to generate untracked local hook configuration for Codex
and Claude. The hook blocks a final stop until one successful verification
receipt from the last two hours exists.

Review and trust the generated hook in each tool. It requires fresh receipts
for every verification command marked required by the current capability-plan
generation. Disable it if it blocks a clean stop, adds more than three seconds,
or interferes with the actual challenge framework.
