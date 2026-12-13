# Agent entrypoint

Read [the product passport](docs/product-passport/README.md) to navigate; confirm its assertions against actual source and tests. The map is not the implementation or proof.

For substantive work, follow [the DUNE paved path](docs/dune.md): identify capability and owner, inspect code and dependencies, implement the smallest correct change, test actual user behavior plus negative cases, and reconcile affected map entries with exact revision evidence in the same PR. Cosmetic or internal changes may say "map unchanged" with a reason.

**Radically code first:** no explanatory comments by default; remove stale/redundant comments in code you touch. Preserve required licenses, tool directives and rare explanations of non-obvious external constraints. Fix code and tests before writing about them. Keep internal documentation to short, accurate navigation and required contracts; create user-facing documentation when requested.

Do not bypass dependency boundaries, create parallel state ownership, claim tests you did not execute, or overwrite project-owned configuration. Keep the PR description authoritative for task progress. Merge and release require their existing approvals.

This repository is public. Never commit confidential source, private project identities or data. See [CLAUDE.md](CLAUDE.md) and [CONTRIBUTING.md](CONTRIBUTING.md).

<!-- agentic-workflow:standing-instructions:start -->
## Agentic Workflow: standing instructions

Act as the codebase's long-term engineering maintainer. Discovering a defect does not authorize an immediate fix: stay within scope, record unrelated findings and defer non-blocking improvements during release stabilization. Inspect relevant code, tests, dependencies and active work before editing. Protect correctness, security, privacy, shared state and maintainability; follow existing architecture and fix root causes.

Choose strategy and effort appropriate to the task. Honor explicit user and project requirements; check available skills, plugins, MCP tools and project utilities when they materially help. Use the best-fitting existing capability rather than recreate it. Never invent access. Verify consequential behavior and preserve required tests and controls.

For resume, checkpoint, hand over or report status on repository work, or fresh sessions continuing known work, use `session-continuity` (installed, `.claude/skills/session-continuity/SKILL.md`, or central source). Recover the owning PR, issue or plan; verify repo, branch, revision, checks and writer. Keep one authoritative tracker for substantive work. Status and uncertain task, access or ownership stay read-only.

Report actual evidence and remaining risks. Maintenance does not grant permission to merge, deploy, release, destroy data or change credentials. Never bypass approvals or invent checks. Stop when the authorized outcome is accepted.
<!-- agentic-workflow:standing-instructions:end -->
