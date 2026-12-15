import { test } from "node:test";
import assert from "node:assert/strict";
import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import { ROOT } from "../lib/kb.mjs";

const dir = path.join(ROOT, "plugins/agent-workflow/skills/humanizer");
const sha = (file) => crypto.createHash("sha256").update(fs.readFileSync(path.join(dir, file))).digest("hex");
const record = fs.readFileSync(path.join(dir, "README.md"), "utf8");
const recorded = (label) => record.match(new RegExp(`\\| ${label} \\| \`([0-9a-f]{64})\``))?.[1];

test("the vendored Humanizer matches its provenance record", () => {
  assert.equal(sha("SKILL.md"), recorded("Local `SKILL.md` sha256"));
  assert.match(record, /\| Upstream commit \| `[0-9a-f]{40}` \|/);
  assert.ok(recorded("Upstream `SKILL.md` sha256"));
});

test("the vendored Humanizer keeps its MIT license and notice", () => {
  const license = fs.readFileSync(path.join(dir, "LICENSE"), "utf8");
  assert.match(license, /MIT License/);
  assert.match(license, /Siqi Chen/);
});

test("the vendored Humanizer forbids invented facts, quotations and experiences", () => {
  const text = fs.readFileSync(path.join(dir, "SKILL.md"), "utf8");
  assert.match(text, /Never add a fact, figure, name, quotation, source or first-person experience/);
  assert.ok(!/add a fact you know to be true/.test(text));
});
