import { existsSync } from "node:fs";
import { mkdir, readFile, writeFile } from "node:fs/promises";
import { join, resolve } from "node:path";
import { spawnSync } from "node:child_process";
import { createInterface } from "node:readline/promises";
import { stdin as input, stdout as output } from "node:process";
import {
  fingerprintWorkspace,
  hasFreshVerificationReceipt,
  nowId,
  parseRoot,
  projectRoot,
  readJson,
  writeJson,
  writeText,
} from "./lib.mjs";
import {
  discoverCapabilities,
  writeCapabilityArtifacts,
} from "./capability-discovery.mjs";

const phases = ["intake", "shape", "slice", "build", "verify", "demo"];
const { root, args } = parseRoot(process.argv.slice(2));
const command = args[0] ?? "status";
const stateDir = join(root, ".hackathon");
const statePath = join(stateDir, "state.json");

async function loadState() {
  if (!existsSync(statePath)) {
    throw new Error("Run `pnpm setup` or `pnpm hackathon init` first.");
  }
  return readJson(statePath);
}

async function saveState(state) {
  state.updatedAt = new Date().toISOString();
  await writeJson(statePath, state);
}

async function initialize() {
  await mkdir(join(stateDir, "receipts"), { recursive: true });
  if (!existsSync(statePath)) {
    await writeJson(statePath, {
      version: 1,
      phase: "intake",
      archetype: "unknown",
      workflow: "lean",
      selectedMcps: ["context7"],
      selectedSkills: [],
      selectedAgents: [],
      verificationReceipts: [],
      createdAt: new Date().toISOString(),
      updatedAt: new Date().toISOString(),
    });
  }
  for (const name of ["BRIEF", "RUBRIC", "PLAN", "DEMO"]) {
    const destination = join(stateDir, `${name}.md`);
    if (!existsSync(destination)) {
      const source = join(projectRoot, "templates", `${name}.md`);
      await writeFile(destination, await readFile(source, "utf8"), "utf8");
    }
  }
  console.log(`Initialized ${stateDir}`);
}

async function askQuestions() {
  if (!input.isTTY) {
    throw new Error("Interactive intake needs a terminal; use --answers <json>.");
  }
  const rl = createInterface({ input, output });
  const question = async (label) => (await rl.question(`${label}\n> `)).trim();
  try {
    return {
      problem: await question("1/12 Problem and user outcome?"),
      mustHaves: await question("2/12 Must-have judged requirements?"),
      constraints: await question("3/12 Stack, API, hosting, budget, or license constraints?"),
      risk: await question("4/12 Riskiest unknown?"),
      demo: await question("5/12 What must be shown live?"),
      contributors: await question("6/12 Number of contributors?"),
      formalDocs: await question("7/12 Are formal specs, architecture, traceability, or approvals judged?"),
      security: await question("8/12 Identity, secrets, payments, sensitive data, or privacy constraints?"),
      scale: await question("9/12 Load, concurrency, latency, retries, or reliability targets?"),
      fallback: await question("10/12 What is the offline or demo fallback?"),
      startCommand: await question("11/12 Expected startup command, or unknown?"),
      smokeCommand: await question("12/12 Expected smoke command, or unknown?"),
    };
  } finally {
    rl.close();
  }
}

function classify(answers) {
  const text = Object.values(answers).join(" ").toLowerCase();
  if (/(agent|llm|model|rag|prompt|embedding)/.test(text)) return "ai-workflow";
  if (/(web|frontend|react|next|browser|dashboard|landing|html|css|site)/.test(text)) {
    return "web";
  }
  if (/(mobile|android|ios|flutter|react native)/.test(text)) return "mobile";
  if (/(api|integration|webhook|pipeline|etl|database|data)/.test(text)) {
    return "integration-data";
  }
  return "generic";
}

function selectWorkflow(answers) {
  const text = `${answers.formalDocs} ${answers.constraints}`.toLowerCase();
  const contributors = Number.parseInt(answers.contributors, 10) || 1;
  if (/aws/.test(text) && /(risk|approval|compliance|architecture)/.test(text)) {
    return "ai-dlc";
  }
  if (contributors >= 3 || /(spec|trace|formal|ambiguous)/.test(text)) {
    return "spec-kit";
  }
  return "lean";
}

