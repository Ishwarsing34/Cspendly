import { readFileSync } from "node:fs";

const input = JSON.parse(readFileSync(0, "utf8"));
const command = input.tool_input?.command || "";

const dangerousPatterns = [
  /\brm\s+-[a-z]*r[a-z]*f/i,
  /\bgit\s+reset\s+--hard\b/i,
  /\bgit\s+push\b.*--force\b/i,
  /\bgit\s+clean\s+-[a-z]*f/i,
  /\bdocker\s+system\s+prune\b/i,
  /\bdocker\s+volume\s+prune\b/i,
  /\bDROP\s+DATABASE\b/i,
  /\bTRUNCATE\s+TABLE\b/i,
  /\bterraform\s+destroy\b/i
];

if (dangerousPatterns.some(p => p.test(command))) {
  console.error(
    "Dangerous command blocked. Request manual approval."
  );

  process.exit(2);
}