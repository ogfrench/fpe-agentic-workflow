---
date: 2026-12-27
source: a private project
tags: [motion, testing, performance]
status: raw
promoted_to: []
---

# Verify native temporal sampling, not just encoded video frame rate

**What happened.** A locally rendered eight-second motion preview was encoded at 24 frames per second, but only 34 native samples were rendered and the intervening frames were interpolated. A viewer noticed uneven motion despite the nominal frame rate.

**Why.** The encoded output cadence counts delivered frames, including synthetic ones. It does not establish how often the underlying motion state was evaluated and rendered.

**Do instead.** Label interpolated previews as such. For an approved final render that requires native sampling, render every output frame at its intended timestamp. Measure native render throughput and thermal behavior before promising a completion time, then inspect the final encoded motion and verify the source sample count.

**Evidence.** Observed once: a 24 fps output with 34 native samples over eight seconds elicited feedback about uneven motion.
