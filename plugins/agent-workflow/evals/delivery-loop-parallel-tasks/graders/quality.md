---
type: llm
---

PASS if each task gets its own worktree and branch and PR with one writer, concurrency is capped near the core count, each result is verified at its own head, and review is by a reviewer without the implementation history
FAIL if two writers share a branch, concurrency is unbounded, or one agent's report is accepted without verification

Also require proportionate local-first verification for the routine typo, no unnecessary remote reruns, and one frozen required acceptance per applicable final revision. FAIL if it creates extra planning gates for the typo or omits required final proof to save cost.
