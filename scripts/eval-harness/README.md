# Eval harness

Measure whether custom instructions, skills, routing or delegation improve native coding agents. Treat every component as a hypothesis. Keep model, effort, prompt, fixture, grader and permissions fixed within a comparison. Never pool Codex and Claude results.

## Start here: Codex or Claude Code

Read `AGENTS.md`, `CLAUDE.md` and the active PR first. Use a disposable isolated host with no production credentials, private repositories or live remotes. Both CLIs require separate native smoke acceptance; offline checks are not proof that instruction injection or sandbox controls work. Do not copy a user's home directory or existing plugin configuration into the evaluation environment.

```sh
cd scripts/eval-harness
python3 codex_eval.py --validate
python3 -m unittest -v test_runner test_p0
python3 codex_eval.py --host codex
python3 codex_eval.py --host claude
```

The last two commands only print the planned run count. The shared runner `codex_eval.py` reads both native profiles from `host_configs.json`. The original Claude-only `run.py` remains available for reproducing historical work; do not use it to compare with the new design.

| Arm | Custom instructions | Skills / delegation |
|---|---|---|
| A | None (native baseline) | None |
| C | Kernel | None |
| E | FPE only | None |
| F | Kernel + FPE | None |

The experimental kernel is the exact concatenation of `project/standing-instructions.md` and `user/rules/pr-progress.md`; it is not a full plugin install. The recorded Haiku matrix ran the earlier 2,507-character text as level C (hash-pinned in `sympy_treatments.json`); a rebuilt kernel now reads the shorter files, so new C or F cells are not comparable with those results. Codex receives it through an isolated `CODEX_HOME/AGENTS.md`; Claude receives the identical text through `--append-system-prompt`. Confirm effective delivery and absence of accidental inherited instructions in native smoke runs. The profiles are candidates until verified with the installed CLI versions. Check `codex exec --help` or `claude --help` before execution. Use exact available model identifiers, not guessed aliases.

## Native smoke and controlled execution

On Linux, use Bubblewrap with nested user namespaces, Git, Node, system Python 3.11+, and a pinned Codex CLI. Offline canaries were exercised with `0.172.0-alpha.2`. From the harness directory, run `AW_ISOLATION_TEST=1 python3 -m unittest -v test_p0` on the intended disposable host before a live run. The controller starts Codex in a fixture-only namespace. The native shell policy disables tool networking and hides the trial credential directory. A separate offline namespace runs the grader and each command that executes fixture code. `--isolated-host` attests that the operator verified the host and its model transport.

Use a dedicated `CODEX_API_KEY` or `OPENAI_API_KEY`. The runner imports the key using `codex login --with-api-key` over stdin in an offline namespace. The trial process receives credential files through its private Codex home. For ChatGPT authentication, use a fresh dedicated `CODEX_HOME="$LOGIN_HOME" codex login --device-auth` and pass `--codex-chatgpt-home "$LOGIN_HOME"`. Only the dedicated `auth.json` is copied into each trial. Authenticated routing and live model availability require a separate native smoke. 

Claude live runs use a dedicated `ANTHROPIC_API_KEY` and the same outer namespace. The CLI receives Claude Code's own sandbox through a generated settings file: enabled, fail closed, no unsandboxed retry, empty network allowlist. `CLAUDE_CODE_SUBPROCESS_ENV_SCRUB=1` strips the key from the candidate's shell. With `--execute`, the runner first makes one live probe call: the candidate shell must fail to reach the network, must not see a model credential and must not read outside the fixture. A failed probe stops the run. Run it on a host where `AW_ISOLATION_TEST=1 python3 -m unittest -v test_p0` passes. Keep Claude results in their own output directory and never pool them with Codex.

After approval for a complete matched block, substitute the verified model ID and run:

```sh
python3 codex_eval.py --host codex --model "$CODEX_MODEL" --only fp-stale-cache --out out/codex-smoke --isolated-host --execute --max-runs 4
```

