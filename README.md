# Agentic Workflow

**An open-source toolkit for building and maintaining software with AI agents.** Agentic Workflow combines code-first engineering, lean standing instructions, specialist skills, automated checks and evidence-driven improvement for Claude Code and ChatGPT.

## Intellectual foundations

- **FPE (Frame, Propose, Evaluate):** adapted from F. P. E. Prévot's 2025 TU Delft master's thesis, [*AI Alchemy: Exploring opportunities for generative AI in new product development*](https://resolver.tudelft.nl/uuid:16bcc363-a914-49a4-9fb2-6ba30dd76166). The design model organizes iteration around information, representation and reflection. Here it guides software-engineering decisions.
- **DUNE-inspired engineering:** draws on Lauren Tan (@poteto) and the Grok Bot team's work on organic architecture, deterministic constraints, radically fewer comments, architectural gardening and runtime verification. [Product Passport](docs/product-passport/README.md) adapts her Feature Map concept to source ownership, user journeys and evidence; Architecture Gardener addresses structural decay. This is not the Grok Bot Dune framework.
- **Lean workflows:** Microsoft's [FreeHand](https://github.com/microsoft/FreeHand) motivates testing minimal agent guidance; Dietrich Gebert's [Ponytail](https://github.com/DietrichGebert/ponytail) motivates minimal implementation and is available as an optional upstream plugin in Claude Code.

These foundations inform the toolkit; their benefits depend on the task, model and host. Our experiments evaluate specific configurations, not the entire philosophy at once. See [Acknowledgments and provenance](ACKNOWLEDGMENTS.md).

## What this repo is

This is the source of Agentic Workflow. It holds three things:

1. **Skills.** Short how-to guides an AI assistant loads when a task needs one, such as reviewing security, choosing the right tests or shipping a pull request. There are 24.
2. **Practices.** Rules learned from real mistakes. Each one traces back to a dated note ([`learnings/`](learnings/)) and the evidence behind it ([`kb/`](kb/)).
3. **Checks.** Small hooks and scripts that run on their own. One example: a check that blocks a push that would publish something private.

It also holds the tools that package all of this for Claude Code and ChatGPT, and copy it into your own projects.

## What problem it solves

AI assistants lose context, skip tests and say "done" when the work is not. Agentic Workflow gives them a working method: read the code first, make the smallest sound change, prove it works, leave a record.

The core rule: **code and observed behavior beat documentation. Tests and real user journeys decide what is correct.**

## How a task goes

1. **Frame.** Read the code, the tests and the instructions. State the outcome and how to prove it.
2. **Propose.** Pick the smallest sound change.
3. **Evaluate.** Check the real behavior. If the evidence disproves the plan, start again from step 1.

This is the software-engineering adaptation of the Frame, Propose, Evaluate (FPE) design model introduced in *AI Alchemy* (TU Delft, 2025). It lives in the [Delivery Loop](plugins/agent-workflow/skills/delivery-loop/SKILL.md) skill. For risky or unclear decisions, independent read-only reviewers can critique the plan first, and an optional judge can reconcile them ([Model Delegation](plugins/agent-workflow/skills/model-delegation/SKILL.md)). One agent stays responsible. Reviewers agreeing never replaces a passing test.

These are instructions, not a service that runs in the background. Installing them does **not** grant repository access, credentials, browser access, MCP connections or background execution.

## What it helps you do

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
| Source version | `2026.12.14` | `2026.12.14` (the account installation stays private) |
| Skills | 24 skills for engineering, stories, design, writing, testing and security | The same 24 skills, adapted for ChatGPT |
| Runs in | Claude Code | ChatGPT |
| Extras | Hooks, an optional review agent and optional project sync | Skills and curated knowledge, using the tools ChatGPT has |
| Package | [Claude source](plugins/agent-workflow/) | [ChatGPT package](portable/agentic-workflow/) |

Both editions share the same engineering guidance and release version. They do **not** have the same abilities: hooks, agents and project sync exist only in Claude Code.

## Get started

### Claude Code

From a checkout you have reviewed:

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

Use the [ChatGPT edition](portable/agentic-workflow/). It has the 24 skills, their references and curated public engineering knowledge.

The ChatGPT plugin stays a private account install, even when its ZIP is published as a GitHub release download. Each release attaches validated Claude and ChatGPT archives with one SHA-256 checksum file. See the [install and update flow](docs/agentic-workflow-chatgpt.md).

## The 24 skills

| Area | Skills |
| --- | --- |
| Understand the product | [Product Passport](plugins/agent-workflow/skills/product-passport/SKILL.md) maps features to code and proof. [Architecture Gardener](plugins/agent-workflow/skills/architecture-gardener/SKILL.md) finds drift and root causes. [Diagram Craft](plugins/agent-workflow/skills/diagram-craft/SKILL.md) draws editable diagrams. |
| Build and ship | [Delivery Loop](plugins/agent-workflow/skills/delivery-loop/SKILL.md) takes a change from plan to handover. [Issue Management](plugins/agent-workflow/skills/issue-management/SKILL.md) scopes issues. [Session Continuity](plugins/agent-workflow/skills/session-continuity/SKILL.md) keeps progress across chats. [Release Readiness](plugins/agent-workflow/skills/release-readiness/SKILL.md) checks the final commit before release. |
| Quality and security | [Test Strategy](plugins/agent-workflow/skills/test-strategy/SKILL.md) picks the right tests. [Security Review](plugins/agent-workflow/skills/security-review/SKILL.md) checks access, secrets and untrusted input. |
| Knowledge | [Best Practices](plugins/agent-workflow/skills/best-practices/SKILL.md) looks up proven rules. [Learning Loop](plugins/agent-workflow/skills/learning-loop/SKILL.md) turns lessons into rules. [Knowledge Base Builder](plugins/agent-workflow/skills/knowledge-base-builder/SKILL.md) builds searchable knowledge bases. |
| Design and presentations | [Visual Loop](plugins/agent-workflow/skills/visual-loop/SKILL.md) inspects real rendered UI. [Presentation Story](plugins/agent-workflow/skills/presentation-story/SKILL.md), [Presentation Design](plugins/agent-workflow/skills/presentation-design/SKILL.md) and [Design System Adapter](plugins/agent-workflow/skills/design-system-adapter/SKILL.md) build and style slides and pages. [Plugin Experience Design](plugins/agent-workflow/skills/plugin-experience-design/SKILL.md) plans plugin install and onboarding. |
| Writing | [Deslopify](plugins/agent-workflow/skills/deslopify/SKILL.md), [Frogify](plugins/agent-workflow/skills/frogify/SKILL.md) and [Humanizer](plugins/agent-workflow/skills/humanizer/SKILL.md) edit text so it reads naturally. |
| Agents and cost | [Model Delegation](plugins/agent-workflow/skills/model-delegation/SKILL.md) decides when to delegate. [Token Efficiency](plugins/agent-workflow/skills/token-efficiency/SKILL.md) cuts wasted tokens. [Actions Cost](plugins/agent-workflow/skills/actions-cost/SKILL.md) and [Netlify Cost](plugins/agent-workflow/skills/netlify-cost/SKILL.md) review CI and hosting bills. |

Independent review, implementation proof, release handover and setup checks are handled by these same skills on both hosts. The [plugin product map](plugins/agent-workflow/skills/product-passport/references/plugin-product-map.md) shows who owns what and how tasks are routed.

## What is DUNE?

DUNE is the code-first engineering method this repo adapts from [Lauren Tan's work on Grok Bot](https://poteto.fyi/en/interviews/all-code-is-slop-except-mine-lauren-tan-spacexsi/). Prefer good APIs and architecture, enforceable types, lint rules and tests, then runtime verification; add prose only where these cannot express a necessary constraint. No explanatory code comments by default: preserve licenses, tool directives and rare non-obvious external constraints. Remove stale or redundant comments in touched code; repair the underlying implementation rather than explaining a workaround.

For substantive changes:

**Start at the Product Passport, check the owning code, change one path, prove real behavior, update the map.**

The [Product Passport](docs/product-passport/README.md) is a navigation map from features to owning code, user journeys and verification routes; a linked test is not proof until it has actually run. DUNE says to read that code before you edit, add a test for the change, and update the map afterwards.

DUNE is deliberately **not** a skill, a plugin or an agent, and nothing "invokes" it. It is a written contract ([the DUNE handbook](docs/dune.md)) that shows up in three places:

- **In this repo, always.** A short DUNE block in `CLAUDE.md` is loaded every session.
- **In any project with the skills installed, when a task loads one.** [Delivery Loop](plugins/agent-workflow/skills/delivery-loop/SKILL.md), [Product Passport](plugins/agent-workflow/skills/product-passport/SKILL.md) and [Architecture Gardener](plugins/agent-workflow/skills/architecture-gardener/SKILL.md) each have a short DUNE section. Skills load only when a task calls for them or you ask for one by name.
- **On every pull request.** The [pull request template](.github/pull_request_template.md) has a "DUNE impact" section.

The standing instructions that sync copies into other projects do not mention DUNE. The [pruning note](docs/agentic-workflow-pruning-2026-11-13.md) records the decision not to add a separate DUNE skill or agent.

## How the Claude Code setup works

The flow is: **canonical skills and practices, then a package for each host, then an install you choose, then a check on real tasks.**

- The skills live in [`plugins/agent-workflow/skills/`](plugins/agent-workflow/skills/).
- Reviewed lessons live in [`learnings/`](learnings/) and [`kb/`](kb/). A generated index lets an assistant look up one rule instead of loading everything. Start at `kb/INDEX.md`.
- A task router ([`plugins/agent-workflow/route/`](plugins/agent-workflow/route/)) suggests the context to load, the model tier and the checks to run. For prompts about logging secrets it also names the security skill.
- Two advisory hooks use the router. A prompt hook prints the suggestion. A Stop hook flags new explanatory comments, workarounds without an issue and new dependencies without a recorded decision.
- The prompt hook writes one metadata line per prompt to `~/.claude/route-log.jsonl`: tier, model, context, skill, length and a hash of the project. It never stores the prompt text. Set `ROUTE_LOG=off` to turn this off, and run `node scripts/route-report.mjs` for a summary.
- Sync also adds `.github/workflows/dune-comments.yml` to a repo that has a `.github` folder and no such file. It reports new explanatory comments on each pull request without failing it. Remove `"--advisory"` from that file to make it block. A new repo should block from the start. An existing repo stays advisory until its added-comment warnings stay clean through normal maintenance.
- A source merge, a passing CI run, an installed plugin and a proven end-user result are four separate milestones. Treat them separately.

### Shipping pull requests

Delivery Loop uses Claude Code's native shipping when it is available and you have authorized it. Other hosts use their own tools. Managed review, fix and approval policies are opt-in, and this repo does not install or sync them. See the [shipping contract](plugins/agent-workflow/skills/delivery-loop/references/native-shipping.md).

## Plugins in the marketplace

| Plugin | Purpose |
| --- | --- |
| `agentic-workflow` | The full Claude Code edition (24 skills). Published as `claude-workflow` through 2026.11.3. |
| `21st` | Pinned UI tooling maintained by someone else. |
| `ponytail` | An optional upstream plugin, pinned to 5.4.0, for the Lean + Ponytail setup. |

The repository is `ogfrench/fpe-agentic-workflow`. The plugin ID stays `agentic-workflow`, with the existing FPE logo. Renaming the repo does not rename or republish installed plugins.

## Documentation

- [Plugin product map](plugins/agent-workflow/skills/product-passport/references/plugin-product-map.md): skill ownership, supported hosts and release boundaries.
- [Product Passport](docs/product-passport/README.md): the architecture map and the [full source inventory](docs/product-passport/inventory.md).
- [DUNE handbook](docs/dune.md): the change loop, verification, CI and releases.
- [Maintainer guide](docs/maintainers-guide.md): architecture, setup, sync, knowledge base, CI and security.
- [ChatGPT edition](docs/agentic-workflow-chatgpt.md): contents, install and integrity checks.
- [Host capability standards](docs/host-capability-standards.md): what instructions, tools and checks can and cannot do on each host.
- [Skill evaluations](plugins/agent-workflow/evals/README.md): the test cases behind the skills.
- [Contributing](CONTRIBUTING.md): pull request rules, tests and privacy controls.

## Releases

[Latest GitHub release](https://github.com/ogfrench/fpe-agentic-workflow/releases/latest). Each dual-host release has separately validated Claude and ChatGPT ZIPs and their checksums. [Release notes](docs/releases/) list the changes and what was not verified. Source, package, published release and installed host are different states. A published archive does not update an existing account installation.

Both editions use `YYYY.MM.N` versions and are checked for version parity. Tags use `vYYYY.MM.N`. See the [release conventions](docs/maintainers-guide.md#release-versioning-and-publication).

This repository is public by design. Private client code, research data, credentials and project-specific evidence belong in the repositories that own them.
