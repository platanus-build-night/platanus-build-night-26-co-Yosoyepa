import { existsSync } from "node:fs";
import { mkdir, readFile } from "node:fs/promises";
import { join } from "node:path";
import { spawnSync } from "node:child_process";
import { projectRoot, writeJson } from "./lib.mjs";

const hookIndex = process.argv.indexOf("--enable-hooks");
const hookTarget = hookIndex >= 0 ? process.argv[hookIndex + 1] : null;
if (hookTarget && !["codex", "claude", "both"].includes(hookTarget)) {
  throw new Error("--enable-hooks accepts codex, claude, or both");
}

function run(script, args = []) {
  const result = spawnSync(process.execPath, [join(projectRoot, "scripts", script), ...args], {
    cwd: projectRoot,
    stdio: "inherit",
  });
  if (result.status !== 0) throw new Error(`${script} failed`);
}

run("sync-skills.mjs", ["--write"]);
run("hackathon.mjs", ["init", "--root", projectRoot]);

async function activate(host) {
  const templateName =
    host === "codex"
      ? "codex.hooks.template.json"
      : "claude.settings.template.json";
  const template = JSON.parse(
    await readFile(join(projectRoot, "profiles", "hooks", templateName), "utf8"),
  );
  const hookPath = join(projectRoot, "scripts", "hooks", "stop-gate.mjs");
  const command = `"${process.execPath}" "${hookPath}" ${host}`;
  template.hooks.Stop[0].hooks[0].command = command;
  const destination =
    host === "codex"
      ? join(projectRoot, ".codex", "hooks.json")
      : join(projectRoot, ".claude", "settings.local.json");
  await mkdir(join(projectRoot, host === "codex" ? ".codex" : ".claude"), {
    recursive: true,
  });
  await writeJson(destination, template);
  console.log(`Enabled local ${host} stop hook: ${destination}`);
}

if (hookTarget === "both" || hookTarget === "codex") await activate("codex");
if (hookTarget === "both" || hookTarget === "claude") await activate("claude");

if (!hookTarget) {
  console.log("Hooks remain disabled. Run `pnpm setup:hooks` to opt in.");
} else {
  console.log("Review and trust local hooks in each agent before the event.");
}

if (!existsSync(join(projectRoot, ".env"))) {
  console.log("No .env created; copy .env.example only when a selected profile needs it.");
}
