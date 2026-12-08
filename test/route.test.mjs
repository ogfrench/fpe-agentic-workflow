import test from "node:test";
import assert from "node:assert/strict";
import { route } from "../lib/route.mjs";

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
  assert.equal(r.context, "kernel+skills");
  assert.ok(r.skills.includes("release-readiness"));
});

test("ambiguous task goes large and needs a judge without a verifier", () => {
  const r = route({ text: "Rework onboarding", ambiguous: true });
  assert.deepEqual([r.tier, r.verify], ["large", "judge"]);
});

test("a read-only question that mentions release stays kernel-governed", () => {
  const r = route({ text: "Summarize the release process and publish the notes" });
  assert.notEqual(r.context, "none");
});

test("codex has no model names until read from the official page", () => {
  const r = route({ text: "Fix the typo", hasVerifier: true }, "codex");
  assert.equal(r.model, null);
  assert.ok(["small", "medium", "large"].includes(r.tier));
});
