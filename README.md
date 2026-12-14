# Agentic Workflow

**Plan, build, review and ship software with AI assistants that work from evidence.**

Agentic Workflow is a modular product-engineering toolkit for **Claude Code and ChatGPT**. It combines specialized skills, reusable engineering practices, architecture and visual-design methods, knowledge management, and end-to-end delivery guidance.

It favors one capable assistant using the right skill for the job over rigid processes or unnecessary multi-agent orchestration. **Code and observed behavior take precedence over documentation; tests and real user journeys determine correctness.**

For everyday implementation, [Delivery Loop](plugins/agent-workflow/skills/delivery-loop/SKILL.md) uses **Frame–Propose–Evaluate (FPE)** as lightweight, iterative reasoning. High-risk or ambiguous decisions can trigger independent read-only critics under [Model Delegation](plugins/agent-workflow/skills/model-delegation/SKILL.md), with an optional judge to reconcile findings. One executive retains responsibility, and agent agreement never substitutes for observed evidence. These are instructions, not an always-running multi-agent service.

## What it helps you do

| Capability | What it covers |
| --- | --- |
| **Architecture and product understanding** | Map features and dependencies, detect architecture drift, investigate root causes, and keep implementation-backed product maps. |
| **Development and delivery** | Plan scoped changes, edit existing code, manage issues and PRs, recover CI, and carry work through verified handover. |
| **Design and diagrams** | Review real UI output, iterate on visual improvements, and produce editable Mermaid architecture, process, and sequence diagrams. |
| **Knowledge and research** | Build source-grounded knowledge bases, retrieve curated practices, capture learnings, and design retrieval and MCP integrations. |
| **Agent coordination** | Select useful skills or tools, delegate only when warranted, preserve progress across sessions, and manage context efficiently. |
| **Cost and operations** | Review GitHub Actions and Netlify costs, audit plugin installation, and maintain disciplined release workflows. |