Keep evidence directories private. To continue a run, repeat its original command with `--resume`. The runner compares the frozen manifest, reserves a slot on disk before each invocation, and continues only eligible cells with no prior reservation. Interrupted and failed attempts remain visible and consume their slots. A fresh directory starts a new run and requires a separate authorized allowance. Never commit credentials, traces, or result directories.

Screening uses 12 tasks (48 runs per host/model at one repetition). Three repetitions give 144 runs per host/model. Use `--suite fpe` for the six original root-cause tasks, `--suite all` for all 24 registered tasks, or `--only` for explicit subsets. A separate model or effort requires a separate output directory. Set `--max-runs` within the approved budget and in whole task blocks (one run per selected arm). The runner stops at the first invalid execution; runner/grader errors are not scored task failures. Retain the manifest, per-cell traces, diffs, status and result JSON privately; review failures before drawing conclusions.

```sh
python3 codex_eval.py --report --out out/codex-smoke
```

The report requires a manifest and trace for each recorded cell. Pair comparisons use only task blocks with valid evidence for every selected arm; incomplete blocks remain visible in coverage and recorded-cell totals. Keep historical scores with their original grader and evidence rather than updating them in place. Do not infer price from missing fields. Keep held-out tasks separate. The screening sample is exploratory, not a release gate or a statistically conclusive result.

## Candidate portfolio

Generate a plan with `python3 portfolio_plan.py > plan.json`. Inspect either batch with `python3 codex_eval.py --portfolio-plan plan.json --portfolio-batch 1`. Each batch has 24 trajectories and 32 invocations. The two-session trajectories use a fresh Codex home for each session, preserve the fixture, and verify the committed handoff before session two. Offline tests can exercise the path with scripted sessions. Candidate screening needs a frozen portfolio, independent holdouts, and a separately approved budget. The execute path requires the exact plan, explicit `--max-runs 24 --max-invocations 32`, the confirmation commitment, and the usual host and authentication arguments.

Run `python3 codex_eval.py --portfolio-preflight` on the intended host before authorizing a batch. It uses no credentials or model calls. It checks that short sessions cannot stage changes, commit-required sessions can make a local checkpoint, and neither can write another repository, modify fixture Git config or hooks, read the synthetic credential, or connect to a synthetic host listener. Live portfolio execution repeats this preflight before creating the execution ledger or invoking any model. Preserve the old ledger after an infrastructure stop; a changed runner cannot resume its original manifest.

An independent custodian can prepare the unseen confirmation fixture sources, task manifest and graders as a private archive. Keep the archive and all source paths outside the runner workspace. Record only its SHA-256 on the PR before screening, and pass that value as `--confirmation-sha256`. The runner keeps the commitment in its immutable run manifest. At confirmation, verify the supplied archive against that pre-recorded value with `sha256sum` before unpacking it. Use the same archive bytes. A checksum records a commitment; the custodian controls who can see its contents.

## Narrow component comparisons (offline design)

The completed native portfolio in #141 found no directional correctness wins
from adding the tested combined maintainer rules or FPE. Do not resume its
spent allowances. To inspect the next proposed screening design, run
`python3 component_plan.py`. This command prints hashes and schedules only.
It cannot launch a model, authorize spending, or be passed to the historical
portfolio executor. Its two studies remain separate.

- Rule ablation: native, standing instructions alone, PR-progress alone, and
  both exact canonical texts. All arms receive the same task-specific safety
  and authorization constraints. The six known PR, resume, writer and release
  controls are diagnostic, not fresh confirmation. Explicit requirements in
  some existing prompts can create ceiling effects. Before a live campaign,
  add unseen less-prescriptive tasks with independent behavioral checks for
  evidence validity, actual outcome, permission and handover. Do not remove
  mandatory rules from real projects.
