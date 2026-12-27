---
date: 2026-12-27
source: a private project
tags: [evaluation, testing, agents]
status: raw
promoted_to: []
---

# A ceiling on leading questions cannot establish an instruction improvement

**What happened.** Two blinded, first-attempt instruction-test arms from the same model family met every predeclared rubric criterion. The questions already signaled much of the intended reasoning, leaving limited room to discriminate the instructions.

**Why.** A saturated rubric cannot distinguish two approaches that already pass it. Leading prompts can supply the behavior that the candidate instruction is intended to teach. A tie is not proof of improvement or equivalence on other tasks.

**Do instead.** Report the tie without claiming improvement. Freeze a less-leading holdout and its rubric before using the candidate on the target host. Preserve first answers, verify material claims against original source pages, and score unchanged criteria independently.

**Evidence.** One controlled comparison tied on every predeclared criterion; the proposed holdout remains untested.
