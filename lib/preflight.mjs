import fs from "node:fs";
import path from "node:path";

const ROUTE_GLOB = ".claude/route/**";
const KNIP_CONFIGS = ["knip.json", "knip.jsonc", ".knip.json", ".knip.jsonc"];
const OTHER_KNIP_CONFIGS = ["knip.ts", "knip.js", "knip.mjs", "knip.config.ts", "knip.config.js", ".knip.ts", ".knip.js"];

const read = (file) => (fs.existsSync(file) ? fs.readFileSync(file, "utf8") : "");

function usesKnip(target) {
  if (OTHER_KNIP_CONFIGS.some((f) => fs.existsSync(path.join(target, f)))) return true;
  if (KNIP_CONFIGS.some((f) => fs.existsSync(path.join(target, f)))) return true;
  if (/"knip"\s*:/.test(read(path.join(target, "package.json")))) return true;
  const workflows = path.join(target, ".github/workflows");
  if (!fs.existsSync(workflows)) return false;
  return fs.readdirSync(workflows).some((f) => /\bknip\b/.test(read(path.join(workflows, f))));
}

export function ignoreRouteInKnip(target) {
  const found = KNIP_CONFIGS.find((f) => fs.existsSync(path.join(target, f)));
  if (!found) {
    return usesKnip(target)
      ? { status: "manual", message: `knip runs here but its config is not JSON: add "${ROUTE_GLOB}" to its ignore list` }
      : { status: "none" };
  }
  const file = path.join(target, found);
  const text = read(file);
  if (text.includes(ROUTE_GLOB) || text.includes('".claude/**"')) return { status: "covered", path: found };
  if (fs.lstatSync(file).isSymbolicLink()) {
    return { status: "manual", message: `${found} is a symlink: add "${ROUTE_GLOB}" to the ignore list of the file it points to` };
  }
  const opening = /"ignore"\s*:\s*\[(?=[ \t]*(\r?\n)?)/;
  if (!opening.test(text)) {
    return { status: "manual", message: `${found} has no ignore list: add "${ROUTE_GLOB}" to it` };
  }
  const indent = text.match(/^([ \t]*)"ignore"\s*:/m)?.[1] ?? "  ";
  const empty = /("ignore"\s*:\s*\[)\s*\]/;
  const next = empty.test(text) ? text.replace(empty, `$1"${ROUTE_GLOB}"]`) : text.replace(opening, (m) => `${m}\n${indent}  "${ROUTE_GLOB}",`).replace(
    new RegExp(`("${ROUTE_GLOB.replace(/[*.]/g, "\\$&")}",)[ \\t]*(?=[^\\s\\]])`),
    `$1\n${indent}  `,
  );
  fs.writeFileSync(file, next);
  return { status: "patched", path: found };
}
