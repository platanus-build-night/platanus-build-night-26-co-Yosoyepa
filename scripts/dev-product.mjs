import { spawn } from "node:child_process";

const commands = [
  ["pnpm", ["dev:api"]],
  ["pnpm", ["dev:web"]],
];

const children = commands.map(([command, args]) =>
  spawn(command, args, {
    cwd: process.cwd(),
    env: process.env,
    stdio: "inherit",
  }),
);

let stopping = false;

function stop(signal = "SIGTERM") {
  if (stopping) {
    return;
  }
  stopping = true;
  for (const child of children) {
    if (!child.killed) {
      child.kill(signal);
    }
  }
}

for (const signal of ["SIGINT", "SIGTERM"]) {
  process.on(signal, () => stop(signal));
}

for (const child of children) {
  child.on("exit", (code, signal) => {
    if (!stopping && code !== 0) {
      stop();
      process.exitCode = code ?? (signal ? 1 : 0);
    }
  });
}
