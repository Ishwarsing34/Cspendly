import { spawnSync } from "node:child_process";
import { readFileSync } from "node:fs";

const input = JSON.parse(readFileSync(0, "utf8"));

if (input.stop_hook_active) process.exit(0);

const result = spawnSync("npm test", {
  cwd: input.cwd || process.cwd(),
  shell: true,
  encoding: "utf8",
  timeout: 120000,
  env: { ...process.env, CI: "true" }
});

if (result.status !== 0) {
  console.error("Tests failed. Review these errors:");
  console.error(result.error?.message || result.stdout);
  console.error(result.stderr || "");

  process.exit(2);
}