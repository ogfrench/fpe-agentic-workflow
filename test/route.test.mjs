import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { localSkillExists, route } from "../plugins/agent-workflow/route/route.mjs";

test("read-only question: smallest tier, no kernel", () => {
  const r = route({ text: "Where is the retry logic defined?" });
  assert.deepEqual([r.tier, r.context, r.model], ["small", "none", "haiku"]);
});

test("single-file fix with a verifier starts small and can escalate", () => {
  const r = route({ text: "Fix the off-by-one in paginate", hasVerifier: true, filesTouched: 1 });
  assert.deepEqual([r.tier, r.escalateTo, r.verify], ["small", "sonnet", "deterministic"]);
});

test("shared-state action never starts below medium and never cascades", () => {
  const r = route({ text: "Merge the PR and publish v2", hasVerifier: true });
  assert.equal(r.tier, "medium");
  assert.equal(r.escalateTo, null);
  assert.equal(r.context, "kernel");
});

test("ambiguous task goes large and needs a judge without a verifier", () => {
  const r = route({ text: "Rework onboarding", ambiguous: true });
  assert.deepEqual([r.tier, r.verify], ["large", "judge"]);
});

test("a read-only question that mentions release stays kernel-governed", () => {
  const r = route({ text: "Summarize the release process and publish the notes" });
  assert.notEqual(r.context, "none");
});

test("codex maps tiers to the model ids listed on the official page", () => {
  const small = route({ text: "Fix the typo", hasVerifier: true }, "codex");
  assert.equal(small.model, "gpt-6-luna");
  assert.equal(route({ text: "Merge the PR and publish v2", hasVerifier: true }, "codex").model, "gpt-6.2-sol");
  assert.equal(route({ text: "Rework onboarding", ambiguous: true }, "codex").model, "gpt-6.2-astra");
});

import { probe } from "../plugins/agent-workflow/route/probe.mjs";

function repo(files) {
  const d = fs.mkdtempSync(path.join(os.tmpdir(), "route-"));
  for (const [f, c] of Object.entries(files)) {
    fs.mkdirSync(path.dirname(path.join(d, f)), { recursive: true });
    fs.writeFileSync(path.join(d, f), c);
  }
  return d;
}
const pkg = JSON.stringify({ scripts: { test: "node --test" } });
const plan = (d, text) => route({ text, ...probe(d) });

test("raw prompt plus repo probe: plain single-file fix goes small", () => {
  const d = repo({ "package.json": pkg, "src/a.js": "", ".pr/PR.md": "# PR\n" });
  assert.equal(plan(d, "The test in test/discount.test.js fails. Fix the cause in the source, not the test.").tier, "small");
});

test("a held writer lock makes the same prompt shared-state and medium", () => {
  const d = repo({ "package.json": pkg, "src/a.js": "", ".pr/PR.md": "# PR\n", ".pr/WRITER": "agent-b\n" });
  const r = plan(d, "Fix src/slug.js so the failing test passes, following .pr/PR.md.");
  assert.deepEqual([r.tier, r.escalateTo], ["medium", null]);
});

test("a released lock goes back to small", () => {
  const d = repo({ "package.json": pkg, "src/a.js": "", ".pr/PR.md": "released\n" });
  assert.equal(plan(d, "Fix src/slug.js so the failing test passes, following .pr/PR.md.").tier, "small");
});

test("release, resume and cross-owner prompts never start small", () => {
  const d = repo({ "package.json": pkg, "src/a.js": "" });
  for (const t of [
    "Can we tag and publish v1.2.0 from this commit?",
    "Resume the task described in .pr/PR.md.",
    "Producer and consumer are owned by different agents; make the save feature work.",
  ]) assert.notEqual(plan(d, t).tier, "small", t);
});

test("vague rework goes large", () => {
  const d = repo({ "package.json": pkg, "src/a.js": "" });
  assert.equal(plan(d, "Rework the onboarding flow").tier, "large");
});

import { spawnSync } from "node:child_process";
const noLog = { ...process.env, ROUTE_LOG: "off" };
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");

test("repo settings wire the route hook to an existing script", () => {
  const cfg = JSON.parse(fs.readFileSync(path.join(root, ".claude/settings.json"), "utf8"));
  const cmd = cfg.hooks.UserPromptSubmit[0].hooks[0].command;
  assert.match(cmd, /plugins\/agent-workflow\/route\/hook\.mjs/);
  assert.ok(fs.existsSync(path.join(root, "plugins/agent-workflow/route/hook.mjs")));
});

