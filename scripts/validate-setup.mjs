import { existsSync } from "node:fs";
import { readFile, readdir } from "node:fs/promises";
import { join } from "node:path";
import { projectRoot } from "./lib.mjs";

const required = [
  "AGENTS.md",
  "CLAUDE.md",
  "README.md",
  "docs/UNIVERSAL_BOOTSTRAP.md",
  "package.json",
  ".mcp.json",
  ".codex/config.toml",
  "profiles/mcp/catalog.json",
  "scripts/capability-discovery.mjs",
  "scripts/hackathon.mjs",
  "scripts/doctor.mjs",
];
const problems = [];

for (const file of required) {
  if (!existsSync(join(projectRoot, file))) problems.push(`missing ${file}`);
}

for (const file of [
  "package.json",
  ".mcp.json",
  "profiles/mcp/catalog.json",
  "profiles/hooks/codex.hooks.template.json",
  "profiles/hooks/claude.settings.template.json",
]) {
  try {
    JSON.parse(await readFile(join(projectRoot, file), "utf8"));
  } catch (error) {
    problems.push(`invalid JSON ${file}: ${error.message}`);
  }
}

const claude = await readFile(join(projectRoot, "CLAUDE.md"), "utf8");
if (!claude.includes("@AGENTS.md")) problems.push("CLAUDE.md does not import AGENTS.md");

const agentsLines = (await readFile(join(projectRoot, "AGENTS.md"), "utf8")).split(
  /\r?\n/,
).length;
if (agentsLines > 200) problems.push(`AGENTS.md is ${agentsLines} lines; target <= 200`);

const vendoredSkills = new Set();
const skillsLock = join(projectRoot, "skills-lock.json");
if (existsSync(skillsLock)) {
  try {
    const lock = JSON.parse(await readFile(skillsLock, "utf8"));
    for (const name of Object.keys(lock.skills ?? {})) vendoredSkills.add(name);
  } catch (error) {
    problems.push(`invalid JSON skills-lock.json: ${error.message}`);
  }
}

for (const skill of await readdir(join(projectRoot, ".agents", "skills"))) {
  const path = join(projectRoot, ".agents", "skills", skill, "SKILL.md");
  const text = await readFile(path, "utf8");
  if (!text.startsWith("---\n") && !text.startsWith("---\r\n")) {
    problems.push(`${skill} has no YAML frontmatter`);
  }
  // The placeholder guard targets unfinished first-party skills. Vendored skill
  // text is upstream content, where "TODO" is usually part of the instructions.
  if (!vendoredSkills.has(skill) && text.includes("TODO")) {
    problems.push(`${skill} contains TODO`);
  }
}

const secretPatterns = [
  /(?:sk|ghp|github_pat)_[A-Za-z0-9_-]{16,}/,
  /AKIA[0-9A-Z]{16}/,
  /-----BEGIN (?:RSA |EC )?PRIVATE KEY-----/,
];
for (const file of [".mcp.json", ".codex/config.toml", ".env.example"]) {
  const text = await readFile(join(projectRoot, file), "utf8");
  if (secretPatterns.some((pattern) => pattern.test(text))) {
    problems.push(`possible committed secret in ${file}`);
  }
}

if (problems.length) {
  console.error(problems.join("\n"));
  process.exitCode = 1;
} else {
  console.log(`Setup validation: PASS (${required.length} required files)`);
}
