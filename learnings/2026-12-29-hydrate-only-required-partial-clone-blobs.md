---
date: 2026-12-29
source: a private project
tags: [git, ci, security]
status: raw
promoted_to: []
---

# A partial-clone push can need missing receiver-known blobs

**What happened.** An ordinary push from a partial clone failed while forming the transfer because a receiver-known blob was absent locally. An offline non-thin pack succeeded, but disabling thin transfer did not fix the actual push. Hydrating only the affected, previously verified source blobs resolved it without downloading the wider repository.

**Why.** A local pack simulation does not reproduce every transfer negotiation and delta-base choice. A commit can be complete enough for scoped local testing but still lack blobs needed for the chosen transfer.

**Do instead.** Keep lazy fetching disabled for restricted source. Identify the exact missing object and its approved path and revision, verify any recovered bytes against the Git object hash, and hydrate only the needed objects. Recheck the intended remote reference and use an ordinary non-force push after review. Stop on an unrelated missing object or authorization failure; do not broaden access or weaken the required gate to make a push succeed.

**Evidence.** The missing objects belonged to the changed source and lockfile inputs; exact local bytes were available. Multiple offline pack variants then succeeded, followed by the ordinary push and its required checks.
