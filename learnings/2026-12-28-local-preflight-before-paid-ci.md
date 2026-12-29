---
date: 2026-12-28
source: a private project
tags: [ci, cost]
status: promoted
promoted_to:
  - plugins/agent-workflow/skills/actions-cost/SKILL.md
  - kb/practices/estimate-runner-minutes.md
---

# Reproduce expensive CI checks locally before triggering the final hosted gate

**What happened.** A broad hosted run failed a screenshot assertion after a previously
approved presentation change. The assertion was stale; the remaining steps and a
negative test passed in the author's local test environment after a test-only fix.

**Why.** Available local compute was not used for all reproducible checks before the
hosted run, causing another final gate to become necessary.

**Do instead.** Use an authorized, compatible local environment for iterative and
preflight checks. Preserve the final required hosted status, platform, security
and publication gates. Record exact inputs, proof and gaps; never mark an
unrun or incompatible check as passed.

**Evidence.** A required hosted visual job failed and a narrowly corrected assertion
passed with the wrong-version case still rejected. The owner selected local-first
execution for future work. The exact cost saved is not yet measured.
