import { spawnSync } from "node:child_process";
import { existsSync } from "node:fs";
import { join } from "node:path";
import { projectRoot } from "./lib.mjs";

const tools = [
  ["git", true],
  ["node", true],
  ["pnpm", true],
  ["codex", false],
  ["claude", false],
  ["uv", false],
  ["docker", false],
  ["gh", false],
];

function version(command) {
  const result = spawnSync(command, ["--version"], {
    encoding: "utf8",
    shell: process.platform === "win32",
    timeout: 10_000,
  });
  return result.status === 0
    ? (result.stdout || result.stderr).trim().split(/\r?\n/)[0]
    : null;
}

let failed = false;
console.log("Hackathon environment doctor\n");
for (const [tool, required] of tools) {
  const found = version(tool);
  const status = found ? "PASS" : required ? "FAIL" : "OPTIONAL";
  console.log(`${status.padEnd(8)} ${tool.padEnd(8)} ${found ?? "not installed"}`);
  if (required && !found) failed = true;
}

const nodeMajor = Number.parseInt(process.versions.node.split(".")[0], 10);
if (nodeMajor < 20) {
  console.error(`FAIL     Node ${process.versions.node}; version 20+ is required.`);
  failed = true;
}

for (const path of ["AGENTS.md", "CLAUDE.md", ".codex/config.toml", ".mcp.json"]) {
  const ok = existsSync(join(projectRoot, path));
  console.log(`${ok ? "PASS" : "FAIL"}     ${path}`);
  if (!ok) failed = true;
}

console.log(
  "\nOptional tools are activated only when intake selects their profile.",
);
process.exitCode = failed ? 1 : 0;
