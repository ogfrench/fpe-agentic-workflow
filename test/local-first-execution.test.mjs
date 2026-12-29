import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const root = new URL("../", import.meta.url);
const read = (file) => readFileSync(new URL(file, root), "utf8");
const skill = (name) => read(`plugins/agent-workflow/skills/${name}/SKILL.md`);

test("local preflight is selected before hosted acceptance without replacing required checks", () => {
  const cost = skill("actions-cost");
  const delivery = skill("delivery-loop");
  const strategy = skill("test-strategy");
  assert.match(cost, /local-first preflight/i);
  assert.match(cost, /references\/ci-audit\.md#local-first-preflight/);
  assert.match(delivery, /local-first preflight/i);
  assert.match(delivery, /if unavailable, use the smallest sufficient trusted alternate check; record gaps/i);
  assert.match(delivery, /keep required exact-head CI/i);
  assert.match(strategy, /local equivalent/i);
  const reference = read("plugins/agent-workflow/skills/actions-cost/references/ci-audit.md");
  for (const phrase of [
    "candidate HEAD", "base SHA", "lockfiles", "OS and architecture", "exact commands",
    "exit codes", "local equivalent", "hosted-required", "required status check",
    "No persistent self-hosted runner", "untrusted PR", "production credentials",
    "electricity", "runner-minutes", "actual billed spend",
  ]) assert.ok(reference.replace(/\s+/g, " ").toLowerCase().includes(phrase.toLowerCase()), phrase);
  assert.match(reference, /never forge or substitute/i);
});

test("local execution requires observed access, measured suitability and bounded recovery", () => {
  const delegation = skill("model-delegation");
  const host = read("docs/host-capability-standards.md");
  const continuity = skill("session-continuity");
  const recovery = read("plugins/agent-workflow/skills/session-continuity/references/recovery.md");
  assert.match(delegation, /authorized local host/i);
  assert.match(delegation, /deterministic tools/i);
  assert.match(host, /local file operation does not implicitly approve sending its content/i);
  assert.match(host, /connected host/i);
  assert.match(continuity, /local job/i);
  for (const phrase of ["job ID", "stop condition", "resource", "no second writer", "never infer completion"]) {
    assert.ok(recovery.replace(/\s+/g, " ").toLowerCase().includes(phrase.toLowerCase()), phrase);
  }
});

test("routed acceptance distinguishes runtime layout, runner eligibility and authentic checks", () => {
  const reference = read("plugins/agent-workflow/skills/actions-cost/references/ci-audit.md").replace(/\s+/g, " ");
  for (const phrase of [
    "canonical toolcache installation layout", "clean-env subprocess behavior", "exact changed source blob hashes",
    "requested labels", "advertised labels", "competing eligible job", "subset of that set",
    "untrusted PRs and public workloads", "expected check App", "exact PR head and tested merge tree",
    "queued or unmatched attempt is not evidence", "authorized hosted fallback", "verify cleanup",
  ]) assert.ok(reference.toLowerCase().includes(phrase.toLowerCase()), phrase);
});