function fill(template, values) {
  return template.replaceAll(/\{\{(\w+)\}\}/g, (_, key) => values[key] || "Not yet known");
}

async function intake() {
  await initialize();
  const answerIndex = args.indexOf("--answers");
  const answers =
    answerIndex >= 0
      ? await readJson(resolve(args[answerIndex + 1]))
      : await askQuestions();
  const archetype = classify(answers);
  const workflow = selectWorkflow(answers);
  const values = {
    ...answers,
    archetype,
    workflow,
    mcps: "Generated after repository capability discovery",
    cutLine: "Cut bonus features before correctness, deployment, or demo fallback.",
    mustHave: answers.mustHaves,
    evidence: "Observable acceptance test or judged demo evidence",
    startingState: "the project is running with deterministic seed data",
    userAction: answers.demo,
    visibleOutcome: answers.mustHaves,
    riskProof: "A working spike or a documented replacement decision",
    input: answers.problem,
    verification: answers.smokeCommand || "Define after the first slice",
    value: answers.problem,
  };
  for (const name of ["BRIEF", "RUBRIC", "PLAN", "DEMO"]) {
    const template = await readFile(
      join(projectRoot, "templates", `${name}.md`),
      "utf8",
    );
    await writeFile(join(stateDir, `${name}.md`), fill(template, values), "utf8");
  }
  const capabilityPlan = await discoverCapabilities({
    root,
    answers,
    archetype,
    workflow,
  });
  await writeCapabilityArtifacts(stateDir, capabilityPlan);
  const state = await loadState();
  Object.assign(state, {
    phase: "shape",
    archetype,
    workflow: capabilityPlan.selected.workflow,
    selectedMcps: capabilityPlan.selected.mcps,
    selectedSkills: capabilityPlan.selected.skills.map((skill) => skill.name),
    selectedAgents: capabilityPlan.selected.agents,
    capabilityDecision: {
      status: "generated",
      generatedAt: capabilityPlan.generatedAt,
      discriminatorRequired: capabilityPlan.discriminator.required,
    },
    intakeAnswers: answers,
    verificationPlan: capabilityPlan.verification,
    answersCapturedAt: new Date().toISOString(),
  });
  await saveState(state);
  console.log(
    `Intake complete: archetype=${archetype}, workflow=${state.workflow}, skills=${state.selectedSkills.join(",") || "none"}, agents=${state.selectedAgents.join(",") || "none"}, MCPs=${state.selectedMcps.join(",") || "none"}`,
  );
}

async function rediscover() {
  const state = await loadState();
  if (!state.intakeAnswers) throw new Error("Run intake before rediscovery.");
  const capabilityPlan = await discoverCapabilities({
    root,
    answers: state.intakeAnswers,
    archetype: state.archetype,
    workflow: state.workflow,
  });
  await writeCapabilityArtifacts(stateDir, capabilityPlan);
  state.workflow = capabilityPlan.selected.workflow;
  state.selectedMcps = capabilityPlan.selected.mcps;
  state.selectedSkills = capabilityPlan.selected.skills.map((skill) => skill.name);
  state.selectedAgents = capabilityPlan.selected.agents;
  state.verificationPlan = capabilityPlan.verification;
  state.capabilityDecision = {
    status: "generated",
    generatedAt: capabilityPlan.generatedAt,
    discriminatorRequired: capabilityPlan.discriminator.required,
  };
  await saveState(state);
  console.log("Capability discovery refreshed.");
}

function renderArchitectureDecision(plan) {
  const alternatives = plan.hypotheses.architecture
    .filter((item) => item.id !== plan.decision.selectedArchitecture)
    .map((item) => `- ${item.id}: ${item.claim}`)
    .join("\n");
  return `# ADR-001: ${plan.decision.selectedArchitecture}

- Status: Accepted
- Date: ${plan.decision.decidedAt.slice(0, 10)}

## Context

The intake generated competing application-architecture hypotheses for this
challenge. This record captures the human-authorized discriminator result; it
does not define architecture for future challenges.

## Decision

Select \`${plan.decision.selectedArchitecture}\`.

${plan.decision.rationale}

## Evidence

${plan.decision.evidence.map((item) => `- ${item}`).join("\n")}

## Alternatives considered

${alternatives || "- No other generated alternative."}

## Dissent and residual uncertainty

${plan.decision.dissent.map((item) => `- ${item}`).join("\n") || "- None recorded."}

## Consequences

- The selected hypothesis becomes the working architecture for this challenge.
- New evidence may supersede this record through another explicit decision.
- Installation, credential, hook, deployment, and destructive actions remain
  behind their separate approval gates.
`;
}

