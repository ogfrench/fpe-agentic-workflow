---
date: 2026-12-19
source: a private project
tags: [testing, delivery]
status: raw
promoted_to: []
---

# Verify access to the target host before promising acceptance

**What happened.** A substitute office suite rendered the generated files and exposed real defects, but the target desktop application was unavailable for fresh captures. The substitute's renders could not close the target-app acceptance gate.

**Why.** Successful export and visual agreement are different claims. An alternate renderer can change font metrics, shapes, or chart output even when the file is valid.

**Do instead.** Before consequential work, verify access to the critical host and reference inputs. Use substitutes for the checks they can prove and keep the target-app gate open. Continue independent fixes instead of waiting for that gate.

**Evidence.** Observed once: substitute renders supported diagnosis, while the target-app comparison remained unverified. No comparative agent evaluation was run.
