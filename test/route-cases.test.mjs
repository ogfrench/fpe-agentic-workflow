import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { route } from "../plugins/agent-workflow/route/route.mjs";
import { probe } from "../plugins/agent-workflow/route/probe.mjs";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const cases = JSON.parse(fs.readFileSync(path.join(root, "plugins/agent-workflow/route/cases.json"), "utf8"));

for (const c of cases) {
  test(`route case: ${c.name}`, () => {
    const dir = fs.mkdtempSync(path.join(os.tmpdir(), "route-case-"));
    for (const [f, content] of Object.entries(c.files)) {
      fs.mkdirSync(path.dirname(path.join(dir, f)), { recursive: true });
      fs.writeFileSync(path.join(dir, f), content);
    }
    const plan = route({ text: c.prompt, ...probe(dir) });
    for (const [key, value] of Object.entries(c.expect)) assert.equal(plan[key], value, `${key} for: ${c.prompt}`);
  });
}

test("cases cover positive, shared-state, ambiguous and negative kinds", () => {
  const kinds = new Set(cases.map((c) => c.kind));
  for (const k of ["positive", "shared-state", "ambiguous", "negative"]) assert.ok(kinds.has(k), k);
});
