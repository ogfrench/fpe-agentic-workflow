import { route } from "../lib/route.mjs";
import { probe } from "../lib/probe.mjs";

const [prompt, host = "claude"] = process.argv.slice(2);
if (!prompt) {
  console.error('usage: node scripts/route.mjs "<prompt>" [claude|codex]');
  process.exit(2);
}
console.log(JSON.stringify(route({ text: prompt, ...probe(process.cwd()) }, host), null, 2));
