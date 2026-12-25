import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const root = new URL("../", import.meta.url);
const read = (file) => readFileSync(new URL(file, root), "utf8");
const skill = "plugins/agent-workflow/skills/session-continuity/";
const contract = read("project/standing-instructions.md").trimEnd();
const recovery = read(skill + "references/recovery.md");

test("fresh-session recovery is discoverable from both canonical entrypoints", () => {
  assert.match(contract, /resume, checkpoint, hand over or report status/);
  assert.match(contract, /\.claude\/skills\/session-continuity\/SKILL\.md/);
  for (const entry of ["AGENTS.md", "CLAUDE.md"]) {
    assert.ok(read(entry).includes(contract));
  }
  assert.match(read(skill + "SKILL.md"), /references\/recovery\.md/);
});

test("recovery preserves scope, single tracker and read-only boundaries", () => {
  const entrypoint = read(skill + "SKILL.md").split("## Where state lives")[0].replace(/\s+/g, " ");
  assert.match(entrypoint, /Commit authorship, a request to resume and tool permission do not establish ownership/);
  assert.match(entrypoint, /handoff is unconfirmed, report stale proof and blockers in the reply only/);
  assert.match(entrypoint, /verified transfer before editing files, reopening checklist items or posting tracker comments/);
  for (const phrase of ["Never choose", "An inaccessible record is unknown",
    "A PR body is not an atomic lock", "remain read-only",
    "A resume request is not fresh permission", "status request",
    "cannot inspect a previous local worktree"]) {
    assert.ok(recovery.replace(/\s+/g, " ").includes(phrase), phrase);
  }
  assert.match(recovery, /PR description\s+remains the live execution record/);
  assert.match(recovery, /stale in read-only status or discovery; reopen them in the\s+owning tracker only when writes are authorized/);
});

test("recovery evaluation definitions cover fresh, ambiguous, competing writer, status and missing access", () => {
  for (const kind of ["fresh", "ambiguous", "writer", "status", "no-access"]) {
    const dir = "plugins/agent-workflow/evals/session-recovery-" + kind + "/";
    assert.match(read(dir + "prompt.md"), /allowed_tools: \[Skill\]/);
    assert.match(read(dir + "graders/quality.md"), /PASS.*FAIL/s);
    assert.match(read(dir + "graders/skill-used.md"), /session-continuity/);
  }
});

test("coordination guidance preserves one tracker, bounded events and actual consumer proof", () => {
  const events = recovery.replace(/\s+/g, " ");
  const progress = read(skill + "references/pr-progress.md").replace(/\s+/g, " ");
  const workers = read("plugins/agent-workflow/skills/model-delegation/references/conflict-aware-parallelism.md");
  const shipping = read("plugins/agent-workflow/skills/delivery-loop/references/native-shipping.md").replace(/\s+/g, " ");
  for (const phrase of ["hints, not fresh authority", "Ignore duplicate or stale events", "remain read-only", "Never claim an automatic wakeup is configured without evidence"]) assert.ok(events.includes(phrase), phrase);
  for (const phrase of ["Only the designated tracker owner", "worker report is a claim", "Workers cannot grant release authorization"]) assert.ok(progress.includes(phrase), phrase);
  for (const phrase of ["base SHA", "writable paths", "budget and stop condition", "rather than requiring fixed spec, build and test agents"]) assert.ok(workers.includes(phrase), phrase);
  for (const phrase of ["dogfood before release", "An unavailable host is an explicit proof gap", "A failed required journey blocks release", "when risk or policy warrants it"]) assert.ok(shipping.includes(phrase), phrase);
  for (const id of ["session-recovery-event-stale", "agent-coordination-worker-report", "release-dogfood-unavailable"]) {
    const dir = "plugins/agent-workflow/evals/" + id + "/";
    assert.match(read(dir + "prompt.md"), /allowed_tools: \[Skill\]/);
    assert.match(read(dir + "graders/quality.md"), /PASS.*FAIL/s);
  }
});


test("the live PR is a legible orchestration snapshot, not an accumulating log", () => {
  const progress = read(skill + "references/pr-progress.md").replace(/\s+/g, " ");
  const template = read(".github/pull_request_template.md");
  const rule = read("user/rules/pr-progress.md");
  const entry = read(skill + "SKILL.md");
  for (const text of [read(skill + "references/pr-progress.md"), template]) {
    const headings = ["## Current coordination", "## Execution checklist", "## Evidence"];
    const positions = headings.map((heading) => text.indexOf(heading));
    assert.ok(positions.every((position) => position >= 0), "required headings are present");
    assert.ok(positions[0] < positions[1] && positions[0] < positions[2], "current coordination comes first");
    assert.match(text, /writer/i);
    assert.match(text, /next action|Next: /i);
    assert.match(text, /blockers/i);
  }
  for (const phrase of ["Replace stale status in place", "preserving significant decisions", "Keep unresolved blockers visible", "not an atomic lock or a chronological diary", "not competing PR edits"]) assert.ok(progress.includes(phrase), phrase);
  assert.match(rule, /Replace stale PR status; link retained proof and name the current writer/);
  assert.match(entry, /shared execution and orchestration record/);
  const grader = read("plugins/agent-workflow/evals/agent-coordination-worker-report/graders/quality.md");
  assert.match(grader, /without hiding the missing combined check/);
});
