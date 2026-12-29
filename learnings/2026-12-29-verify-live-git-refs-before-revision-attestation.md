---
date: 2026-12-29
source: a private project
tags: [git, ci, testing]
status: raw
promoted_to: []
---

# Verify live Git references before attesting to a revision

**What happened.** Two API versions returned different values for a pull request's test-merge field, although the open pull request's head and mergeability agreed. A summary also retained an older base. Direct reference lookups and the merge commit's ordered parents and tree identified the actual current candidate.

**Why.** A metadata projection can be stale or absent without the underlying Git references changing. A previously observed commit alone does not establish that it is still the pull request's merge candidate.

**Do instead.** Pin the API version and test its actual response. Verify the current head, base and merge references and the immutable commit, ordered parents and relevant inputs against the recorded proof. Reject contradictory metadata or missing required references rather than treating an absent field as a pass. Recheck before any consequential attestation or merge; preserve the required check source and gate.

**Evidence.** Identical authorized reads with different API versions reproduced the missing field while the exact merge reference remained stable. A later exact merge tree matched the independently tested tree. No automated publication improvement is established by this observation.
