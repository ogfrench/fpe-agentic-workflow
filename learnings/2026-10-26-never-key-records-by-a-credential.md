---
date: 2026-10-26
source: a private project
tags: [security, analytics, privacy]
status: practice
promoted_to:
  - plugins/agent-workflow/skills/best-practices/security.md
---

# Do not key a stored record by a value that is also a credential

**What happened.** A usage record used an identifier that also authorized an operation. Backups and copies would have retained a live credential. Review caught this before deployment.

**Why.** An identifier may also be a credential in another part of the system; its name does not determine its security properties.

**Do instead.** Prefer an independent non-credential identifier. If deterministic linkage is required, use a keyed digest such as HMAC-SHA-256 with a secret key stored separately from the records. Plain or truncated hashes do not protect short or guessable values against enumeration. Check all consumers, logs and dumps. Plan key rotation when stable linkage matters.

**Evidence.** Review caught the issue before migration; a test confirmed the stored value did not contain the original credential. That test did not establish resistance to offline guessing. Keyed hashing is a subsequent review recommendation.
