import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve, join } from "node:path";
import { spawnSync } from "node:child_process";

const repo = resolve(import.meta.dirname, "..");

function nodeScript(name, ...args) {
  return spawnSync(process.execPath, [join(repo, "scripts", name), ...args], {
    cwd: repo,
    encoding: "utf8",
  });
}

test("skill mirror is byte-identical", () => {
  const result = nodeScript("sync-skills.mjs", "--check");
  assert.equal(result.status, 0, `${result.stdout}\n${result.stderr}`);
  assert.match(result.stdout, /Skill mirror: PASS/);
});

test("repository setup validates without credentials", () => {
  const result = nodeScript("validate-setup.mjs");
  assert.equal(result.status, 0, `${result.stdout}\n${result.stderr}`);
  assert.match(result.stdout, /Setup validation: PASS/);
});

test("Codex agent concurrency uses the cross-version configuration key", () => {
  const config = readFileSync(join(repo, ".codex", "config.toml"), "utf8");
  assert.match(config, /^max_threads = 2$/m);
  assert.doesNotMatch(config, /^max_concurrent_threads_per_session\s*=/m);
});

test("the environment doctor avoids pnpm's built-in command collision", () => {
  const packageJson = JSON.parse(readFileSync(join(repo, "package.json"), "utf8"));
  const guidance = [
    readFileSync(join(repo, "README.md"), "utf8"),
    readFileSync(join(repo, "AGENTS.md"), "utf8"),
  ].join("\n");

  assert.equal(
    packageJson.scripts["env:doctor"],
    "node scripts/doctor.mjs",
    "expected an unambiguous env:doctor script",
  );
  assert.doesNotMatch(guidance, /`?pnpm doctor`?/);

  const result = spawnSync("pnpm", ["env:doctor"], {
    cwd: repo,
    encoding: "utf8",
    shell: process.platform === "win32",
  });
  assert.equal(result.status, 0, `${result.stdout}\n${result.stderr}`);
  assert.match(result.stdout, /Hackathon environment doctor/);
});

test("the universal bootstrap contains no A2A contract or guidance", () => {
  const guidance = [
    readFileSync(join(repo, "README.md"), "utf8"),
    readFileSync(join(repo, "AGENTS.md"), "utf8"),
    readFileSync(join(repo, "docs", "OPTIONAL_PROFILES.md"), "utf8"),
    readFileSync(join(repo, "docs", "UNIVERSAL_BOOTSTRAP.md"), "utf8"),
  ].join("\n");

  assert.doesNotMatch(guidance, /\bA2A\b/i);
  assert.throws(() =>
    readFileSync(
      join(repo, "profiles", "a2a", "task-envelope.schema.json"),
      "utf8",
    ),
  );
});

test("the package exposes capability rediscovery", () => {
  const packageJson = JSON.parse(readFileSync(join(repo, "package.json"), "utf8"));
  assert.equal(
    packageJson.scripts.discover,
    "node scripts/hackathon.mjs discover",
  );
});

test("risk review is a conditional flat read-only agent on both hosts", () => {
  const codex = readFileSync(
    join(repo, ".codex", "agents", "risk_reviewer.toml"),
    "utf8",
  );
  const claude = readFileSync(
    join(repo, ".claude", "agents", "risk-reviewer.md"),
    "utf8",
  );
  assert.match(codex, /name = "risk_reviewer"/);
  assert.match(codex, /sandbox_mode = "read-only"/);
  assert.match(claude, /name: risk-reviewer/);
  assert.match(claude, /permissionMode: plan/);
  assert.doesNotMatch(claude, /\bAgent\b|\bTask\b/);
});