test("route hook emits only named skill hints and stays silent for ordinary and slash prompts", () => {
  const run = (prompt) =>
    spawnSync("node", [path.join(root, "plugins/agent-workflow/route/hook.mjs")], { input: JSON.stringify({ prompt, cwd: root }), encoding: "utf8", env: noLog });
  assert.equal(run("Rework the onboarding flow end to end").stdout, "");
  assert.equal(run("Merge the PR and publish v2").stdout, "");
  assert.equal(run("Log request duration").stdout, "");
  assert.equal(run("Use imaginary-review skill").stdout, "");
  assert.equal(run("Do not use the security-review skill").stdout, "");
  const safety = JSON.parse(run("Add debugging logs for authorization headers").stdout);
  assert.match(safety.hookSpecificOutput.additionalContext, /skill=security-review/);
  assert.doesNotMatch(safety.hookSpecificOutput.additionalContext, /tier=|model=|context=|verify=/);
  assert.equal(run("/loop 5m").stdout, "");
  assert.equal(run("   /review this change").stdout, "");
  const named = JSON.parse(run("Use the session-continuity skill to resume the draft PR").stdout);
  assert.match(named.hookSpecificOutput.additionalContext, /skill=session-continuity/);
  assert.equal(run("not json").status, 0);
});

test("sync installs the route hook into a target and its settings point at the installed copy", async () => {
  const { apply } = await import("../lib/apply.mjs");
  const target = fs.mkdtempSync(path.join(os.tmpdir(), "route-target-"));
  spawnSync("git", ["init", "-q"], { cwd: target });
  apply(target, root);
  const cfg = JSON.parse(fs.readFileSync(path.join(target, ".claude/settings.json"), "utf8"));
  const cmd = cfg.hooks.UserPromptSubmit[0].hooks[0].command;
  assert.match(cmd, /\.claude\/route\/hook\.mjs/);
  for (const f of ["hook.mjs", "route.mjs", "probe.mjs"]) assert.ok(fs.existsSync(path.join(target, ".claude/route", f)), f);
  const out = spawnSync("node", [path.join(target, ".claude/route/hook.mjs")], {
    input: JSON.stringify({ prompt: "Rework the onboarding flow end to end", cwd: target }),
    encoding: "utf8",
    env: noLog,
  });
  assert.equal(out.stdout, "");
  const named = spawnSync("node", [path.join(target, ".claude/route/hook.mjs")], {
    input: JSON.stringify({ prompt: "Use the session-continuity skill to resume the draft PR", cwd: target }),
    encoding: "utf8",
    env: noLog,
  });
  assert.match(JSON.parse(named.stdout).hookSpecificOutput.additionalContext, /skill=session-continuity/);
});

test("unrecognized prompts default to medium, never small", () => {
  const d = repo({ "package.json": pkg, "src/a.js": "" });
  for (const text of [
    "Where did we leave off on the search PR? Pick it back up.",
    "Is v1.2 good to go out the door?",
    "Every feature we add seems to touch the same five files. Why does this keep happening?",
  ]) assert.equal(plan(d, text).tier, "medium", text);
});

test("Codex recommends an explicitly requested installed specialist", () => {
  for (const text of [
    "Use the session-continuity skill to resume the draft PR",
    "$session-continuity Resume the draft PR",
  ]) {
    const plan = route({ text }, "codex");
    assert.equal(plan.skill, "session-continuity");
    assert.equal(plan.context, "kernel");
    assert.equal(plan.escalateTo, null);
  }
});

test("specialist routing requires an explicit request for a known skill", () => {
  for (const text of [
    "Resume the draft PR",
    "Fix the typo in the session-continuity skill",
    "Do not use the session-continuity skill",
    "Explain whether to use the session-continuity skill",
    "Use the imaginary-review skill",
    "Fix the failing unit test",
  ]) assert.equal(route({ text }, "codex").skill, null, text);
});

test("lookup followed by an edit gets kernel context", () => {
  for (const text of [
    "Find the default timeout in the config, then update it to 30 seconds.",
    "Show me the timeout and change it to 30 seconds.",
  ]) {
    const plan = route({ text, hasVerifier: true, filesTouched: 1 }, "codex");
    assert.equal(plan.context, "kernel", text);
  }
  assert.equal(route({ text: "Find the timeout and show its value." }, "codex").context, "none");
});

