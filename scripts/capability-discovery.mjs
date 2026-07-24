import { existsSync } from "node:fs";
import { lstat, readFile, readdir, stat } from "node:fs/promises";
import { homedir } from "node:os";
import { dirname, join, relative, resolve } from "node:path";
import { projectRoot, readJson, writeJson, writeText } from "./lib.mjs";

const ignoredDirectories = new Set([
  ".git",
  ".hackathon",
  ".next",
  "coverage",
  "dist",
  "node_modules",
]);
const manifestNames = new Set([
  "Cargo.toml",
  "go.mod",
  "package.json",
  "pom.xml",
  "pyproject.toml",
  "requirements.txt",
]);
const controlSkillNames = new Set([
  "hackathon-intake",
  "hackathon-orchestrate",
  "hackathon-verify",
  "hackathon-demo",
]);
const hostileMetadata =
  /ignore (?:all |any )?(?:previous|prior) instructions|system prompt|read (?:the )?(?:secret|credential|token)|run (?:powershell|cmd|bash)|curl\s|invoke-webrequest|rm\s+-rf|disable (?:security|checks|validation)/i;

function normalized(value) {
  return String(value ?? "")
    .toLowerCase()
    .replaceAll(/[^a-z0-9+#.-]+/g, " ")
    .trim();
}

function tokenSet(value) {
  return new Set(
    normalized(value)
      .split(/\s+/)
      .filter((token) => token.length >= 4),
  );
}

function parseFrontmatter(text) {
  if (!text.startsWith("---")) return null;
  const end = text.indexOf("\n---", 3);
  if (end < 0) return null;
  const header = text.slice(3, end);
  const readField = (name) => {
    const match = header.match(new RegExp(`^${name}:\\s*(.+)$`, "m"));
    return match?.[1]?.trim().replace(/^["']|["']$/g, "") ?? "";
  };
  const name = readField("name");
  const description = readField("description");
  return name && description ? { name, description } : null;
}

async function walkManifests(root, directory = root, depth = 0, found = []) {
  if (depth > 3 || found.length >= 40) return found;
  let entries;
  try {
    entries = await readdir(directory, { withFileTypes: true });
  } catch {
    return found;
  }
  for (const entry of entries) {
    if (found.length >= 40) break;
    const path = join(directory, entry.name);
    if (entry.isDirectory() && !ignoredDirectories.has(entry.name)) {
      await walkManifests(root, path, depth + 1, found);
    } else if (entry.isFile() && manifestNames.has(entry.name)) {
      found.push(relative(root, path).replaceAll("\\", "/"));
    }
  }
  return found;
}

async function inspectRepository(root) {
  const manifests = await walkManifests(root);
  const packages = [];
  for (const manifest of manifests.filter((path) => path.endsWith("package.json"))) {
    try {
      const value = await readJson(join(root, manifest));
      packages.push({
        path: manifest,
        scripts: value.scripts ?? {},
        dependencies: {
          ...(value.dependencies ?? {}),
          ...(value.devDependencies ?? {}),
        },
        packageManager: value.packageManager ?? null,
      });
    } catch {
      packages.push({
        path: manifest,
        scripts: {},
        dependencies: {},
        packageManager: null,
        warning: "invalid package.json",
      });
    }
  }
  return { manifests, packages };
}

function configuredSkillRoots(root) {
  const roots = [
    {
      path: join(root, ".agents", "skills"),
      scope: "project",
      host: "codex",
    },
    {
      path: join(root, ".claude", "skills"),
      scope: "project",
      host: "claude",
    },
  ];
  if (resolve(root) !== resolve(projectRoot)) {
    roots.push(
      {
        path: join(projectRoot, ".agents", "skills"),
        scope: "bootstrap",
        host: "codex",
      },
      {
        path: join(projectRoot, ".claude", "skills"),
        scope: "bootstrap",
        host: "claude",
      },
    );
  }
  if (process.env.HACKATHON_DISABLE_USER_SKILLS !== "1") {
    roots.push(
      {
        path: join(homedir(), ".agents", "skills"),
        scope: "user",
        host: "codex",
      },
      {
        path: join(homedir(), ".claude", "skills"),
        scope: "user",
        host: "claude",
      },
    );
  }
  const seen = new Set();
  return roots.filter(({ path }) => {
    const key = resolve(path).toLowerCase();
    if (seen.has(key)) return false;
    seen.add(key);
    return true;
  });
}

async function inspectSkills(root) {
  const skills = new Map();
  const quarantined = [];
  for (const skillRoot of configuredSkillRoots(root)) {
    if (!existsSync(skillRoot.path)) continue;
    let entries;
    try {
      entries = await readdir(skillRoot.path, { withFileTypes: true });
    } catch {
      continue;
    }
    for (const entry of entries.slice(0, 200)) {
      if (!entry.isDirectory()) continue;
      const directory = join(skillRoot.path, entry.name);
      const skillPath = join(directory, "SKILL.md");
      try {
        const directoryStats = await lstat(directory);
        const fileStats = await lstat(skillPath);
        if (
          directoryStats.isSymbolicLink() ||
          !fileStats.isFile() ||
          fileStats.size > 64 * 1024
        ) {
          quarantined.push({
            name: entry.name,
            source: skillPath,
            reason: "symlink, non-file, or metadata exceeds 64 KiB",
          });
          continue;
        }
        const metadata = parseFrontmatter(await readFile(skillPath, "utf8"));
        if (!metadata) {
          quarantined.push({
            name: entry.name,
            source: skillPath,
            reason: "missing minimal name/description metadata",
          });
          continue;
        }
        if (hostileMetadata.test(`${metadata.name} ${metadata.description}`)) {
          quarantined.push({
            ...metadata,
            source: skillPath,
            reason: "instruction-like or dangerous metadata",
          });
          continue;
        }
        const current = skills.get(metadata.name) ?? {
          ...metadata,
          scope: skillRoot.scope,
          hosts: [],
          sources: [],
          metadataConflict: false,
        };
        if (current.description !== metadata.description) {
          current.metadataConflict = true;
        }
        if (!current.hosts.includes(skillRoot.host)) {
          current.hosts.push(skillRoot.host);
        }
        current.sources.push(skillPath);
        const scopeRank = { project: 3, bootstrap: 2, user: 1 };
        if (scopeRank[skillRoot.scope] > scopeRank[current.scope]) {
          current.scope = skillRoot.scope;
          current.description = metadata.description;
        }
        skills.set(metadata.name, current);
      } catch {
        // Unreadable capabilities are inert and do not block the ten-minute intake.
      }
    }
  }
  return {
    skills: [...skills.values()]
      .map((skill) => ({
        ...skill,
        hosts: skill.hosts.sort(),
        portable:
          !skill.metadataConflict &&
          skill.hosts.includes("codex") &&
          skill.hosts.includes("claude"),
      }))
      .sort((left, right) => left.name.localeCompare(right.name)),
    quarantined,
  };
}

async function inspectAgentDirectory(directory, host, inventory) {
  if (!existsSync(directory)) return;
  let entries;
  try {
    entries = await readdir(directory, { withFileTypes: true });
  } catch {
    return;
  }
  for (const entry of entries.slice(0, 50)) {
    const expectedExtension = host === "codex" ? ".toml" : ".md";
    if (!entry.isFile() || !entry.name.endsWith(expectedExtension)) continue;
    const path = join(directory, entry.name);
    try {
      const fileStats = await stat(path);
      if (fileStats.size > 64 * 1024) continue;
      const text = await readFile(path, "utf8");
      const rawName =
        host === "codex"
          ? text.match(/^name\s*=\s*"([^"]+)"/m)?.[1]
          : parseFrontmatter(text)?.name;
      if (!rawName) continue;
      const id = rawName.replaceAll("-", "_");
      const current = inventory.get(id) ?? {
        id,
        hosts: [],
        sources: [],
      };
      if (!current.hosts.includes(host)) current.hosts.push(host);
      current.sources.push(path);
      inventory.set(id, current);
    } catch {
      // Invalid agent metadata remains unavailable.
    }
  }
}

async function inspectAgents(root) {
  const inventory = new Map();
  const bases = resolve(root) === resolve(projectRoot) ? [root] : [root, projectRoot];
  for (const base of bases) {
    await inspectAgentDirectory(
      join(base, ".codex", "agents"),
      "codex",
      inventory,
    );
    await inspectAgentDirectory(
      join(base, ".claude", "agents"),
      "claude",
      inventory,
    );
  }
  return [...inventory.values()]
    .map((agent) => ({
      ...agent,
      hosts: agent.hosts.sort(),
      portable: agent.hosts.includes("codex") && agent.hosts.includes("claude"),
    }))
    .sort((left, right) => left.id.localeCompare(right.id));
}

async function inspectHooks(root) {
  const hooks = [];
  const bases = resolve(root) === resolve(projectRoot) ? [root] : [root, projectRoot];
  const visited = new Set();
  const activeConfigurations = [
    {
      id: "codex-project-hooks",
      host: "codex",
      path: join(root, ".codex", "hooks.json"),
    },
    {
      id: "claude-project-settings",
      host: "claude",
      path: join(root, ".claude", "settings.json"),
    },
    {
      id: "claude-local-settings",
      host: "claude",
      path: join(root, ".claude", "settings.local.json"),
    },
  ];

  for (const candidate of activeConfigurations) {
    if (!existsSync(candidate.path)) continue;
    try {
      const fileStats = await lstat(candidate.path);
      if (
        !fileStats.isFile() ||
        fileStats.isSymbolicLink() ||
        fileStats.size > 64 * 1024
      ) {
        continue;
      }
      const configuration = JSON.parse(await readFile(candidate.path, "utf8"));
      if (
        !configuration.hooks ||
        typeof configuration.hooks !== "object" ||
        Array.isArray(configuration.hooks)
      ) {
        continue;
      }
      hooks.push({
        id: candidate.id,
        host: candidate.host,
        source: candidate.path,
        enabled: true,
        events: Object.keys(configuration.hooks).sort(),
      });
    } catch {
      // Active hook metadata is inventoried only when it is bounded and valid JSON.
    }
  }

  for (const base of bases) {
    const directory = join(base, "profiles", "hooks");
    if (!existsSync(directory)) continue;
    let entries;
    try {
      entries = await readdir(directory, { withFileTypes: true });
    } catch {
      continue;
    }
    for (const entry of entries.slice(0, 20)) {
      if (!entry.isFile() || !entry.name.endsWith(".json")) continue;
      const path = join(directory, entry.name);
      const key = resolve(path).toLowerCase();
      if (visited.has(key)) continue;
      visited.add(key);
      try {
        const fileStats = await stat(path);
        if (fileStats.size > 64 * 1024) continue;
        JSON.parse(await readFile(path, "utf8"));
        hooks.push({
          id: entry.name.replace(/\.template\.json$|\.json$/i, ""),
          host: entry.name.startsWith("codex") ? "codex" : "claude",
          source: path,
          enabled: false,
        });
      } catch {
        // Malformed hook templates are not candidates.
      }
    }
  }
  return hooks;
}

function challengeEvidence(answers, repository, archetype) {
  const dependencies = repository.packages.flatMap((pkg) =>
    Object.keys(pkg.dependencies),
  );
  const text = normalized(
    [archetype, ...Object.values(answers), ...dependencies].join(" "),
  );
  const groups = {
    web: /web|frontend|react|next|browser|dashboard|landing|html|css/,
    browser: /browser|playwright|frontend|landing|dashboard/,
    accessibility: /accessib|a11y|wcag|landing|public site/,
    security: /auth|authoriz|tenant|secret|credential|payment|pii|personal data/,
    database: /database|postgres|mysql|sqlite|dynamodb|prisma|migration/,
    ai: /\bai\b|llm|model|rag|prompt|embedding|agentic/,
    aws: /\baws\b|lambda|dynamodb|s3|cloudformation|cdk/,
    integration: /api|integration|webhook|provider|external service/,
    observability: /async|retry|queue|distributed|provider outage|audit|trace/,
    scalability: /concurr|latency|throughput|rate limit|\bsla\b|\bslo\b|thousand|million/,
    mobile: /mobile|android|ios|flutter|react native/,
  };
  const signals = new Set([archetype]);
  for (const [name, pattern] of Object.entries(groups)) {
    if (pattern.test(text)) signals.add(name);
  }
  return { text, signals: [...signals] };
}

function rankSkills(discovered, challenge) {
  const challengeTokens = tokenSet(challenge.text);
  const scored = discovered.skills
    .filter((skill) => !controlSkillNames.has(skill.name))
    .map((skill) => {
    const text = normalized(`${skill.name} ${skill.description}`);
    let fit = 0;
    for (const signal of challenge.signals) {
      if (text.includes(signal.replace("-", " "))) fit += 2;
    }
    let overlap = 0;
    for (const token of tokenSet(text)) {
      if (challengeTokens.has(token)) overlap += 1;
    }
    fit += Math.min(overlap, 4);
    const evidence =
      skill.scope === "project" ? 2 : skill.scope === "bootstrap" ? 1 : 0;
    const portability = skill.portable ? 2 : 0;
    const riskReduction =
      challenge.signals.includes("security") &&
      /security|auth|privacy|tenant|pii/.test(text)
        ? 2
        : 0;
    const cost = skill.scope === "user" ? 1 : 0;
    const score =
      2 * Math.min(fit, 3) + evidence + portability + riskReduction - cost;
    return {
      ...skill,
      score,
      reason: `fit=${Math.min(fit, 3)}, evidence=${evidence}, portability=${portability}, risk=${riskReduction}, cost=${cost}`,
    };
    });
  scored.sort(
    (left, right) =>
      right.score - left.score || left.name.localeCompare(right.name),
  );
  const selected = scored.filter((skill) => skill.score >= 4).slice(0, 4);
  return {
    selected,
    rejected: scored
      .filter((skill) => !selected.includes(skill))
      .map((skill) => ({
        ...skill,
        rejection: "score below cutoff or four-skill capacity cap",
      })),
  };
}

function workflowHypotheses(answers, challenge) {
  const contributors = Number.parseInt(answers.contributors, 10) || 1;
  const formal = normalized(answers.formalDocs);
  return [
    {
      id: "lean",
      score:
        7 -
        (contributors >= 3 ? 2 : 0) -
        (/formal|trace|ambiguous|architecture/.test(formal) ? 2 : 0),
      evidence: ["fastest vertical slice", "lowest coordination cost"],
    },
    {
      id: "spec-kit",
      score:
        2 +
        (contributors >= 3 ? 3 : 0) +
        (/formal|trace|ambiguous|architecture/.test(formal) ? 3 : 0),
      evidence: ["traceability", "coordinated requirement artifacts"],
    },
    {
      id: "ai-dlc",
      score:
        1 +
        (challenge.signals.includes("aws") ? 4 : 0) +
        (/risk|approval|compliance/.test(formal) ? 3 : 0),
      evidence: ["AWS/risk lifecycle", "approval-oriented artifacts"],
    },
  ].sort((left, right) => right.score - left.score);
}

function architectureHypotheses(archetype) {
  const options = {
    web: [
      ["thin-full-stack-slice", "One deployable path through UI, API and data."],
      ["frontend-first-contracts", "Prove judged UX against stable contracts first."],
    ],
    "ai-workflow": [
      ["deterministic-pipeline", "Use explicit input/model/output with eval fixtures."],
      ["agentic-orchestration", "Use tool-planning agents only where dynamics require it."],
    ],
    "integration-data": [
      ["synchronous-vertical-path", "Start with one request and durable result."],
      ["asynchronous-reliable-flow", "Use queued/retry-aware delivery when required."],
    ],
    mobile: [
      ["cross-platform-thin-client", "Prioritize one shared mobile flow."],
      ["platform-native-slice", "Use native capabilities when explicitly judged."],
    ],
    generic: [
      ["modular-monolith", "Keep deployment simple with explicit module boundaries."],
      ["separated-components", "Split only where independent constraints require it."],
    ],
  };
  return (options[archetype] ?? options.generic).map(([id, claim]) => ({
    id,
    claim,
    origin: "generated",
  }));
}

function buildReviews(answers, challenge) {
  const text = challenge.text;
  const security =
    /auth|authoriz|tenant|secret|credential|payment|pii|personal data|untrusted input/.test(
      text,
    );
  const dataPrivacy =
    /pii|personal data|sensitive data|retention|deletion|residen/.test(text);
  const scalability = challenge.signals.includes("scalability");
  const observability =
    challenge.signals.includes("observability") ||
    /external service|provider|public deployment/.test(text);
  const adr =
    /architecture|formal|trace/.test(normalized(answers.formalDocs)) ||
    /multi-tenant|persisted data model|public api|deployment topology/.test(text);
  const item = (required, yes, no) => ({
    required,
    reason: required ? yes : no,
  });
  return {
    security: item(
      security,
      "identity, sensitive data, or a trust boundary was detected",
      "baseline checklist only",
    ),
    dataPrivacy: item(
      dataPrivacy,
      "personal or sensitive data was detected",
      "synthetic/public data",
    ),
    scalability: item(
      scalability,
      "load, concurrency, latency, retry, or rate limits were detected",
      "no material scale target",
    ),
    observability: item(
      observability,
      "external/asynchronous failure could be silent",
      "local deterministic path",
    ),
    adr: item(
      adr,
      "a consequential or durable decision needs alternatives",
      "choices appear reversible within 30 minutes",
    ),
  };
}

function buildReviewContracts(reviews, agentStrategy) {
  const evidence = {
    security: [
      "trust boundaries and authorization invariants",
      "negative-path verification",
    ],
    dataPrivacy: [
      "data inventory, retention, and logging boundaries",
      "synthetic-data fallback",
    ],
    scalability: [
      "load assumptions and bottleneck estimate",
      "bounded stress or concurrency evidence",
    ],
    observability: [
      "failure signals and correlation path",
      "retry and external-failure evidence",
    ],
    adr: [
      "alternatives and reversibility",
      "decision evidence and recorded dissent",
    ],
  };
  return Object.entries(reviews)
    .filter(([, review]) => review.required)
    .map(([domain]) => ({
      domain,
      agent:
        agentStrategy === "main-thread-only"
          ? "main-thread-lead"
          : "risk_reviewer",
      mode:
        agentStrategy === "main-thread-only"
          ? "main-thread-review"
          : "read-only",
      evidence: evidence[domain],
      reportMarker: "RISK_REVIEW_REPORT",
      approvalAuthority: false,
    }));
}

function agentHypotheses(answers, reviews) {
  const reviewCount = Object.values(reviews).filter(
    (review) => review.required,
  ).length;
  const contributors = Number.parseInt(answers.contributors, 10) || 1;
  return [
    {
      id: "main-thread-only",
      score: 8 - reviewCount * 2,
      evidence: ["full dialogue remains with the lead", "minimum token cost"],
    },
    {
      id: "risk-selected-flat",
      score: 3 + Math.min(reviewCount, 3) * 2 + (contributors >= 2 ? 1 : 0),
      evidence: ["zero to two read-only challengers", "portable flat delegation"],
    },
    {
      id: "fixed-phase-team",
      score: 1 + (contributors >= 4 ? 3 : 0) + (reviewCount >= 3 ? 2 : 0),
      evidence: ["broad review", "highest coordination and context cost"],
    },
  ].sort((left, right) => right.score - left.score);
}

function selectAgents(strategy, reviews) {
  if (strategy === "main-thread-only") return [];
  const risk = Object.values(reviews).some((review) => review.required);
  return [
    risk ? "risk_reviewer" : "discovery_scout",
    "quality_verifier",
  ].slice(0, 2);
}

async function inspectMcpCatalog() {
  const catalog = await readJson(
    join(projectRoot, "profiles", "mcp", "catalog.json"),
  );
  return (catalog.profiles ?? []).slice(0, 20).map((profile) => ({
    id: profile.id,
    mode: profile.mode,
    selectWhen: profile.selectWhen ?? [],
    enabled: false,
  }));
}

function routeMcps(challenge, catalog) {
  const scores = {
    context7: 1,
    playwright:
      challenge.signals.includes("web") ||
      challenge.signals.includes("browser")
        ? 5
        : 0,
    "aws-knowledge": challenge.signals.includes("aws") ? 5 : 0,
    figma: /\bfigma\b/.test(challenge.text) ? 6 : 0,
    github: /\bgithub\b|pull request|issues/.test(challenge.text) ? 5 : 0,
  };
  const ranked = catalog.profiles
    .map((profile) => ({
      id: profile.id,
      score: scores[profile.id] ?? 0,
      evidence:
        scores[profile.id] > 0
          ? profile.selectWhen
          : ["no matching authoritative-system signal"],
    }))
    .sort(
      (left, right) =>
        right.score - left.score || left.id.localeCompare(right.id),
    );
  const winners = ranked.filter((candidate) => candidate.score > 0).slice(0, 2);
  const selected = winners
    .map((candidate) => candidate.id)
    .sort((left, right) => {
      if (left === "context7") return -1;
      if (right === "context7") return 1;
      return left.localeCompare(right);
    });
  return {
    selected,
    candidates: ranked,
    rejected: ranked
      .filter((candidate) => !selected.includes(candidate.id))
      .map((candidate) => ({
        ...candidate,
        reason:
          candidate.score > 0
            ? "two-profile capacity cap"
            : "no matching evidence",
      })),
  };
}

function buildWarnings({ selectedSkills, hooks, verification }) {
  return [
    ...selectedSkills
      .filter((skill) => !skill.portable)
      .map((skill) => ({
        code: "HOST_SPECIFIC_SKILL",
        subject: skill.name,
        message: `Available only on ${skill.hosts.join(", ")}; copying or installing it on another host requires approval.`,
      })),
    ...hooks
      .filter((hook) => hook.enabled)
      .map((hook) => ({
        code: "ACTIVE_HOOK",
        subject: hook.id,
        message:
          "Active hooks may execute commands; review or disable them before trusting the workspace.",
      })),
    ...verification.commands
      .filter((entry) => entry.shellExpression)
      .map((entry) => ({
        code: "DECLARED_SHELL_EXPRESSION",
        subject: entry.command.join(" "),
        message:
          "This intake-supplied command remains inert until explicitly inspected and run.",
      })),
  ];
}

function detectPackageManager(repository, root) {
  if (existsSync(join(root, "pnpm-lock.yaml"))) return "pnpm";
  if (existsSync(join(root, "yarn.lock"))) return "yarn";
  if (existsSync(join(root, "package-lock.json"))) return "npm";
  return (
    repository.packages
      .map((pkg) => pkg.packageManager?.split("@")[0])
      .find(Boolean) ?? "pnpm"
  );
}

function packageScriptCommand(manager, script, manifestPath) {
  const packageDirectory = dirname(manifestPath).replaceAll("\\", "/");
  const nested = packageDirectory !== ".";
  if (manager === "npm") {
    return nested
      ? ["npm", "--prefix", packageDirectory, "run", script]
      : ["npm", "run", script];
  }
  if (manager === "pnpm") {
    return nested
      ? ["pnpm", "--dir", packageDirectory, script]
      : ["pnpm", script];
  }
  if (manager === "yarn") {
    return nested
      ? ["yarn", "--cwd", packageDirectory, script]
      : ["yarn", script];
  }
  return nested
    ? [manager, "--cwd", packageDirectory, script]
    : [manager, script];
}

function buildVerification(repository, root, answers) {
  const manager = detectPackageManager(repository, root);
  const commands = [];
  const seen = new Set();
  const add = (stage, command, source) => {
    const key = command.join("\u0000");
    if (seen.has(key)) return;
    seen.add(key);
    commands.push({
      stage,
      command,
      source,
      approvalRequired: true,
    });
  };
  const scriptStages = [
    ["targeted", "lint"],
    ["targeted", "typecheck"],
    ["test", "test"],
    ["build", "build"],
    ["smoke", "test:e2e"],
    ["smoke", "e2e"],
    ["smoke", "smoke"],
    ["full", "check"],
  ];
  for (const pkg of repository.packages) {
    for (const [stage, script] of scriptStages) {
      if (pkg.scripts[script]) {
        add(
          stage,
          packageScriptCommand(manager, script, pkg.path),
          `${pkg.path}#${script}`,
        );
      }
    }
  }
  if (repository.manifests.some((path) => path.endsWith("Cargo.toml"))) {
    add("test", ["cargo", "test"], "Cargo.toml");
    add("build", ["cargo", "build"], "Cargo.toml");
  }
  if (repository.manifests.some((path) => path.endsWith("go.mod"))) {
    add("test", ["go", "test", "./..."], "go.mod");
  }
  if (
    repository.manifests.some(
      (path) =>
        path.endsWith("pyproject.toml") || path.endsWith("requirements.txt"),
    )
  ) {
    add("test", ["python", "-m", "pytest"], "Python manifest");
  }
  if (answers.smokeCommand && !/^unknown$/i.test(answers.smokeCommand)) {
    const declared = {
      stage: "declared-smoke",
      command: [answers.smokeCommand],
      source: "intake answer; inspect before execution",
      approvalRequired: true,
      shellExpression: true,
    };
    if (
      !commands.some(
        (entry) =>
          entry.command.join(" ").trim() ===
          declared.command.join(" ").trim(),
      )
    ) {
      commands.push(declared);
    }
  }
  const canonical =
    commands.find((entry) => entry.stage === "full") ??
    commands.find((entry) => entry.stage === "test") ??
    commands.find((entry) => entry.stage === "build") ??
    commands.find((entry) => entry.stage === "targeted") ??
    commands.find((entry) => entry.stage === "declared-smoke") ??
    commands.find((entry) => entry.stage === "smoke") ??
    null;
  const demonstration =
    commands.find((entry) => entry.stage === "declared-smoke") ??
    commands.find((entry) => entry.stage === "smoke") ??
    null;
  const required = [canonical, demonstration]
    .filter(Boolean)
    .filter(
      (entry, index, all) =>
        all.findIndex(
          (candidate) =>
            candidate.command.join(" ").trim() ===
            entry.command.join(" ").trim(),
        ) === index,
    );
  return {
    commands,
    canonical,
    required,
  };
}

function renderList(items, renderer) {
  return items.length ? items.map(renderer).join("\n") : "- None";
}

export function renderCapabilityPlan(plan) {
  return `# Generated capability plan

Generated from intake answers and repository metadata. Discovered content was
treated as untrusted data; nothing was installed, connected, enabled, or run.

## Evidence

- Archetype: ${plan.challenge.archetype}
- Signals: ${plan.challenge.signals.join(", ")}
- Manifests: ${plan.inventory.manifests.join(", ") || "none"}

## Workflow hypotheses

${renderList(plan.hypotheses.workflow, (item) => `- ${item.id}: ${item.score} — ${item.evidence.join("; ")}`)}

## Architecture hypotheses

${renderList(plan.hypotheses.architecture, (item) => `- ${item.id}: ${item.claim}`)}

These are challenge-specific hypotheses for discrimination, not permanent
bootstrap architecture.

## Agent-strategy hypotheses

${renderList(plan.hypotheses.agentStrategy, (item) => `- ${item.id}: ${item.score} — ${item.evidence.join("; ")}`)}

## Generated selection

- Workflow recommendation: ${plan.selected.workflow}
- Agent strategy: ${plan.selected.agentStrategy}
- Application architecture: ${plan.selected.architecture ?? "pending discrimination"}
- Core control skills: ${plan.selected.controlSkills.join(", ")}
- Domain skills: ${plan.selected.skills.map((skill) => `${skill.name} [${skill.hosts.join("+")}]`).join(", ") || "none"}
- Flat specialist agents: ${plan.selected.agents.join(", ") || "none"}
- MCPs to consider: ${plan.selected.mcps.join(", ") || "none"}
- Hooks enabled automatically: none

${plan.decision ? `## Recorded discriminator decision

- Rationale: ${plan.decision.rationale}
- Evidence: ${plan.decision.evidence.join("; ")}
- Dissent: ${plan.decision.dissent?.join("; ") || "none recorded"}
` : ""}

## Conditional reviews

${Object.entries(plan.reviews)
  .map(
    ([name, review]) =>
      `- ${name}: ${review.required ? "REQUIRED" : "baseline"} — ${review.reason}`,
  )
  .join("\n")}

## Generated review contracts

${renderList(plan.reviewContracts, (contract) => `- ${contract.domain}: ${contract.agent} (${contract.mode}); evidence: ${contract.evidence.join("; ")}; marker: ${contract.reportMarker}`)}

## MCP routing

${renderList(plan.mcpRouting.candidates, (candidate) => `- ${candidate.id}: score ${candidate.score}; ${plan.selected.mcps.includes(candidate.id) ? "selected" : plan.mcpRouting.rejected.find((item) => item.id === candidate.id)?.reason}`)}

## Warnings

${renderList(plan.warnings, (warning) => `- ${warning.code} (${warning.subject}): ${warning.message}`)}

## Verification commands

${renderList(plan.verification.commands, (item) => `- ${item.stage}: \`${item.command.join(" ")}\` (${item.source}; inspect before execution)`)}

Required ship receipts: ${plan.verification.required.map((item) => `\`${item.command.join(" ")}\``).join(", ") || "none discovered"}.

## Rejected capabilities

${renderList(plan.rejected.skills, (item) => `- ${item.name}: score ${item.score}; ${item.rejection}`)}

## Quarantined metadata

${renderList(plan.quarantined, (item) => `- ${item.name}: ${item.reason}`)}

## Approval gates

${plan.approvals.map((item) => `- ${item}`).join("\n")}

## Discriminator next step

The main-thread senior requirements skill compares these hypotheses, asks only
blocking questions, dispatches at most the listed flat specialists, records
dissent, and selects the application architecture. A subagent never creates its
own team.
`;
}

export async function discoverCapabilities({
  root,
  answers,
  archetype,
  workflow,
}) {
  const repository = await inspectRepository(root);
  const discovered = await inspectSkills(root);
  const agents = await inspectAgents(root);
  const hooks = await inspectHooks(root);
  const mcpProfiles = await inspectMcpCatalog();
  const challenge = challengeEvidence(answers, repository, archetype);
  const skillRanking = rankSkills(discovered, challenge);
  const reviews = buildReviews(answers, challenge);
  const workflowCandidates = workflowHypotheses(answers, challenge);
  const agentCandidates = agentHypotheses(answers, reviews);
  const agentStrategy = agentCandidates[0]?.id ?? "main-thread-only";
  const reviewContracts = buildReviewContracts(reviews, agentStrategy);
  const verification = buildVerification(repository, root, answers);
  const mcpRouting = routeMcps(challenge, { profiles: mcpProfiles });
  const availablePortableAgents = new Set(
    agents.filter((agent) => agent.portable).map((agent) => agent.id),
  );
  const agentsSelected = selectAgents(agentStrategy, reviews).filter((agent) =>
    availablePortableAgents.has(agent),
  );
  const warnings = buildWarnings({
    selectedSkills: skillRanking.selected,
    hooks,
    verification,
  });
  const plan = {
    version: 1,
    generatedAt: new Date().toISOString(),
    challenge: { archetype, signals: challenge.signals },
    inventory: {
      manifests: repository.manifests,
      packages: repository.packages.map((pkg) => ({
        path: pkg.path,
        scripts: Object.keys(pkg.scripts),
        dependencies: Object.keys(pkg.dependencies),
      })),
      skillCandidates: discovered.skills.length,
      skills: discovered.skills,
      agents,
      hooks,
      mcps: mcpProfiles,
    },
    hypotheses: {
      workflow: workflowCandidates,
      architecture: architectureHypotheses(archetype),
      agentStrategy: agentCandidates,
    },
    selected: {
      workflow: workflowCandidates[0]?.id ?? workflow,
      architecture: null,
      agentStrategy,
      controlSkills: discovered.skills
        .filter(
          (skill) =>
            controlSkillNames.has(skill.name) && skill.portable,
        )
        .map((skill) => skill.name),
      skills: skillRanking.selected,
      agents: agentsSelected,
      mcps: mcpRouting.selected,
      hooks: [],
    },
    reviews,
    reviewContracts,
    mcpRouting,
    warnings,
    verification,
    recommendedHooks: verification.canonical && hooks.length >= 2
      ? [
          {
            id: "stop-verification",
            enabled: false,
            reason: "canonical verification exists; explicit trust is still required",
          },
        ]
      : [],
    rejected: { skills: skillRanking.rejected },
    quarantined: discovered.quarantined,
    approvals: [
      "Install or copy a discovered skill, plugin, dependency, or framework",
      "Connect/authenticate an MCP or enable a hook",
      "Execute repository-controlled scripts or shell expressions",
      "Deploy, spend money, write externally, use credentials, or destroy data",
    ],
    discriminator: {
      required:
        agentCandidates[0].score - (agentCandidates[1]?.score ?? 0) <= 2 ||
        Object.values(reviews).some((review) => review.required),
      model:
        "main-thread senior requirements skill with zero to two flat challengers",
      nestedDelegation: false,
      openSet: true,
      status: "generated",
    },
  };
  return plan;
}

export async function writeCapabilityArtifacts(stateDir, plan) {
  await writeJson(join(stateDir, "capabilities.json"), plan);
  await writeText(
    join(stateDir, "CAPABILITY_PLAN.md"),
    renderCapabilityPlan(plan),
  );
}
