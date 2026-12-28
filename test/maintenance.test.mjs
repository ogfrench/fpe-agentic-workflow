import { test } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { execFileSync } from "node:child_process";
import { loadKb, validate, ROOT } from "../lib/kb.mjs";
import { audit, formatAudit, newLearning } from "../lib/maintain.mjs";

const tmpRepo = () => {
  const t = fs.mkdtempSync(path.join(os.tmpdir(), "ccs-kb-"));
  fs.cpSync(path.join(ROOT, "kb"), path.join(t, "kb"), { recursive: true });
  fs.cpSync(path.join(ROOT, "learnings"), path.join(t, "learnings"), { recursive: true });
  // Copy all plugin skills and agents: adding a new skill must not require
  // updating a second hard-coded inventory just to validate the knowledge graph.
  fs.cpSync(path.join(ROOT, "plugins"), path.join(t, "plugins"), { recursive: true });
  for (const f of ["scripts/check-public.mjs", ".githooks/pre-push"]) {
    fs.mkdirSync(path.dirname(path.join(t, f)), { recursive: true });
    fs.cpSync(path.join(ROOT, f), path.join(t, f), { recursive: true });
  }
  return t;
};

test("kb-new scaffolds a learning that the tests refuse until it is written", () => {
  const t = tmpRepo();
  const rel = newLearning(t, "a-new-lesson", { date: "2026-10-12" });
  assert.equal(rel, path.join("learnings", "2026-10-12-a-new-lesson.md"));
  const errors = validate(loadKb(t));
  assert.ok(errors.some((e) => e.includes("2026-10-12-a-new-lesson") && e.includes("TODO")), errors.join("\n"));
  assert.throws(() => newLearning(t, "a-new-lesson", { date: "2026-10-12" }), /exists/);
  assert.throws(() => newLearning(t, "Bad Slug"), /slug/);

  const file = path.join(t, rel);
  fs.writeFileSync(file, fs.readFileSync(file, "utf8").replaceAll("TODO: ", "").replaceAll("TODO", "Done."));
  assert.deepEqual(validate(loadKb(t)), []);
});

test("the kb-new command refuses a call without a slug, and writes nothing", () => {
  const before = fs.readdirSync(path.join(ROOT, "learnings")).length;
  assert.throws(() => execFileSync("node", [path.join(ROOT, "scripts/kb-new.mjs"), "learning"], { stdio: "pipe" }), (e) => e.status === 2);
  assert.equal(fs.readdirSync(path.join(ROOT, "learnings")).length, before);
});

test("the audit finds stale nodes, old raw learnings and promotion candidates, and nothing else", () => {
  const root = tmpRepo();
  const { vocab } = loadKb(root);
  const practice = (id, last_verified, extra = {}) => ({
    id, last_verified, concern: "testing", stack: ["any"], severity: "tip",
    summary: "Synthetic practice", body: "Synthetic reason.", tokens: 10, status: "active", ...extra,
  });
  const tool = (id, last_reviewed, state = "installed") => ({
    id, last_reviewed, state, kind: "skill", summary: "Synthetic tool", where: "plugins/agent-workflow/skills/fixture", tokens: 10,
  });
  const learning = (id, date, status = "raw") => ({
    id, date, status, title: "Synthetic learning", source: "a private project", tokens: 10,
  });
  const evidence = ["old-raw", "boundary-raw"];
  const kb = {
    root, vocab,
    practices: [
      practice("old-practice", "2026-12-15", { source: "judgment" }),
      practice("boundary-practice", "2026-12-16", { derived_from: evidence }),
      practice("fresh-practice", "2026-12-27", { derived_from: evidence, implemented_by: ["fixture"] }),
      practice("marked-practice", "2026-12-15", { status: "stale", derived_from: evidence }),
    ],
    tools: [
      tool("old-tool", "2026-12-15"),
      tool("boundary-tool", "2026-12-16"),
      tool("retired-tool", "2026-12-15", "retired"),
    ],
    learnings: [
      learning("old-raw", "2027-03-31"),
      learning("boundary-raw", "2027-04-01"),
      learning("promoted-learning", "2027-03-31", "promoted"),
    ],
  };
  const clean = audit(kb, "2026-12-27");
  assert.deepEqual(clean.stalePractices, []);
  assert.deepEqual(clean.staleTools, []);
  assert.deepEqual(clean.rawLearnings, []);
  const later = audit(kb, "2027-04-15");
  assert.deepEqual(later.stalePractices, ["old-practice"]);
  assert.deepEqual(later.staleTools, ["old-tool"]);
  assert.deepEqual(later.markedStale, ["marked-practice"]);
  assert.deepEqual(later.rawLearnings, ["old-raw"]);
  assert.deepEqual(later.promotionCandidates, ["boundary-practice"]);
  assert.deepEqual(later.judgmentOnly, ["old-practice"]);
  assert.ok(Object.values(later.headroom).every((n) => n > 0), "inside every budget");

  newLearning(root, "waiting", { date: "2026-09-01" });
  assert.ok(audit(loadKb(root), "2026-10-12").rawLearnings.includes("2026-09-01-waiting"));

  const text = formatAudit(later);
  assert.match(text, /Knowledge audit, 2027-04-15/);
  assert.match(text, /Token headroom/);
});

test("the audit command prints a report and exits 0", () => {
  const out = execFileSync("node", [path.join(ROOT, "scripts/kb-audit.mjs"), "--json"], { encoding: "utf8" });
  const report = JSON.parse(out);
  assert.ok(Array.isArray(report.stalePractices) && report.headroom.index > 0);
});
