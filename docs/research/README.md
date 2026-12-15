# Research and evaluation

Agentic Workflow treats instructions, skills, hooks and delegation as hypotheses. The research question is whether each intervention improves a measurable user outcome enough to justify its context, time and operational cost. The source toolkit and experimental treatments are not interchangeable.

## Findings and decisions

The following are reported historical findings, not new runs at the current revision. Counts describe the named comparisons only.

| Finding | Evidence and scope | Implication |
| --- | --- | --- |
| Standing instructions improved interrupted-work recovery | 24/30 passes with the tested kernel text versus 13/30 without it, on oracle-graded resume fixtures. [Learning record, 2026-12-09](../../learnings/2026-12-09-measure-a-workflow-component-before-shipping-it.md). | Preserve a minimal recovery contract; test it against its absence. Do not extrapolate to unrelated coding tasks or attribute this result to FPE alone. |
| More guidance did not reliably improve the first lean candidate | On 15 Sonnet prompts per arm, native passed 3/15, the then-current workflow 6/15, and the original lean candidate 5/15. On the four tasks both workflow arms passed, the candidate used 3.5% fewer tokens and 2.2% less elapsed time. [Dated handover](../LEAN-WORKFLOW-HANDOVER-2026-12-08.md#what-ran). | A shorter prompt is not a sufficient reason to adopt a configuration; compare correct outcomes and costs. |
| Adding a no-comments sentence to the kernel showed no detectable benefit in the measured runs | No added comments in 8/8 native runs; the sentence was dropped. [Learning record](../../learnings/2026-12-09-measure-a-workflow-component-before-shipping-it.md). | Keep DUNE's engineering policy distinct from evidence for an additional prompt instruction. Use deterministic checks where appropriate. |
| Native Codex screen found no directional wins for the tested maintainer instructions or FPE | On nine complete matched task blocks at medium effort, all four arms passed 6/9. The maintainer-instructions and combined arms used 22.5% and about 50% more total input than native; elapsed time increased about 22% and 18%, respectively. Three blocks were incomplete; clarified offline graders accepted the twelve patches from three originally failed matched blocks, but frozen scores remain unchanged. Dollar cost was unavailable. [Merged native portfolio report, PR #141](https://github.com/ogfrench/fpe-agentic-workflow/pull/141). | Preserve project-required rules; do not add global instructions or FPE layering on this evidence. If revisiting maintainer rules, isolate the two components and score approval behavior, exact-revision proof and handover explicitly. |
| Native Ponytail warranted a cost-focused follow-up | The Haiku SymPy ablation protocol records that the lean + native Ponytail arm was carried forward for cost only. It also registers a stronger-model re-test on the same selected tasks. [Ablation protocol and addenda](../../scripts/eval-harness/ABLATION.md). | A screening result is grounds for follow-up, not a universal capability claim. Fresh-task confirmation and host acceptance remain distinct. |

The lean-workflow handover is a dated experiment record, not today's installation recommendation. Raw run logs and exact grader receipts must be consulted before making additional quantitative claims; this index does not claim to include every run or reproduce them.

## Research questions

| Question | Comparison | Current evidence source |
| --- | --- | --- |
| Does persistent minimal guidance improve recovery and correctness? | Native versus exact standing-instruction treatment | [Harness README](../../scripts/eval-harness/README.md), [recovery learning](../../learnings/2026-12-09-measure-a-workflow-component-before-shipping-it.md) |
| Does FPE add value independently of standing instructions? | Native, kernel, FPE only, kernel + FPE; matched host/model | [Controlled execution protocol](../../scripts/eval-harness/README.md) |
| Which specialist skills are worth loading? | Skill-enabled versus disabled; positive, negative and ambiguous requests; comparable task outcomes | [Skill evaluations](../../plugins/agent-workflow/evals/README.md) |
| Does a minimal-solution intervention reduce cost without harming correctness? | Lean reference versus native Ponytail and frozen component ablations | [SymPy preregistration](../../scripts/eval-harness/ABLATION.md) |
| When does independent critique or multi-agent coordination pay off? | Single executive versus risk-gated review or a matched coordination setup | [Research sequence](../../scripts/eval-harness/README.md#research-sequence) |

These are open research questions unless an explicitly scoped result is linked. Neither publication of DUNE nor the thesis establishes coding-agent performance; both are intellectual foundations. See [Acknowledgments](../../ACKNOWLEDGMENTS.md).

## Evidence standards

- Freeze the exact treatment text, task revision, grader, model, host, tool grants and budget; test an absence baseline.
- Use disposable isolated environments and oracle checks where possible; distinguish reduced isolation from strict isolation. Validate the real agent's instruction delivery before live measurement.
- Balance and randomize order; predeclare stopping, exclusions and decision thresholds. Record invalid runs, timeouts, missing usage, failures and deviations, not just wins.
- Compare task correctness and cost per successful task, as well as tokens and time. Do not pool incompatible hosts, models, treatment revisions or selection procedures.
- Screening selects candidates. Confirmation uses fresh tasks and a frozen rule; a same-task model re-check is not independent confirmation.
- Static fixtures, route matches, installation acceptance and deployed user behavior establish different claims. Report each separately.

## Reproduce or extend

Start with the [native evaluation harness](../../scripts/eval-harness/README.md) and its offline validation commands. For skill-specific evaluations use the [plugin evaluation suite](../../plugins/agent-workflow/evals/README.md). Live model calls require explicit cost authorization and verified host isolation. Do not reuse private repositories or credentials in the public evidence set.

Keep protocols and raw measurements at their owning source paths. Link new accepted experiment reports here with date, exact revisions, treatment definitions, result counts, limitations and the decision they support. Do not turn this index into a duplicate results ledger.

External catalogs mapped against this repository: [claude-code-best-practice, 2026-12](claude-code-best-practice-map-2026-12.md). It is a map and a to-do list, not a measured result.