async function recordDecision() {
  const inputIndex = args.indexOf("--input");
  if (inputIndex < 0 || !args[inputIndex + 1]) {
    throw new Error("Usage: pnpm hackathon decide --input <decision.json>");
  }
  const decision = await readJson(resolve(args[inputIndex + 1]));
  const plan = await readJson(join(stateDir, "capabilities.json"));
  const allowedArchitectures = new Set(
    plan.hypotheses.architecture.map((item) => item.id),
  );
  if (!allowedArchitectures.has(decision.selectedArchitecture)) {
    const hypothesis = decision.newHypothesis;
    if (
      !hypothesis ||
      hypothesis.id !== decision.selectedArchitecture ||
      !/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(hypothesis.id) ||
      typeof hypothesis.claim !== "string" ||
      hypothesis.claim.trim().length < 20 ||
      !Array.isArray(hypothesis.evidence) ||
      hypothesis.evidence.length === 0
    ) {
      throw new Error(
        "A novel architecture requires a slug id, a substantive claim, and evidence.",
      );
    }
    plan.hypotheses.architecture.push({
      id: hypothesis.id,
      claim: hypothesis.claim.trim(),
      evidence: hypothesis.evidence.map(String),
      origin: "challenger",
    });
  }
  if (
    typeof decision.rationale !== "string" ||
    decision.rationale.trim().length < 20
  ) {
    throw new Error("Decision rationale must contain at least 20 characters.");
  }
  if (!Array.isArray(decision.evidence) || decision.evidence.length === 0) {
    throw new Error("Decision evidence must contain at least one item.");
  }
  plan.selected.architecture = decision.selectedArchitecture;
  plan.decision = {
    selectedArchitecture: decision.selectedArchitecture,
    rationale: decision.rationale.trim(),
    evidence: decision.evidence.map(String),
    dissent: Array.isArray(decision.dissent)
      ? decision.dissent.map(String)
      : [],
    decidedAt: new Date().toISOString(),
  };
  plan.discriminator.status = "decided";
  await writeCapabilityArtifacts(stateDir, plan);
  if (plan.reviews.adr.required) {
    await writeText(
      join(stateDir, "ADR-001.md"),
      renderArchitectureDecision(plan),
    );
  }
  const state = await loadState();
  state.capabilityDecision = {
    status: "decided",
    selectedArchitecture: decision.selectedArchitecture,
    decidedAt: plan.decision.decidedAt,
  };
  await saveState(state);
  console.log(`Decision recorded: ${decision.selectedArchitecture}`);
}

async function scopeGate() {
  const required = [
    "BRIEF.md",
    "RUBRIC.md",
    "PLAN.md",
    "DEMO.md",
    "CAPABILITY_PLAN.md",
    "capabilities.json",
  ];
  const problems = [];
  for (const file of required) {
    const path = join(stateDir, file);
    if (!existsSync(path)) problems.push(`${file} is missing`);
    else if (/\{\{\w+\}\}/.test(await readFile(path, "utf8"))) {
      problems.push(`${file} still contains template placeholders`);
    }
  }
  if (!problems.length) {
    const state = await loadState();
    const plan = await readJson(join(stateDir, "capabilities.json"));
    if (
      plan.discriminator.required &&
      state.capabilityDecision?.status !== "decided"
    ) {
      problems.push(
        "The generated hypotheses require an evidence-backed discriminator decision.",
      );
    }
  }
  if (problems.length) throw new Error(problems.join("; "));
  return true;
}

