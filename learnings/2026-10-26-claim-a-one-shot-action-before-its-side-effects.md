---
date: 2026-10-26
source: a private project
tags: [concurrency, api, idempotency]
status: practice
promoted_to:
  - plugins/agent-workflow/skills/best-practices/data-and-concurrency.md
---

# Claim a one-shot action atomically before its side effects, and answer a retry with the first result

**What happened.** A repeated request created multiple successor records and redirected consumers inconsistently.

**Why.** Eligibility checks stayed true after the first success. They did not establish whether the action had already run.

**Do instead.** Atomically claim the action before any side effect. Return the recorded result for a completed action and reject or defer a concurrent retry. Keep the pending claim valid throughout execution; if using a lease, prevent an expired owner from continuing. Release only when no side effect occurred; reconcile partial failures before retrying.

**Evidence.** A repeated-request test originally produced distinct results and, after the fix, returned the same result twice with one side effect. Lease expiry and partial failure handling are additional review recommendations, not outcomes of that test.
