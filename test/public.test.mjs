// This repo is public: the tree carries nothing private, and the check that says so works.
import { test } from "node:test";
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import path from "node:path";
import fs from "node:fs";
import os from "node:os";
import { decode, loadRules, scan, scanBlock } from "../scripts/check-public.mjs";

const ROOT = path.resolve(import.meta.dirname, "..");
const SCRIPT = path.join(ROOT, "scripts/check-public.mjs");
const rulesFor = (repos = ["ogfrench/fpe-agentic-workflow"]) => ({ publicRepos: new Set(repos) });
// Built at runtime: written out, these would trip the check on this very file.
const join = (...parts) => parts.join("");

test("the tree carries nothing private", () => {
  execFileSync("node", [SCRIPT], { cwd: ROOT, stdio: "pipe" });
});

test("the generic rules", () => {
  const rules = rulesFor();
  assert.deepEqual(scan(`see ${join("ogf", "rench/zork-rfp-2026")}`, rules), ["a repo not in public-repos.txt"]);
  assert.deepEqual(scan(`mail ${join("jane.doe", "@", "bigcorp.com")}`, rules), ["an email address"]);
  assert.deepEqual(scan(`the box at ${join("10.0.", "4.17")}.`, rules), ["an IP address"]);
});

test("configured private repository names are literal, case-insensitive, and optional", (t) => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "public-name-scan-"));
  t.after(() => fs.rmSync(root, { recursive: true, force: true }));
  fs.writeFileSync(path.join(root, "public-repos.txt"), "ogfrench/fpe-agentic-workflow\n");
  const name = "synthetic-project.v2";
  const config = path.join(root, ".private-terms");
  assert.deepEqual(scan(name, loadRules({}, root)), []);
  fs.writeFileSync(config, "# configured names only\n  " + name + "\n");
  const rules = loadRules({}, root);
  const finding = ["a configured private repository name"];
  assert.deepEqual(scan("Use " + name.toUpperCase(), rules), finding);
  assert.deepEqual(scan("docs/" + name + "-guide.md", rules), finding);
  assert.deepEqual(scan("prefix" + name + "suffix", rules), []);
  assert.deepEqual(scan(name.replace(".", "x"), rules), []);
  assert.deepEqual(scanBlock("notes.md", name, rules), ["notes.md:1: " + finding[0]]);
  fs.writeFileSync(config, "invalid term+value\n");
  assert.throws(() => loadRules({}, root), /Invalid configured private repository name/);
});

test("configured private names in paths and text are redacted from scanner output", (t) => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "public-name-tree-"));
  t.after(() => fs.rmSync(root, { recursive: true, force: true }));
  const name = "synthetic-project.v2";
  fs.mkdirSync(path.join(root, "scripts"));
  fs.copyFileSync(SCRIPT, path.join(root, "scripts/check-public.mjs"));
  fs.writeFileSync(path.join(root, "public-repos.txt"), "ogfrench/fpe-agentic-workflow\n");
  fs.writeFileSync(path.join(root, ".private-terms"), name + "\n");
  fs.writeFileSync(path.join(root, name + "-notes.md"), "Use " + name + "\n");
  execFileSync("git", ["init", "-q"], { cwd: root, stdio: "pipe" });
  execFileSync("git", ["add", name + "-notes.md"], { cwd: root, stdio: "pipe" });
  assert.throws(() => execFileSync("node", [path.join(root, "scripts/check-public.mjs")], { cwd: root, stdio: "pipe" }), (error) => {
    const output = error.stderr.toString();
    assert.equal(error.status, 1);
    assert.match(output, /<flagged file name #1>/);
    assert.match(output, /a configured private repository name/);
    assert.ok(!output.toLowerCase().includes(name));
    return true;
  });
});

