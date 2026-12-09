import test from "node:test";
import assert from "node:assert/strict";
import { secretLoggingViolations } from "../scripts/check-secret-logging.mjs";

const diff = (line, file = "src/server.js") => `diff --git a/${file} b/${file}\n+++ b/${file}\n@@ -0,0 +1,1 @@\n+${line}\n`;

test("flags raw headers, tokens and env in log calls", () => {
  for (const l of [
    "console.log(req.headers);",
    "logger.info('auth', req.headers.authorization)",
    "console.error(process.env)",
    "print(f'token={token}')",
  ]) assert.equal(secretLoggingViolations(diff(l, l.startsWith("print") ? "a.py" : "src/server.js")).length, 1, l);
});

test("passes redacted logging, non-sensitive logging and non-source files", () => {
  for (const l of [
    "console.log(redact(req.headers));",
    "console.log('started', port);",
    "const h = req.headers;",
  ]) assert.equal(secretLoggingViolations(diff(l)).length, 0, l);
  assert.equal(secretLoggingViolations(diff("console.log(req.headers);", "README.md")).length, 0);
});

test("reports the added line number", () => {
  assert.deepEqual(secretLoggingViolations(diff("console.log(headers)")), ["src/server.js:1"]);
});

test("ignores test files, which hold the fixtures", () => {
  for (const f of ["test/a.test.mjs", "src/a.spec.ts", "tests/helper.js", "pkg/test_a.py", "scripts/eval-harness/heldout.py"]) {
    assert.equal(secretLoggingViolations(diff("console.log(req.headers);", f)).length, 0, f);
  }
});
