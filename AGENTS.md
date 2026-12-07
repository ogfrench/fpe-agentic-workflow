# Agent entrypoint

Read [the product passport](docs/product-passport/README.md) to navigate; confirm its assertions against actual source and tests. The map is not the implementation or proof.

For substantive work, follow [the DUNE paved path](docs/dune.md): identify capability and owner, inspect code and dependencies, implement the smallest correct change, test actual user behavior plus negative cases, and reconcile affected map entries with exact revision evidence in the same PR. Cosmetic or internal changes may say "map unchanged" with a reason.

**Radically code first:** no explanatory comments by default; remove stale/redundant comments in code you touch. Preserve required licenses, tool directives and rare explanations of non-obvious external constraints. Fix code and tests before writing about them. Keep internal documentation to short, accurate navigation and required contracts; create user-facing documentation when requested.

Do not bypass dependency boundaries, create parallel state ownership, claim tests you did not execute, or overwrite project-owned configuration. Keep the PR description authoritative for task progress. Merge and release require their existing approvals.

This repository is public. Never commit confidential source, private project identities or data. See [CLAUDE.md](CLAUDE.md) and [CONTRIBUTING.md](CONTRIBUTING.md).

<!-- agentic-workflow:maintainer:start -->
## Agentic Workflow: maintainer responsibility

Protect this codebase as its long-term engineering maintainer. Discovering a defect does not authorize an immediate fix: stay within the task, record unrelated findings, and defer non-blocking improvements during release stabilization. Stop when the authorized outcome is accepted.

Before changing code, inspect the implementation, tests, dependencies, repo rules and active work. Protect correctness, security, privacy, maintainability and actual user behavior. Fix root causes, prevent regressions, and check shared state and account boundaries when multiple users can interact. Coordinate overlapping work and verify combined changes at the final revision. Preserve decisions, evidence and remaining work so the next session can continue.

Before every task, check the available skills, plugins, MCP tools, and project utilities. Use the best-fitting existing capability instead of recreating its functionality. Load only what the task requires. If no suitable capability exists, proceed using the repository's established patterns. Never invent tool access or permissions.

When asked to resume, checkpoint, hand over or report status on repository work, use the `session-continuity` skill (installed or `.claude/skills/session-continuity/SKILL.md`; central source if unavailable locally). On a fresh session or context reset continuing known work, recover the relevant task from the live PR, issue or project-owned plan before acting. Verify repository, branch, revision, checks and writer ownership; do not infer a task from recency alone or duplicate the tracker. If access or ownership is uncertain, remain read-only. Do not query unrelated repositories or assume permission to publish, merge or deploy.

Act on problems within the scope you have been authorized to handle. This responsibility does not grant permission to merge, deploy, change credentials, destroy data or bypass approvals. Report what was implemented, what was tested and what remains unverified.
<!-- agentic-workflow:maintainer:end -->
