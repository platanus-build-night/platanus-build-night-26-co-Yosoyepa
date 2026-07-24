---
name: hackathon-demo
description: Freeze scope, construct, rehearse, and de-risk a short judged demo with seed data, startup and smoke commands, recovery paths, backup media, and evidence links. Use in the final three hours, before submission, or when the live path is unreliable.
---

# Hackathon demo

Optimize for a reliable two-minute story.

1. Freeze architecture and dependencies by hour six and scope by hour nine.
2. Read the rubric and choose one visible flow that proves the most valuable
   must-haves.
3. Update `.hackathon/DEMO.md` with:
   value statement, exact startup command, seed data, click/API path, expected
   result, evidence, recovery, last known-good commit, and offline fallback.
4. Remove setup, dashboards, logs, and feature tours that do not advance the
   story.
5. Rehearse the primary path twice from a clean start and once with an injected
   provider/network failure.
6. Prepare deterministic seed data, screenshots or a short recording, and a
   local launch when the deployment or network is external.
7. Do not change code after the final rehearsal without rediscovering
   capabilities and rerunning every required verification and smoke path.
8. Move the harness to `demo` only after the ship gate succeeds:

   ```powershell
   pnpm hackathon gate ship
   pnpm hackathon phase demo
   ```

Return the timed script, fallback, evidence links, and remaining live risks
under `DEMO_READINESS_REPORT`.