test("removing a configured private filename is permitted, but adding it or naming it in a message is not", (t) => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "public-name-commit-"));
  t.after(() => fs.rmSync(root, { recursive: true, force: true }));
  const name = "synthetic-project.v2";
  const file = name + "-notes.md";
  fs.mkdirSync(path.join(root, "scripts"));
  fs.copyFileSync(SCRIPT, path.join(root, "scripts/check-public.mjs"));
  fs.writeFileSync(path.join(root, "public-repos.txt"), "ogfrench/fpe-agentic-workflow\n");
  fs.writeFileSync(path.join(root, ".private-terms"), name + "\n");
  const git = (...args) => execFileSync("git", args, { cwd: root, stdio: "pipe" });
  git("init", "-q");
  git("config", "user.name", "Synthetic fixture");
  git("config", "user.email", "fixture@example.com");
  fs.writeFileSync(path.join(root, file), "Already tracked name.\n");
  git("add", file);
  git("commit", "-qm", "Legacy fixture");
  fs.unlinkSync(path.join(root, file));
  git("add", "-u");
  git("commit", "-qm", "Remove legacy path");
  const check = () => execFileSync("node", [path.join(root, "scripts/check-public.mjs"), "HEAD^!"], { cwd: root, stdio: "pipe" });
  assert.doesNotThrow(check);
  const rejects = (error) => {
    const output = error.stderr.toString();
    assert.equal(error.status, 1);
    assert.match(output, /a configured private repository name/);
    assert.ok(!output.toLowerCase().includes(name));
    return true;
  };
  fs.writeFileSync(path.join(root, file), "New path.\n");
  git("add", file);
  git("commit", "-qm", "Add path");
  assert.throws(check, rejects);
  git("commit", "--allow-empty", "-qm", "Mention " + name);
  assert.throws(check, rejects);
  git("mv", file, "generic-notes.md");
  git("commit", "-qm", "Rename to a generic path");
  assert.doesNotThrow(check);
  git("mv", "generic-notes.md", file);
  git("commit", "-qm", "Rename to a private path");
  assert.throws(check, rejects);
  git("mv", file, "generic-notes.md");
  git("commit", "-qm", "Restore the generic path");
  fs.writeFileSync(path.join(root, "generic-notes.md"), "Use " + name + "\n");
  git("add", "generic-notes.md");
  git("commit", "-qm", "Add private text");
  assert.throws(check, rejects);
  fs.writeFileSync(path.join(root, "generic-notes.md"), "Use the specialist product.\n");
  git("add", "generic-notes.md");
  git("commit", "-qm", "Remove private text");
  assert.doesNotThrow(check);
  const ref = name + "-branch";
  git("branch", ref);
  assert.throws(() => execFileSync("node", [path.join(root, "scripts/check-public.mjs"), "--ref", ref, "HEAD^!"], { cwd: root, stdio: "pipe" }), rejects);
});

test("GitHub's default merge message is not mistaken for a repo", () => {
  const rules = rulesFor();
  assert.deepEqual(scan(`Merge pull request #7 from ${join("ogf", "rench/some-branch")}`, rules), []);
  assert.deepEqual(scan(`see Merge pull request #7 from ${join("ogf", "rench/some-branch")} and more`, rules), ["a repo not in public-repos.txt"]);
});

test("the check lets through what is meant to be here", () => {
  const rules = rulesFor();
  for (const ok of [
    "git clone https://github.com/ogfrench/fpe-agentic-workflow.git",
    "From ogfrench/fpe-agentic-workflow.",
    "Co-Authored-By: Claude <noreply@anthropic.com>",
    "Frenchie <42068679+ogfrench@users.noreply.github.com>",
    "caveman@ogfrench",
    "write to you@example.com",
    "icon@2x.png",
    "v1.2.3, 127.0.0.1 and 192.0.2.10",
  ]) {
    assert.deepEqual(scan(ok, rules), [], ok);
  }
});

test("only the canonical Dependabot signature is exempted", () => {
  const rules = rulesFor();
  const address = join("support", "@", "github.com");
  const trailer = `Signed-off-by: dependabot[bot] <${address}>`;
  assert.deepEqual(scan(trailer, rules), []);
  for (const suspicious of [
    `Contact <${address}>`,
    `Co-Authored-By: dependabot[bot] <${address}>`,
    `Signed-off-by: another-user <${address}>`,
    `${trailer} and <${join("other", "@", "private.example.org")}>`,
  ]) {
    const expected = suspicious.includes(" and <") ? ["an email address", "an email address"] : ["an email address"];
    assert.deepEqual(scan(suspicious, rules), expected, suspicious);
  }
});

test("a UTF-16 file is read, not skipped", () => {
  const utf16 = Buffer.concat([Buffer.from([0xff, 0xfe]), Buffer.from("hello\r\n", "utf16le")]);
  assert.equal(decode(utf16).text.trim(), "hello");
  assert.equal(decode(utf16).binary, false);
});

test("public-repos.txt lists only this owner's repos", () => {
  for (const repo of loadRules({}, ROOT).publicRepos) assert.match(repo, /^ogfrench\/[a-z0-9._-]+$/);
});
