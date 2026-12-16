# Agentic Workflow

**An open-source toolkit for building and maintaining software with AI agents.** Agentic Workflow combines code-first engineering, lean standing instructions, specialist skills, automated checks and evidence-driven improvement for Claude Code and ChatGPT.

[Get started](#get-started) · [Download the latest release](https://github.com/ogfrench/fpe-agentic-workflow/releases/latest) · [What has been measured](#what-has-been-measured)

## What problem it solves

AI assistants lose context, skip tests and say "done" when the work is not. Agentic Workflow gives them a working method: read the code first, make the smallest sound change, prove it works, leave a record.

The core rule: **code and observed behavior beat documentation. Tests and real user journeys decide what is correct.**

## What you can do

| Capability | What it covers |
| --- | --- |
| **Understand a product** | Map each feature to the code that owns it, spot architecture drift and find root causes. |
| **Build and ship** | Plan a scoped change, edit existing code, manage issues and pull requests, recover failing CI and hand work over cleanly. |
| **Design and diagrams** | Review the real rendered UI, improve it step by step and draw editable architecture, process and sequence diagrams. |
| **Knowledge and research** | Build knowledge bases that cite their sources, look up proven practices and capture new lessons. |
| **Coordinate agents** | Pick the right skill or tool, delegate only when it pays off, keep progress across sessions and save tokens. |
| **Cost and operations** | Review GitHub Actions and Netlify costs, audit plugin installs and keep releases disciplined. |

## Choose an edition

| | **Claude Workflow** | **ChatGPT Agentic Workflow** |
| --- | --- | --- |
| Version | Shared release version | Shared release version; account installation stays private |
| Skills | 22 skills for engineering, stories, design, writing, testing and security | The same 22 skills, adapted for ChatGPT |
| Runs in | Claude Code | ChatGPT |
| Extras | Hooks, an optional review agent and optional project sync | Skills and curated knowledge, using the tools ChatGPT has |
| Package | [Claude source](plugins/agent-workflow/) | [ChatGPT package](portable/agentic-workflow/) |

Both editions share the same engineering guidance and release version. They do **not** have the same abilities: this toolkit's hooks, agent and project sync exist only in Claude Code.

| Configuration | When to use it |
| --- | --- |
| Native agent | No custom workflow; useful for simple work and as the experimental control. |
| Full Agentic Workflow | Shared practices and specialist skills for engineering tasks on either supported host. |
| Lean + native Ponytail | Explicit Claude Code opt-in for minimal-solution engineering; [setup and privacy requirements](docs/maintainers-guide.md#lean--native-ponytail-explicit-opt-in). |
| Experimental treatments | Frozen research configurations, including Codex and Claude CLI comparisons; not equivalent to installed plugins. |

The supported distribution targets are Claude Code and ChatGPT. Codex is a native evaluation target and may consume compatible project guidance, but this repository does not provide an equivalent Codex plugin installation.

## Get started

### Claude Code

Use the [published Claude ZIP and its checksum](https://github.com/ogfrench/fpe-agentic-workflow/releases/latest) for a versioned package, or run the setup script from source after reviewing the checkout:

```bash
git clone https://github.com/ogfrench/fpe-agentic-workflow.git
cd fpe-agentic-workflow
bash setup-user.sh
```

This installs the skills and plugin settings for your user account. Setting up a project is a separate step:

- `sync-to-repos.sh` copies the managed skills into the repositories you choose and adds a small block of standing instructions to their root instruction files.
- Existing instructions stay as they are. Later syncs only touch the managed sections.
- A repo that only has `AGENTS.md` stays single-source. A project can name its own instruction files in `.claude/agentic-workflow-sync.json`.
- Each project decides which plugins to turn on in `.claude/settings.json`. The sync no longer enables third-party plugins by default.
- Installing and syncing are choices you make. Merging a pull request never does either.
- To check a project, run `node scripts/check-sync.mjs /path/to/project --json` from this checkout. It is read-only and reports copies that are out of date or edited by hand. An open sync pull request does not prove the copies are current.

More detail, including cloud sessions, local overrides and rollback, is in the [Claude Code setup and sync guide](docs/maintainers-guide.md#claude-code-installation-and-repository-sync). The optional Lean + native Ponytail setup has its own [opt-in steps](docs/maintainers-guide.md#lean--native-ponytail-explicit-opt-in). Nothing turns it on automatically in synced projects.

### ChatGPT

Download the ChatGPT ZIP and checksum from the [latest release](https://github.com/ogfrench/fpe-agentic-workflow/releases/latest), then follow the [ChatGPT install guide](docs/agentic-workflow-chatgpt.md). That edition contains the 22 skills, their references and curated public engineering knowledge.

The ChatGPT plugin stays a private account install, even when its ZIP is published as a GitHub release download. Each release attaches validated Claude and ChatGPT archives with one SHA-256 checksum file. See the [install and update flow](docs/agentic-workflow-chatgpt.md).

## What it looks like in practice

These illustrative tasks describe intended behavior, not independently verified case studies.

| Task | Workflow response | Evidence to expect |
| --- | --- | --- |
| Resume an interrupted PR | Check repository, branch, revision and writer; recover the owning PR's remaining work. | Exact head, live checks, blockers and next action. |
| Fix a recurring defect | Find the owning code and structural cause; repair the smallest canonical path rather than add another workaround. | Regression that catches the original defect and a legitimate contrasting case. |
| Deliver a feature | Frame the outcome, navigate the Product Passport, implement and exercise the real user journey, reconcile the map. | Tests and observed behavior tied to the revision; map updated or explicitly unchanged. |

## How it fits together

```mermaid
flowchart TD
    FPE["FPE: reasoning"] --> Toolkit["Agentic Workflow"]
    DUNE["DUNE: engineering"] --> Toolkit
    Lean["Lean: minimal guidance and code"] --> Toolkit
    Toolkit --> Source["Standing instructions, skills, practices and checks"]
    Source --> Claude["Claude Code: skills, optional agent, hooks and sync"]
    Source --> ChatGPT["ChatGPT: skills and knowledge"]
    Source -. "evaluate components" .-> Research["Research and learning"]
    Research -. "retain, revise or retire" .-> Toolkit
```

This is a conceptual view of the methodology and its implementation, not a runtime dependency graph. See the [technical architecture](docs/product-passport/README.md#architecture-and-responsibility-boundaries) for the actual source, packaging and installation relationships.

## What this repo is

The source contains [standing instructions](project/standing-instructions.md), 22 on-demand specialist skills, [dated learnings](learnings/) and [curated practices](kb/), plus checks and distribution tools. Claude-specific hooks can flag or block mistakes when enabled; the ChatGPT package supplies guidance and relies on its host for execution.

## How a task goes

1. **Frame.** Read the code, the tests and the instructions. State the outcome and how to prove it.
2. **Propose.** Pick the smallest sound change.
3. **Evaluate.** Check the real behavior. If the evidence disproves the plan, start again from step 1.

This is the software-engineering adaptation of the Frame, Propose, Evaluate (FPE) design model introduced in *AI Alchemy* (TU Delft, 2025). It lives in the [Delivery Loop](plugins/agent-workflow/skills/delivery-loop/SKILL.md) skill. For risky or unclear decisions, independent read-only reviewers can critique the plan first, and an optional judge can reconcile them ([Model Delegation](plugins/agent-workflow/skills/model-delegation/SKILL.md)). One agent stays responsible. Reviewers agreeing never replaces a passing test.

These are instructions, not a service that runs in the background. Installing them does **not** grant repository access, credentials, browser access, MCP connections or background execution.

## What is DUNE?

DUNE is the code-first engineering method this repo adapts from [Lauren Tan's work on Grok Bot](https://ai.engineer/code/2026/talks/lauren-tan). Prefer good APIs and architecture, enforceable types, lint rules and tests, then runtime verification; add prose only where these cannot express a necessary constraint. No explanatory code comments by default: preserve licenses, tool directives and rare non-obvious external constraints. Remove stale or redundant comments in touched code; repair the underlying implementation rather than explaining a workaround.

For substantive changes:

**Start at the Product Passport, check the owning code, change one path, prove real behavior, update the map.**

The [Product Passport](docs/product-passport/README.md) is a navigation map from features to owning code, user journeys and verification routes; a linked test is not proof until it has actually run. DUNE says to read that code before you edit, add a test for the change, and update the map afterwards.

DUNE is deliberately **not** a skill, a plugin or an agent, and nothing "invokes" it. It is a written contract ([the DUNE handbook](docs/dune.md)) that shows up in three places:

- **In this repo, always.** A short DUNE block in `CLAUDE.md` is loaded every session.
- **In any project with the skills installed, when a task loads one.** [Delivery Loop](plugins/agent-workflow/skills/delivery-loop/SKILL.md), [Product Passport](plugins/agent-workflow/skills/product-passport/SKILL.md) and [Architecture Gardener](plugins/agent-workflow/skills/architecture-gardener/SKILL.md) each have a short DUNE section. Skills load only when a task calls for them or you ask for one by name.
- **On every pull request.** The [pull request template](.github/pull_request_template.md) has a "DUNE impact" section.

The standing instructions that sync copies into other projects do not mention DUNE. The [pruning note](docs/agentic-workflow-pruning-2026-11-13.md) records the decision not to add a separate DUNE skill or agent.

## The 22 skills

Skills load on demand. The [canonical skill inventory and responsibility boundaries](docs/product-passport/inventory.md#canonical-skills-22) list each skill with its owning source; the [plugin product map](plugins/agent-workflow/skills/product-passport/references/plugin-product-map.md) describes task routing and complements.

Choose Product Passport for feature navigation, Architecture Gardener for structural defects, Delivery Loop for authorized implementation, and Test Strategy for proof selection. For writing, Humanizer rewrites and reviews prose, including deslopify requests; Visual Loop owns rendered visual review.

## How the Claude Code setup works

The source, packaging, installation and task verification are distinct stages. See the [maintainer guide](docs/maintainers-guide.md) for hooks, router, marketplace pins, privacy, project sync and operational checks. The DUNE comment workflow can be advisory in downstream repositories; enabling it as a blocking check is a product-level decision.

Delivery Loop uses native shipping when the host supports it and the user has authorized it. See the [shipping contract](plugins/agent-workflow/skills/delivery-loop/references/native-shipping.md). No managed service or billing is enabled merely by installing the toolkit.

## Plugins in the marketplace

| Plugin | Purpose |
| --- | --- |
| `agentic-workflow` | The full Claude Code edition (22 skills). Published as `claude-workflow` through 2026.11.3. |
| `21st` | Pinned UI tooling maintained by someone else. |
| `ponytail` | An optional upstream plugin, pinned to 5.4.0, for the Lean + Ponytail setup. |

The repository is `ogfrench/fpe-agentic-workflow`. The plugin ID stays `agentic-workflow`, with the existing FPE logo. Renaming the repo does not rename or republish installed plugins.

## What has been measured

- **Interrupted-work recovery:** the tested standing instructions passed **24/30** oracle-graded fixtures versus **13/30** without them. That result applies to recovery, not to all coding work.
- **Native Codex comparison:** on nine complete matched task blocks, all four arms passed **6/9**. The tested maintainer instructions and combined arm used more input than native. That did not justify adding global instructions.
- **Greenfield:** the browser grader was checked against a working flow and controls that lacked real submission. That shows the grader can detect a false success, not that the playbook makes agents better at starting new products.

See the [research index](docs/research/README.md) for methods, negative results and limitations. The [v2026.12.16 release notes](docs/releases/2026.12.16.md) record the new evaluation tools and guarded sync improvements separately from measured agent outcomes.

### Use only what the task needs

A typo, simple question or narrow low-risk edit usually needs no specialist skill or delegation. Additional instructions, agents and verification cost time and context. Keep required safety checks, but choose the smallest sufficient intervention; measure a component against its absence before promoting it.

## Intellectual foundations

- **FPE (Frame, Propose, Evaluate):** adapted from F. P. E. Prévot's 2025 TU Delft master's thesis, [*AI Alchemy: Exploring opportunities for generative AI in new product development*](https://repository.tudelft.nl/record/uuid%3A16bcc363-a914-49a4-9fb2-6ba30dd76166). The design model organizes iteration around information, representation and reflection. Here it guides software-engineering decisions.
- **DUNE-inspired engineering:** draws on Lauren Tan (@poteto) and the Grok Bot team's work on organic architecture, deterministic constraints, radically fewer comments, architectural gardening and runtime verification. [Product Passport](docs/product-passport/README.md) adapts her Feature Map concept to source ownership, user journeys and evidence; Architecture Gardener addresses structural decay. This is not the Grok Bot Dune framework.
- **Lean workflows:** Microsoft's [FreeHand](https://github.com/microsoft/FreeHand) motivates testing minimal agent guidance; Dietrich Gebert's [Ponytail](https://github.com/DietrichGebert/ponytail) motivates minimal implementation and is available as an optional upstream plugin in Claude Code.

These foundations inform the toolkit; their benefits depend on the task, model and host. Our experiments evaluate specific configurations, not the entire philosophy at once. See [Acknowledgments and provenance](ACKNOWLEDGMENTS.md).

## Documentation

- [Research and evaluation](docs/research/README.md): findings, hypotheses, protocols and limitations.
- [Acknowledgments](ACKNOWLEDGMENTS.md): intellectual origins and upstream contributions.
- [Plugin product map](plugins/agent-workflow/skills/product-passport/references/plugin-product-map.md): skill ownership, supported hosts and release boundaries.
- [Product Passport](docs/product-passport/README.md): the architecture map and the [full source inventory](docs/product-passport/inventory.md).
- [DUNE handbook](docs/dune.md): the change loop, verification, CI and releases.
- [Maintainer guide](docs/maintainers-guide.md): architecture, setup, sync, knowledge base, CI and security.
- [ChatGPT edition](docs/agentic-workflow-chatgpt.md): contents, install and integrity checks.
- [Host capability standards](docs/host-capability-standards.md): what instructions, tools and checks can and cannot do on each host.
- [Skill evaluations](plugins/agent-workflow/evals/README.md): the test cases behind the skills.
- [Contributing](CONTRIBUTING.md): pull request rules, tests and privacy controls.

## Get help or contribute

For installation and sync questions, start with the [maintainer guide](docs/maintainers-guide.md). To report a reproducible problem or propose an improvement, use [GitHub Issues](https://github.com/ogfrench/fpe-agentic-workflow/issues) and follow [the contribution and privacy rules](CONTRIBUTING.md). Use synthetic examples in public reports.

## Releases

[Latest GitHub release](https://github.com/ogfrench/fpe-agentic-workflow/releases/latest). Each dual-host release has separately validated Claude and ChatGPT ZIPs and their checksums. [Release notes](docs/releases/) list the changes and what was not verified. Source, package, published release and installed host are different states. A published archive does not update an existing account installation.

Both editions use `YYYY.MM.N` versions and are checked for version parity. Tags use `vYYYY.MM.N`. See the [release conventions](docs/maintainers-guide.md#release-versioning-and-publication).

This repository is public by design. Private client code, research data, credentials and project-specific evidence belong in the repositories that own them.
