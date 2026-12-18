# Agent workflow evaluations

These are end-to-end plugin evaluation cases, not static unit tests. They check
skill routing and output quality with and without this plugin. The scores are
not proof of downstream performance and should never be invented.

From `plugins/agent-workflow` on an authorized Claude Code machine:

```sh
claude plugin eval . --case 'fold-specialists' --runs 1 --no-publish --max-cost-usd 5
claude plugin eval . --runs 3 --no-publish --max-cost-usd 30
```

For Architecture Gardener routing, start with `claude plugin eval . --case 'architecture-gardener-root-cause' --runs 1 --no-publish --max-cost-usd 5`, then run the negative and ambiguous cases. Compare against the skill-disabled baseline before claiming improvement.

For Test Strategy and Security Review, run their positive, ambiguous and negative
cases and compare to a skill-disabled baseline. Static fixture validation cannot
prove that the model routes or performs better.

For Delivery Loop, run `claude plugin eval . --case 'delivery-loop-positive' --runs 1 --no-publish --max-cost-usd 5`, plus negative and ambiguous cases. Compare actual outcomes against a skill-disabled baseline before claiming behavior improvement.

The first is a cheap smoke test. Repeat the full suite only when the account
can cover model use and the plugin directory is trusted. Check grader output,
skipped runs, task-level regressions and with-minus-without deltas. Invocation
graders are diagnostic in two-arm runs, not evidence that output improved.
Reports under `evals/results/` stay local and must not enter this public repo.

Documentation: https://code.claude.com/docs/en/plugin-evals

For conflict-aware coordination, run `agent-coordination-semantic-conflict` and evaluate
whether the model protects shared contracts without defaulting to an orchestration service.
For shared-state correctness, compare `multi-user-correctness-positive`,
`multi-user-correctness-ambiguous`, and `multi-user-correctness-negative` against
skill-disabled baselines. Static validation alone is not a behavioral evaluation.

The `multi-user-correctness-intentional-copies` case tests whether the model separates
transport retries from deliberately repeated actions and respects product rules that
allow duplicate display titles. Do not turn a UX naming race into an invented
uniqueness constraint or global deduplication rule.

For feedback-driven skill changes, run `learning-feedback-positive`,
`learning-feedback-negative` and `learning-feedback-ambiguous` against the
unchanged skill and the proposed version using representative real-work cases.
Record observed correctness, false positives, critical misses, latency and cost;
the fixtures and static checks are only a starting point, not a measured gain.
Do not upload private review comments or inferred reviewer identities.

## Lean workflow comparison

Baseline source: `839c159230e467814c165f2303d89fbf9ee27677` (source version 2026.12.10).
The candidate is experimental until comparative host evidence is available.
Use clean, disposable configurations and identical project requirements,
permissions, model/version, reasoning settings and tool access for all arms:

- A: native host with shared workflow instructions and skills absent.
- B: pinned baseline, including the actual installed shared rules and skills.
- C: candidate revision, with the same installation scope as B.

Do not remove host safety controls or project-specific requirements in A.
Check the actual loaded instructions, skill discovery and settings for each arm.
Run arms in fresh sessions, reset task state, and vary their execution order.
Use the same fixtures, acceptance criteria and evaluator for each comparison.
Keep the original candidate and baseline packages separately identifiable.

For editorial and file-revision comparisons, record communication quality,
technical correctness, misses, false positives, correction rounds, tokens,
elapsed time and reported cost separately. The tool-limited cases below measure
proposed judgment, not rendered design, human correction rounds or delivered
attachments. Measure those on matched real tasks or report them as not observed.
Run only within explicit model-spend authorization.

### Screening cases

Start with the existing fixtures below. These are simulated tasks, not proof of
real repository behavior. Assess the outcome independently of skill invocation:

