import { test } from "node:test";
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import path from "node:path";

const dir = path.join(path.dirname(fileURLToPath(import.meta.url)), "..", "scripts/eval-harness");
const probe = spawnSync("python3", ["--version"]);

test("narrow component study plans are offline and review controls have verified outcomes", { skip: probe.error ? "python3 unavailable" : false }, () => {
  const r = spawnSync("python3", ["-B", "-m", "unittest", "-v", "test_component_plan"], { cwd: dir, encoding: "utf8", env: Object.fromEntries(Object.entries(process.env).filter(([k]) => !k.startsWith("NODE_TEST"))) });
  assert.equal(r.status, 0, r.stderr);
});

test("every eval fixture grader passes good, fails bad and fails untouched", { skip: probe.error ? "python3 unavailable" : false }, () => {
  const r = spawnSync("python3", ["-B", "-c", "import harness,heldout,skillval;harness.validate()"], { cwd: dir, encoding: "utf8", env: Object.fromEntries(Object.entries(process.env).filter(([k]) => !k.startsWith("NODE_TEST"))) });
  assert.equal(r.status, 0, r.stderr);
  assert.match(r.stdout, /PHASE0 OK/);
});

test("execution observations preserve private evidence and distinguish unknowns", { skip: process.platform !== "linux" ? "Linux evaluation host required" : probe.error ? "python3 unavailable" : false }, () => {
  const r = spawnSync("python3", ["-B", "-m", "unittest", "-v", "test_execution_observations"], { cwd: dir, encoding: "utf8" });
  assert.equal(r.status, 0, r.stderr);
});
