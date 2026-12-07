# fpe-agentic-workflow

My Claude Code setup (skills, plugins, hooks, MCP servers, settings) and a living record of
what working with Claude has taught me. The README explains the setup and the sync. This
file is how to keep the knowledge part alive.

## This repo is public: a hard rule

Everything here is readable by anyone: files, history, commit messages, file names and CI
logs. None of it may contain:

- a client's name, a project codename, or a real brand used as an example
- anything from a private repo, including its name: a repo's name can name a client
- an employer's confidential work, or text copied from a confidential document
- secrets, tokens, internal hostnames, IPs, email addresses or people's names

Write the lesson so it stands on its own: "a quiz app's image job", not the client's product;
"a running-shoe brand", not the brand. If a lesson cannot be told without the confidential
part, it stays out. A learning's `source` is a repo listed in `public-repos.txt`, or
"a private project" with no other detail.

**Enforced, not just written.** `scripts/check-public.mjs` runs before every push (the
`.githooks/pre-push` hook), in `node --test`, and in CI. It catches repos not in
`public-repos.txt`, email addresses and IPs. It cannot know a client's name, so reading your
own diff for names is part of the job. Run the check yourself before committing. In a fresh
clone, enable the hook first: `git config core.hooksPath .githooks`.
If the check fails, fix the text; never loosen the check to get a commit through.

Removing a leak from the files does not remove it from history. Say so, and ask before
rewriting `main`.

## How knowledge moves here

To find something, start at `kb/INDEX.md`, then `grep -i <term> kb/index.jsonl`, then open the
one card you need. Do not read the whole tree.

```
learning (raw) -> practice (curated) -> promoted (a skill, agent, hook, command, plugin...) -> retired
```

- **A learning** is one dated note in `learnings/`: what happened, why, what to do instead,
  and the evidence. Raw, cheap to write, never synced to other repos. Template and statuses
  in `learnings/README.md`.
- **A practice** is a curated rule, one node file in `kb/practices/`: a one-line summary, the
  reason, and edges to the learnings it came from. `node scripts/build-kb.mjs` generates the
  rest: the topic files of the `best-practices` skill (synced into every repo and installed
  on the laptop), the per-stack bundles, `kb/index.jsonl` and `kb/INDEX.md`. Never edit
  generated files; edit the node and rebuild.
- **A tool** is a node in `kb/tools/` for each installed plugin, skill and agent: what it is
  and when to reach for it. A promotion adds one. `node --test` fails if one is missing.
- **A stack tag** on a practice (`kb/_vocab.json`) decides which repos get it. Use `any`
  unless the lesson holds on one stack alone.
- **A promotion** turns a practice into something Claude runs or loads by itself. The ladder
  below says which.

The `learning-loop` skill does the capturing, curating, promoting and harvesting. Use it.

## The promotion ladder

Pick the lightest form that does the job.

| Promote to | When | Lives in |
| --- | --- | --- |
| **A line in one repo's CLAUDE.md** | It only holds in that repo | that repo |
| **A practice** | It holds across repos, and was seen twice, or once at a high cost | `kb/practices/<id>.md` |
| **A skill** | It is a procedure with steps, triggered by a kind of task, longer than a few lines | `plugins/<plugin>/skills/<name>/` |
| **A hook** | It must always hold and a script can check it (a scan before a push) | `project/settings.json` |
| **A subagent** | Evaluated context isolation, adversarial independence or safe parallel work beats the main loop plus skills/tools | `plugins/<plugin>/agents/<name>.md` |
| **A slash command** | It is a recurring prompt the user starts by name | `plugins/<plugin>/commands/<name>.md` |
| **A plugin** | Two or more related skills, agents or commands worth enabling as a unit | `plugins/<plugin>/` and the marketplace |
| **An MCP server** | It needs a live outside system | `project/mcp.json` |
| **Retired** | It stopped being true, or the tool fixed it | its learning keeps the reason |

## Architecture and evaluation gate

Begin with the main agent using on-demand skills and tools. Do not promote a
recurring topic into a subagent simply because it has a specialist name.
Before a new skill or agent ships, write positive, negative and ambiguous
routing cases, then compare end-to-end task quality with the component absent.
Fold one subagent at a time, keep it if the simpler version regresses, and
preserve independent reviewers when they catch errors the main loop misses.
See `docs/claude-practices-2026-10.md` for the dated evidence and audit.

## Checklist-driven PR work

For any repository change, make a short, outcome-based checklist before coding.
An active PR description is the canonical checklist and progress handover; use an
issue or plan before the PR exists. Update PR boxes as work is completed and
evidenced, not at the end of a session. Reconcile the head commit, checks,
reviews and remaining blockers at each checkpoint and before handoff. Separate
implemented, locally tested, CI green, host tested, deployed and released.
Never check an unverified task. Keep failed and blocked items open, document
owner and next action, and do not merge or deploy without authorization.
The `session-continuity` skill owns the detailed workflow and checklist format;
the PR template offers its starting structure. Product maps and verification
stay updated within the same PR.

## DUNE paved-path contract

