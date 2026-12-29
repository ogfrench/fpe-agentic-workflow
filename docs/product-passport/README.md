# Product Passport | fpe-agentic-workflow

This repository is the source and distribution layer for Claude Code and ChatGPT Agentic Workflow. Claude Code has user setup, agents and downstream sync; the ChatGPT edition is a generated skills-only package with independent installation and host capabilities. It is not a universal orchestrator or a hosted service. Product maps are navigation aids; implementation and observed behavior take precedence.

**Map evidence:** capability routes and source paths are checked by the Product Passport validator; the detailed [repository inventory](inventory.md) records the current manifests and tracked source counts. Tests and host acceptance must be recorded separately for the exact revision.

The source-linked [capability index](index.json) is checked by `node scripts/check-product-passport.mjs`. This verifies path and test references only; it cannot establish actual user behavior. The [DUNE engineering contract](../dune.md) describes paved paths and evidence reconciliation without replacing source or this map.

## Origin and scope

Product Passport is our source-linked adaptation of Lauren Tan's [Feature Map and verification skill](https://poteto.fyi/en/prompts/the-verification-skill-and-the-feature-map/). Her pstack approach maps features from the user's perspective and maintains project-local verification guidance. Our passport also records implementation owners, dependencies, verification routes and release evidence. It is not the upstream pstack skill, a source of independent proof, or a replacement for the code. Architecture Gardener owns structural root causes; FPE owns iterative reasoning. See [Acknowledgments](../../ACKNOWLEDGMENTS.md).

## Product surfaces and journeys

| User journey | Entry point and owning implementation | Intended outcome | Verification route |
| --- | --- | --- | --- |
| Install local personal skills, agents and rules | `setup-user.sh`, `user/plugins.txt`, `.claude-plugin/marketplace.json` | User-scope install on a laptop or cloud environment | Isolated local install and no-network regression tests; host installation **not run for this map** |
| Package the full portable ChatGPT edition (22 canonical skills) | `scripts/package_agentic_workflow_chatgpt.py`, `portable/agentic-workflow/plugin.json`, canonical source in `plugins/agent-workflow/skills/` | Deterministic 22-skill ZIP with curated public practices and provenance metadata | `test/test_agentic_workflow_chatgpt.py`, package/manifest checks and artifact integrity; private installation and real routing require independent host proof |
| Sync shared capabilities into a project | `sync-to-repos.sh`, `lib/apply.mjs`, `project/settings.json` | Reviewable downstream PR with managed skills and filtered knowledge; preserve mode detects migrations before resolving a sync branch and can fast-forward safe changes; optional merge is bound to the reviewed generated head and never deferred | `test/sync-quiet.test.mjs`, `test/apply.test.mjs`, and the pinned public-consumer upgrade on sync-relevant PR changes; inspect exact-head CI for results |
| Inspect copy drift | `scripts/check-sync.mjs`, `lib/sync-status.mjs` | Detect out-of-date or modified managed copies | `node scripts/check-sync.mjs <project-dir> --json`; **not run for this map** |
| Capture and promote practices | `learnings/`, `kb/practices/`, `scripts/build-kb.mjs`, `plugins/agent-workflow/skills/learning-loop/` | Move evidence into on-demand reusable guidance | `node --test`; **not run for this map** |
| Map features and verify products | `plugins/agent-workflow/skills/product-passport/` | Source-grounded feature ownership, journeys, verification and map upkeep | Test a substantive task in a real target repository; **not run** |
| Audit structural causes and ownership drift | `plugins/agent-workflow/skills/architecture-gardener/` | Read-only structural findings and scoped repairs | Inspect source and negative paths; no host evaluation claimed |
| Execute authorized multi-step repository work | `plugins/agent-workflow/skills/delivery-loop/`, `REVIEW.md`, `.github/pull_request_template.md` | Code-first implementation with proportionate planning, bounded delegation, local-first preflight where compatible, native shipping where available and real consumer acceptance at final head | Source checks and shipping evaluation definitions; real native shipping and independent reviewer outcomes require host proof |
| Frame, propose, evaluate and escalate review proportionately | `plugins/agent-workflow/skills/delivery-loop/SKILL.md`, `plugins/agent-workflow/skills/model-delegation/SKILL.md`, `plugins/agent-workflow/skills/model-delegation/references/risk-gated-review.md` | Source/evaluation fixtures cover routine, high-risk and conflicting-review cases; actual model comparisons and independent judge execution are **not verified** |
| Validate locally before paid CI | `plugins/agent-workflow/skills/actions-cost/`, `plugins/agent-workflow/skills/test-strategy/`, `docs/host-capability-standards.md` | Map exact-revision local equivalents, gaps and required hosted checks; use trusted isolation and compare measured cost | `test/local-first-execution.test.mjs` checks guidance; actual local/hosted parity and savings require target-repo proof |
| Preserve PR evidence and recover tasks across sessions | `plugins/agent-workflow/skills/session-continuity/`, `project/standing-instructions.md`, `user/rules/pr-progress.md` | Resume, checkpoint, handover, read-only status and bounded event recovery using the owning PR/issue/plan; scope, revision and writer verification | Source and package checks plus recovery evaluation fixtures; live cross-host recovery not yet verified |
| Visual QA and other working practices | `plugins/agent-workflow/skills/` | Select specialized workflows only when task-relevant | Task-level evaluation; **not run** |
| Evaluate native coding-agent instruction treatments | [`codex_eval.py`](../../scripts/eval-harness/codex_eval.py), [`isolation.py`](../../scripts/eval-harness/isolation.py), [`ledger.py`](../../scripts/eval-harness/ledger.py) | Matched dry plans, durable invocation accounting, and separate Linux namespaces for Codex tools and grading | [`test_p0.py`](../../scripts/eval-harness/test_p0.py) covers offline containment and resume. Authenticated smoke and Claude live execution, including its containment probe, are pending host acceptance. |
| Design targeted rule and independent-review comparisons | [`component_plan.py`](../../scripts/eval-harness/component_plan.py), [`review_controls.py`](../../scripts/eval-harness/review_controls.py) | Offline candidate schedules and controller-owned known review controls; no model dispatch | [`test_component_plan.py`](../../scripts/eval-harness/test_component_plan.py); live adapter, isolation and fresh confirmation remain separate gates |
| Inspect observed native execution after an evaluation | [`execution_observations.py`](../../scripts/eval-harness/execution_observations.py) | Local read-only observations from checksum-protected valid traces; distinguish reported tool calls and receipts from guidance, and unknown host evidence from zero | [`test_execution_observations.py`](../../scripts/eval-harness/test_execution_observations.py); native trace compatibility requires separate host acceptance |

