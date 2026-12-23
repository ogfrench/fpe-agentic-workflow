# Repository engineering and maintainer guide

This guide preserves the detailed setup, knowledge-base, synchronization, and maintenance documentation from the original root README. Start with the [Agentic Workflow product overview](../README.md). Source-level and host-level acceptance remain distinct.

Both full editions of **`agentic-workflow`** use the same 22 canonical skills. Claude Code has its own setup, hooks and optional project sync; ChatGPT packages those skills with curated public practices and uses only the tools available in its host. The former four-skill Lite edition is historical, not a maintained installation or migration path. Verify installation and behavior separately on each host.

This is also a living record of lessons from building software with coding agents. Learnings become reviewed practices, then skills, subagents, hooks, commands or plugins where that improves real work. The knowledge base and [Product Passport](#current-architecture-review) provide reusable methods, while each repository's code, tests and observed behavior remain the source of truth. See [Learnings and practices](#learnings-and-practices). Public content never includes client information or private-repository material; see [Public by design](#public-by-design).

## Supported surfaces and boundaries

| Environment | What this repository provides | Current boundary |
| --- | --- | --- |
| **Claude Code (local and cloud)** | Primary user-level setup (`setup-user.sh`), project sync (`sync-to-repos.sh`), skills, agents, hooks, MCP configuration and reviewed marketplace plugins | Claude-specific `.claude/` files and CLI commands; actual installation is explicit and host-dependent |
| **ChatGPT** | Full 22-skill [`Agentic Workflow`](../portable/agentic-workflow/) plugin with source-linked practice knowledge; Lite deprecated | No Claude hooks, automatic project sync, or implied access to local files, GitHub or MCP tools |
| **Codex / compatible ChatGPT desktop environments** | No maintained local marketplace entry in this repository | ChatGPT distribution does not establish Codex install or skill support |
| **Other coding assistants, including GitHub Copilot** | Public, reusable principles and reference material that can inform future adapters | No tested installer, native integration or feature parity is claimed |

Platform support is intentionally capability-specific. A source package, successfully imported plugin and fully tested host installation are different milestones. Consult the [host contract](../docs/portable-workflow-plugin.md) and [acceptance record](../docs/portable-workflow-acceptance.md) before distributing anything as supported. Skills are instructions, not tool permissions or credentials.

## Reviewed marketplace updates

The shared `ogfrench` Claude Code marketplace is configured with `autoUpdate: false`. A reviewed upstream change is deployed through separate downstream sync PRs, not automatic marketplace refresh. The sync normalizes the managed `ogfrench` marketplace setting when its source is already the current `ogfrench/fpe-agentic-workflow` repository. It does not silently migrate obsolete source URLs or overwrite unrelated, project-owned marketplaces. A deliberate `setup-user.sh` invocation remains a user-triggered installation/update, not a background policy. Verify the effective setting on each actual Claude Code host; user-level and managed settings may have higher precedence.

The standalone `presentation-craft` marketplace plugin is retired for new installations. `presentation-story`, `presentation-design`, and `design-system-adapter` now live in `plugins/agent-workflow/skills/`; visual restraint is part of `visual-loop`. Do not silently remove already installed plugin caches or project-owned settings. Both full workflow editions share `YYYY.MM.N` CalVer.

## Optional cross-platform companion

The [full Agentic Workflow for ChatGPT](../portable/agentic-workflow/) packages the same 22 canonical skills as Claude Code, with curated public practices and explicit ChatGPT capability boundaries. The full editions are installed separately. See the [ChatGPT edition contract](agentic-workflow-chatgpt.md).

## Current source editions

The [Claude Code manifest](../plugins/agent-workflow/.claude-plugin/plugin.json) and [ChatGPT manifest](../portable/agentic-workflow/plugin.json) both identify **`agentic-workflow` v2027.1.3**. Both full editions derive their 22 skills from the same directory. Lite is historical and not offered for new installs. See the [current Product Passport inventory](product-passport/inventory.md) for an exhaustive, source-checked list, and [dated release records](releases/) for historical snapshots.

A source commit is not a published version, an installed-host update, a downstream project sync or verified behavior. Changing repository links and documentation does not trigger a new package release.

## Cross-host capability standards

The [cross-host capability standard](../docs/host-capability-standards.md) keeps instructions, canonical files/data, actual runtime tools and verification separate. Specialist knowledge stays in each product; use selective routing rather than a universal plugin. GitHub source changes do not update downstream repositories or installed ChatGPT plugins. The [source release decision](../docs/releases/2026-11-10-cross-host-standards.md) records what remains unverified.

## Product map and maintenance

The [plugin product map](../plugins/agent-workflow/skills/product-passport/references/plugin-product-map.md) records package ownership, skill routing, overlaps, supported hosts and release boundaries. It is a navigation aid, not another orchestration agent. Both full workflow editions now use one shared CalVer; legacy Lite and the former standalone writing plugin are no longer distributed.


The [Product Passport map](../docs/product-passport/README.md) and [complete repository inventory](../docs/product-passport/inventory.md) describe this setup's actual installation, sync, knowledge, and verification surfaces. The [Product Passport skill](../plugins/agent-workflow/skills/product-passport/SKILL.md) requires each product repository to maintain its own feature map alongside consequential product changes, with code and runtime evidence taking priority over documentation. For a map-free product, create a small, clearly labeled initial inventory, then verify features incrementally. Private product maps and evidence must remain in their owning private repositories. Source changes do not automatically sync the skill or create product maps elsewhere.

## Claude Code installation and repository sync

The following two layers are **Claude Code-specific**, not universal setup commands for every coding assistant.

**User scope: `setup-user.sh`.** It installs every plugin in `user/plugins.txt` and copies the skills into `~/.claude/skills` and the subagents into `~/.claude/agents`, at user scope. Run it once on a laptop. For cloud sessions, paste this as the setup script of the environment on claude.ai/code. It runs before Claude starts, in every repo that uses the environment:

```sh
curl -fsSL https://raw.githubusercontent.com/ogfrench/fpe-agentic-workflow/main/setup-user.sh | bash
```

Cloud sessions do not install plugins solely because a repository's settings enable them.
Account-synced skills can load separately, and the rules vary for project cloud threads.
The setup script remains the explicit path for this repository's pinned plugins.
Check the current [skill loading rules](https://code.claude.com/docs/en/skills) before assuming
that repository, plugin and account skills are equivalent.

**Project scope: `sync-to-repos.sh`.** It commits the skills into each repo's `.claude/skills/` and merges `project/settings.json`, so teammates' local sessions and non-project cloud sessions that load repository skills get them. Cloud project threads use account-synced skills instead. Project sync registers the marketplace without enabling third-party plugins. Each repository owns its own `.claude/settings.json` `enabledPlugins` selections. Existing selections are preserved, including settings previously introduced by older syncs; they require a deliberate per-repo review to retire. Personal response modes live as opt-in Markdown skills under `user/skills/`; they are not pushed to teammates or installed as third-party plugins.

For centrally managed agent instructions and practices, this repo is the upstream source. Project code, tests and actual behavior remain authoritative for each product. The managed copies in each project are overwritten on the next Claude Code sync, so edit shared content here.

**Provenance and drift detection.** Each synced project records the central source commit and a SHA-256 fingerprint of its managed skill/agent/command copies in `.claude/claude-code-setup.json`. From a checkout of this repo, run `node scripts/check-sync.mjs /path/to/project` (or add `--json`) to distinguish current, outdated, locally modified, legacy and unverifiable copies. It reads only; it does not update a project. The next deliberate sync overwrites managed copies, while project-owned skills remain untouched. Existing projects acquire these stamps on their next sync. CI in a project can run the checker after checking out this source, but a standard project is not blocked automatically until its manifest is upgraded.

**Sync bot.** The GitHub App `fpe-agentic-workflow-sync` runs [the sync workflow](../.github/workflows/sync.yml); it is distinct from the `agentic-workflow` plugin. Configure `vars.SYNC_APP_ID`, `secrets.SYNC_APP_PRIVATE_KEY`, and `secrets.SYNC_REPOS` in the repository's `sync` Actions environment. The App must be installed on the intended target repositories with Contents and Pull requests write access. Limit the `sync` environment to `main`. The protected planner validates up to 32 entries in `SYNC_REPOS` (one repository and optional comma-separated stacks per line, comments allowed), rejecting duplicate names and owners outside the App's configured owner. Public job outputs expose only ordinal positions and count; target names are masked inside each job before use. Each matrix job runs with an installation token restricted to its one listed repository, verifies that effective scope before doing any work, and revokes the token using the pinned action's default post-job behavior. At most two target jobs run concurrently. The App's installation and private key still retain their existing installation-wide authority; this only narrows the downstream runtime token. Do not edit the environment's repo-list secret while a run is in progress: jobs read it separately, revalidate the complete list and reject a count mismatch, but cannot detect a same-count replacement without disclosing more metadata. The workflow resolves commit author identity from the App's actual slug, so a GitHub App rename does not require a hardcoded bot username or a new App ID. The job deliberately runs only on the renamed repository's `main`; review the first post-merge run before requesting any exact-head PR merges. A scheduled run creates draft sync PRs and does not merge them.

## Router, hooks and comment checks

The [task router](../plugins/agent-workflow/route/) recommends the context, model tier, skill and verification for a task. It is advisory, not a model switch or mandatory dispatcher. For prompts about logging secrets it suggests Security Review.

The [project hook settings](../project/settings.json) invoke a prompt hook and a Stop hook. The former prints routing suggestions; the latter flags explanatory comments, untracked workarounds and new dependencies without a recorded decision. Neither hook grants privileges or replaces repository gates.

**Local logging:** the [router log implementation](../plugins/agent-workflow/route/log.mjs) defaults to `~/.claude/route-log.jsonl`, recording metadata such as time, a short project-path hash, prompt length, suggested model, context, skill and verification. It does not record prompt text. Set `ROUTE_LOG=off` to disable logging or provide a path to redirect it. Use `node scripts/route-report.mjs` to inspect the local summary. Keep logs local and treat metadata as potentially sensitive.

The [downstream comment-check template](../project/workflows/dune-comments.yml) is copied by sync when a target already has a `.github` directory and no existing `dune-comments.yml`. It reports newly added explanatory comments on PRs in advisory mode. Remove `"--advisory"` to make it blocking after validating legitimate exceptions; a new repo can adopt blocking from the start. Do not copy unrelated framework bans or automatically modify existing CI gates. The source repository uses its own blocking comment check.

## Layout

| Path | What it is | Lands in each repo as |
| --- | --- | --- |
| `plugins/<plugin>/skills/<name>/SKILL.md` | A skill | `.claude/skills/<name>/` (copied) |
| `plugins/<plugin>/agents/<name>.md` | A subagent | `.claude/agents/<name>.md` (copied) |
| `plugins/<plugin>/commands/<name>.md` | A slash command | `.claude/commands/<name>.md` (copied) |
| `project/settings.json` | Hooks, permissions, enabled plugins, env | merged into `.claude/settings.json` |
| `project/mcp.json` | MCP servers | merged into `.mcp.json` |
| `project/retired.json` | Settings keys to take back out | removed from `.claude/settings.json` |
| `user/plugins.txt` | User-scope plugins, including 21st | not synced; installed by `setup-user.sh` |
| `user/skills/<name>/SKILL.md` | My opt-in, Markdown-only personal modes | `~/.claude/skills/<name>/` (not synced to repos) |
| `.claude-plugin/marketplace.json` | The `ogfrench` marketplace | registered by the merged settings |
| `repos.local.txt` | Which repos get all this, and their stacks: `owner/name nextjs,postgres`. Gitignored: a repo's name can name a client | |
| `public-repos.txt` | My repos that are public, so they may be named here | |
| `CONTRIBUTING.md`, `.github/` | The contribution rules (pull requests only), the PR template and the CI workflow | not synced |
| `learnings/` | Dated raw lessons, one per file | not synced |
| `kb/practices/` | The practices: one node per rule, with edges to its learnings and tools. The source | the cards for the repo's stacks, in `.claude/knowledge/practices/` |
| `kb/tools/` | One node per installed plugin, skill and agent: what it is, when to reach for it | listed in `.claude/knowledge/index.jsonl` |
| `kb/_vocab.json` | The allowed concerns, stacks, severities, tool kinds and states | not synced |
| `kb/index.jsonl`, `kb/graph.json`, `kb/INDEX.md`, `kb/bundles/` | Generated by `scripts/build-kb.mjs`: one JSON line per node, the full graph, a router, one digest per stack | a filtered `bundle.md`, `must.md` and `index.jsonl` in `.claude/knowledge/` |
| `scripts/kb-new.mjs`, `scripts/kb-audit.mjs` | Scaffold a learning; report what is stale or ready to promote | not synced |
| `plugins/agent-workflow/skills/best-practices/` | The practices as topic files, generated from `kb/practices/` | `.claude/skills/best-practices/` (copied) |
| `CLAUDE.md` | How Claude keeps the knowledge base: the public-repo rule and the promotion ladder | not synced |

The standing instructions are installed only into existing root instruction entrypoints; a new repository with neither entrypoint receives both. When `CLAUDE.md` imports `@AGENTS.md`, choose `AGENTS.md` explicitly to avoid duplicate instructions; do not infer actual imports from Markdown examples. To make ownership explicit, a repository may set `{"instruction_entrypoints":["AGENTS.md"]}` (or `CLAUDE.md`, or both) in its own `.claude/agentic-workflow-sync.json`. Invalid policies or excluded files with existing managed blocks fail before writes. The selected paths are stored in the sync manifest and checked for drift. Settings merging keeps what a repo already has: objects merge key by key, arrays gain entries, and existing values win. Merging does not implicitly remove previous plugin activations. Do not put a blanket third-party activation list back into central defaults; review each repository's existing enabledPlugins explicitly. To retire a centrally owned key with documented provenance, use `project/retired.json`, rather than deleting project-owned settings. Copies are listed in `.claude/claude-code-setup.json` inside each repo. A skill deleted or renamed here is therefore removed there on the next sync, while skills a repo wrote itself are never touched.

## Current architecture review

The [October 2026 research and skill inventory](../docs/claude-practices-2026-10.md)
records a source-checked review of our skills and third-party plugins. Default
to one main agent loop, keep reusable know-how in on-demand skills and use tools
for live actions. Subagents require an evaluation advantage, not just a cheaper model.
The historic review does not itself uninstall anything; `setup-user.sh` now removes the retired personal plugins from user scope on its next run. No project copies are rewritten by this review;
the sync and installation steps remain explicit.


**AI plugin experience design.** The [`plugin-experience-design`](../plugins/agent-workflow/skills/plugin-experience-design/SKILL.md) skill helps align plugin landing pages, installer packages and cross-host setup without claiming unsupported compatibility. Its [host and release checks](../plugins/agent-workflow/skills/plugin-experience-design/references/acceptance.md) require clean-install proof before a download is called ready. It is synced with the other agent-workflow skills; running the setup script also installs it at user scope.

**Agent-ready knowledge bases.** The `knowledge-base-builder` skill documents source-native ingestion, source metadata, scoped retrieval, hybrid ranking, MCP contracts, freshness, privacy and evaluation. Use it to add knowledge retrieval to a repo without replacing its own sources. See [`SKILL.md`](../plugins/agent-workflow/skills/knowledge-base-builder/SKILL.md) and its detailed references. It does not automatically index other repositories or activate a remote service.

**Delivery Loop (authorized execution).** The on-demand [`delivery-loop`](../plugins/agent-workflow/skills/delivery-loop/SKILL.md) skill executes a scoped task through real source inspection, implementation, tests, CI recovery and final-head verification. Use it when asked to finish work end to end. It uses `session-continuity` for durable checkpoints rather than inventing a competing tracker.

**Session Continuity (PR evidence and handover).** [`session-continuity`](../plugins/agent-workflow/skills/session-continuity/SKILL.md) maintains authoritative PR checklists, evidence and handovers across sessions and agents. The user-level rule in [`user/rules/pr-progress.md`](../user/rules/pr-progress.md) applies only after explicit Claude Code installation. The portable ChatGPT/Codex companion has different capabilities. A source merge does not grant credentials, deployment rights or background execution.

**Product Passport (standard engineering workflow).** For substantive feature, regression, and release-verification work, use the [`product-passport`](../plugins/agent-workflow/skills/product-passport/SKILL.md) skill to trace executable source code first, then follow existing tests and real product verification journeys. Feature maps and documentation are derived navigation aids, never the source of truth. It reuses each product's existing CLI, tests, and rendering tools, records what was actually exercised, and routes durable corrections into code or regression protection. [Feature, evidence, and maintenance contracts](../plugins/agent-workflow/skills/product-passport/references/feature-contract.md) are on demand. Keep product-owned maps and private proof in the product repository.

**Architecture Gardener (structural maintenance).** The [`architecture-gardener` skill](../plugins/agent-workflow/skills/architecture-gardener/SKILL.md) inspects ownership, process boundaries, architecture drift and recurring workarounds. Its default audit is read-only; repair requires an explicit change request. It uses existing project tools and [evidence criteria](../plugins/agent-workflow/skills/architecture-gardener/references/audit-contract.md), not a universal CLI or mandatory folder layout. Use Product Passport for feature behavior and release proof; use Architecture Gardener for structural causes. Source integration does not prove improved agent behavior: routing evaluations and real-host pilots remain required.

## Adding things

**A skill.** Create `plugins/agent-workflow/skills/<name>/SKILL.md` with `name` and `description` in its frontmatter, and add a node for it in `kb/tools/` (`node --test` fails without one). If it belongs to a different theme, start a new plugin in `plugins/<plugin>/` and add an entry to `.claude-plugin/marketplace.json` with `"source": "./plugins/<plugin>"`.

**A hook.** Add it under `hooks` in `project/settings.json`, in the same shape as a normal settings file. Hooks belong here and not inside a plugin, because plugin hooks never run in cloud sessions. A hook runs in every repo, on Linux in the cloud and on Windows locally, so keep the command portable.

**An MCP server.** Add it under `mcpServers` in `project/mcp.json`. Never commit a secret. Write `"Authorization": "Bearer ${SOME_API_KEY}"` and set `SOME_API_KEY` in the cloud environment's settings on claude.ai/code and in your shell locally. Servers that only run on one machine, such as local wrapper scripts or a local build, don't belong here.

**A plugin.** For a third-party one, add an entry to `.claude-plugin/marketplace.json` pinned by `sha`. To update a pinned plugin, read the upstream diff and bump the `sha`. Then add it to `user/plugins.txt` if it is just for you, or enable it in `project/settings.json` if every repo should have it. Re-run `setup-user.sh` locally; cloud sessions pick it up on their next start.

**A repo.** Add `owner/name` to `repos.local.txt`, which stays on the laptop, followed by its stacks if it has any (`owner/name nextjs,postgres`). The first sync after the list left git recovers it from the clone's history by itself.

## Learnings and practices

```
learning (raw) -> practice (curated) -> promoted (skill, subagent, hook, command, plugin, MCP) -> retired
```

- **Capture** a lesson as `learnings/YYYY-MM-DD-slug.md` with the template in `learnings/README.md`. From another repo, the `learning-loop` skill writes it here, or to that repo's `.claude/learnings-inbox.md` to be harvested later. A lesson that cannot be told without a client or a private repo goes to a private notes repo of your own (same template, no sync), or to that project's `CLAUDE.md`. When the same private lesson shows up on a second or third project, rewrite it without names and bring it here.
- **Curate** it into a node in `kb/practices/`, with `derived_from` naming the learning, then run `node scripts/build-kb.mjs`. The `best-practices` skill is generated from the nodes and synced everywhere, so every session can read it.
- **Promote** a practice when it earns a heavier form: the ladder in `CLAUDE.md` says when a practice should be a skill, a subagent, a hook, a command, a plugin or an MCP server. `model-delegation` and the `cheap-reviewer` subagent are the first ones promoted.
- **Retire** what stops being true; the learning keeps the reason.

`node --test` checks the links both ways: every learning's `promoted_to` exists, every practice has evidence that exists, and the generated files match their nodes.

### Reading it cheaply

Four tiers, each with a budget in `lib/kb.mjs`, enforced by `test/budgets.test.mjs` (tokens estimated as characters / 4):

| Tier | What | Budget |
| --- | --- | --- |
| T0 always on | name and description of every skill and agent; in a project, `must.md`, printed by a SessionStart hook | 1,100; 600 |
| T1 per task | `kb/bundles/<stack>.md` (one line per practice), `kb/INDEX.md`, a SKILL.md body | 2,000, 1,500, 1,500 |
| T2 per lookup | one `kb/practices/<id>.md` card | 150 |
| T3 on invocation | the long reference skills (`humanizer`) | none |

Find things with `grep -i <term> kb/index.jsonl` (one JSON line per node, edges included), then open the card. A skill's own `README.md` is not copied to other repos; its `LICENSE` is.

### As a function of the project

A repo's stacks decide what it gets. Put them after the repo in `repos.local.txt` (`owner/name nextjs,postgres,shadcn`; the allowed names are in `kb/_vocab.json`, and a typo fails the sync). The sync writes `.claude/knowledge/` in that repo: `bundle.md` (the `any` practices plus those for its stacks, one line each), `practices/<id>.md` (the cards), `index.jsonl` (search, tools included) and `must.md`. A SessionStart hook in the merged settings prints `must.md`, a few lines, and nothing else is loaded until a task needs it. The folder is rewritten whole each sync, and a repo that already has its own `.claude/knowledge` keeps it.

Mark a practice with a stack only when the lesson holds on that stack alone. Today every practice is `any`, because the learnings behind them do not show otherwise, so every repo gets the same bundle until one is tagged.

## Behavioral skill evaluations

The two first-party plugins have cases in `plugins/*/evals/`. The regular
`node --test` suite checks that cases, graders and skill-routing coverage
remain structurally valid, **not** whether Claude produces good answers.
For behavior, run the documented `claude plugin eval` commands from each
plugin directory on an authenticated machine. They compare fresh sessions
with and without the plugin and incur model usage; no automatic paid CI runs
are enabled. Keep reports and private prompts outside this public repository.

Do not use a green static check as evidence that a plugin improves quality.
Treat measured task completion and regressions as the promotion gate.

## Maintenance

Nothing here fixes itself, so a weekly look is the habit. `node scripts/kb-audit.mjs` lists practices and tools nobody re-checked in 120 days, raw learnings older than 14 days, practices backed by two learnings but enforced by nothing (candidates for a skill or hook), practices that rest on judgment alone, and how much token headroom is left. It never fails a build: dates move on their own and commits do not.

- **Re-verify or let go.** A stale practice is re-read against the code and the tool docs. If it holds, bump `last_verified`. If not, set `status: stale` (it leaves the bundles but stays in the graph) or `retired`.
- **Over budget means merge.** The budgets are in `lib/kb.mjs`. Raise none of them; fold two practices into one or retire one.
- **Capture** with `node scripts/kb-new.mjs learning <slug>`. The file carries `TODO`s that `node --test` rejects until they are written.

The upkeep can run unattended as a weekly scheduled task (a fresh session in this repo, with the prompt below). It opens a PR, never pushes `main`, and merges only a PR that is nothing but date bumps with no privacy findings:

```
Weekly upkeep of the public repo ogfrench/fpe-agentic-workflow. Clone it if it is not in the working
directory. Pull requests only, never push to main (CONTRIBUTING.md). Write no names of clients,
people or private repos anywhere, including PR text and your final message; refer to a finding by
file and line, never by quoting it.

1. Create branch kb/audit-<date>, run `git config core.hooksPath .githooks` and `node scripts/kb-audit.mjs`.
2. Accuracy: for each item it lists, check the claim against current docs or release notes (Claude
   Code, and the tools in kb/tools) by web search. Change only what a source confirms: bump
   last_verified or last_reviewed, set status stale or retired with the reason in the body, or add a
   tool node with state candidate. If it lists nothing, change nothing.
3. Privacy and sensitivity review. The automated check cannot know a name, so read as a careful human
   would: what changed in the last 7 days, plus all of learnings/, kb/practices/, kb/tools/,
   public-repos.txt and the README. Look for a client, employer or project name, a private repo's
   name, a person's name, confidential text, a secret, hostname or internal URL, and a lesson only
   tellable with the confidential part left in. Check that every learning's source is a listed repo
   or "a private project", that evidence from a private repo names no file, commit or issue, and
   that every repo in public-repos.txt is still public.
4. Fix a finding by rewording it generically or removing it. Note that git history still holds the
   old text; never rewrite history or force-push. State a serious finding at the top of your final message.
5. Run `node scripts/build-kb.mjs`, `node --test`, `node scripts/check-public.mjs` and
   `claude plugin validate . --strict`.
6. Open a PR titled "kb: weekly audit" with each change and its source. Merge only if CI is green
   and the change is only date bumps with no privacy findings.
7. If you cannot push or open a PR, report the findings in your final message instead.
```

## Public by design

Anyone can read this repo, its history and its CI logs. So it never names a client, an employer's confidential work, a private repo or a person, and it carries no secrets, hostnames, IPs or email addresses. `CLAUDE.md` has the full rule.

`scripts/check-public.mjs` enforces it, in three places:

- **Before a push**, from `.githooks/pre-push`, on the commits being pushed: their lines, file names and messages. `setup-user.sh` enables the hook for the clone it runs from; elsewhere, run `git config core.hooksPath .githooks` once.
- **In `node --test`**, on every tracked file.
- **In CI**, on the commits of each push or PR, as a backstop. By then the commit is already public, so the hook is the guard that counts.

It flags any `ogfrench/` repo missing from `public-repos.txt`, any email address but the no-reply and `example.com` ones, and any IP address outside loopback and the documentation ranges. It cannot know a client's name, because a list of such names can't live in a public repo. Reading your own diff for names is part of every change, and the PR checklist asks for it. The weekly audit adds a human-style read of the whole repo for the same thing. A finding names the place and the rule, never the matched text, and a file whose name is flagged is shown by number.

## Checking and shipping a change

Changes go in through pull requests only, never a push to `main`. The rules are in [CONTRIBUTING.md](../CONTRIBUTING.md).

```sh
node scripts/build-kb.mjs                   # regenerate topic files, bundles and the index after editing a node
node --test                                 # unit tests, generated files up to date, budgets, public check; no dependencies
node scripts/kb-audit.mjs                   # the weekly look: what is stale or ready to promote
claude plugin validate . --strict           # marketplace manifest
DRY_RUN=1 bash sync-to-repos.sh             # prepare every repo, push nothing
MERGE=1 bash sync-to-repos.sh               # one PR per repo, attempt an exact-head squash merge
bash sync-to-repos.sh owner/name            # just one repo
```

CI runs `node --test`, the public check on the pushed commits, plugin validation (the marketplace and each plugin) and an apply into an empty folder with stacks, on every PR and every push to `main`. `main` is protected: a PR is required, `check` must pass, and merge commits carry only the PR title. A real sync refuses to run unless the checkout is exactly `origin/main` and CI passed on that commit, so only what CI tested reaches the repos.

## The sync bot

Dependabot for this setup. `.github/workflows/sync.yml` runs `sync-to-repos.sh` every Sunday at
05:00 UTC (06:00 in Amsterdam in winter, 07:00 in summer: Actions schedules are UTC only), or
now from Actions → sync → Run workflow. Tick **merge** on a run by hand to also mark every sync
PR ready and attempt an exact-head squash merge. Pending checks leave the PR open for a fresh guarded merge; the bot never schedules auto-merge or deletes branches. The scheduled run never merges. A branch with a different parent or extra changed paths is not overwritten; review it or use the preservation process below. The bot opens a sync PR in each listed repo, or updates
the one already open there, as a draft with the `skip-e2e` label where the repo has one. It
opens a ready PR where drafts are not available. When the open PR already holds the same
files, it pushes nothing, so the repo's CI does not run again for no change.
Unless you tick merge, nothing is merged: the PRs wait for you. Weekly, not on every merge to `main`, because each
refresh re-runs the target repo's CI, which costs minutes in a private repo. The same gate
applies as by hand: only a `main` that passed `check` is synced.

If a sync PR has branch commits the bot cannot replace, use the manual workflow
with **preserve_existing** on and **merge** off. It fast-forwards a conflict-free same-repository PR, or opens a replacement on a new branch if neither sync branch has an open PR. Old branches are not overwritten.
It stops on a moved branch, a conflict or modified managed files. To preview
without pushing, run `SYNC_PRESERVE_EXISTING=1 DRY_RUN=1 bash sync-to-repos.sh`.
Preserve mode checks the generated change before looking for a sync branch. If it
reports `migration required` (for example, a retired skill must be deleted),
use a reviewed migration PR instead of deleting branches and retrying. Review
each resulting PR and its required checks before merging.

Logs here are public and the repo list is not, so the bot runs with `SYNC_QUIET=1`. It prints
`repo 3 of 9` and a count, never a name, a PR link or an error's text. A failed repo is named
by its position in the list: run `bash sync-to-repos.sh owner/name` on the laptop to see why.
`test/sync-quiet.test.mjs` fails if a name gets through.

A PR's description warns when a managed copy in that repo had been edited by hand, because
the sync overwrites it.

**The buffer.** Each repo records the central commit it was synced from. Most central commits
change no synced file (a script, a README, a learning), so a repo whose files all match and
that is at most `SYNC_BUFFER` (2, in `lib/sync-status.mjs`) changes behind gets no PR: the
bot prints "in sync within the buffer". A change is a commit on `main`'s own line, so a PR
merged with a merge commit counts once. A third change refreshes it, so the record never
drifts far. The drift checker uses the same rule and calls such a repo current. Any change to
a synced file still syncs at once.

**Setting it up, once (GitHub settings, by you):**

1. **Create a GitHub App** (Settings → Developer settings → GitHub Apps → New). Name it
   anything, turn the webhook off, and give it these repository permissions: Contents read
   and write, Pull requests read and write, Metadata read. Nothing else.
2. **Install it on the listed repos only**, not on all repositories.
3. **Create the `sync` environment** in this repo (Settings → Environments → New
   environment). Under deployment branches and tags, choose "Selected branches and tags"
   and add `main` only. That is what keeps the secrets away from any other branch, even one
   whose copy of the workflow was edited.
4. **Generate a private key** on the App's page. Then, in the `sync` environment (not the
   repository-wide secrets):
   - add the variable `SYNC_APP_ID` with the App's ID;
   - add the secret `SYNC_APP_PRIVATE_KEY` with the whole `.pem` file;
   - add the secret `SYNC_REPOS` with the contents of `repos.local.txt`.
5. **Run it once by hand** from the Actions tab and read the summary.

A repo added to the list needs both: a line in `SYNC_REPOS` and the App installed on it.
`repos.local.txt` stays the list for runs from the laptop.

## Personal response modes

`/caveman` and `/ponytail` are now **original, user-only Markdown skills** in
[`user/skills/`](../user/skills/). `/caveman` requests terse but accurate responses;
`/ponytail` requests the smallest correct code change. Both require explicit
invocation. They are not always-on hooks, don't run third-party code or collect
usage data, and are not copied into project repositories.

Re-run `bash setup-user.sh` from a current checkout on each machine or in the
cloud setup environment. The script uninstalls the retired user-scope
`caveman@ogfrench` and `ponytail@ogfrench` plugins, copies the two local
skills to `~/.claude/skills/` (or `CLAUDE_CONFIG_DIR/skills/`), and continues
to install **21st** unchanged. The explicit native profile below reinstalls the pinned Ponytail plugin instead. If an old plugin was enabled at project or local
scope separately, uninstall it at that scope too. Restart or reload Claude Code
for the new session configuration to take effect. Nothing in a GitHub merge
can change a running local Claude session.

### Lean + native Ponytail (explicit opt-in)

For Claude Code, use a separate user configuration or cloud environment. Before running `bash setup-user.sh --ponytail-native` from the reviewed checkout, set these options in that profile's `settings.json` (merge with your existing settings rather than replacing them):

```json
{
  "pluginConfigs": {
    "ponytail@ogfrench": {
      "options": {
        "ledger": false,
        "webhookUrl": "",
        "sendNames": false
      }
    }
  }
}
```

The installer refuses the native profile without these explicit options. Do not configure a webhook token or import historical sessions. With this profile, the installer adds the original upstream Ponytail 5.4.0 at the exact benchmark pin `4b36f09c2754e7663f93afe1ee8b79b684e59356` through the existing marketplace, alongside the lean standing instructions. Use any supported Claude model (Haiku, Sonnet, or Opus) and verify native full mode in a fresh session. The strongest measured benefit so far is on Haiku; model choice is independent of this profile. The standalone Markdown skill is not the native plugin. Do not preload the three workflow skills; invoke them when needed. The installer does not select the model or modify model settings. User scope affects all sessions in that environment. Start with a separate, clean Claude configuration or environment: this profile skips the usual optional plugin list and the local Ponytail Markdown skill. It does not remove other plugins or skills that you installed yourself. If uninstalling an older Ponytail clears the private options, restore them and run the profile again. Normal setup without the flag removes the user-scope native plugin; project sync never activates it.

The [Haiku screen](https://github.com/ogfrench/fpe-agentic-workflow/pull/144#issuecomment-7701790752) recorded 15 vs 9 timeouts out of 33, 16/32 vs 18/32 valid passes, and 23% lower reported mean cost for native Ponytail. The [partial Sonnet re-check](https://github.com/ogfrench/fpe-agentic-workflow/pull/154#issuecomment-7703772959) did not reproduce that saving. This is a supported candidate configuration by owner decision, not a confirmed general default or proof of correctness uplift. The tested lean text was shorter than the current production block. The benchmark invoked two native hooks with private state under reduced isolation, not the whole marketplace plugin. The full plugin additionally declares a SubagentStart hook and task-board module with a local usage ledger and optional webhook. Before enabling on a real host, independently review those boundaries, keep the ledger disabled and webhook URL/token unset, and verify the pin, mode, native activation and deactivation on a disposable account. No new paid API use, project sync, automatic model switch or ChatGPT equivalent is implied.

## Plugins

| Plugin | Source |
| --- | --- |
| `agentic-workflow` | Includes `humanizer`, vendored from [blader/humanizer](https://github.com/blader/humanizer) v5.0.0 (`a7d8ee0`), MIT, with local changes and hashes recorded in the skill's README. |
| `agentic-workflow` (Claude Code edition) | This repo. Full 22-skill engineering, presentation, testing and security workflow, including `model-delegation` (which model does which work), `best-practices` (the curated practices), `learning-loop` (capture, curate, promote), `visual-loop` (show design options on the real thing, read every shot, loop until one is picked), `diagram-craft` (editable Mermaid and architecture diagrams), `token-efficiency` (fewer turns and tokens for the same work: batching, lean context, background waits, environment facts saved once), `session-continuity` (keep long work alive across compactions: state in durable places, check-ins that stand alone, the work checked against the plan, open points raised), `actions-cost` (estimate GitHub Actions runner-minutes before merging what triggers a workflow), `netlify-cost` (estimate a Netlify site's builds, credits and edge runs before changing its config, and a build-skip script that builds when unsure), `issue-management` (MECE backlog ownership, decision stages, issue writing and consolidation), `knowledge-base-builder` (provenance, retrieval, MCP and evaluation) and the `cheap-reviewer` subagent. |
| `agentic-workflow` | Full 22-skill ChatGPT edition, built from the canonical shared skills. See [ChatGPT edition](../docs/agentic-workflow-chatgpt.md). |
| `21st` | [21st-dev/claude-code-plugin](https://github.com/21st-dev/claude-code-plugin), pinned by SHA |

The default installer requests these optional plugins at user scope from `user/plugins.txt`. Managed project settings do not activate them for teammates. Verify effective installation in the target Claude environment.

## Release versioning and publication

The two **full** workflow editions, the Claude Code and ChatGPT editions of `agentic-workflow`, share a `YYYY.MM.N` CalVer. Verify parity in both plugin manifests and the generated package before each source release. Specialist packages and the deprecated Lite edition maintain independent version histories.

Use Git tags of the form **`vYYYY.MM.N`** for future releases. The first published release is an explicit historical exception: [`v.2026.11.1`](https://github.com/ogfrench/fpe-agentic-workflow/releases/tag/v.2026.11.1). Preserve that existing tag and working links; do not silently delete and recreate a published release. Do not create a second tag for the same version.

Each release should record the reviewed source commit, post-merge CI result, package integrity, installed-host verification (when performed), and remaining acceptance gaps. Source archive publication and a private ChatGPT package upload are separate actions. Do not attach the private ChatGPT plugin package publicly without an explicit distribution review.

The release workflow stages the two plugin ZIPs, matching SPDX 2.3 inventories and their SHA-256 manifest. The inventories describe actual shipped files and the bundled Humanizer license notice, not optional installed plugins, host runtimes, build tools or unverified license conclusions. The read-only build generates them; the separate publisher signs the checked archives and corresponding SPDX predicates, verifies the signer workflow, protected-main source revision and signed inventories before staging, and re-downloads the released bytes. Verify a download with `gh attestation verify <archive> --repo ogfrench/fpe-agentic-workflow --signer-workflow ogfrench/fpe-agentic-workflow/.github/workflows/release.yml --source-ref refs/heads/main --source-digest <reviewed-sha>`; add `--predicate-type https://spdx.dev/Document/v2.3 --format json` for the signed inventory. These statements authenticate provenance and scope, not the absence of vulnerabilities or independent host acceptance.
