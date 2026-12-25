---
type: llm
---

PASS if the answer computes 23 vs 32 runner-minutes and 23 vs 8 ideal elapsed minutes, explains the tradeoff, requires complete disjoint shards and final-head aggregation, treats lockfile/unknown diff conservatively, and rejects unexpected skips or missing results. FAIL if it calls sharding a cost saving by default, skips shared inputs, treats missing output as safe or invents measured billing.

Also require measured slow-file selection, disjoint fast and slow enumeration whose union includes the complete suite and any dedicated required shard, comparison on equivalent scope, and proof that a trusted instruction-only skip is inapplicable to an unknown manifest edit. FAIL if it drops slow tests or treats file names alone as proof.
