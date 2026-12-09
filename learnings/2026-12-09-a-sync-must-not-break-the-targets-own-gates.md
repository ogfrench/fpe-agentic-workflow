---
date: 2026-12-09
source: a private project
tags: [sync, ci, tooling]
status: promoted
promoted_to:
  - lib/preflight.mjs
---

# A sync must not break the target's own gates

**What happened.** A shared setup was copied into seven repos. In one, the dead-code check failed on the new hook scripts, which nothing imports because the host runs them. In another, a hand edit had dropped the start marker of the managed block, so the sync could not apply at all.

**Why.** The sync treated every target as a folder to copy into. Targets have their own gates, and files that a host runs rather than imports look unused to a dead-code linter.

**Do instead.** Check the target before opening the PR. Where a fix is mechanical and safe, apply it in the sync (add the hook folder to the linter's ignore list). Where it is not, print the exact edit. Fail with a clear message when the managed markers are broken.

**Evidence.** `ignoreRouteInKnip` in `lib/preflight.mjs`, with two tests in `test/apply.test.mjs`.
