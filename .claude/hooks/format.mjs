import { readFileSync, writeFileSync } from "node:fs";
import prettier from "prettier";

const input = JSON.parse(readFileSync(0, "utf8"));
const file = input.tool_input?.file_path;

if (!file) process.exit(0);

const info = await prettier.getFileInfo(file);

if (info.ignored || !info.inferredParser) {
  process.exit(0);
}

const config = await prettier.resolveConfig(file);
const content = readFileSync(file, "utf8");

const formatted = await prettier.format(content, {
  ...config,
  filepath: file
});

if (formatted !== content) {
  writeFileSync(file, formatted);
}