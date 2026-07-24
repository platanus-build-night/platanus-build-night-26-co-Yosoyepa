---
name: hackathon-verify
description: Verify a hackathon project with fresh requirement-to-evidence mapping, narrow and full checks, security review, user-visible smoke testing, and recorded receipts. Use before claiming a slice, build, deployment, requirement, or final submission is complete or passing.
---

# Hackathon verification

Evidence precedes every success claim.

1. Read the must-have rubric and map each requirement to an observable test,
   command, screenshot, URL, or file.
2. Read `.hackathon/capabilities.json`. Identify the command that proves the
   current claim, then run the narrowest check and every command listed in
   `verification.required`.
3. Record each successful required command with:

   ```powershell
   pnpm verify -- <command>
   ```

4. Inspect the full output and exit code. A previous run, agent summary, or
   partial check is not evidence.
5. Exercise the primary user-visible path. A unit suite does not prove the
   browser, model, integration, data, or deployment path.
6. Review the final diff for secrets, disabled validation, swallowed errors,
   fake data presented as real, unbounded costs, and unapproved cloud writes.
7. Test one failure or recovery path and confirm errors are visible.
8. Run the smoke path twice using deterministic seed data.
9. Report unverified requirements and residual risks directly; never weaken a
   gate to obtain green output.

Return `Commands run`, `Requirement evidence`, `Failures or gaps`, and
`Residual risk` under `HACKATHON_VERIFICATION_REPORT`.
