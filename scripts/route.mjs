import { route } from "../plugins/agent-workflow/route/route.mjs";
import { probe } from "../plugins/agent-workflow/route/probe.mjs";

const [prompt, host = "claude"] = process.argv.slice(2);
if (!prompt) {
  console.error('usage: node scripts/route.mjs "<prompt>" [claude|codex]');
  process.exit(2);
}
console.log(JSON.stringify(route({ text: prompt, ...probe(process.cwd()) }, host), null, 2));
