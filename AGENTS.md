# Agent entrypoint

Read [the product passport](docs/product-passport/README.md) to navigate; confirm its assertions against actual source and tests. The map is not the implementation or proof.

For substantive work, follow [the DUNE paved path](docs/dune.md): identify capability and owner, inspect code and dependencies, implement the smallest correct change, test actual user behavior plus negative cases, and reconcile affected map entries with exact revision evidence in the same PR. Cosmetic or internal changes may say "map unchanged" with a reason.

**Radically code first:** no explanatory comments by default; remove stale/redundant comments in code you touch. Preserve required licenses, tool directives and rare explanations of non-obvious external constraints. Fix code and tests before writing about them. Keep internal documentation to short, accurate navigation and required contracts; create user-facing documentation when requested.

Do not bypass dependency boundaries, create parallel state ownership, claim tests you did not execute, or overwrite project-owned configuration. Keep the PR description authoritative for task progress. Merge and release require their existing approvals.

This repository is public. Never commit confidential source, private project identities or data. See [CLAUDE.md](CLAUDE.md) and [CONTRIBUTING.md](CONTRIBUTING.md).

<!-- agentic-workflow:standing-instructions:start -->
## Agentic Workflow: standing instructions

Work only on the requested outcome and keep changes scoped to it. Record unrelated findings; do not fix them unasked. Inspect the relevant code, tests and dependencies before editing, follow the repository's existing conventions and architecture, and fix root causes.

Verify behavior that matters and keep existing tests and safeguards. Report the patch, the commands you actually ran with their results, and anything you could not verify. Never claim a check you did not run.

Merging, deploying, releasing, destroying data and changing credentials need explicit authority. Never invent access or bypass an approval.

To resume, checkpoint, hand over or report status on repository work, use `session-continuity` (installed, `.claude/skills/session-continuity/SKILL.md`, or central source). Verify the repo, branch, revision and writer first; status stays read-only when ownership is unclear.
<!-- agentic-workflow:standing-instructions:end -->
