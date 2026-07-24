import { createHash } from "node:crypto";
import { existsSync } from "node:fs";
import { copyFile, mkdir, readdir, readFile } from "node:fs/promises";
import { dirname, join, relative } from "node:path";
import { projectRoot } from "./lib.mjs";

const mode = process.argv[2] ?? "--check";
const source = join(projectRoot, ".agents", "skills");
const destination = join(projectRoot, ".claude", "skills");

async function files(root, current = root) {
  if (!existsSync(current)) return [];
  const entries = await readdir(current, { withFileTypes: true });
  const nested = await Promise.all(
    entries.map((entry) => {
      const path = join(current, entry.name);
      return entry.isDirectory() ? files(root, path) : relative(root, path);
    }),
  );
  return nested.flat().sort();
}

async function digest(path) {
  return createHash("sha256").update(await readFile(path)).digest("hex");
}

if (mode === "--write") {
  for (const file of await files(source)) {
    const target = join(destination, file);
    await mkdir(dirname(target), { recursive: true });
    await copyFile(join(source, file), target);
  }
}

const sourceFiles = await files(source);
const destinationFiles = await files(destination);
const problems = [];
for (const file of sourceFiles) {
  const target = join(destination, file);
  if (!existsSync(target)) problems.push(`missing mirror: ${file}`);
  else if ((await digest(join(source, file))) !== (await digest(target))) {
    problems.push(`changed mirror: ${file}`);
  }
}
for (const file of destinationFiles) {
  if (!sourceFiles.includes(file)) problems.push(`extra mirror file: ${file}`);
}

if (problems.length) {
  console.error(problems.join("\n"));
  process.exitCode = 1;
} else {
  console.log(`Skill mirror: PASS (${sourceFiles.length} files)`);
}
