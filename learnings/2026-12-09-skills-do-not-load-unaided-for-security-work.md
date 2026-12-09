---
date: 2026-12-09
source: ogfrench/fpe-agentic-workflow
tags: [agents, security, skills]
status: promoted
promoted_to:
  - plugins/agent-workflow/route/route.mjs
  - plugins/agent-workflow/route/hook.mjs
---

# Skills never load unaided, so a hook must name the one that matters

**What happened.** Across the harness tasks the model never loaded a skill on its own. Naming a skill in the prompt cost about two to three times the tokens. Only the security review skill changed an outcome: on a task that logs request headers, 0 of 20 runs avoided leaking secrets without it and 10 of 10 did with it; a hook that adds the hint scored 6 of 6 against 2 of 6.

**Why.** Skill descriptions compete with the task for attention and lose. A narrow, high-precision trigger pays for its tokens only where the failure is costly.

**Do instead.** Add a routing hint only for a measured failure, keep it advisory, and cover it with positive, negative and ambiguous routing cases.

**Evidence.** `route()` returns `skill=security-review` for secret-logging prompts; cases in `cases.json`.
