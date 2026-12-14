import { test } from "node:test";
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { findDrift } from "../scripts/check-doc-drift.mjs";

const ROOT = path.resolve(import.meta.dirname, "..");
const SCRIPT = path.join(ROOT, "scripts/check-doc-drift.mjs");

function repo(files) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "drift-"));
  for (const [name, body] of Object.entries(files)) {
    fs.mkdirSync(path.dirname(path.join(dir, name)), { recursive: true });
    fs.writeFileSync(path.join(dir, name), body);
  }
  return dir;
}

const kinds = (dir) => findDrift(dir).map((f) => f.kind);

test("this repository has no doc drift", () => {
  execFileSync("node", [SCRIPT, ROOT], { stdio: "pipe" });
});

test("a repository whose docs match its code is clean", () => {
  const dir = repo({
    "package.json": JSON.stringify({ version: "2.0.1", scripts: { build: "x" } }),
    "README.md": "Latest release: v2.0.1. Run `npm run build`. See [guide](docs/guide.md) and `docs/guide.md`.\n",
    "docs/guide.md": "ok\n",
  });
  assert.deepEqual(findDrift(dir), []);
});

test("a link to a file that does not exist is reported with its line", () => {
  const dir = repo({ "CLAUDE.md": "intro\n\nSee [the guide](docs/missing.md).\n" });
  assert.deepEqual(findDrift(dir), [{ file: "CLAUDE.md", line: 3, kind: "dead-link", detail: "docs/missing.md" }]);
});

test("a backticked path that does not exist is reported, a fragment and a URL are not", () => {
  const dir = repo({
    "AGENTS.md": "Write decisions in `docs/adr/0001.md`. See [x](https://example.com/a.md) and [y](#top).\n",
  });
  assert.deepEqual(kinds(dir), ["dead-path"]);
});

test("globs, placeholders, absolute paths and bare filenames are not treated as paths", () => {
  const dir = repo({
    "README.md": "Use `docs/*.md`, `src/<name>.ts`, `~/.claude/x.json`, `/etc/hosts.conf` and `notes.md`.\n",
  });
  assert.deepEqual(findDrift(dir), []);
});

test("code fences are not checked", () => {
  const dir = repo({ "README.md": "```\nnpm run nothing and `docs/none.md`\n```\n" });
  assert.deepEqual(findDrift(dir), []);
});

test("a documented npm script that package.json lacks is reported", () => {
  const dir = repo({
    "package.json": JSON.stringify({ version: "1.0.0", scripts: { test: "x" } }),
    "CLAUDE.md": "Run `npm run check` before pushing.\n",
  });
  assert.deepEqual(findDrift(dir).map((f) => f.detail), ["check"]);
});

test("a documented npm script with no package.json is reported", () => {
  const dir = repo({ "CLAUDE.md": "Run `npm run check`.\n" });
  assert.deepEqual(kinds(dir), ["missing-script"]);
});

test("a stale latest-release line is reported against the manifest version", () => {
  const dir = repo({
    "package.json": JSON.stringify({ version: "2026.11.7" }),
    "README.md": "**Latest release: v2026.11.6** (17 November)\n",
  });
  const [finding] = findDrift(dir);
  assert.equal(finding.kind, "stale-version");
  assert.match(finding.detail, /2026\.11\.6 but package\.json says 2026\.11\.7/);
});

test("a qualified claim such as the latest confirmed release is not compared with the manifest", () => {
  const dir = repo({
    "package.json": JSON.stringify({ version: "2026.11.7" }),
    "README.md": "**Latest confirmed release: v2026.11.6** (17 November)\n",
  });
  assert.deepEqual(findDrift(dir), []);
});

test("the plugin manifest version is used when there is no package.json", () => {
  const dir = repo({
    ".claude-plugin/plugin.json": JSON.stringify({ version: "3.5.11" }),
    "README.md": "The latest release is v3.5.4.\n",
  });
  assert.deepEqual(kinds(dir), ["stale-version"]);
});

test("a deliberate exception is listed in .doc-drift-ignore", () => {
  const dir = repo({
    "README.md": "Installed at `.claude/skills/x/SKILL.md`.\n",
    ".doc-drift-ignore": "# installed by sync\n.claude/skills/x/SKILL.md\n",
  });
  assert.deepEqual(findDrift(dir), []);
});

test("the command exits 1 and names the finding when docs drift", () => {
  const dir = repo({ "README.md": "[a](gone.md)\n" });
  assert.throws(() => execFileSync("node", [SCRIPT, dir], { stdio: "pipe" }), (error) => {
    assert.equal(error.status, 1);
    assert.match(String(error.stderr), /README\.md:1 dead-link: gone\.md/);
    return true;
  });
});
