---
date: 2026-12-09
source: ogfrench/fpe-agentic-workflow
tags: [agents, evaluation, workflow]
status: promoted
promoted_to:
  - plugins/agent-workflow/route/route.mjs
  - plugins/agent-workflow/route/cases.json
  - scripts/eval-harness/README.md
---

# Measure a workflow component against its absence before it ships

**What happened.** Fixture runs with oracle-validated graders showed that always-on kernel text doubled the pass rate on resume work (24 of 30 against 13 of 30), a cheap model passed verifiable single-file fixes at about one seventh of the cost per pass, and most skills were already at ceiling. A sentence added to the kernel to stop explanatory comments changed nothing (0 comments in 8 of 8 native runs) and was dropped.

**Why.** A component can read as useful and still add nothing on the tasks it targets. Only an arm without it shows the difference.

**Do instead.** Write routing cases, run the component against its absence on balanced shuffled rounds, read the failed transcripts, and keep only what the numbers support.

**Evidence.** `scripts/eval-harness/` reproduces the arms; `plugins/agent-workflow/route/cases.json` pins the routing decisions.
