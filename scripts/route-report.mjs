import { logPath, readLog, summarize } from "../plugins/agent-workflow/route/log.mjs";

const days = Number(process.argv.find((a) => a.startsWith("--days="))?.slice(7) ?? 7);
const file = process.env.ROUTE_LOG && process.env.ROUTE_LOG !== "off" ? process.env.ROUTE_LOG : logPath();
const entries = readLog(file);
const report = summarize(entries, Date.now() - days * 86_400_000);
if (process.argv.includes("--json")) {
  console.log(JSON.stringify(report, null, 2));
} else if (!entries.length) {
  console.log(`No route log yet at ${file ?? "(logging off)"}. It fills as prompts go through the hook.`);
} else {
  const fmt = (o) => Object.entries(o).sort((a, b) => b[1] - a[1]).map(([k, v]) => `${k} ${v}`).join(", ") || "none";
  console.log(`Route log, last ${days} days: ${report.prompts} prompts in ${report.projects} projects, median ${report.medianChars} chars`);
  for (const key of ["tier", "model", "context", "skill", "escalateTo"]) console.log(`  ${key}: ${fmt(report[key])}`);
}
