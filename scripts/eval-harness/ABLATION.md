# Claude ablation from lean: pre-registration

**Historical record only.** External skill installations and third-party executable evaluation treatments are retired. Do not follow historical setup commands or rerun those treatments. The records below are preserved for provenance and audit.

Written before any ablation cell runs. Reduced-isolation Claude Haiku only; not comparable to Sol or Luna and never pooled with them.

## Question

Does any single component added to the lean instructions (B) improve fix rate or reduce cost on tasks where the bare model sometimes fails?

## Tasks

SWE-bench Lite SymPy tasks that pass the oracle checks (no-op fails exactly the issue tests, reference passes all). Calibration: arm `A-off`, 3 runs per task, seed 47. A task enters the ablation if its calibration pass rate is 1/3 or 2/3. `agent_budget_exhausted` counts as a failed run. SymPy-20049 is excluded because its grader and issue example disagree. If fewer than 6 tasks qualify, the ablation does not run; the shortfall is reported and the pool is widened or the model changed in a separate, newly registered series.

## Arms

`B-off` lean (reference), `B-rules` lean + reuse and caller-tracing rules, `B-dl`, `B-ts`, `B-sc` lean + one frozen skill each, `L-off` lean + all three skills, `B-native` lean + native Ponytail. Same prompt, model, tools, caps and grader for all.

## Design

3 rounds, task blocks shuffled with a fixed seed, arm order shuffled inside each block, serial runs, one frozen copy of the harness. A series that halts on an invalid cell is resumed unchanged or reported incomplete; it is not re-seeded.

## Decision rule (screening, not confirmation)

For each arm against `B-off`, paired by task:

- **Carry forward** if pass rate is at least 10 points higher and it wins on more tasks than it loses.
- **Cost carry forward** if mean reported cost is at least 20% lower with pass rate not lower by more than 5 points.
- **Drop** if pass rate is lower by 10 points or more, or cost is higher with no pass-rate gain.
- Anything else is **no evidence of effect**.

"Carry forward" means test again on fresh tasks and on Sonnet; it never means adopt. With about 6 to 10 tasks and 3 rounds, each arm has 18 to 30 runs, so a 10-point gap is inside run-to-run noise. A result is reported with its counts, not as a ranking.

## Reporting

All arms, including losers and incomplete cells, in one table with per-task counts. Aborted or invalid cells listed with their status. Timing is reported but not used for decisions, since runs share a machine.

## Not claimed

Anything about Sol, Luna, other models, other task types, or what the skills do on their intended problems (stale evidence, interrupted sessions, trust boundaries).

## Addendum 1: widened pool (registered after the first screen, before any ablation cell)

The first screen (25 SymPy tasks, `A-off`, 3 runs each, seed 47) produced 4 qualifying tasks (15346, 15678, 20154, 21055), below the minimum of 6, so the ablation did not run.

This addendum widens the pool and changes nothing else:

- **New tasks.** Every SWE-bench Lite SymPy task not yet used, at version 1.4 or later (older versions fail on the container's Python). Each must pass the oracle checks (no-op fails exactly the issue tests, reference passes all) or it is dropped and listed.
- **Screen.** Same as before: `A-off`, 3 runs per task, serial, one frozen harness copy, new seed. All new tasks are screened in full; there is no early stop once enough qualify.
- **Qualifying tasks.** The 4 from the first screen plus new tasks passing 1 or 2 of 3. The minimum of 6 total and the decision rule above are unchanged.
- **If still fewer than 6.** The ablation does not run and the shortfall is reported.
- **Arms, rounds, seed discipline.** Unchanged.

## Addendum 2: how the ablation was executed (recorded after the series, nothing here changes the rule)

Screen 2 produced 11 qualifying tasks in total (the 4 from the first screen plus 7 from the widened pool: 17139, 18057, 18698, 19007, 19487, 21379, 22005), so the ablation ran as registered: 7 arms, 11 tasks, 3 rounds, seed 71, 231 runs.

- **Task-partitioned shards.** The tasks were split across three shards that ran at once, each with its own output directory: shard 1 = 15346, 15678, 17139, 18057 (84 runs); shard 2 = 18698, 19007, 19487, 20154 (84); shard 3 = 21055, 21379, 22005 (63). Every shard used the same seed and arm order. This deviates from the serial execution of the Design section; it changes wall time, not the design.
- **Halts.** The runner halts on any non-valid cell other than `agent_budget_exhausted`. All halts were `infrastructure_error` cells caused by the one-completion rule (a session that starts a background test run emits an extra result event). Each halted shard was resumed with the original command, unchanged, and no cell was re-run or re-seeded.
- **Not pooled.** A serial partial run, a four-shard run that contended on four cores, and a two-shard aside exist as separate directories and are excluded from every table.
- **Reporting.** Timed-out runs report no usage. Token and cost means are taken over runs with usage, and a "no usage" column is reported. Invalid cells are listed per arm. The selection bias from the one-completion rule (arms or tasks where the agent runs tests in the background lose cells) is flagged in the report.

## Addendum 3: Sonnet re-check of the carried-forward arm (registered before any cell runs)

The Haiku ablation carried `B-native` forward for cost only. "Carry forward" means test again on Sonnet. This addendum registers that re-test and changes no rule.

- **Model.** `claude-sonnet-5-5`, reduced isolation, same harness, caps, prompt and grader as the Haiku series. Never pooled with Haiku, Sol or Luna.
- **Tasks.** The same 11 SymPy tasks as the Haiku ablation. They were selected on Haiku calibration, so this is a re-test on a stronger model, not on fresh tasks. A fresh-task confirmation needs a second repository in the harness and is a separate series.
- **Arms.** `B-off` (reference) and `B-native`. No other arm runs. Splitting `B-native` into its rule text and its repository map needs a new arm in the harness and is out of scope here.
- **Design.** 3 rounds, task blocks shuffled with a fixed seed, arm order shuffled inside each block, seed 83, 66 runs, 420 second cap, three task-partitioned shards. Halted shards are resumed unchanged. Shards that contend with other load are not pooled.
- **Rule.** The pre-registered rule above, applied to `B-native` against `B-off`, paired by task.
- **Inconclusive if.** More than 60% of `B-off` runs end in a timeout, because pass rate then measures finishing in time. This is reported as inconclusive, not as a result.
- **Reporting.** Counts per arm, uncached input, cache read, output, cost per run and cost per pass, a no-usage column, timeouts per arm, invalid cells per arm and the background-run selection bias.
- **Not claimed.** Anything about fresh tasks, other task types, Sol, Luna or Haiku.
