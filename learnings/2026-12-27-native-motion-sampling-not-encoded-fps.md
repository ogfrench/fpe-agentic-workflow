---
date: 2026-12-27
source: a private project
tags: [motion, testing, performance]
status: raw
promoted_to: []
---

# Verify native temporal sampling, not just encoded video frame rate

**What happened.** A motion preview was encoded at its requested frame rate, but fewer native samples were rendered and the intervening frames were interpolated. A viewer noticed uneven motion despite the nominal frame rate.

**Why.** The encoded output cadence counts delivered frames, including synthetic ones. It does not establish how often the underlying motion state was evaluated and rendered.

**Do instead.** Label interpolated previews as such. For an approved final render that requires native sampling, render every output frame at its intended timestamp. Measure native render throughput before promising a completion time, then inspect the final encoded motion and verify the source sample count.

**Evidence.** Observed once: an interpolated preview met the requested encoded frame rate but elicited feedback about uneven motion.