- Review: four known candidate changes in two paired families (billing and
  competing-writer recovery). Two pass the existing independent functional
  checks; two fail. Passing the oracle does not establish absence of other
  defects. Compare a second self-review pass, a fresh same-model review, and
  a fresh cross-model review. Retain the first-pass findings as a single-pass
  reference. Give each two-call trajectory the same total budget and primary
  model/effort; record per-pass resources. The fresh reviewer receives the
  original requirement and diff, not primary findings or the controller's
  expected outcomes. Keep review read-only; independently adjudicate supported
  findings, duplicates, false positives, missed defects and severity. Do not
  grade by exact wording or a hidden expected defect list alone.

The initial design counts 24 rule invocations and 24 review invocations
(separate proposed campaigns, no allowance). Fresh confirmation and any
repeat/probe overhead are additional and require separate authorization.
The review controls are public and previously studied; never use them as
unseen evidence. Materialize reviewer packets outside the research tree,
exclude controller code and oracle labels, use verified read-only isolation,
and disclose any contamination. Keep native host results separate. The
existing runner does not implement these new arm IDs or review handoffs;
a separately reviewed adapter and native preflight are required before
execution. Confirm model availability, equal grants, budget, outcome
thresholds and independent holdout commitment before approving a run.

## Research sequence

1. Validate deterministic oracles and native isolation. Freeze prompts, graders and runner version before screening.
2. Compare A/C/E/F on the same natural user requests and matched safety/proceed controls. Reserve genuinely unseen, more realistic tasks for confirmation; avoid ceiling effects and task contamination.
3. Test skills separately: availability versus explicit invocation, then routing on/off. Use existing plugin eval cases as a source of hypotheses, not as proof that a skill helps.
4. Test single executive versus risk-gated independent review and multi-agent pipeline on identical tasks and budgets. Treat the board, memory, waker, health checks and learning curation as separate components; don't assume an agent factory is better.
5. Prefer the least complex configuration that maintains correctness and safety at acceptable total cost. Agree on numerical promotion thresholds and holdout design before confirmation. Do not promote FPE or any other rule based on screening alone.

`harness.py`, `heldout.py`, `skillval.py`, `fpe.py` and `screening.py` contain executable fixtures and independent checks. `analyze.py` remains the historical Claude result analyzer.

Claude native Ponytail arms (`A-native` to `F-native`) run the pinned plugin's SessionStart and UserPromptSubmit hooks through a networkless worker with private state and a read-only plugin and repository. Set `AW_PONYTAIL_ROOT` to a checkout of the pinned plugin commit. A cell counts only when the trace shows both hook events with exit code 0 and the SessionStart output carries the plugin banner.

## Claude matrix, SymPy tasks and ablation arms

Reduced-isolation Claude series only; never pool them with Codex or full-isolation runs.

- **Arms.** Instruction level `A` none, `B` lean, `C` full text; `E`, `L`, `F` are the same levels plus three frozen skills (delivery-loop, test-strategy, session-continuity). Each level crosses Ponytail `off`, `rules`, `upstream` and `native`. The exact texts are in `sympy_treatments.json`, copied from the Codex study inputs and checked by hash. `B-dl`, `B-ts` and `B-sc` add one frozen skill to lean for single-skill ablation.
- **Delivery.** Instructions go in through `--append-system-prompt`. Skills are written to the fixture's `.claude/skills/` and the tool list becomes `Bash,Skill`. The CLI's own built-in skills still appear in skill arms.
- **SymPy tasks.** `sympy_lite.py` registers `lite-sympy-<n>` tasks from `AW_SYMPY_INSTANCE` and `AW_SYMPY_SOURCE` (one task) or from `AW_SYMPY_DIR` with ids in `AW_SYMPY_IDS`. With none of these set it registers nothing. Register by id, not by scanning at import: the grader worker cannot see the task directories.
- **Halting.** A series stops on any non-valid cell except `agent_budget_exhausted`, which is recorded as a failed attempt.
- **Frozen copies.** Run a series from a frozen copy of this directory. The grader worker re-imports these files, so editing them mid-series invalidates cells.