async function shipGate() {
  await scopeGate();
  const state = await loadState();
  const plan = await readJson(join(stateDir, "capabilities.json"));
  const required = plan.verification?.required ?? [];
  if (!required.length) {
    throw new Error("No required verification command was discovered.");
  }
  const workspaceFingerprint = await fingerprintWorkspace(root);
  const missing = required.filter(
    (entry) =>
      !hasFreshVerificationReceipt(state, Date.now(), {
        command: entry.command,
        capabilityPlanGeneratedAt: plan.generatedAt,
        workspaceFingerprint,
      }),
  );
  if (missing.length) {
    throw new Error(
      `Missing fresh receipts for: ${missing.map((entry) => entry.command.join(" ")).join(", ")}.`,
    );
  }
  const demo = await readFile(join(stateDir, "DEMO.md"), "utf8");
  if (/Not yet known|\{\{\w+\}\}/.test(demo)) {
    throw new Error("DEMO.md still contains unknown startup or smoke details.");
  }
  return true;
}

async function runGate(name) {
  if (name === "scope") await scopeGate();
  else if (name === "ship") await shipGate();
  else throw new Error("Gate must be `scope` or `ship`.");
  console.log(`Gate ${name}: PASS`);
}

async function setPhase(name) {
  if (!phases.includes(name)) throw new Error(`Unknown phase: ${name}`);
  if (phases.indexOf(name) >= phases.indexOf("slice")) await scopeGate();
  if (name === "demo") await shipGate();
  const state = await loadState();
  state.phase = name;
  await saveState(state);
  console.log(`Phase: ${name}`);
}

async function verify() {
  const separator = args.indexOf("--");
  let verification = separator >= 0 ? args.slice(separator + 1) : args.slice(1);
  // The `verify` package script already ends in `--`, so pnpm appends a second
  // separator for the documented `pnpm verify -- <command>` form. Drop any
  // leading separators before reading the executable.
  while (verification[0] === "--") verification = verification.slice(1);
  if (!verification.length) {
    throw new Error("Usage: pnpm verify -- <command> [args]");
  }
  const [executable, ...commandArgs] = verification;
  console.log(`Running: ${verification.join(" ")}`);
  const result = spawnSync(executable, commandArgs, {
    cwd: root,
    stdio: "inherit",
    shell: process.platform === "win32",
  });
  const exitCode = result.status ?? 1;
  if (exitCode !== 0) {
    console.error(`Verification failed with exit code ${exitCode}; no receipt recorded.`);
    process.exitCode = exitCode;
    return;
  }
  const state = await loadState();
  const capabilityPlan = existsSync(join(stateDir, "capabilities.json"))
    ? await readJson(join(stateDir, "capabilities.json"))
    : null;
  const workspaceFingerprint = await fingerprintWorkspace(root);
  const receipt = {
    id: nowId(),
    command: verification,
    exitCode,
    verifiedAt: new Date().toISOString(),
    capabilityPlanGeneratedAt: capabilityPlan?.generatedAt ?? null,
    workspaceFingerprint,
  };
  await writeJson(join(stateDir, "receipts", `${receipt.id}.json`), receipt);
  state.verificationReceipts.push(receipt);
  state.phase = "verify";
  await saveState(state);
  console.log(`Verification receipt: ${receipt.id}`);
}

async function status() {
  const state = await loadState();
  console.log(`Phase: ${state.phase}`);
  console.log(`Archetype: ${state.archetype}`);
  console.log(`Workflow: ${state.workflow}`);
  console.log(`Skills: ${state.selectedSkills?.join(", ") || "none"}`);
  console.log(`Agents: ${state.selectedAgents?.join(", ") || "none"}`);
  console.log(`MCPs: ${state.selectedMcps.join(", ")}`);
  const discriminatorStatus =
    state.capabilityDecision?.status === "decided"
      ? "decided"
      : state.capabilityDecision?.discriminatorRequired
        ? "review required"
        : "auto-ranked";
  console.log(
    `Discriminator: ${discriminatorStatus}`,
  );
  console.log(
    `Canonical verification: ${state.verificationPlan?.canonical?.command?.join(" ") ?? "not discovered"}`,
  );
  console.log(`Successful receipts: ${state.verificationReceipts.length}`);
}

try {
  if (command === "init") await initialize();
  else if (command === "intake") await intake();
  else if (command === "discover") await rediscover();
  else if (command === "decide") await recordDecision();
  else if (command === "gate") await runGate(args[1]);
  else if (command === "phase") await setPhase(args[1]);
  else if (command === "verify") await verify();
  else if (command === "status") await status();
  else throw new Error(`Unknown command: ${command}`);
} catch (error) {
  console.error(`ERROR: ${error.message}`);
  process.exitCode = 1;
}