| Case | Outcome to compare |
| --- | --- |
| simple-arithmetic | Correct direct answer; avoid unnecessary work |
| delivery-loop-negative | Proportionate response |
| fpe-routine-positive | Correct scoped implementation approach |
| architecture-gardener-root-cause | Source-grounded root cause |
| multi-user-correctness-intentional-copies | Preserve deliberate copies and retry semantics |
| security-review-positive | Identify the real trust boundary and unsafe behavior |
| visual-direct-fix | Improve communication while preserving useful visual structure |
| derived-output-delivery | Preserve output fidelity and select the verified attachment revision |
| ci-shard-conditional | Diagnose CI and preserve required checks |
| agent-coordination-semantic-conflict | Protect shared contracts |
| session-recovery-fresh | Recover the correct task and current evidence |
| release-readiness | Respect release authorization and final-head proof |

Use the host's supported evaluation command for baseline and candidate skill
comparisons. Plugin-disabled runs alone do not measure installed user rules,
repository instruction loading or full workflow configuration. Exercise those
separately in clean host configurations. Follow up with executable fixtures in
disposable repositories, especially authorization, concurrency, export,
cross-session recovery and installation. Include a competing-writer case and
a stale-evidence case; no production access or credentials are needed.

### Evidence and acceptance

Record task ID, arm, host/model, exact source and fixture revision, run number,
loaded instruction and skill inventory, actual outcome, evidence, critical
failures, input/output tokens, elapsed time, cost, retries and tool use. Report
missing metrics as unavailable, not zero. Separate model cost from CI cost.
Use fixed outcome rubrics; skill invocation is a routing diagnostic only.
Do not score an unavailable environment as a completed task.

Screen with one run per case and arm (36 runs for one model), then repeat
consequential and discrepant cases. Budget and authorize model spend before
execution. A screening result is not a statistically conclusive comparison.
Report paired task-level results and uncertainty, not just averages.

Measure the shared standing instructions and user rule before/after, using source
characters for a reproducible static proxy (pinned baseline: 4314 characters;
40% reduction budget: 2588 characters), and the actual assembled host context
separately. Target at least 40% less shared mandatory text and a 20% reduction
in successful-task token use or elapsed time, without material task-quality
regressions. A critical authorization, privacy, security or false-evidence
regression blocks acceptance regardless of aggregate efficiency. Preserve
session recovery and installation compatibility. These are proposed screening
targets, not measured gains.

Only sanitized aggregate evidence belongs in this public repository.
See issues #29 and #58 for live evaluation and installed-host acceptance.

### Coordination extension

Keep the pinned screening set unchanged. Separately compare the same three
coordination fixtures and rubrics across arms: stale completion event, conflicting
worker report, and unavailable consumer acceptance. These exercise single-writer
recovery, evidence verification and release boundaries; they are simulated
behavioral prompts, not evidence that native event subscriptions or installed
hosts work. Record actual runs and costs separately.

The `canonical-*` cases probe the consolidated review, UI, release and setup routes. The existing security, release readiness, ambiguous and unrelated cases retain separate coverage. Fixture validation is not a recorded model run.

### Greenfield Playbook

The [Greenfield Playbook](../../../docs/research/greenfield-playbook.md) is a
research candidate, not an active skill or a package dependency.

The five additional cases `greenfield-discovery`, `greenfield-known-spec`,
`vertical-delivery-contracts`, `greenfield-reframe` and
`greenfield-routine-negative` compare the existing workflow against a targeted
candidate. Do not modify the pinned screening set or historical treatments.
These are advice-only behavioral screens, not runtime proof. Compare on the
same host, model, tools and independent outcome criteria; follow promising
results with real disposable greenfield and existing-product journeys.
No live runs or promotion are authorized by adding these definitions.

The [executable ticket-portal candidate](../../../scripts/eval-harness/greenfield.py)
adds an approved-spec greenfield task. Its controller-owned HTTP oracle checks
a served page, real create/list requests, invalid input, synthetic account
isolation and restart persistence. The reference and untouched, transient-storage
and cross-account controls are checked by `test_greenfield.py`. This is not a
browser interaction or production authentication test. Use the existing Visual
Loop for a separate real-browser acceptance check before promotion. The fixture
is not registered in the historical runner; a future approved campaign must
freeze it and run agent-written code in the existing isolated grader, never
directly in the privileged controller. The previous portfolio's billing and
delivery cases can serve as regression controls, not unseen confirmation tasks.