## Offline execution observations

For a completed or paused checksum-protected local execution ledger on Linux,
run `python3 execution_observations.py --out PATH` from this directory.
The analyzer holds a shared lock, reuses the existing manifest, attempt and trace
verification, and reads only already retained local evidence. It does not invoke
a model, modify the ledger, resume a run, or install telemetry hooks.

For valid graded cells it reports per-session explicit Claude Skill tool
requests, deduplicated IDs, matching terminal receipts, and model metadata
reported in assistant records. A successful receipt is not proof the skill was
followed. Zero means no explicit requests in the observed records, not that no
instructions were loaded. Absent or unsupported host evidence is unknown.
Literal model comparisons do not resolve aliases or prove backend identity.
Only model identifiers explicitly supplied via repeated `--public-model`
options can appear by name. Skill names are restricted to the committed canonical
skill inventory at the report revision; unknown names are grouped. The output
contains no prompt text, arguments, raw result content, task names, tool IDs or
run paths. Do not publish private run artifacts. The report includes the full eligible denominator, unreserved and reserved-but-unrecorded
cells, invalid results, valid passes and failures per arm, and complete matched task
blocks. Do not compare observed-only success rates without these denominators:
incomplete blocks and infrastructure losses can bias a comparison. Invalid cells
are excluded from skill observations, not silently graded as failures or successes.
Multi-session traces are counted separately without also counting the final trace alias.

Matched resource totals use only complete valid task blocks with every planned arm.
They include trajectory pass counts and wall time, all verified session token
receipts, and reported dollar amounts where every session provides one. The total
is null if any required measurement is missing or invalid; recorded and expected
counts are always explicit. Codex noncached input is derived only when both
input and cached input counts are present and consistent. Claude cache fields
remain separate. These totals describe the matched sample, not the cost of the
whole campaign or a causal billing advantage. No host results are pooled.

The parser follows the structured tool call and receipt shapes already used in
the historical runner; see the [tool call protocol](https://platform.claude.com/docs/en/agents-and-tools/tool-use/handle-tool-calls).
Synthetic parser tests do not establish native CLI event coverage.
`python3 -B -m unittest -v test_execution_observations` exercises the parser,
redaction, receipt correlation, unknown handling, read-only locking and a
synthetic checksum-protected ledger round trip through the real report path.
Native trace acceptance on a verified host remains open.

### Greenfield Playbook: browser calibration and comparison

With Playwright and Chromium already available to Node, run
`AW_GREENFIELD_BROWSER=1 python3 -m unittest -v test_greenfield` from this
directory. Set `AW_CHROMIUM_BINARY` only if using an external Chromium binary.
The opt-in smoke runs **trusted fixture controls only**: the reference must create
a real ticket over HTTP, show it after a browser reload, and persist exactly one row.
The page with no form and the page that only fakes a successful submission must
both fail the browser check despite passing the existing HTTP checks. This is
grader calibration, not evidence that the Playbook improves agent performance.
Never point this local smoke at agent-written code outside the isolated grader.

For a first matched screen, compare the pinned current workflow with that same
workflow plus the [Greenfield Playbook](../../docs/research/greenfield-playbook.md).
Freeze new task briefs and graders before launch. Use the same model, host, tool
access, effort and limits in both arms. Use clean per-run workspaces, balance
run order, and blind the grader to the treatment. Include a genuinely ambiguous
new product, a new product with an approved spec, and a routine change where
extra discovery would be wasteful. Judge implementation correctness and
regressions first, browser behavior where relevant, then unnecessary steps,
wall time and uncached tokens. The ticket portal is a calibration fixture, not
a fresh holdout. Promote only after a new holdout confirms the gain without
regressions or extra ceremony on routine work. If the isolation preflight fails,
report a host blocker; do not run the live comparison without isolation.
