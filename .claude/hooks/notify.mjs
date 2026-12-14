import notifier from "node-notifier";
import { readFileSync } from "node:fs";

const input = JSON.parse(readFileSync(0, "utf8"));

notifier.notify({
  title: "Claude Code",
  message: input.message || "Claude needs your attention",
  sound: true
});