## Architecture and responsibility boundaries

```mermaid
flowchart TB
  subgraph Source["Public FPE source repository"]
    Skills["22 canonical skill sources"]
    Learning["Dated learnings and curated practices"]
    Packager["ChatGPT package builder"]
    ClaudeRepo["Claude plugin source and marketplace"]
    Sync["Sync script and project configuration"]
  end
  subgraph Hosts["Explicit host installations"]
    Claude["Claude Code: skills, optional agent, hooks"]
    ChatGPT["ChatGPT: 22 canonical skills and public knowledge"]
    Projects["Downstream project PRs and managed copies"]
  end
  subgraph CI["GitHub Actions (separate stages)"]
    Check["Source CI and candidate archives"]
    Bot["GitHub App sync workflow"]
    Release["Read-only build, separate publisher"]
  end
  Learning --> Skills
  Learning --> Packager
  Skills --> ClaudeRepo
  Skills --> Packager
  ClaudeRepo --> Claude
  Packager --> ChatGPT
  Skills --> Sync
  Sync --> Projects
  Check -. "validates source" .-> Skills
  Bot --> Sync
  Release -. "publishes archives only" .-> Claude
  Release -. "publishes archives only" .-> ChatGPT
```

The arrows represent **source and packaging relationships**, not automatic installation or network access. See the [complete, path-linked inventory](inventory.md) for all skills, plugins, scripts, integrations, bot controls and evidence boundaries.

## Maintained product-map contract

When code or task journeys change, read affected implementation and tests first, then update this map in the same PR. For each downstream product, maintain `docs/product-passport/README.md` (or its established canonical equivalent) and optional `features/<stable-id>.md` entries. A repository-level Claude rule must require map impact assessment even when Product Passport is not selected. Detailed format: [feature contract](../../plugins/agent-workflow/skills/product-passport/references/feature-contract.md).

A change with no capability or ownership impact does not need artificial Markdown churn; explicitly report `map unchanged`. If a capability is only described by documentation, label it `documentation-derived, not source-verified`. Record real tests and user journeys separately with revision and environment, never infer passes from paths.
