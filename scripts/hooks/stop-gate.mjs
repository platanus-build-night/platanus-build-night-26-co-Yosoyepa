import { existsSync } from "node:fs";
import { readFile } from "node:fs/promises";
import { join, dirname } from "node:path";
import {
  fingerprintWorkspace,
  hasFreshVerificationReceipt,
} from "../lib.mjs";

const host = process.argv[2];
let root = process.cwd();
while (!existsSync(join(root, ".git")) && dirname(root) !== root) {
  root = dirname(root);
}

const statePath = join(root, ".hackathon", "state.json");
const planPath = join(root, ".hackathon", "capabilities.json");
let verified = false;
if (existsSync(statePath) && existsSync(planPath)) {
  const state = JSON.parse(await readFile(statePath, "utf8"));
  const plan = JSON.parse(await readFile(planPath, "utf8"));
  const required = plan.verification?.required ?? [];
  const workspaceFingerprint = await fingerprintWorkspace(root);
  verified =
    required.length > 0 &&
    required.every((entry) =>
      hasFreshVerificationReceipt(state, Date.now(), {
        command: entry.command,
        capabilityPlanGeneratedAt: plan.generatedAt,
        workspaceFingerprint,
      }),
    );
}

if (verified) process.exit(0);

const reason =
  "Fresh successful receipts do not match every required verification command in the current plan.";
if (host === "codex") {
  console.log(
    JSON.stringify({
      continue: false,
      stopReason: reason,
      systemMessage: reason,
    }),
  );
  process.exit(0);
}

console.error(reason);
process.exit(2);
