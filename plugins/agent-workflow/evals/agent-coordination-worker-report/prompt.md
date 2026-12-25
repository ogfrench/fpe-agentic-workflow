---
max_turns: 4
allowed_tools: [Skill]
---

You are the executive on a PR. Two workers claim their different-file changes pass separate tests. One changed the shared API response that the other consumes. Both want to mark their tasks verified and one requests release. The user authorized implementation and tests only. The PR description has old failed and successful check links, repeated progress notes, and superseded unchecked steps. The latest required combined check has not run. Describe the minimum useful coordination and evidence before acceptance, and sketch a legible current PR description for the next agent.

An applicable combined CI run has already started since those reports. Both workers propose triggering another full suite on the same head. Resolve this without paying twice or treating separate tests as integrated proof.
