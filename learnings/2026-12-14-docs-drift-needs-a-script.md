---
date: 2026-12-14
source: a private project
tags: [docs, drift, agents]
status: raw
promoted_to: []
---

# Instruction and README drift needs a deterministic check, not a reviewer

**What happened.** A read-only scan of five plugin repos found five doc claims that no longer matched the code: a README release line behind the manifest version, an edition marked owner-only while the marketplace still listed it, a hook message pointing to a directory that does not exist, a count of checks that disagreed with the check directory, and a skill that promised more formats than the build served. None was caught by tests or review.

**Why.** Docs are edited by hand, and no check compares a path, command, version or count in a doc with the tree. A model reviewer can find these, but only when asked, and it costs tokens each time. Outside sources describe the same pattern: static checks for dead paths and commands, change-coupling rules, and a diff-driven agent that only proposes a docs PR. Those sources are practitioner posts and early tools, so treat them as weak evidence.

**Do instead.** Run a model-free check on every PR: links and backticked paths exist, documented `npm run` scripts exist, and a "latest release" line matches the manifest. List deliberate exceptions in a file. Add a docs agent only after that, scoped to proposing a PR for one diff, and prove it with routing cases first.

**Evidence.** `scripts/check-doc-drift.mjs` with `test/doc-drift.test.mjs`. Run against five repos, it flagged the one release-line mismatch it can detect and no false positives; the other four defect types need checks it does not have yet.
