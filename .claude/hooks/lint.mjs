import { readFileSync } from "node:fs";
import { ESLint } from "eslint";
import path from "node:path";

async function main() {
  const input = JSON.parse(readFileSync(0, "utf8"));

  const filePath = input.tool_input?.file_path;

  if (!filePath) return;

  // Only lint JavaScript and TypeScript files
  const supportedExtensions = [
    ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs"
  ];

  if (!supportedExtensions.includes(path.extname(filePath))) {
    return;
  }

  const eslint = new ESLint({
    cwd: process.env.CLAUDE_PROJECT_DIR || process.cwd(),
    fix: true
  });

  const results = await eslint.lintFiles([filePath]);

  // Apply automatically fixable errors
  await ESLint.outputFixes(results);

  const formatter = await eslint.loadFormatter("stylish");
  const output = formatter.format(results);

  const hasErrors = results.some(
    result => result.errorCount > 0
  );

  if (hasErrors) {
    console.error(
      `ESLint errors detected in ${filePath}:\n${output}`
    );

    process.exitCode = 2;
    return;
  }

  console.log(`Lint passed: ${filePath}`);
}

main().catch(error => {
  console.error(`Linter hook failed: ${error.message}`);
  process.exitCode = 2;
});
