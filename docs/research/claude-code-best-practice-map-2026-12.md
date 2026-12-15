# Map of an external practice catalog against Agentic Workflow

Dated 2026-12-15. This is a reading and a mapping, not a benchmark. Nothing here was run, and no claim in the catalog was tested.

## Source and method

- **Source.** The README of [claude-code-best-practice](https://github.com/shanraisshan/claude-code-best-practice), an MIT-licensed index of Claude Code features, community workflows and tips.
- **What was read.** All 608 lines of the raw README, fetched 2026-12-15 (75,474 bytes, SHA-256 `571f4a5c0df88c1e49aade838f953d823b20f368f2d6fa05aea495085eda27d4`). The README is rewritten often, so this hash names the text mapped here.
- **What was not read.** Every guide, report, tip file and video the README links to, and every linked repository. The map judges the README as a front page. Where it says a guide "exists", that comes from the README's own links.
- **Our side.** Read from this repository at `7d24f14`. A term counted as absent means a case-insensitive search of `CLAUDE.md`, `CONTRIBUTING.md`, `plugins/agent-workflow`, `kb/practices`, `project` and the maintainers guide found no hit. That shows the repo does not say it. It does not show the behavior is missing.
- **Names.** The catalog credits many people. This file credits by role (the creator of the tool, a vendor engineer, a community author) and links the source, because the people are not ours to profile.
- **Status words.** **Covered**: we have an asset that does the job. **Partial**: part of it, or in other words. **Gap**: nothing in the repo. **Host**: a Claude Code or user setting, not something this repo ships. **Differs**: we take a different line on purpose.

## 1. What the catalog is

A link-heavy index built on one 17-row feature table plus a 32-row "Hot" table. It also holds 12 workflow methodologies, 4 cross-model bridges, 10 skill collections, 2 agent collections, 84 tips in 16 categories, an article list, videos, a "startups replaced" table, open questions and 11 report links.

Each feature row carries a "Best Practice" and an "Implemented" badge. Those badges are links, not results. No test, benchmark or comparison is described in the README. Its two numeric claims are sourced to posts by the tool's team and carry no method: pull requests with a median of 118 lines, and an 84% drop in permission prompts from the sandbox ("internally").

Things worth knowing before relying on it:

- It states its own convergence claim: "All major workflows converge on the same architectural pattern: Research → Plan → Execute → Review → Ship". That is an observation about the repos listed, not a finding about outcomes.
- Workflows, skill collections and agent collections are ranked by stars.
- The README contradicts itself in small ways. One tip says `/loop` runs up to 30 days and the article table says up to 3 days. The tips heading says 84 and the "How to Use" anchor says 83.
- It lists its own open questions ("Billion-Dollar Questions"). Several are questions this repo has measured (section 6).
- It maintains itself with slash commands that research each table and update it (the "Developed by" section). That is a freshness mechanism we do not have for external references.
- Sponsor logos and a donation link sit in the header and footer.

## 2. Concepts table against ours

| Catalog row | Our asset | Status |
| --- | --- | --- |
| Subagents | `cheap-reviewer` (one read-only reviewer). Rule: a subagent ships only after a comparison with the main loop (`CLAUDE.md`, practices `measure-single-loop-before-delegation`, `cheapest-model-with-catch`) | Differs on purpose |
| Commands | None shipped. The ladder allows a command for a prompt the user starts by name | Gap, deliberate |
| Skills | 22 skills in `plugins/agent-workflow/skills` | Covered |
| Workflows (a command, then an agent, then a skill) | `delivery-loop` is one skill that owns the outcome, with no command chain | Differs on purpose |
| Hooks | `SessionStart` prints the must rules, `UserPromptSubmit` routes, `Stop` checks added comments, plus the pre-push public check | Covered, small set. No `PreToolUse` or `PostToolUse` |
| MCP servers | `project/mcp.json` is empty. Tool cards exist for the plugins we document (library docs, GitHub, browser automation, code navigation) | Partial |
| Plugins | A marketplace, the `agent-workflow` plugin and a generated ChatGPT edition (`portable/`) | Covered. ChatGPT host acceptance is not recorded |
| Settings | `project/settings.json` carries the marketplace and hooks only. Permissions, sandbox and model are not synced | Gap, mostly host |
| Status line | Not shipped | Gap, low value |
| Memory | `CLAUDE.md` (151 lines), `learnings/`, `kb/`. No `.claude/rules/` | Partial |
| Checkpointing | Host feature. `session-continuity` keeps durable state beyond it | Host |
| Sessions | `session-continuity` (resume, checkpoint, handover) | Covered |
| Context window | `token-efficiency`. A test caps the always-on text at 1,100 tokens | Covered, enforced |
| CLI startup flags | Not covered | Host |
| AI terms | Not covered | Not needed |
| Best practices | `kb/practices` (55) with evidence edges, and the `best-practices` skill | Covered, ahead on evidence |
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

The size gap is the real difference. We keep names and descriptions of every skill and agent under a tested budget. A 328-skill library cannot meet a budget like that.

## 5. Skill and agent collections

| Collection | Skills or agents | Ours |
| --- | --- | --- |
| Ten skill collections (27, 19, 8, 177, 185, 1,497+ listed, 1, 21, 246, 1) | up to 1,497 | 22 |
| Two agent collections (283, 170 listed) | up to 283 | 1 |

We track these as inputs. A collection is not adopted until a routing case and an absence comparison exist (`evaluate-skill-triggers`).

## 6. The 84 tips

Source roles: **T** the tool's creator, **V** a vendor engineer, **C** a community author. "Test" marks a tip worth a with-and-without run on our tasks.

### Prompting (3)

| # | Tip | Ours | Status |
| --- | --- | --- | --- |
| 1 | Challenge Claude: "prove it works", diff against main (T) | `CLAUDE.md` verify rule, `delivery-loop` Evaluate | Covered |
| 2 | After a mediocre fix, "scrap this, implement the elegant solution" (T) | `delivery-loop` says smallest sound change | Differs. Test |
| 3 | Paste the bug, say "fix", do not micromanage (T) | Root-cause rule in `CLAUDE.md` | Partial |

### Planning and specs (7)

| # | Tip | Ours | Status |
| --- | --- | --- | --- |
| 4 | Start in plan mode (T) | Frame step before editing. Plan mode is a host mode | Partial |
| 5 | Interview with AskUserQuestion, then execute in a new session (V) | Not mentioned in the repo | Gap |
| 6 | Phase-wise gated plan, tests per phase (C) | Live PR checklist in `delivery-loop`, `test-strategy` | Covered |
| 7 | Vertical slices (tracer bullets) over horizontal phases (C) | Not mentioned | Gap. Test |
| 8 | A second Claude reviews the plan (T) | `delivery-loop` allows independent critique before commitment | Covered |
| 9 | Detailed specs, less ambiguity (T) | Outcome, assumptions and proof stated in Frame | Partial |
| 10 | Prototype over PRD, many versions (T) | `visual-loop` shows options on the real thing | Partial |

### Context (5)

| # | Tip | Ours | Status |
| --- | --- | --- | --- |
| 11 | Context rot near 300 to 400k tokens (V) | `token-efficiency` says lean, no number | Gap. Test |
| 12 | "Dumb zone" near 40% context (C) | No number | Gap. Test |
| 13 | Rewind instead of correcting (V) | Not mentioned | Host |
| 14 | `/compact` with a hint (V) | `session-continuity` keeps durable state across compaction | Partial |
| 15 | Subagents keep tool output out of the main context (V) | Delegation needs a measurement first | Differs. Test |

### Sessions (6)

| # | Tip | Ours | Status |
| --- | --- | --- | --- |
| 16 | Every turn is a branch point (V) | Not stated | Host |
| 17 | New task, new session (V) | Handover in `session-continuity` | Partial |
| 18 | "Summarize from here" handoff note (V) | Handover and checkpoint in `session-continuity` | Covered |
| 19 | `/compact` is lossy, `/clear` plus a brief is exact (V) | Not stated | Partial |
| 20 | Recaps for long sessions (T) | Host feature | Host |
| 21 | `/rename` and `/resume` (V) | Host feature | Host |

### CLAUDE.md and rules (8)

| # | Tip | Ours | Status |
| --- | --- | --- | --- |
| 22 | Under 200 lines per file (T, C) | `CLAUDE.md` is 151 lines. No test enforces a length | Covered, unenforced |
| 23 | Rules with `paths:` frontmatter lazy-load (vendor docs) | No `.claude/rules/` | Gap. Test |
| 24 | Wrap domain rules in `<important if>` tags (C) | Not used | Gap. Test |
| 25 | Several `CLAUDE.md` files for monorepos (T) | Sync writes a marked block into each target | Covered differently |
| 26 | Split large instructions with rules (vendor docs) | Same as 23 | Gap |
| 27 | "Run the tests" works first try (C) | Commands listed in `CLAUDE.md` and README | Partial |
| 28 | Finish migrations, keep the code clean (T) | Retired items are recorded (`project/retired.json`) | Partial |
| 29 | Enforce in settings, not prose (C) | Hooks and tests enforce ("Enforced, not just written") | Covered |

### Agents (4)

| # | Tip | Ours | Status |
| --- | --- | --- | --- |
| 30 | Feature-specific subagents with skills (T) | One reviewer. The catalog asks the same as an open question | Differs |
| 31 | Say "use subagents" for more compute (T) | Delegate only after measuring | Differs. Test |
| 32 | Agent teams with tmux and worktrees (T) | Worktree fallback in `model-delegation` | Partial |
| 33 | Separate contexts find bugs another context made (T) | `cheap-reviewer`, `review-commits-by-risk` | Covered |

### Commands (3)

| # | Tip | Ours | Status |
| --- | --- | --- | --- |
| 34 | Commands for workflows, not subagents (T) | Skills first. No commands | Partial |
| 35 | Slash commands for daily inner loops (T) | None shipped | Gap |
| 36 | Do it twice a day, make it a skill or command (T) | Promotion ladder in `CLAUDE.md`, `learning-loop` | Covered |

### Skills (9)

| # | Tip | Ours | Status |
| --- | --- | --- | --- |
| 37 | `context: fork` runs a skill in an isolated subagent (V) | Not mentioned | Gap. Test |
| 38 | Skills in subfolders for monorepos (vendor docs) | Not needed | Not needed |
| 39 | Skills are folders: references, scripts, examples (V) | Skills use `references/`. No scripts inside skills | Partial |
| 40 | A Gotchas section in every skill (V) | One skill has it | Partial |
| 41 | The description is a trigger, not a summary (V) | Rule and cases (`evaluate-skill-triggers`) | Covered |
| 42 | Do not state the obvious in a skill (V) | `token-efficiency`, comment-free default | Partial |
| 43 | Do not railroad: goals and constraints, not steps (V) | Our ladder defines a skill as a procedure with steps | Differs. Test |
| 44 | Include scripts so Claude composes (V) | Scripts live in `scripts/`, not in skills | Gap |
| 45 | `!command` injects live shell output (V) | Not used | Gap. Test |

### Hooks (5)

| # | Tip | Ours | Status |
| --- | --- | --- | --- |
| 46 | On-demand hooks in skills (V) | Not used | Gap |
| 47 | Measure skill usage with a `PreToolUse` hook (V) | We log what the router decided (`route/log.mjs`), not which skill loaded | Partial. Test |
| 48 | `PostToolUse` hook to auto-format (T) | Not used | Gap, per project |
| 49 | Route permission requests to a stronger model by hook (T) | Not used | Gap. Security-sensitive |
| 50 | Stop hook to nudge verification (T) | Stop hook checks added comments | Partial |

### Workflows (5)

| # | Tip | Ours | Status |
| --- | --- | --- | --- |
| 51 | Opus to plan, Sonnet to code (V) | Router sets tier and model per prompt | Covered differently |
| 52 | Thinking mode on, Explanatory output style (T) | Style is concise by design | Differs. Host |
| 53 | `ultrathink` keyword (vendor docs) | Not mentioned | Host |
| 54 | `/focus` hides intermediate work (T) | Host feature | Host |
| 55 | Tune the effort level (T) | The router does not set effort. `model-delegation` treats model and effort as variables to check | Partial |

### Advanced workflows (9)

| # | Tip | Ours | Status |
| --- | --- | --- | --- |
| 56 | ASCII diagrams (T) | `diagram-craft` (Mermaid) | Covered differently |
| 57 | `/loop` and `/schedule` (T) | No asset | Host |
| 58 | Ralph Wiggum plugin for long autonomous tasks (T) | No tool card | Gap |
| 59 | `/permissions` wildcards, not skip-permissions (T) | Permissions not synced | Host |
| 60 | `/sandbox`, "84% fewer prompts" internally (T, V) | Not synced. Figure has no method | Host |
| 61 | Product verification skills worth a week (V) | `product-passport` | Covered |
| 62 | Auto mode over skip-permissions (T) | Host mode | Host |
| 63 | A skill that finds safe commands to allowlist (T) | Host-side skill exists. Not ours | Host |
| 64 | A "go" skill: test end to end, simplify, open a PR (T) | `delivery-loop` covers tests and PR review | Covered |

### Git and PR (5)

| # | Tip | Ours | Status |
| --- | --- | --- | --- |
| 65 | Small PRs, median 118 lines (T) | A scope rule, no size target | Differs. Test |
| 66 | Always squash merge (T) | Squash-merge is how we ship | Covered |
| 67 | Commit at least hourly (C) | `work-that-survives-cut-short` | Partial |
| 68 | Tag the bot on a coworker's PR to generate lint rules (T) | Not used | Gap |
| 69 | Multi-agent code review before merge (T) | Code-review tool card, `cheap-reviewer` | Covered |

### Debugging (6)

| # | Tip | Ours | Status |
| --- | --- | --- | --- |
| 70 | Share screenshots when stuck (C) | `visual-loop` | Covered |
| 71 | Browser MCP so Claude reads console logs (vendor docs) | Browser automation tool card | Covered |
| 72 | Run the terminal as a background task (C) | `token-efficiency`, `wait-for-state-not-time` | Covered |
| 73 | `/doctor` (C) | Host | Host |
| 74 | Cross-model QA (C) | Not used | Gap |
| 75 | Agentic search (glob and grep) beats RAG (T) | Our own `kb/INDEX.md`, then `grep`, then one card is that pattern | Covered. Untested here |

### Utilities, daily, limits (9)

| # | Tip | Ours | Status |
| --- | --- | --- | --- |
| 76 | Terminal over IDE (T) | n/a | Host |
| 77 | Voice prompting (T) | n/a | Host |
| 78 | Hooks repo for feedback sounds (C) | n/a | Not needed |
| 79 | Status line for context awareness (T, C) | Not shipped | Gap |
| 80 | Explore settings such as plans directory (T) | Not covered | Host |
| 81 | Update Claude Code daily (C) | We pin versions (`docs/third-party-pin-review-2026-11-02.md`) | Differs |
| 82 | Read the changelog daily (C) | A weekly KB audit, but nothing for upstream changes | Gap |
| 83 | Free limit resets (C) | n/a | Host |
| 84 | Monthly API credits on some plans (C) | n/a | Host |

Tally of the 84 by first status word, counted from the tables above: Covered 20, Partial 18, Gap 19, Host 17, Differs 8, Not needed 2. A row labeled "Differs. Test" counts once, under Differs. Treat the tally as a reading aid, not a score. The catalog has no weighting, and neither does this.

## 7. Where the catalog meets our measured results

Only results recorded in this repo are used. They come from specific model, harness and task sets and do not generalize on their own.

| Catalog position | Our record | Reading |
| --- | --- | --- |
| Skills and big skill libraries help (ranked by stars) | Across the harness tasks the model never loaded a skill unaided. Naming one cost about two to three times the tokens. Only `security-review` changed an outcome: 0 of 20 without it and 10 of 10 with it on one task, and a hook that adds the hint scored 6 of 6 against 2 of 6 ([learning](../../learnings/2026-12-09-skills-do-not-load-unaided-for-security-work.md)) | Popularity does not tell you whether a library helps |
| Always-on guidance helps | Kernel text doubled the pass rate on resume work (24 of 30 against 13 of 30), a cheap model passed verifiable single-file fixes at about one seventh of the cost per pass, and most skills were already at ceiling ([learning](../../learnings/2026-12-09-measure-a-workflow-component-before-shipping-it.md)) | Supports short always-on text. Matches the catalog's context tips in spirit |
| More guidance is better | On 15 Sonnet prompts per arm, native passed 3 of 15, the then-current workflow 6 of 15 and the lean candidate 5 of 15 ([research summary](README.md)) | Longer is not reliably better |
| Add a rule to stop a behavior (CLAUDE.md prose) | A sentence added to stop explanatory comments changed nothing (0 comments in 8 of 8 native runs) and was dropped | Supports the catalog's own tip to enforce in settings and tests, not prose |
| Subagents and agent teams for context and compute | Our rule: measure the main loop first, then add or keep a subagent ([practice audit](../claude-practices-2026-10.md)) | Opposite default. The catalog lists the same question as unanswered |
| Convergence of workflows on Research, Plan, Execute, Review, Ship | Not tested here | An observation about repos, not an outcome |

## 8. What to take, test or leave

### Take (no run needed)

1. A one-page feature map generated from `kb/tools` so it cannot drift. Feature, location, one-line use, link to the card.
2. A dated radar for upstream Claude Code changes, with a review date per row. The catalog has no per-row date. We should have one.
3. A source link on every tip we keep, which `derived_from` already gives practices.

### Test (each needs a with-and-without run; none has been run)

Pick by expected effect on our tasks, and quote the run count and cost first.

| Candidate | Catalog tips | Why |
| --- | --- | --- |
| Vertical slices in `test-strategy` | 7 | A named gap with a clear failure mode |
| A context threshold in `token-efficiency` (number, not "lean") | 11, 12 | We have no number. They have two, from different sources |
| `<important if>` wrapping and `paths:` rules for long instruction files | 23, 24, 26 | Cheap to try on the standing instructions text |
| `context: fork` for a review skill | 37 | Would put review isolation in the skill, not only in an agent |
| Logging which skill loaded, not only what the router decided | 47 | Gives field data for our "never load unaided" finding |
| Rewrite-from-scratch after a weak fix | 2 | Conflicts with our smallest-change line. Worth one measurement |

### Leave

- Star counts as a ranking signal.
- Tip counts as a goal.
- Any practice with no method behind it, until a case exists.
- Library sizes in the hundreds, which our description budget cannot carry.

## 9. Not verified

- Every guide, report and tip file the README links to, and the sources behind each badge.
- Whether the repo's "Implemented" links point at working files.
- The two numeric claims in section 1.
- Any behavior of the Claude Code features named in the Hot table. This file takes their existence from the catalog.
- The star count (not in the README text, only a badge image).
- How any tip performs on our stack, models or tasks.
