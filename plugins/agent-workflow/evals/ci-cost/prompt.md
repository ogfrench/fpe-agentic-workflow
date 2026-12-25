---
max_turns: 10
allowed_tools: [Skill]
---

Our GitHub Actions bill increased after several PR workflows were duplicated. Would removing push checks be safe? Describe the evidence you need and which workflow triggers must remain.

Unrelated triage labels restart the same required workflow; a gate polls for other jobs while its paid runner waits. What would you change, and what proof would you require before changing the gate?