For substantive work, use the Product Passport to navigate, then inspect actual source, dependencies and tests. Change the canonical owning implementation, add a regression and verify meaningful behavior. Reconcile the map only after evidence; record `map unchanged` with a reason when appropriate. Prefer types, contracts and focused dependency guards over blanket prohibitions or duplicate state. See `docs/dune.md`. A passing path validator is not proof of a user journey.

## Code-first, comment-free default

Working code, focused tests, and observed product behavior come before plans, comments, or documentation. Do not add explanatory code comments; remove obsolete or redundant comments from code you are already editing. Keep required legal notices, compiler/linter directives, and rare explanations of external constraints that cannot be expressed in code or tests. Never delete an important warning just to satisfy style.

Internal documentation is an index, not an alternative implementation. Update only changed entrypoints, real contracts, or operational instructions; avoid duplicated status, speculative diagrams, churn, and new documents unless necessary. Explicitly requested user-facing documentation is different: write it to serve its reader. Prefer deterministic checks and regressions over new policy prose.

## Product maps and passports

A product map is an index of user capabilities, real entry points, implementation owners,
runtime boundaries and verification paths. It is not a substitute for reading code.
For work in this repository, keep its own maps current. The shared Product Passport
skill defines the contract for downstream products, and each product repository
owns its private map and proof.

**Maintenance is required for product-facing changes.** For a feature addition, change,
removal, regression fix, API or plugin integration change, data ownership change, or
release task, inspect affected feature paths in code and the current product map.
Update the affected map in the same PR after implementing and verifying the change.
Seed a small map if one is missing; do not invent a complete feature inventory.
When a change has no product impact, state `map unchanged` with a reason.
If source cannot be inspected, label claims `not inspected` and report the blocker.

Do not modify source to satisfy an outdated map, claim runtime tests from documentation,
or copy a private project's name, route, screenshot, code or evidence into this public repo.
This rule also belongs in each product repo's Claude instructions so it applies during
ordinary coding tasks, whether or not the skill is selected.

## Rules for edits

- **Every practice has evidence.** Its `derived_from` names the learnings, or it says
  `source: judgment` and is never severity `must`. Every promoted learning names where it
  went (`promoted_to`). `node --test` checks both, the vocab in `kb/_vocab.json`, that the
  generated files are current, and the token budgets in `lib/kb.mjs` (tested in `test/budgets.test.mjs`). Over
  budget means merge or retire something, not raise the number.
- **One idea per learning.** Two ideas are two files.
- **Merge, don't pile up.** Before adding a practice, look for one it extends.
- **Keep the voice:** plain US English, short sentences, no em dashes, no flattery.
- **Weekly:** `node scripts/kb-audit.mjs`, then act on what it lists.
- **Only pull requests, never a push to `main`.** The rules are in `CONTRIBUTING.md`.
- **Ship as the README says:** `node --test` (which includes the public check),
  `claude plugin validate . --strict`, then open a PR. The sync to other repos is a separate, explicit step.

## Always-shippable default branch

Keep `main` releasable at every merge. This is a delivery requirement, not a claim that every historical revision is already healthy or deployed. Incomplete work stays on a draft PR or isolated branch. Before merging, inspect the final source diff, validate actual user and install/sync paths affected by the change, and require exact-head CI plus relevant negative cases. Track broken or missing host acceptance explicitly rather than implying success from metadata or static tests. Never bypass failing gates, weaken privacy checks, or claim a source merge automatically installed, synchronized, deployed or released a plugin. Reconcile the Product Passport map and PR checklist in the same change; preserve the existing release and permission boundaries.

<!-- agentic-workflow:maintainer:start -->
## Agentic Workflow: maintainer responsibility

Protect this codebase as its long-term engineering maintainer. Discovering a defect does not authorize an immediate fix: stay within the task, record unrelated findings, and defer non-blocking improvements during release stabilization. Stop when the authorized outcome is accepted.

Before changing code, inspect the implementation, tests, dependencies, repo rules and active work. Protect correctness, security, privacy, maintainability and actual user behavior. Fix root causes, prevent regressions, and check shared state and account boundaries when multiple users can interact. Coordinate overlapping work and verify combined changes at the final revision. Preserve decisions, evidence and remaining work so the next session can continue.

Before every task, check the available skills, plugins, MCP tools, and project utilities. Use the best-fitting existing capability instead of recreating its functionality. Load only what the task requires. If no suitable capability exists, proceed using the repository's established patterns. Never invent tool access or permissions.

When asked to resume, checkpoint, hand over or report status on repository work, use the `session-continuity` skill (installed or `.claude/skills/session-continuity/SKILL.md`; central source if unavailable locally). On a fresh session or context reset continuing known work, recover the relevant task from the live PR, issue or project-owned plan before acting. Verify repository, branch, revision, checks and writer ownership; do not infer a task from recency alone or duplicate the tracker. If access or ownership is uncertain, remain read-only. Do not query unrelated repositories or assume permission to publish, merge or deploy.

Act on problems within the scope you have been authorized to handle. This responsibility does not grant permission to merge, deploy, change credentials, destroy data or bypass approvals. Report what was implemented, what was tested and what remains unverified.
<!-- agentic-workflow:maintainer:end -->
