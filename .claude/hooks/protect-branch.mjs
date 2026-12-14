import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";

const input = JSON.parse(readFileSync(0, "utf8"));

let branch;

try {
  branch = execFileSync(
    "git",
    ["branch", "--show-current"],
    {
      cwd: input.cwd || process.cwd(),
      encoding: "utf8"
    }
  ).trim();
} catch {
  process.exit(0);
}

if (["main", "master", "production"].includes(branch)) {
  console.error(
    `Cannot edit files on ${branch}. ` +
    "Create a separate feature branch first."
  );

  process.exit(2);
}