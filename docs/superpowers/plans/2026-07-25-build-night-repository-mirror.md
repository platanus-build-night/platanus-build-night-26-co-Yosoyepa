# Build Night Repository Mirror Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Execute these steps inline and preserve both repositories' histories. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Publish the complete CloudPath development history and final evidence to the Platanus Build Night repository while retaining the organizer-provided commits and deployable personal repository.

**Architecture:** The personal repository remains the deploy source for Vercel and Railway. The Build Night organization repository becomes an evidence mirror by merging its bootstrap history into CloudPath's `main`, then receiving the resulting shared history plus all local development branches. No force-push, ref deletion, secret, dependency cache, or local `.env` is included.

**Tech Stack:** Git, GitHub, pnpm, Vite, React, TypeScript, FastAPI, uv, Docker/Railway.

## Global Constraints

- Preserve the three organizer commits already present on the official repository.
- Preserve the complete CloudPath commit history through the latest local `main`.
- Include the generated prototype and local project skills, excluding ignored caches and dependencies.
- Keep `project-logo.png` exactly 1000×1000 pixels and below 500 KB.
- Complete all fields in `build-night-project.json` without placeholders.
- Keep Railway deployment configured from the repository root with `Dockerfile` and `railway.json`.
- Never commit `.env`, credentials, tokens, browser storage, `node_modules`, virtual environments, or generated test caches.
- Use normal pushes only; never force-push or delete remote references.

---

### Task 1: Freeze the current development state

**Files:**
- Create: `docs/superpowers/plans/2026-07-25-build-night-repository-mirror.md`
- Add: `Web-Prototype/**`
- Add: `.agents/skills/remotion-best-practices/**`
- Add: `.agents/skills/remotion-to-hyperframes/**`
- Add: `.agents/skills/ui-ux-pro-max/**`
- Modify: `.hackathon/state.json`
- Modify: `skills-lock.json`

**Interfaces:**
- Consumes: current working tree at `main`.
- Produces: one clean commit containing every non-ignored local artifact.

- [ ] **Step 1: Scan candidate files for ignored secrets and oversized GitHub blobs**

Run: `git status --short --ignored` and inspect files above GitHub's 100 MB hard limit.

- [ ] **Step 2: Stage all non-ignored files**

Run: `git add --all`.

- [ ] **Step 3: Review the staged file list and secret indicators**

Run: `git diff --cached --check` and a filename-only credential-pattern scan.

- [ ] **Step 4: Commit the frozen state**

Run: `git commit -m "chore: preserve final hackathon workspace"`.

### Task 2: Join the official repository history

**Files:**
- Preserve: `build-night-project.json`
- Preserve and replace content: `project-logo.png`
- Resolve: `README.md`

**Interfaces:**
- Consumes: official `main` at `58e0e1c` and the clean CloudPath `main`.
- Produces: a non-destructive merge containing both histories.

- [ ] **Step 1: Add and fetch the official repository**

Run: `git remote add build-night https://github.com/platanus-build-night/platanus-build-night-26-co-Yosoyepa.git` followed by `git fetch build-night`.

- [ ] **Step 2: Merge unrelated histories without committing**

Run: `git merge --allow-unrelated-histories --no-commit build-night/main`.

- [ ] **Step 3: Resolve README while retaining the organizer requirements**

Replace the conflict with the final CloudPath submission README defined in Task 3.

### Task 3: Complete judged submission metadata

**Files:**
- Modify: `README.md`
- Modify: `build-night-project.json`
- Modify: `project-logo.png`

**Interfaces:**
- Consumes: `.hackathon/BRIEF.md`, `.hackathon/RUBRIC.md`, `.hackathon/DEMO.md`, `Web-Prototype/assets/cloudpath-icon.svg`, `Dockerfile`, and `railway.json`.
- Produces: complete repository landing evidence and compliant submission metadata.

- [ ] **Step 1: Render the approved CloudPath icon**

Render `Web-Prototype/assets/cloudpath-icon.svg` to a 1000×1000 PNG and verify the result is smaller than 500 KB.

- [ ] **Step 2: Fill the project manifest**

Set the project name to `CloudPath`, add a concise Spanish one-liner, and describe the voice interview, personalized AWS route, lesson, assessment, and explainable adaptation.

- [ ] **Step 3: Write the final README**

Include the product pitch, organizer requirements, architecture, local start commands, environment-variable names without values, Railway/Vercel topology, deterministic fallback, and direct evidence links.

### Task 4: Verify and publish

**Files:**
- Modify through receipts: `.hackathon/state.json`

**Interfaces:**
- Consumes: the resolved merged tree.
- Produces: fresh checks, a final merge commit, and matching remote `main` branches.

- [ ] **Step 1: Run narrow checks**

Run API tests, contract checks, web tests, web typecheck, and web build with provider calls disabled.

- [ ] **Step 2: Run the canonical checks**

Run `pnpm verify -- pnpm check` and `pnpm verify -- pnpm smoke` twice with deterministic data.

- [ ] **Step 3: Review the final diff and repository metadata**

Confirm no secret files are tracked, the logo and manifest meet organizer requirements, and Railway config remains at the root.

- [ ] **Step 4: Commit the merge**

Run `git commit -m "docs: publish CloudPath Build Night submission"`.

- [ ] **Step 5: Publish both repositories**

Push `main` to `origin` and `build-night`, then add the local development branches to `build-night` without deleting any remote refs.

- [ ] **Step 6: Verify remote commit equality**

Compare local `main`, `origin/main`, and `build-night/main` object IDs and inspect the official repository landing files.
