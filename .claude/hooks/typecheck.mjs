import { spawnSync } from "node:child_process";
import { readFileSync, existsSync } from "node:fs";
import path from "node:path";

const input = JSON.parse(readFileSync(0, "utf8"));
const cwd = input.cwd || process.cwd();

if (input.stop_hook_active) process.exit(0);

if (!existsSync(path.join(cwd, "tsconfig.json"))) {
  process.exit(0);
}

const result = spawnSync(
  process.execPath,
  ["node_modules/typescript/bin/tsc", "--noEmit"],
  { cwd, encoding: "utf8", timeout: 60000 }
);

if (result.status !== 0) {
  console.error(
    result.error?.message ||
    result.stdout + result.stderr
  );

  process.exit(2);
}