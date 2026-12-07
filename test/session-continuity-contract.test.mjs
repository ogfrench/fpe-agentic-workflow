import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const root = new URL("../", import.meta.url);
const read = (file) => readFileSync(new URL(file, root), "utf8");
const skill = "plugins/agent-workflow/skills/session-continuity/";
const contract = read("project/maintainer-contract.md").trimEnd();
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
