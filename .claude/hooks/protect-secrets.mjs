import { readFileSync } from "node:fs";
import path from "node:path";

const input = JSON.parse(readFileSync(0, "utf8"));
const file = input.tool_input?.file_path || "";

const name = path.basename(file).toLowerCase();

const isProtected =
  (name.startsWith(".env") && name !== ".env.example") ||
  /\.(pem|key|p12|pfx)$/.test(name) ||
  ["credentials.json", "secrets.json", "id_rsa", "id_ed25519"]
    .includes(name);

if (isProtected) {
  console.error(`Access denied: Protected file ${name}`);
  process.exit(2);
}