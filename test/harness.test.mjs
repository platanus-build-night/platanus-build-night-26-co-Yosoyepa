import test from "node:test";
import assert from "node:assert/strict";
import { mkdir, mkdtemp, readFile, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { spawnSync } from "node:child_process";

const repo = resolve(import.meta.dirname, "..");
const script = join(repo, "scripts", "hackathon.mjs");

function run(root, ...args) {
  return spawnSync(process.execPath, [script, ...args, "--root", root], {
    cwd: repo,
    encoding: "utf8",
  });
}

test("intake creates a scope-gated plan and selects profiles", async () => {
  const root = await mkdtemp(join(tmpdir(), "hackathon-intake-"));
  assert.equal(run(root, "init").status, 0);
  assert.notEqual(run(root, "gate", "scope").status, 0);

  const answersPath = join(root, "answers.json");
  await writeFile(
    answersPath,
    JSON.stringify({
      problem: "Build a web dashboard for incident response",
      mustHaves: "A user can create and resolve an incident",
      constraints: "React, public API, free hosting",
      risk: "Authentication and deployment",
      demo: "Create an incident and show it resolved",
      contributors: "2",
      multipleMachines: "no",
      formalDocs: "no",
      security: "OAuth sign-in and incident access controls",
      scale: "One hundred concurrent responders",
      fallback: "Use deterministic seed incidents if the public API is down",
      startCommand: "pnpm dev",
      smokeCommand: "pnpm test:e2e",
    }),
  );

  assert.equal(run(root, "intake", "--answers", answersPath).status, 0);
  assert.notEqual(run(root, "gate", "scope").status, 0);
  const generatedPlan = JSON.parse(
    await readFile(join(root, ".hackathon", "capabilities.json"), "utf8"),
  );
  const decisionPath = join(root, "decision.json");
  await writeFile(
    decisionPath,
    JSON.stringify({
      selectedArchitecture: generatedPlan.hypotheses.architecture[0].id,
      rationale:
        "This hypothesis preserves the required incident path with the smallest reversible implementation surface.",
      evidence: ["The brief requires one create-and-resolve flow."],
      dissent: ["Authentication details still need a bounded spike."],
    }),
  );
  assert.equal(run(root, "decide", "--input", decisionPath).status, 0);
  assert.equal(run(root, "gate", "scope").status, 0);
  const state = JSON.parse(
    await readFile(join(root, ".hackathon", "state.json"), "utf8"),
  );
  assert.equal(state.archetype, "web");
  assert.equal(state.workflow, "lean");
  assert.deepEqual(state.selectedMcps, ["context7", "playwright"]);
  const brief = await readFile(join(root, ".hackathon", "BRIEF.md"), "utf8");
  assert.match(brief, /OAuth sign-in and incident access controls/);
  assert.match(brief, /One hundred concurrent responders/);
  assert.match(brief, /deterministic seed incidents/);
});

test("ship gate requires a fresh receipt for the discovered canonical command", async () => {
  const root = await mkdtemp(join(tmpdir(), "hackathon-verify-"));
  await writeFile(
    join(root, "package.json"),
    JSON.stringify({
      packageManager: "pnpm@10.13.1",
      scripts: { test: 'node -e "process.exit(0)"' },
    }),
  );
  const answersPath = join(root, "answers.json");
  await writeFile(
    answersPath,
    JSON.stringify({
      problem: "Build a deterministic CLI formatter",
      mustHaves: "A local input produces a formatted result",
      constraints: "Node.js",
      risk: "none",
      demo: "Format one local fixture",
      contributors: "1",
      formalDocs: "no",
      security: "synthetic local data",
      scale: "one bounded demo fixture",
      fallback: "Use the checked-in fixture and local CLI output",
      startCommand: "node server.mjs",
      smokeCommand: "pnpm test",
    }),
  );
  assert.equal(run(root, "intake", "--answers", answersPath).status, 0);
  assert.notEqual(run(root, "gate", "ship").status, 0);

  const unrelatedVerification = run(
    root,
    "verify",
    "--",
    process.execPath,
    "-e",
    "process.exit(0)",
  );
  assert.equal(
    unrelatedVerification.status,
    0,
    unrelatedVerification.stderr,
  );
  assert.notEqual(run(root, "gate", "ship").status, 0);

  const canonicalVerification = run(root, "verify", "--", "pnpm", "test");
  assert.equal(
    canonicalVerification.status,
    0,
    canonicalVerification.stderr,
  );
  await writeFile(join(root, "changed-after-verification.mjs"), "export default 1;\n");
  assert.notEqual(run(root, "gate", "ship").status, 0);
  const refreshedVerification = run(root, "verify", "--", "pnpm", "test");
  assert.equal(
    refreshedVerification.status,
    0,
    refreshedVerification.stderr,
  );
  assert.equal(run(root, "gate", "ship").status, 0);
  assert.equal(run(root, "phase", "demo").status, 0);
});

test("verify accepts the duplicated separator pnpm produces", async () => {
  const root = await mkdtemp(join(tmpdir(), "hackathon-separator-"));
  assert.equal(run(root, "init").status, 0);
  // `pnpm verify -- <command>` reaches the script as `verify -- -- <command>`
  // because the package script already ends in a separator.
  const duplicated = run(root, "verify", "--", "--", process.execPath, "-e", "process.exit(0)");
  assert.equal(duplicated.status, 0, duplicated.stderr);
  assert.match(duplicated.stdout, /Verification receipt:/);

  const missing = run(root, "verify", "--", "--");
  assert.notEqual(missing.status, 0);
  assert.match(missing.stderr, /Usage: pnpm verify -- <command>/);
});

test("ship gate rejects a missing demo fallback even after verification", async () => {
  const root = await mkdtemp(join(tmpdir(), "hackathon-fallback-"));
  await writeFile(
    join(root, "package.json"),
    JSON.stringify({
      packageManager: "pnpm@10.13.1",
      scripts: { test: 'node -e "process.exit(0)"' },
    }),
  );
  const answersPath = join(root, "answers.json");
  await writeFile(
    answersPath,
    JSON.stringify({
      problem: "Build a deterministic local formatter",
      mustHaves: "Format one fixture",
      constraints: "Node.js",
      risk: "none",
      demo: "Format the fixture",
      contributors: "1",
      formalDocs: "no",
      security: "synthetic data",
      scale: "bounded",
      startCommand: "node app.mjs",
      smokeCommand: "pnpm test",
    }),
  );
  assert.equal(run(root, "intake", "--answers", answersPath).status, 0);
  assert.equal(run(root, "verify", "--", "pnpm", "test").status, 0);
  const ship = run(root, "gate", "ship");
  assert.notEqual(ship.status, 0);
  assert.match(ship.stderr, /DEMO\.md still contains unknown/);
});

test("failed verification records no receipt", async () => {
  const root = await mkdtemp(join(tmpdir(), "hackathon-fail-"));
  assert.equal(run(root, "init").status, 0);
  const result = run(
    root,
    "verify",
    "--",
    process.execPath,
    "-e",
    "process.exit(7)",
  );
  assert.equal(result.status, 7);
  const state = JSON.parse(
    await readFile(join(root, ".hackathon", "state.json"), "utf8"),
  );
  assert.equal(state.verificationReceipts.length, 0);
});

test("ship and stop gates reject stale successful receipts", async () => {
  const root = await mkdtemp(join(tmpdir(), "hackathon-stale-"));
  const answersPath = join(root, "answers.json");
  await writeFile(
    answersPath,
    JSON.stringify({
      problem: "Build a deterministic demo",
      mustHaves: "The visible path completes",
      constraints: "Node.js",
      risk: "Stale verification evidence",
      demo: "Run the visible path",
      contributors: "1",
      multipleMachines: "no",
      formalDocs: "no",
      startCommand: "node server.mjs",
      smokeCommand: "node smoke.mjs",
    }),
  );
  assert.equal(run(root, "intake", "--answers", answersPath).status, 0);

  const statePath = join(root, ".hackathon", "state.json");
  const state = JSON.parse(await readFile(statePath, "utf8"));
  state.verificationReceipts.push({
    id: "stale",
    command: ["pnpm", "check"],
    exitCode: 0,
    verifiedAt: "2000-01-01T00:00:00.000Z",
  });
  await writeFile(statePath, JSON.stringify(state));

  assert.notEqual(run(root, "gate", "ship").status, 0);

  await mkdir(join(root, ".git"));
  const hook = join(repo, "scripts", "hooks", "stop-gate.mjs");
  const codex = spawnSync(process.execPath, [hook, "codex"], {
    cwd: root,
    encoding: "utf8",
  });
  assert.equal(JSON.parse(codex.stdout).continue, false);
});

test("Codex and Claude stop gates reject missing evidence", async () => {
  const root = await mkdtemp(join(tmpdir(), "hackathon-hook-"));
  await mkdir(join(root, ".git"));
  await mkdir(join(root, ".hackathon"));
  await writeFile(
    join(root, ".hackathon", "state.json"),
    JSON.stringify({ verificationReceipts: [] }),
  );
  const hook = join(repo, "scripts", "hooks", "stop-gate.mjs");
  const codex = spawnSync(process.execPath, [hook, "codex"], {
    cwd: root,
    encoding: "utf8",
  });
  assert.equal(codex.status, 0);
  assert.equal(JSON.parse(codex.stdout).continue, false);

  const claude = spawnSync(process.execPath, [hook, "claude"], {
    cwd: root,
    encoding: "utf8",
  });
  assert.equal(claude.status, 2);
  assert.match(claude.stderr, /receipt/);
});
