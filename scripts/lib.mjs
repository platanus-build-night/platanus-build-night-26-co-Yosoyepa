import {
  lstat,
  mkdir,
  readFile,
  readdir,
  rename,
  writeFile,
} from "node:fs/promises";
import { createHash } from "node:crypto";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

export const projectRoot = resolve(
  dirname(fileURLToPath(import.meta.url)),
  "..",
);

export async function readJson(path) {
  return JSON.parse(await readFile(path, "utf8"));
}

export async function writeJson(path, value) {
  await writeText(path, `${JSON.stringify(value, null, 2)}\n`);
}

export async function writeText(path, value) {
  await mkdir(dirname(path), { recursive: true });
  const temporary = `${path}.${process.pid}.tmp`;
  await writeFile(temporary, value, "utf8");
  await rename(temporary, path);
}

export function parseRoot(args) {
  const rootIndex = args.indexOf("--root");
  if (rootIndex === -1) {
    return { root: process.cwd(), args };
  }
  const root = args[rootIndex + 1];
  if (!root) {
    throw new Error("--root requires a directory");
  }
  return {
    root: resolve(root),
    args: [...args.slice(0, rootIndex), ...args.slice(rootIndex + 2)],
  };
}

export function nowId() {
  return new Date().toISOString().replaceAll(":", "-").replaceAll(".", "-");
}

export async function fingerprintWorkspace(root) {
  const ignored = new Set([
    ".git",
    ".hackathon",
    ".next",
    ".pnpm-store",
    "coverage",
    "dist",
    "node_modules",
  ]);
  const hash = createHash("sha256");
  let fileCount = 0;
  let contentBytes = 0;
  const maximumFiles = 5000;
  const maximumContentBytes = 64 * 1024 * 1024;

  async function visit(directory, relativeDirectory = "", depth = 0) {
    if (depth > 10) return;
    const entries = (await readdir(directory, { withFileTypes: true })).sort(
      (left, right) => left.name.localeCompare(right.name),
    );
    for (const entry of entries) {
      if (entry.isSymbolicLink() || ignored.has(entry.name)) continue;
      const relativePath = relativeDirectory
        ? `${relativeDirectory}/${entry.name}`
        : entry.name;
      const absolutePath = resolve(directory, entry.name);
      if (entry.isDirectory()) {
        await visit(absolutePath, relativePath, depth + 1);
        continue;
      }
      if (!entry.isFile()) continue;
      fileCount += 1;
      if (fileCount > maximumFiles) {
        throw new Error(
          `Workspace fingerprint exceeds ${maximumFiles} files after exclusions.`,
        );
      }
      const fileStats = await lstat(absolutePath);
      hash.update(relativePath);
      hash.update("\0");
      if (contentBytes + fileStats.size <= maximumContentBytes) {
        hash.update(await readFile(absolutePath));
        contentBytes += fileStats.size;
      } else {
        hash.update(
          `metadata:${fileStats.size}:${fileStats.mtimeMs}`,
        );
      }
      hash.update("\0");
    }
  }

  await visit(resolve(root));
  return hash.digest("hex");
}

export const verificationMaxAgeMs = 2 * 60 * 60 * 1000;

export function hasFreshVerificationReceipt(
  state,
  now = Date.now(),
  criteria = {},
) {
  return state.verificationReceipts?.some((receipt) => {
    const verifiedAt = Date.parse(receipt.verifiedAt);
    const age = now - verifiedAt;
    return (
      receipt.exitCode === 0 &&
      Number.isFinite(verifiedAt) &&
      age >= 0 &&
      age <= verificationMaxAgeMs &&
      (!criteria.command ||
        receipt.command?.join("\u0000") === criteria.command.join("\u0000")) &&
      (!criteria.capabilityPlanGeneratedAt ||
        receipt.capabilityPlanGeneratedAt ===
          criteria.capabilityPlanGeneratedAt) &&
      (!criteria.workspaceFingerprint ||
        receipt.workspaceFingerprint === criteria.workspaceFingerprint)
    );
  }) ?? false;
}
