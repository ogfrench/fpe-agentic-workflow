---
date: 2026-12-19
source: a private project
tags: [testing, visuals]
status: raw
promoted_to: []
---

# Recompute fidelity from retained captures, not the score report

**What happened.** A visual acceptance path could trust scores supplied by a report. A whole-image pass also could not establish that each critical region matched.

**Why.** Internal consistency proves what the report says, not whether the values follow from the captures. A local defect can be too small to move the aggregate.

**Do instead.** Retain the comparable reference and candidate images with their inputs and renderer versions. Recompute the acceptance measures from the captures and check required regions separately. Use the authoritative source to distinguish authored choices from defects.

**Evidence.** A regression paired unchanged image evidence with an internally consistent false passing report. The verifier was changed to reject it rather than admit the reported scores.
