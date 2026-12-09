import { test } from "node:test";
import assert from "node:assert/strict";
import { execFileSync, spawnSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const hook = path.join(path.dirname(fileURLToPath(import.meta.url)), "..", "plugins/agent-workflow/route/comments-hook.mjs");

function repo() {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "comments-hook-"));
  const git = (...a) => execFileSync("git", a, { cwd: dir, stdio: "pipe" });
  git("init", "-q");
  git("config", "user.name", "t");
  git("config", "user.email", "t");
  fs.writeFileSync(path.join(dir, "a.js"), "export const a = 1;\n");
  git("add", ".");
  git("commit", "-q", "-m", "init");
  return dir;
}

test("the Stop hook reports an added explanatory comment and exits 0", () => {
  const dir = repo();
  fs.writeFileSync(path.join(dir, "a.js"), "// explains the obvious\nexport const a = 2;\n");
  const r = spawnSync("node", [hook], { cwd: dir, encoding: "utf8" });
  assert.equal(r.status, 0);
  assert.match(r.stderr, /Added source comments: a\.js:1/);
});

test("the Stop hook is silent for a comment-free change and outside a repo", () => {
  const dir = repo();
  fs.writeFileSync(path.join(dir, "a.js"), "export const a = 2;\n");
  assert.equal(spawnSync("node", [hook], { cwd: dir, encoding: "utf8" }).stderr, "");
  const outside = fs.mkdtempSync(path.join(os.tmpdir(), "no-repo-"));
  const r = spawnSync("node", [hook], { cwd: outside, encoding: "utf8" });
  assert.equal(r.status, 0);
  assert.equal(r.stderr, "");
});