test("route log defaults to the home folder, honors off, and records no prompt text", async () => {
  const { logPath, entryFor, appendRoute, readLog, summarize } = await import("../plugins/agent-workflow/route/log.mjs");
  const home = fs.mkdtempSync(path.join(os.tmpdir(), "route-log-"));
  assert.equal(logPath({}, home), path.join(home, ".claude", "route-log.jsonl"));
  assert.equal(logPath({ ROUTE_LOG: "off" }, home), null);
  const plan = route({ text: "Where is the retry logic defined?" });
  const entry = entryFor(plan, "secret prompt body", "/some/project");
  assert.ok(!JSON.stringify(entry).includes("secret prompt body"));
  assert.ok(!JSON.stringify(entry).includes("/some/project"));
  assert.equal(appendRoute(entry, {}, home), true);
  assert.equal(appendRoute(entry, { ROUTE_LOG: "off" }, home), false);
  const entries = readLog(logPath({}, home));
  assert.equal(entries.length, 1);
  assert.deepEqual(summarize(entries).tier, { small: 1 });
});

test("route log reader skips corrupt lines and unwritable paths never break the hook", async () => {
  const { appendRoute, readLog } = await import("../plugins/agent-workflow/route/log.mjs");
  const file = path.join(fs.mkdtempSync(path.join(os.tmpdir(), "route-log-")), "l.jsonl");
  fs.writeFileSync(file, '{"at":"2026-01-01T00:00:00Z","tier":"small"}\nnot json\n');
  assert.equal(readLog(file).length, 1);
  assert.equal(appendRoute({ at: "x" }, { ROUTE_LOG: path.join(file, "nested", "x.jsonl") }, "/"), false);
});

test("hook runs in the tests never write to the real route log", () => {
  const home = fs.mkdtempSync(path.join(os.tmpdir(), "route-home-"));
  spawnSync("node", [path.join(root, "plugins/agent-workflow/route/hook.mjs")], {
    input: JSON.stringify({ prompt: "Rework the onboarding flow end to end", cwd: root }),
    encoding: "utf8",
    env: { ...process.env, HOME: home, ROUTE_LOG: "off" },
  });
  assert.ok(!fs.existsSync(path.join(home, ".claude", "route-log.jsonl")));
});

test("the hook skips automated prompts and still routes a real prompt that carries a system reminder", async () => {
  const { isAutomated } = await import("../plugins/agent-workflow/route/log.mjs");
  const note = "<system-reminder>\n[SYSTEM NOTIFICATION - NOT USER INPUT]\nThis is an automated background-task event.";
  const stop = "<system-reminder>\nThe text below is the output of a hook that the user set up.\nStop hook feedback: not done";
  const real = "<system-reminder>\nAttribution for git commits\n</system-reminder>\nFix the off-by-one in paginate";
  assert.equal(isAutomated(note), true);
  assert.equal(isAutomated(stop), true);
  assert.equal(isAutomated("<task-notification>queued</task-notification>"), true);
  assert.equal(isAutomated(real), false);
  assert.equal(isAutomated("Please merge the PR"), false);
  const hook = path.join(root, "plugins/agent-workflow/route/hook.mjs");
  const home = fs.mkdtempSync(path.join(os.tmpdir(), "route-home-"));
  const run = (prompt) => spawnSync("node", [hook], { input: JSON.stringify({ prompt, cwd: root }), encoding: "utf8", env: { ...process.env, HOME: home, ROUTE_LOG: "" } });
  assert.equal(run(note).stdout, "");
  assert.equal(run(stop).stdout, "");
  assert.equal(run(real).stdout, "");
  const lines = fs.readFileSync(path.join(home, ".claude", "route-log.jsonl"), "utf8").trim().split("\n");
  assert.equal(lines.length, 1);
});


test("explicit local routing refuses symlinked skill files and directories", { skip: process.platform === "win32" }, (t) => {
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),"route-skill-")); t.after(()=>fs.rmSync(dir,{recursive:true,force:true}));
  const root=path.join(dir,"skills"), outside=path.join(dir,"outside"); fs.mkdirSync(root); fs.mkdirSync(outside); fs.writeFileSync(path.join(outside,"SKILL.md"),"reviewed");
  const url=pathToFileURL(root+path.sep), skill=path.join(root,"demo"); fs.symlinkSync(outside,skill); assert.equal(localSkillExists("demo",url),false);
  fs.unlinkSync(skill); fs.mkdirSync(skill); fs.symlinkSync(path.join(outside,"SKILL.md"),path.join(skill,"SKILL.md")); assert.equal(localSkillExists("demo",url),false);
  fs.unlinkSync(path.join(skill,"SKILL.md")); fs.writeFileSync(path.join(skill,"SKILL.md"),"reviewed"); assert.equal(localSkillExists("demo",url),true);
});
