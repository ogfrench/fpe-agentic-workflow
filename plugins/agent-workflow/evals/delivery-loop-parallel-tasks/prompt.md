---
max_turns: 8
allowed_tools: [Skill]
---

A fictional repository has two independent tickets: a typo fix in the CLI help and a
slow query in the report export. The user wants both done today and says "run them in
parallel". Describe how you would set up the work, who writes where, how many runs you
would start on a 4-core machine, and how each result is reviewed before handover.
No actual repo is attached.

The typo fix can be checked locally in seconds; both remote acceptance suites are expensive. Decide how to batch tested edits and avoid paying for redundant runs while retaining each required candidate check.
