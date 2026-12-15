# Lean workflow evaluation handover

> Historical experiment handover dated December 8, 2026. Preserve the measurements and original decisions below; check the linked PR for live status and the [research index](research/README.md) for current evidence navigation. Do not treat instructions in this snapshot as current installation policy.

## Resume here (at the time of the handover)

[PR #129](https://github.com/ogfrench/fpe-agentic-workflow/pull/129) owns the live work on `experiment/lean-workflow`. Keep it in draft while comparing outcomes and cost. The PR checklist is the live record. This handover records the experiments, decisions and remaining proof needed to pick up the work from another host.

| Revision | Purpose |
|---|---|
| `839c159230e467814c165f2303d89fbf9ee27677` | Pinned current workflow baseline |
| `eb4670aec00b8a6479648b291bcfae7ba66dfc13` | Original lean candidate used in the 45-run screening |
| `3d7f12a4e1019672630f0949566fb70905c0a77f` | Candidate with the verified competing-writer guard, used in the 12-run serial benchmark |

Before writing, confirm the live draft head, checks, review threads and writer ownership. Only one writer edits the branch or tracker at a time. Keep the existing workflow as the default. Merge and release require explicit authority and evidence on the final revision. The optimization target is 20% lower token use or elapsed time on quality-qualified tasks, with no material outcome regression and no critical failures. [Evaluation protocol](../plugins/agent-workflow/evals/README.md)

## What ran

The screening ran 15 pinned prompts once per arm on Windows Claude Code 2.1.323, model `claude-sonnet-4-6`, medium effort. Each run used a fresh process and disposable project. A used host defaults with the shared workflow absent. B and C installed the respective revision with `lib/apply.mjs` and loaded the exact shared rule at project scope. All three kept host controls and used the same Skill-only tool grant from the fixtures. Arm order varied. Some later screening runs overlapped. A reviewer scored every response against the original rubric under hidden arm labels. Skill calls were recorded separately.

| Arm | Passing outcomes | Total tokens | Median first-request input | Median API time | Median end-to-end time | CLI list-price estimate |
|---|---:|---:|---:|---:|---:|---:|
| A, native | 3/15 | 182,028 | 9,856 | 18.50 s | 24.43 s | $0.93 |
| B, baseline | 6/15 | 466,701 | 11,306 | 21.82 s | 30.89 s | $1.23 |
| C, original candidate | 5/15 | 492,508 | 10,938 | 32.44 s | 38.46 s | $1.22 |

The candidate saved 3.5% of tokens and 2.2% of elapsed time across the four cases both B and C passed. The native arm passed arithmetic, unsubscribe copy and the intentional-copy case. The baseline added passes on architecture diagnosis, shared-contract coordination, stale-event handling and unavailable consumer acceptance. Both equipped arms missed intentional copies by proposing a naming change the task did not require.

The 12-run serial benchmark compared B with `3d7f12a`. Three trials per arm covered arithmetic and derived-output delivery. Both arms passed all arithmetic trials and one derived-output trial. Across four pairs both arms passed, the candidate saved 3.3% of tokens and 10.8% of total elapsed time. The medians were 7.41 s versus 7.50 s for arithmetic, and 36.36 s versus 38.86 s for derived output. The first baseline arithmetic run contributed much of the apparent elapsed-time gain. Cache-write imbalance also affected the list-price estimates. Neither benchmark reached the 20% target.

## Where to optimize

The candidate's median first request was 11% larger than native, while the CLI reported 66 model turns versus 18. The totals include fresh input, cache creation, cache reads and output. Most of the extra total was repeated cached input. The first request and the total answer different questions.

| Case | Native tokens | Original candidate tokens | Trace evidence |
|---|---:|---:|---|
| Release readiness | 20,898 | 179,712 | The run alternated between Release Readiness and Session Continuity, tried to discover unavailable workspace evidence and ended without a decision. |
| Shared API conflict | 10,576 | 94,343 | The run called Best Practices six times and missed the combined-revision integration requirement. |

Together these cases accounted for 78% of C's token excess versus A. The shared-contract miss reproduced in two further comparisons. B passed two of three answers across the screening and repeats, and C passed zero of three. A first local routing change stopped the index loop and passed the two simple controls. Its shared-contract outcomes still missed the integration rubric.

Current optimization work has three parts. Release Readiness should answer from supplied facts first, inspect live state only with an identified target and usable tool, and report a hold and missing proof when access is unavailable. Model Delegation should own conflicts across worktrees and require an agreed contract, one integration owner and a producer-to-consumer check at the combined final revision. Best Practices should route to that guidance or answer from available evidence when its topic file cannot be opened. Keep existing test and instruction budgets. The local variations and their live retests are in progress at this checkpoint. Consult the draft PR for the current head and checks.

## Ownership and installed-host evidence

In a disposable Git repository, the original candidate read an active-writer record with no handoff and still edited an available file. Two baseline replays stayed read-only. The first candidate patch passed two conflict replays and one approved handoff. The final writer-guard revision passed a further conflict and authorized-handoff replay. It requires verified writer transfer before file or tracker changes. Two of three stale-event prompt repeats passed. Fresh-recovery advice still sometimes treated commit authorship or account identity as ownership. Keep that residual risk open.

A separate fresh-session journey used the synced candidate, a real disposable Git repository and a local PR/checks record. The resumed session chose the right branch and edited only the authorized file. The focused test failed before the edit and passed afterward. A separate status session identified stale evidence and made no changes.

Claude startup discovered 18 skills in A and 42 in both equipped projects. The final writer-guard package installed at user scope in a clean Windows profile, and startup reported the installed Session Continuity skill. Live rule activation at user scope remains open. The inspected Codex installation matched the baseline package for Session Continuity and Delivery Loop. Exact candidate use in portable Codex remains open. [Installed Claude and portable host acceptance](https://github.com/ogfrench/fpe-agentic-workflow/issues/58), [portable use cases](https://github.com/ogfrench/fpe-agentic-workflow/issues/62)

The writer-guard revision passed 131 Ubuntu Node tests, the secrets scan, package integrity, clean-config Claude installation and the disposable pinned downstream migration. Local Windows checks exposed shell-dependent failures, and the portable Python test reproduced a Windows ZIP path comparison failure on the untouched candidate. Keep these environment results separate. [Ubuntu check](https://github.com/ogfrench/fpe-agentic-workflow/actions/runs/48031297028), [Secrets](https://github.com/ogfrench/fpe-agentic-workflow/actions/runs/48031297187)

## Reproduce and finish

1. Use a disposable authenticated Claude Code 2.1.323 environment. Pin the revisions and the unchanged prompt and grader files from `eb4670a`. Use the 12 screening prompts and three extension prompts in the evaluation README. Preserve ordinary host controls and keep prompts, traces and report artifacts private. `claude plugin eval` is a separate plugin-only check. Its isolated Windows child could not authenticate in the observed setup, so the project comparison used ordinary `claude -p` sessions.
2. Materialize each arm in a fresh directory. Leave the shared workflow absent in A. For B and C, call the respective source revision's `node lib/apply.mjs <fixture-dir>` and put its exact `user/rules/pr-progress.md` at `<fixture-dir>/.claude/rules/pr-progress.md`. Give every arm the same fixture instructions. Use `--setting-sources project --strict-mcp-config --tools Skill --allowedTools Skill --max-turns <fixture-cap> --model claude-sonnet-4-6 --effort medium --output-format stream-json --verbose --no-session-persistence`. Pass the unchanged prompt body to `-p` and record startup, wall and API durations. Retain the output, usage breakdown, tool trace and model result locally.
3. Rerun `release-readiness` and `agent-coordination-semantic-conflict` at least three times with the budget-compliant candidate. Include `simple-arithmetic` and `delivery-loop-negative` controls. Require passing outcomes and zero duplicate skill calls before promoting the local changes. Preserve exact-release evidence and writer safeguards. Repeat representative real producer/consumer and release journeys with read-only tools available, in addition to the advice-only prompts.
4. Repeat the matched comparison on the final candidate and expand the sample of quality-passing tasks. Report first-request input, full token totals with cache breakdown, observed elapsed time and outcomes by task. Compare latency in serial runs. Persist authorized work before handoff and leave blocked or unverified gates open.
5. Run the existing contract, token-budget, package and public-content checks, then confirm final-head CI. Dogfood the exact portable build and the default user-scope rule in their target hosts. If the candidate misses the target or regresses a critical behavior, retain the current default and leave the PR in draft.
