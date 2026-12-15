# Map of an external practice catalog against Agentic Workflow

Dated 2026-12-15. This is a reading and a mapping, not a benchmark. Nothing here was run, and no claim in the catalog was tested.

## Source and method

- **Source.** The README of [claude-code-best-practice README at the reviewed revision](https://github.com/shanraisshan/claude-code-best-practice/blob/9d8d16f92459397eede125699e3bf15c2a889055/README.md), an MIT-licensed index of Claude Code features, community workflows and tips.
- **What was read.** All 608 lines of the raw README, fetched 2026-12-15 (75,474 bytes, SHA-256 `571f4a5c0df88c1e49aade838f953d823b20f368f2d6fa05aea495085eda27d4`). The immutable upstream commit is `9d8d16f92459397eede125699e3bf15c2a889055`; its README blob is `d40cea81f958c6a562d821662f43ec7dbf5f147f`. Independent review matched the byte count and SHA-256.
- **What was not read.** Every guide, report, tip file and video the README links to, and every linked repository. The map judges the README as a front page. Where it says a guide "exists", that comes from the README's own links.
- **Our side.** Read from this repository at `7d24f14`. A term counted as absent means a case-insensitive search of `CLAUDE.md`, `CONTRIBUTING.md`, `plugins/agent-workflow`, `kb/practices`, `project` and the maintainers guide found no hit. That shows the repo does not say it. It does not show the behavior is missing.
- **Names.** The catalog credits many people. This file credits by role (the creator of the tool, a vendor engineer, a community author) and links the source, because the people are not ours to profile.
- **Status words.** **Covered**: we have an asset that does the job. **Partial**: part of it, or in other words. **Absent**: no corresponding implementation identified in the inspected scope; not necessarily a deficiency. **Host**: a Claude Code or user setting, not something this repo ships. **Differs**: a different design choice, not proof of superiority. The tip tables below separate implementation coverage, empirical evidence and an adoption decision. Unmeasured means no direct comparison for that tip was established in this review; it does not assert there is no evidence anywhere.

## 1. What the catalog is

A link-heavy index built on one 17-row feature table plus a 32-row "Hot" table. It also holds 12 workflow methodologies, 4 cross-model bridges, 10 skill collections, 2 agent collections, 84 tips in 16 categories, an article list, videos, a "startups replaced" table, open questions and 11 report links.

Each feature row carries a "Best Practice" and an "Implemented" badge. Those badges are links, not results. No test, benchmark or comparison is described in the README. Its two numeric claims are sourced to posts by the tool's team and carry no method: pull requests with a median of 118 lines, and an 84% drop in permission prompts from the sandbox ("internally").

Things worth knowing before relying on it:

- It states its own convergence claim: "All major workflows converge on the same architectural pattern: Research → Plan → Execute → Review → Ship". That is an observation about the repos listed, not a finding about outcomes.
- Workflows, skill collections and agent collections are ranked by stars.
- The README contradicts itself in small ways. One tip says `/loop` runs up to 30 days and the article table says up to 3 days. The tips heading says 84 and the "How to Use" anchor says 83.
- It lists its own open questions ("Billion-Dollar Questions"). Several overlap with this repository's open research questions and scoped experiments (section 7).
- The catalog describes maintenance commands that research and update its tables. This is a useful reference for freshness, not evidence that the tables are accurate.
- Sponsor logos and a donation link sit in the header and footer.

## 2. Concepts table against ours

| Catalog row | Our asset | Status |
| --- | --- | --- |
| Subagents | `cheap-reviewer` (one read-only reviewer). Rule: a subagent ships only after a comparison with the main loop (`CLAUDE.md`, practices `measure-single-loop-before-delegation`, `cheapest-model-with-catch`) | Differs on purpose |
| Commands | None shipped. The ladder allows a command for a prompt the user starts by name | Absent, deliberate alternative |
| Skills | 22 skills in `plugins/agent-workflow/skills` | Covered |
| Workflows (a command, then an agent, then a skill) | `delivery-loop` is one skill that owns the outcome, with no command chain | Differs on purpose |
| Hooks | `SessionStart` prints the must rules, `UserPromptSubmit` routes, `Stop` checks added comments, plus the pre-push public check | Covered, small set. No `PreToolUse` or `PostToolUse` |
| MCP servers | `project/mcp.json` is empty. Tool cards exist for the plugins we document (library docs, GitHub, browser automation, code navigation) | Partial |
| Plugins | A marketplace, the `agent-workflow` plugin and a generated ChatGPT edition (`portable/`) | Covered. ChatGPT host acceptance is not recorded |
| Settings | `project/settings.json` carries the marketplace and hooks only. Permissions, sandbox and model are not synced | Partial, mostly host |
| Status line | Not shipped | Absent, optional host feature |
| Memory | `CLAUDE.md`, `learnings/`, `kb/`, and `user/rules/pr-progress.md`. Path-scoped loading has not been established. | Partial |
| Checkpointing | Host feature. `session-continuity` keeps durable state beyond it | Host |
| Sessions | `session-continuity` (resume, checkpoint, handover) | Covered |
| Context window | `token-efficiency`. A test caps estimated skill and agent description tokens at 1,100; mandatory shared instructions have a separate character budget | Covered, enforced |
| CLI startup flags | Not covered | Host |
| AI terms | Not covered | Not needed |
| Best practices | `kb/practices` (55) with evidence edges, and the `best-practices` skill | Covered as an implementation; relative evidence quality not assessed |
| Prompt library | Not covered. Our reusable prompts are skills | Not needed |

## 3. The "Hot" table (32 rows)

Most rows are Claude Code host features. This repo ships assets for a few and says nothing about the rest.

| Group | Rows | What this repo has |
| --- | --- | --- |
| Review and shipping | Ultrareview, Code Review, GitHub Actions, Bundled Skills | A tool card for the code-review plugin, `cheap-reviewer`, and `actions-cost` for runner minutes. Covered in part |
| Parallel work | Git Worktrees, Agent Teams, Agent View, Cross-Session Messaging | Worktree practices (`own-install-per-worktree`, `one-dev-stack-per-tree`) and a worktree fallback in `model-delegation`. Teams and messaging: no asset |
| Scheduling and loops | Scheduled Tasks, Routines, Tasks, Goal, Ralph Wiggum Loop | No asset. The Ralph loop has no tool card |
| Remote and web | Claude Code Web, Projects, Remote Control, Channels, Slack, Deep Links, Artifacts | No asset |
| Browser and computer | Chrome, Computer Use | A browser automation tool card and `visual-loop` |
| Modes and tuning | Auto Mode, Fast Mode, Advisor, Code Mode, No Flicker Mode, Power-ups, Voice Dictation | Host settings. No asset |
| Platform | Agent SDK, Devcontainers, Dynamic Workflows | No asset |

Read this group as a radar we do not keep. Nothing here is a defect in the repo.

## 4. The 12 development workflows

Counts are the catalog's own (agents, commands, skills).

| Workflow | A / C / S | Nearest piece of ours |
| --- | --- | --- |
| Matt Pocock Skills | 0 / 0 / 40 | `delivery-loop` and `test-strategy`, as skills |
| Superpowers | 0 / 0 / 15 | Documented as a plugin tool card. Not part of our plugin |
| Everything Claude Code | 75 / 99 / 328 | None. About 15 times our whole skill count |
| Spec Kit | 0 / 9 / 0 | Frame step in `delivery-loop`, `product-passport` for the map |
| gstack | 0 / 0 / 66 | `release-readiness` for ship and land |
| agent-skills | 3 / 7 / 21 | Closest in size to ours (22 skills, 1 agent) |
| OpenSpec | 0 / 0 / 17 | Passport plus PR as the durable plan |
| Get Shit Done | 33 / 85 / 0 | None |
| BMAD-METHOD | 11 / 0 / 32 | None |
| oh-my-claudecode | 19 / 21 / 85 | None |
| Compound Engineering | 0 / 1 / 40 | `learning-loop` (capture, curate, promote, retire) |
| HumanLayer | 0 / 0 / 29 | `session-continuity` |

The shared chain "Research, Plan, Execute, Review, Ship" maps to ours as: Frame and Propose and Evaluate in `delivery-loop` (reasoning, not gates), `cheap-reviewer` and the review-by-risk practice for review, and `release-readiness` for ship. The step we have that most catalog chains label "remember" or "improve" is `learning-loop`, and ours ends in a retire step.

The configured exposure and maintenance cost matter more than catalog size. We budget estimated descriptions for the shipped skill and agent inventory; a larger library could use selective activation or manual invocation. Compare actual assembled context and task outcomes rather than library counts.

### Cross-model workflows and bridges

The source includes a manual Claude-to-Codex plan/QA workflow and four bridge implementations. These are not four requirements for this repository.

| Upstream mechanism | Existing boundary | Decision |
| --- | --- | --- |
| Manual Claude planning, Codex QA | `model-delegation`, `session-continuity`, separate native-host profiles in the evaluation harness | Test same-model versus cross-model review with a frozen diff and independent defect oracle |
| OpenAI Codex plugin for Claude Code | Existing host-specific tools and read-only review boundary | Investigate only if it reduces a measured workflow cost; no installation proposed |
| Claude Code Router and CLIProxyAPI | Advisory model recommendations, not automatic model switching | Skip a new transport layer absent a demonstrated requirement |
| PAL MCP server | Existing host tool interfaces | Skip additional MCP exposure absent a measured capability gap |

Cross-model delegation is not proved by supporting two hosts. Keep model, effort, context isolation, reviewer independence, permissions and total cost explicit. The executive remains responsible for verified results. See the [native evaluation protocol](../../scripts/eval-harness/README.md) and [model delegation](../../plugins/agent-workflow/skills/model-delegation/SKILL.md).

## 5. Skill and agent collections

| Collection | Skills or agents | Ours |
| --- | --- | --- |
| Ten skill collections (27, 19, 8, 177, 185, 1,497+ listed, 1, 21, 246, 1) | up to 1,497 | 22 |
| Two agent collections (283, 170 listed) | up to 283 | 1 |

Treat these as reference material. A new component is not promoted until routing cases and an absence comparison exist (`evaluate-skill-triggers`).

## 6. The 84 tips

Source roles: **T** the tool's creator, **V** a vendor engineer, **C** a community author. Coverage describes the inspected implementation, not effectiveness. Evidence is scoped to the particular comparison; related evidence is not direct validation. Decisions are proposed, not implementation authorization.

### Prompting (3)

| # | Tip | Repository implementation | Coverage | Evidence | Proposed decision |
| --- | --- | --- | --- | --- | --- |
| 1 | Challenge Claude: "prove it works", diff against main (T) | `CLAUDE.md` verify rule, `delivery-loop` Evaluate | Present | Direct comparison not established | Retain / improve |
| 2 | After a mediocre fix, "scrap this, implement the elegant solution" (T) | FPE allows reframing when evidence disproves the proposal; delivery-loop prefers the smallest sound change, not indefinite patching | Partial | Direct comparison not established | Retain / improve |
| 3 | Paste the bug, say "fix", do not micromanage (T) | Root-cause rule in `CLAUDE.md` | Partial | Direct comparison not established | Retain / improve |

### Planning and specs (7)

| # | Tip | Repository implementation | Coverage | Evidence | Proposed decision |
| --- | --- | --- | --- | --- | --- |
| 4 | Start in plan mode (T) | Frame step before editing. Plan mode is a host mode | Partial | Direct comparison not established | Skip mandatory use; use native plan mode when warranted |
| 5 | Interview with AskUserQuestion, then execute in a new session (V) | Delivery-loop frames material ambiguity; explicit greenfield interview and fresh-session execution are not established | Partial | Direct comparison not established | Retain / improve |
| 6 | Phase-wise gated plan, tests per phase (C) | PR checklist and proportionate test-strategy; FPE is reasoning rather than a fixed phase-gate process | Partial | Direct comparison not established | Retain / improve |
| 7 | Vertical slices (tracer bullets) over horizontal phases (C) | Product Passport and test-strategy verify whole user journeys; explicit vertical-slice delivery is not established | Partial | Direct comparison not established | Test |
| 8 | A second Claude reviews the plan (T) | `delivery-loop` allows independent critique before commitment | Present | Direct comparison not established | Retain / improve |
| 9 | Detailed specs, less ambiguity (T) | Outcome, assumptions and proof stated in Frame | Partial | Direct comparison not established | Retain / improve |
| 10 | Prototype over PRD, many versions (T) | `visual-loop` shows options on the real thing | Partial | Direct comparison not established | Retain / improve |

### Context (5)

| # | Tip | Repository implementation | Coverage | Evidence | Proposed decision |
| --- | --- | --- | --- | --- | --- |
| 11 | Context rot near 300 to 400k tokens (V) | Token-efficiency recommends lean context; no model-specific threshold established | Partial | Direct comparison not established | Test |
| 12 | "Dumb zone" near 40% context (C) | No validated percentage threshold; use context management based on task and model | Partial | Direct comparison not established | Test |
| 13 | Rewind instead of correcting (V) | Not mentioned | Host | Direct comparison not established | Use native rewind when available |
| 14 | `/compact` with a hint (V) | Token-efficiency explicitly recommends focused /compact; session-continuity preserves durable state | Present | Direct comparison not established | Retain / improve |
| 15 | Subagents keep tool output out of the main context (V) | Delegation needs a measurement first | Alternative | Related delegation policy; direct comparison not established | Test |

### Sessions (6)

| # | Tip | Repository implementation | Coverage | Evidence | Proposed decision |
| --- | --- | --- | --- | --- | --- |
| 16 | Every turn is a branch point (V) | Not stated | Host | Direct comparison not established | Host / optional |
| 17 | New task, new session (V) | Token-efficiency explicitly recommends /clear between unrelated tasks | Present | Direct comparison not established | Retain / improve |
| 18 | "Summarize from here" handoff note (V) | Handover and checkpoint in `session-continuity` | Present | Direct comparison not established | Retain / improve |
| 19 | `/compact` is lossy, `/clear` plus a brief is exact (V) | Token-efficiency and session-continuity cover fresh context with a durable brief; no guarantee of exact reconstruction | Present | Direct comparison not established | Retain / improve |
| 20 | Recaps for long sessions (T) | Host feature | Host | Direct comparison not established | Host / optional |
| 21 | `/rename` and `/resume` (V) | Host feature | Host | Direct comparison not established | Host / optional |

### CLAUDE.md and rules (8)

| # | Tip | Repository implementation | Coverage | Evidence | Proposed decision |
| --- | --- | --- | --- | --- | --- |
| 22 | Under 200 lines per file (T, C) | `CLAUDE.md` is 151 lines. No test enforces a length | Present | Direct comparison not established | Retain / improve |
| 23 | Rules with `paths:` frontmatter lazy-load (vendor docs) | Existing user/rules/pr-progress.md rule infrastructure; path-scoped rules not established | Partial | Direct comparison not established | Test |
| 24 | Wrap domain rules in `<important if>` tags (C) | Not used | Absent | Direct comparison not established | Defer until a concrete need |
| 25 | Several `CLAUDE.md` files for monorepos (T) | Sync writes managed instructions into target repositories; hierarchical ancestor/descendant monorepo loading is distinct | Partial | Direct comparison not established | Retain / improve |
| 26 | Split large instructions with rules (vendor docs) | user/rules/pr-progress.md already separates shared rules; scope rules by relevance, not file count | Present | Direct comparison not established | Retain / improve |
| 27 | "Run the tests" works first try (C) | Commands listed in `CLAUDE.md` and README | Partial | Direct comparison not established | Retain / improve |
| 28 | Finish migrations, keep the code clean (T) | Architecture Gardener addresses structural drift and recurring workarounds; code migrations need canonical ownership and proof | Present | Direct comparison not established | Retain / improve |
| 29 | Enforce in settings, not prose (C) | Hooks and tests enforce ("Enforced, not just written") | Present | Related no-comments ablation and deterministic CI checks | Retain / improve |

### Agents (4)

| # | Tip | Repository implementation | Coverage | Evidence | Proposed decision |
| --- | --- | --- | --- | --- | --- |
| 30 | Feature-specific subagents with skills (T) | One reviewer. The catalog asks the same as an open question | Alternative | Direct comparison not established | Skip / defer |
| 31 | Say "use subagents" for more compute (T) | Delegate only after measuring | Alternative | Direct comparison not established | Skip / defer |
| 32 | Agent teams with tmux and worktrees (T) | Worktree fallback in `model-delegation` | Partial | Direct comparison not established | Retain / improve |
| 33 | Separate contexts find bugs another context made (T) | `cheap-reviewer`, `review-commits-by-risk` | Present | Related review policy; direct comparative benefit unestablished | Test |

### Commands (3)

| # | Tip | Repository implementation | Coverage | Evidence | Proposed decision |
| --- | --- | --- | --- | --- | --- |
| 34 | Commands for workflows, not subagents (T) | Skills first. No commands | Partial | Direct comparison not established | Retain / improve |
| 35 | Slash commands for daily inner loops (T) | Recurring workflows are primarily on-demand skills; no redundant first-party slash commands needed by default | Alternative | Direct comparison not established | Skip / defer |
| 36 | Do it twice a day, make it a skill or command (T) | Promotion ladder in `CLAUDE.md`, `learning-loop` | Present | Direct comparison not established | Retain / improve |

### Skills (9)

| # | Tip | Repository implementation | Coverage | Evidence | Proposed decision |
| --- | --- | --- | --- | --- | --- |
| 37 | `context: fork` runs a skill in an isolated subagent (V) | Not mentioned | Absent | Direct comparison not established | Test |
| 38 | Skills in subfolders for monorepos (vendor docs) | Not needed | Not applicable | Direct comparison not established | Defer unless a monorepo requires it |
| 39 | Skills are folders: references, scripts, examples (V) | Skills use `references/`. No scripts inside skills | Partial | Direct comparison not established | Retain / improve |
| 40 | A Gotchas section in every skill (V) | Visual Loop contains Gotchas; use failure-driven guidance rather than a mandatory section in every skill | Partial | Direct comparison not established | Retain / improve |
| 41 | The description is a trigger, not a summary (V) | Rule and cases (`evaluate-skill-triggers`) | Present | Related routing cases; skill behavior not inferred | Retain / improve |
| 42 | Do not state the obvious in a skill (V) | `token-efficiency`, comment-free default | Partial | Direct comparison not established | Retain / improve |
| 43 | Do not railroad: goals and constraints, not steps (V) | Delivery Loop defines outcomes and constraints, adapts by complexity and uses a procedure where it pays off | Partial | Direct comparison not established | Retain / improve |
| 44 | Include scripts so Claude composes (V) | Reusable scripts already live in scripts/; location is not proof of reuse or effectiveness | Partial | Direct comparison not established | Retain / improve |
| 45 | `!command` injects live shell output (V) | Not used | Absent | Direct comparison not established | Defer until a concrete use case |

### Hooks (5)

| # | Tip | Repository implementation | Coverage | Evidence | Proposed decision |
| --- | --- | --- | --- | --- | --- |
| 46 | On-demand hooks in skills (V) | Not used | Absent | Direct comparison not established | Test only for a demonstrated safety gap |
| 47 | Measure skill usage with a `PreToolUse` hook (V) | route/log.mjs records recommendations, not observed invocation; the native evaluation harness has execution records | Partial | Scoped historical skill-loading experiment | Implement local observability candidate first |
| 48 | `PostToolUse` hook to auto-format (T) | Not used | Absent | Direct comparison not established | Project-specific only |
| 49 | Route permission requests to a stronger model by hook (T) | Not shipped; model-based automatic approval would cross an authorization boundary | Absent | Direct comparison not established | Reject custom automatic approval |
| 50 | Stop hook to nudge verification (T) | Stop hook reports comments and missing dependency ADRs; settings swallow failures. General task verification is not a Stop-hook guarantee | Partial | Direct comparison not established | Reject universal verification nudges |

### Workflows (5)

| # | Tip | Repository implementation | Coverage | Evidence | Proposed decision |
| --- | --- | --- | --- | --- | --- |
| 51 | Opus to plan, Sonnet to code (V) | route/route.mjs recommends tier/model and route/hook.mjs injects advisory context; neither switches models or implements a plan-to-code split | Partial | Related cheap-model fixture result; split not measured | Test |
| 52 | Thinking mode on, Explanatory output style (T) | Style is concise by design | Alternative | Direct comparison not established | Skip / defer |
| 53 | `ultrathink` keyword (vendor docs) | Not mentioned | Host | Direct comparison not established | Host / optional |
| 54 | `/focus` hides intermediate work (T) | Host feature | Host | Direct comparison not established | Host / optional |
| 55 | Tune the effort level (T) | Router does not set effort; model-delegation treats actual model and effort as variables to verify | Partial | Direct comparison not established | Test |

### Advanced workflows (9)

| # | Tip | Repository implementation | Coverage | Evidence | Proposed decision |
| --- | --- | --- | --- | --- | --- |
| 56 | ASCII diagrams (T) | `diagram-craft` (Mermaid) | Present | Direct comparison not established | Retain / improve |
| 57 | `/loop` and `/schedule` (T) | No asset | Host | Direct comparison not established | Host / optional |
| 58 | Ralph Wiggum plugin for long autonomous tasks (T) | No tool card | Absent | Direct comparison not established | Reject default autonomous loops |
| 59 | `/permissions` wildcards, not skip-permissions (T) | Permissions not synced | Host | Direct comparison not established | Retain / improve |
| 60 | `/sandbox`, "84% fewer prompts" internally (T, V) | Not synced. Figure has no method | Host | Direct comparison not established | Retain / improve |
| 61 | Product verification skills worth a week (V) | Product Passport identifies ownership and meaningful user journeys; product-specific verification is not supplied automatically | Partial | Related product verification contract; host-specific proof required | Retain / improve |
| 62 | Auto mode over skip-permissions (T) | Host mode | Host | Direct comparison not established | Host / optional |
| 63 | A skill that finds safe commands to allowlist (T) | Host-side skill exists. Not ours | Host | Direct comparison not established | Use native recommendations with manual review |
| 64 | A "go" skill: test end to end, simplify, open a PR (T) | `delivery-loop` covers tests and PR review | Present | Direct comparison not established | Skip / defer |

### Git and PR (5)

| # | Tip | Repository implementation | Coverage | Evidence | Proposed decision |
| --- | --- | --- | --- | --- | --- |
| 65 | Small PRs, median 118 lines (T) | A scope rule, no size target | Alternative | Direct comparison not established | Retain / improve |
| 66 | Always squash merge (T) | Squash-merge is how we ship | Present | Direct comparison not established | Retain / improve |
| 67 | Commit at least hourly (C) | `work-that-survives-cut-short` | Partial | Direct comparison not established | Retain / improve |
| 68 | Tag the bot on a coworker's PR to generate lint rules (T) | Not used | Absent | Direct comparison not established | Skip / defer |
| 69 | Multi-agent code review before merge (T) | Code-review tool card, `cheap-reviewer` | Present | Direct comparison not established | Test proportional independent review |

### Debugging (6)

| # | Tip | Repository implementation | Coverage | Evidence | Proposed decision |
| --- | --- | --- | --- | --- | --- |
| 70 | Share screenshots when stuck (C) | `visual-loop` | Present | Direct comparison not established | Retain / improve |
| 71 | Browser MCP so Claude reads console logs (vendor docs) | Browser automation tool card | Present | Direct comparison not established | Retain / improve |
| 72 | Run the terminal as a background task (C) | `token-efficiency`, `wait-for-state-not-time` | Present | Direct comparison not established | Retain / improve |
| 73 | `/doctor` (C) | Host | Host | Direct comparison not established | Host / optional |
| 74 | Cross-model QA (C) | Separate Claude and Codex native-host profiles and independent-review guidance exist; automated cross-model QA and comparative benefit are not established | Partial | Direct comparison not established | Test |
| 75 | Agentic search (glob and grep) beats RAG (T) | KB index and targeted search support repository navigation; no comparative RAG result established | Partial | Direct comparison not established | Choose retrieval by corpus and access boundaries |

### Utilities, daily, limits (9)

| # | Tip | Repository implementation | Coverage | Evidence | Proposed decision |
| --- | --- | --- | --- | --- | --- |
| 76 | Terminal over IDE (T) | n/a | Host | Direct comparison not established | Host / optional |
| 77 | Voice prompting (T) | n/a | Host | Direct comparison not established | Host / optional |
| 78 | Hooks repo for feedback sounds (C) | n/a | Not applicable | Direct comparison not established | Skip / defer |
| 79 | Status line for context awareness (T, C) | Not shipped | Absent | Direct comparison not established | Optional host preference |
| 80 | Explore settings such as plans directory (T) | Not covered | Host | Direct comparison not established | Host / optional |
| 81 | Update Claude Code daily (C) | Third-party plugin pins are distinct from Claude Code host-version update policy; native updates need separate compatibility review | Host | Direct comparison not established | Use targeted compatibility review; no forced update policy |
| 82 | Read the changelog daily (C) | Weekly KB audit and dated third-party pin review exist; a targeted host compatibility audit is useful only when changes matter | Partial | Direct comparison not established | Use targeted compatibility review instead of daily reading |
| 83 | Free limit resets (C) | n/a | Host | Direct comparison not established | Host / optional |
| 84 | Monthly API credits on some plans (C) | n/a | Host | Direct comparison not established | Host / optional |

Coverage tally (84 rows): Present 20, Partial 29, Host 18, Alternative 6, Absent 9, Not applicable 2. Decision families: Retain / improve 39, Skip / defer 14, Test 14, Host / optional 17. Neither tally is a weighted score; the catalog is not a requirements document.

## 7. Where the catalog meets our measured results

Only results recorded in this repo are used. They come from specific model, harness and task sets and do not generalize on their own.

| Catalog position | Our record | Reading |
| --- | --- | --- |
| Skills and big skill libraries help (ranked by stars) | In the reported harness task set, the model did not load a skill unaided. Naming one cost about two to three times the tokens. Only `security-review` changed an outcome in those reported comparisons: 0 of 20 without it and 10 of 10 with it on one task, and a hook that adds the hint scored 6 of 6 against 2 of 6 ([learning](../../learnings/2026-12-09-skills-do-not-load-unaided-for-security-work.md)) | Popularity does not tell you whether a library helps |
| Always-on guidance helps | The tested kernel treatment increased recovery passes from 13 of 30 to 24 of 30 (about 1.85 times) on oracle-graded resume fixtures, a cheap model passed verifiable single-file fixes at about one seventh of the cost per pass, and most skills were already at ceiling ([learning](../../learnings/2026-12-09-measure-a-workflow-component-before-shipping-it.md)) | Supports investigating the tested recovery guidance, not FPE alone or all always-on instructions |
| Add general workflow guidance to native coding agents | The [merged native Codex portfolio report, PR #141](https://github.com/ogfrench/fpe-agentic-workflow/pull/141) reports 6/9 on each of A/C/E/F across nine complete matched tasks, zero directional wins, higher total input and elapsed time for the maintainer-instructions and combined treatments, and unavailable dollar cost. Three blocks were incomplete; corrected offline grading of the twelve originally failed patches did not change frozen scores | Preserve required rules but do not globally add instructions or FPE. Test narrower interventions against their absence on the outcomes they specifically target |
| More guidance is better | On 15 Sonnet prompts per arm, native passed 3 of 15, the then-current workflow 6 of 15 and the lean candidate 5 of 15 ([research summary](README.md)) | In this screening, shorter did not reliably improve the outcome; no general length rule follows |
| Add a rule to stop a behavior (CLAUDE.md prose) | A sentence added to stop explanatory comments changed nothing (0 comments in 8 of 8 native runs) and was dropped | The additional sentence showed no detectable benefit on these runs; deterministic enforcement is a separate engineering decision |
| Subagents and agent teams for context and compute | Our rule: measure the main loop first, then add or keep a subagent ([practice audit](../claude-practices-2026-10.md)) | A deliberate default; comparative effectiveness remains an open question |
| Convergence of workflows on Research, Plan, Execute, Review, Ship | Not tested here | An observation about repos, not an outcome |

## 8. What to implement, test or leave

The latest native Codex screen is a reason to narrow, not enlarge, this program. The existing portfolio is finished; its spent allowances must not be resumed. Native Codex smoke was accepted on the recorded pinned CLI and isolated host, not every future host. Claude live acceptance is distinct. Prioritize deterministic checks and offline evidence reuse; do not schedule another broad matrix until the specific decision, fresh fixtures, independent grading, host acceptance and invocation allowance are established. Preserve project-required maintainer rules; their individual effect on approval and handover is still an open question. The greenfield, review and context candidates below are hypotheses, not a rollout.

The decisions below use existing owners. Candidate implementation is not promotion, and no new skill, agent, framework or host permission is required for this research change.

| Priority | Candidate | Owner | Acceptance |
| --- | --- | --- | --- |
| First | Observe actual skill invocation, model and treatment exposure separately from routing recommendations (47, 51) | Existing route log and native evaluation harness | Local-only, minimal events; unknown measurements stay unknown; deterministic privacy and parsing tests; native-host proof |
| First | Greenfield discovery, interactive core-flow prototypes, incremental cross-layer delivery, and evidence-driven reframing (2, 5, 7, 10) | Delivery Loop, Visual Loop, Test Strategy | Compare candidate against current skills on complex new products, existing products and small fixes; no mandatory ceremony |
| High | Cross-model independent review and risk-sensitive model/effort choices (8, 33, 51, 55, 69, 74) | Model Delegation and existing evaluation harness | Same task and permissions; frozen defect oracle, confirmed findings, false positives and total cost; compare main-only and same-model review |
| High | Path-scoped rules and selective context loading (23, 26, 41) | Token Efficiency and existing rule infrastructure | Compare assembled context and correctness; preserve security rules and platform boundaries |
| Medium | Failure-driven Gotchas and skill quality (39–44) | Learning Loop | Evidence-backed edits, routing controls, no increase in standing budgets |
| Medium | Context isolation and recovery (11–19, 37) | Model Delegation, Token Efficiency, Session Continuity | Model- and task-specific comparisons; no universal token threshold |
| Selective | Native feature and external practice audit | Existing research and third-party review process | Compare native versus custom mechanisms, document retain/replace decisions; no automatic installation or consolidation |

For source inspection, start at the upstream [Planning/Specs](https://github.com/shanraisshan/claude-code-best-practice/blob/9d8d16f92459397eede125699e3bf15c2a889055/README.md#-tips-and-tricks-84) and [cross-model workflow section](https://github.com/shanraisshan/claude-code-best-practice/blob/9d8d16f92459397eede125699e3bf15c2a889055/README.md#-cross-model-workflows). Follow the original links for each selected practice before freezing a candidate; this review has not evaluated every linked implementation.

A December 13, 2026 [public discussion of building complex new projects with agents](https://xitter.cf/trq212/status/2132216819415228543) reproduces a contributor's advice to clarify specifications through an interview, iterate on interactive mockups, implement incrementally, and reconsider a diverging solution. This is consistent with existing Frame–Propose–Evaluate, Visual Loop and Delivery Loop. It suggests more explicit greenfield guidance, not a new FPE origin or measured validation. The linked discussion is a mirror of a follow-up, not a verified primary permalink for the original post.

Keep the boundaries distinct: FPE is reasoning; DUNE is engineering discipline; Product Passport is product navigation and verification; the toolkit provides mechanisms; the harness evaluates interventions. The existing [acknowledgments](../../ACKNOWLEDGMENTS.md) record intellectual foundations.

Do not adopt star rankings, tip counts, massive libraries, automatic permission approval, mandatory planning, a generic autonomous loop or a new orchestration layer. Use native features when suitable. Improve existing mechanisms before adding new ones. Live comparisons require the existing isolated-host protocol, independent graders, frozen treatments, explicit invocation and spend limits, and fresh-task confirmation before promotion.

## 9. Not verified

- Every guide, report and tip file the README links to, and the sources behind each badge.
- Whether the repo's "Implemented" links point at working files.
- The two numeric claims in section 1.
- Any behavior of the Claude Code features named in the Hot table. This file takes their existence from the catalog.
- The current repository-level star count; the catalog does print star counts for listed projects.
- How any tip performs on our stack, models or tasks.
