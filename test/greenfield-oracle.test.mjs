import { test } from "node:test";
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import path from "node:path";

const dir = path.join(path.dirname(fileURLToPath(import.meta.url)), "..", "scripts/eval-harness");
const probe = spawnSync("python3", ["--version"]);

test("greenfield HTTP oracle accepts a reference and rejects incomplete or unsafe controls", { skip: probe.error ? "python3 unavailable" : false }, () => {
  const result = spawnSync("python3", ["-B", "-m", "unittest", "-v", "test_greenfield"], {
    cwd: dir, encoding: "utf8", timeout: 90000,
    env: Object.fromEntries(Object.entries(process.env).filter(([key]) => !key.startsWith("NODE_TEST")))
  });
  assert.equal(result.status, 0, result.stderr || String(result.error));
});
