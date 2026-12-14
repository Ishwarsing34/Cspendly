import js from "@eslint/js";
import globals from "globals";
import { defineConfig, globalIgnores } from "eslint/config";

export default defineConfig([
  globalIgnores(["venv/**"]),
  {
    files: ["**/*.{js,mjs,cjs}"],
    plugins: { js },
    extends: ["js/recommended"],
  },
  {
    // Loaded with a plain <script> tag in the browser.
    files: ["static/js/**/*.js"],
    languageOptions: { sourceType: "script", globals: globals.browser },
  },
  {
    // Claude Code hooks run under Node.
    files: [".claude/hooks/**/*.mjs", "eslint.config.mjs"],
    languageOptions: { globals: globals.node },
  },
]);