The [Product Passport](docs/product-passport/README.md) includes an editable [Mermaid architecture map](docs/product-passport/README.md#architecture-and-responsibility-boundaries) and a [complete source inventory](docs/product-passport/inventory.md) of skills, plugins, agents, scripts, knowledge, CI, sync and release boundaries.

Skills are invoked selectively. Installing the package does **not** grant repository access, credentials, browser capabilities, MCP connections, or background execution.

## Choose an edition

| | **Claude Workflow** | **ChatGPT Agentic Workflow** |
| --- | --- | --- |
| Source version | `2026.12.12` | `2026.12.12` (account installation stays private) |
| Skills | 24 canonical engineering, story, design, writing, testing and security skills | 28 portable skills (24 shared + 4 review and verification skills) |
| Environment | Claude Code | ChatGPT |
| Integration | Claude-specific setup, agents, hooks, and optional project sync | Skills and curated knowledge using the tools available in ChatGPT |
| Package | [Claude source](plugins/agent-workflow/) | [ChatGPT package](portable/agentic-workflow/) |

The editions share canonical engineering guidance and a coordinated release version, but **not identical runtime capabilities**. The historical four-skill [ChatGPT Workflow Lite](portable/ogfrench-workflow/) is deprecated for new ChatGPT installations and retained for compatibility.

## Plugin ecosystem

The marketplace provides the unified workflow and pinned UI tooling:

| Plugin | Purpose |
| --- | --- |
| `agentic-workflow` | Full Claude Code edition of Agentic Workflow (24 canonical engineering, story, design, writing, testing and security skills). Published as `claude-workflow` through 2026.11.3. |
| `21st` | Pinned, externally maintained UI tooling. |
| `ponytail` | Optional native upstream plugin, pinned to 5.4.0 for the Haiku-first Lean + Ponytail profile. |

**Names:** the repository is `ogfrench/fpe-agentic-workflow`; the Claude and ChatGPT plugin IDs remain `agentic-workflow`, with the existing FPE logo. A repository rename does not rename or republish installed plugins.

The full **ChatGPT `agentic-workflow`** edition is packaged separately and does not require these Claude marketplace entries.

## Core skills

| Area | Skills |
| --- | --- |
| Architecture and products | [Architecture Gardener](plugins/agent-workflow/skills/architecture-gardener/SKILL.md), [Product Passport](plugins/agent-workflow/skills/product-passport/SKILL.md), [Diagram Craft](plugins/agent-workflow/skills/diagram-craft/SKILL.md) |
| Implementation and delivery | [Delivery Loop](plugins/agent-workflow/skills/delivery-loop/SKILL.md), [Issue Management](plugins/agent-workflow/skills/issue-management/SKILL.md), [Session Continuity](plugins/agent-workflow/skills/session-continuity/SKILL.md) |
| Quality and security | [Test Strategy](plugins/agent-workflow/skills/test-strategy/SKILL.md), [Security Review](plugins/agent-workflow/skills/security-review/SKILL.md) |
| Engineering knowledge | [Best Practices](plugins/agent-workflow/skills/best-practices/SKILL.md), [Learning Loop](plugins/agent-workflow/skills/learning-loop/SKILL.md), [Knowledge Base Builder](plugins/agent-workflow/skills/knowledge-base-builder/SKILL.md) |
| Design and experience | [Visual Loop](plugins/agent-workflow/skills/visual-loop/SKILL.md), [Plugin Experience Design](plugins/agent-workflow/skills/plugin-experience-design/SKILL.md) |
| Orchestration and efficiency | [Model Delegation](plugins/agent-workflow/skills/model-delegation/SKILL.md), [Token Efficiency](plugins/agent-workflow/skills/token-efficiency/SKILL.md), [Actions Cost](plugins/agent-workflow/skills/actions-cost/SKILL.md), [Netlify Cost](plugins/agent-workflow/skills/netlify-cost/SKILL.md) |

Three shared skills, **Presentation Story**, **Presentation Design** and **Design System Adapter**, support narrative work and independent authoring when appropriate. **Visual Loop** incorporates visual-restraint review. A named specialist such as frogViz owns its real template/build/export pipeline. The ChatGPT edition additionally includes **Adversarial Review, Implementation Proof, Release Handover, and Setup Audit**. Read the [plugin product map](plugins/agent-workflow/skills/product-passport/references/plugin-product-map.md) for ownership, boundaries, and routing.

**Optional testing reference:** [mobile-agent-testers](https://github.com/pierridotite/mobile-agent-testers) illustrates parallel mobile persona testing. Its exploratory findings complement, rather than replace, repeatable regression tests. It is not part of this plugin or required CI; see [DUNE testing guidance](docs/dune.md#5-testing-and-independent-proof).

See the [full DUNE Engineering handbook](docs/dune.md) for the Product Passport loop, paved paths, verification, CI, releases, and active-repository adoption. The handbook links the [Claude plugin](plugins/agent-workflow/) and [ChatGPT plugin source](portable/agentic-workflow/). DUNE strengthens existing skills; it is not a new plugin or mandatory agent.

## Get started

### Claude Code

From a reviewed checkout:

```bash
git clone https://github.com/ogfrench/fpe-agentic-workflow.git
cd fpe-agentic-workflow
bash setup-user.sh
```

This installs supported user-level Claude Code skills and plugin configuration. Project setup is separate: `sync-to-repos.sh` copies managed skills into selected repositories and adds a bounded standing-instructions block only to their chosen root instruction files. An existing `AGENTS.md`-only repository remains single-source; projects can specify `instruction_entrypoints` in their own `.claude/agentic-workflow-sync.json`. Plugin activation remains project-owned under `.claude/settings.json`; the central sync no longer enables third-party plugins by default. Existing repository instructions remain intact, and later syncs update only managed sections. Installation and synchronization are explicit actions, not automatic consequences of merging a PR. Validate an existing project checkout with `node scripts/check-sync.mjs /path/to/project --json` from this central checkout. The read-only checker verifies the downstream fingerprint and detects canonical skill, knowledge, or settings changes even inside the short commit buffer; an open sync PR is not evidence of merged or current copies.

See the [full Claude Code setup and sync guide](docs/maintainers-guide.md#claude-code-installation-and-repository-sync) for cloud sessions, local overrides, drift checking, and rollback.

For the optional Haiku-first Lean + native Ponytail configuration, see the [explicit installation and verification steps](docs/maintainers-guide.md#lean--native-ponytail-haiku-first-explicit-opt-in). No automatic activation in synced projects.

### ChatGPT

Use the full [Agentic Workflow ChatGPT edition](portable/agentic-workflow/). It contains 28 portable skills, their references, and curated public engineering knowledge.

The ChatGPT plugin remains a private account installation, even when its ZIP is published as a GitHub release download. Since `v2026.11.10`, the release workflow attaches validated Claude and ChatGPT archives with a shared SHA-256 file. The older `v2026.11.9` release is immutable and contains only the Claude ZIP. See the [installation and update flow](docs/agentic-workflow-chatgpt.md).

## Native PR delivery

Use the existing Delivery Loop with native Claude Code shipping when available
and authorized. Other hosts retain their own tool-based delivery path. Managed
review, remediation and approval policies are opt-in, not installed or synced
by this repository. See the [shipping contract](plugins/agent-workflow/skills/delivery-loop/references/native-shipping.md).

## How it works

**Canonical skills and practices → host-specific package → explicit installation → real-task verification.**

- The canonical engineering skills live in [`plugins/agent-workflow/skills/`](plugins/agent-workflow/skills/).
- Reviewed lessons and practices live in [`learnings/`](learnings/) and [`kb/`](kb/). The generated knowledge index supports targeted lookup instead of loading everything into every task.
- A task router ([`plugins/agent-workflow/route/`](plugins/agent-workflow/route/)) recommends context, model tier, verification and, for secret-logging prompts, the security review skill. Two advisory hooks use it: a prompt hook prints the recommendation, and a Stop hook flags new explanatory comments, workarounds without an issue and dependencies without an ADR. The prompt hook appends one metadata line per prompt (tier, model, context, skill, length, a hash of the project, never the prompt text) to `~/.claude/route-log.jsonl`; set `ROUTE_LOG=off` to disable it. `node scripts/route-report.mjs` summarizes the log. Sync also installs `.github/workflows/dune-comments.yml` in a repo that has a `.github` folder and none yet: it reports newly added explanatory comments on each pull request without failing it. Remove `"--advisory"` in that file to make it block. Policy: a greenfield repo blocks from the start; an existing repo stays advisory and moves to blocking once its added-comment annotations have stayed clean through normal maintenance.
- The Claude Code setup can integrate skills, hooks, agents, and project sync; the ChatGPT builder adapts skills for a skills-only host.
- A source merge, passing CI, installed plugin, and proven end-user outcome are separate milestones.

## Documentation

- [Plugin product map](plugins/agent-workflow/skills/product-passport/references/plugin-product-map.md): ecosystem, skill ownership, supported hosts, release boundaries.
- [Repository engineering and maintainer guide](docs/maintainers-guide.md): architecture, setup, sync, knowledge base, maintenance, CI, and security.
- [ChatGPT edition and packaging](docs/agentic-workflow-chatgpt.md): contents, capability contract, installation, and integrity checks.
- [Host capability standards](docs/host-capability-standards.md): what instructions, available tools, and verification can actually do.
- [Skill evaluations](plugins/agent-workflow/evals/README.md): behavioral evaluation cases and acceptance boundaries.
- [Contributing](CONTRIBUTING.md): PR requirements, tests, and privacy controls.

## Releases

**Public releases:** [Latest GitHub release](https://github.com/ogfrench/fpe-agentic-workflow/releases/latest).
Each published dual-host release includes separately validated Claude and ChatGPT ZIPs and their checksums. See [versioned release notes](docs/releases/) for changes and explicit acceptance limits. Source, package, published release and installed-host acceptance are different states; published archives do not update existing account installations.

Both full editions follow `YYYY.MM.N` CalVer and are checked for version parity. The standalone presentation-craft plugin is retired; its content is part of Agentic Workflow. The writing skills ship inside Agentic Workflow; the old standalone marketplace entries are retired. The published first release uses the historical tag `v.2026.11.1`; future Git tags use the convention `vYYYY.MM.N` (no dot after `v`). See [release conventions](docs/maintainers-guide.md#release-versioning-and-publication).

This repository is public by design. Private client code, research corpora, credentials, and project-specific evidence belong in their owning repositories.
