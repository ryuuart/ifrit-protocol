---
name: pace-against-plan-limits
description: "Before any multi-agent fan-out read the plan limits (mcp__ccd_session_mgmt__get_usage); the 5-hour window and the WEEKLY all-models cap are real ceilings — one overnight campaign used ~45% of a week, and the limit kills agents mid-edit"
metadata: 
  node_type: memory
  type: feedback
  originSessionId: 1b414adc-4f51-4daa-8d77-51c98d3a3bad
  modified: 2026-09-20T13:25:15.913Z
---

Read `mcp__ccd_session_mgmt__get_usage` (deferred tool; load it with ToolSearch) before launching
workflows and between waves. It reports the 5-hour window, "Weekly · all models" and "Weekly ·
Fable" with reset times. Opus subagents count toward "all models".

**Why:** on 2026-09-20 an overnight campaign (22 + 35 + 15 + … Opus agents, then four workflows at
once) ran the 5-hour window out at ~08:10, which killed ~100 agents mid-flight — one left a
half-written, uncommitted binding file — and by 08:21 had taken the weekly all-models quota to 47%
about sixteen hours into the week, with more work still planned than the rest of the week could pay
for. The user's earlier "only run the next pass when it's 3:20 AM" was the same window resetting; the
user has said before that budget burns fast (see [[agents-on-opus]]).

**How to apply:** estimate a wave's cost before launching (observed: a working Opus agent costs
roughly 0.3–0.8M tokens; ~0.67M tokens ≈ 1% of this plan's week); keep total width modest (about four
to six working agents, one serial chain beside them) rather than several workflows at full width; put
a usage check in any heartbeat and stop launching at a stated ceiling (65% weekly was the one chosen
that night); tell every agent its session can be cut off without warning, so it commits early and
treats uncommitted files in its own paths as a predecessor's interrupted work; resume a killed
workflow with `resumeFromRunId`, keeping completed agents' prompts byte-identical so their results
replay from cache (add new rules only to calls that never completed; pass selections through `args`,
which is not part of a prompt). When what remains exceeds what the week can pay for, say so plainly
and let the user choose the order ([[morning-review-2026-09-20]]).

2026-09-20 afternoon (user): "Once we get to 90% weekly use, try to stabilize whatever we have and
instead, we focus in documenting remaining steps for future passes." → the ceiling for this campaign
is 90% weekly all-models (it had been 80%); from about 84% launch no new feature work, because
running work and the stabilisation pass itself need the remaining points; at 88–90% stop feature
workflows, run ONE stabilisation agent (whole-tree build, fix forward, suites green, half-written
files finished or listed, ledgers current), then refresh [[next-passes-2026-09-20]]. Observed burn
with three Fable agents plus this long-context main loop: about ten points of the week per hour —
my own turns re-read a ~750K-token context each time, so be frugal with turns too.

- 2026-09-23: for THIS week the owner allowed the weekly all-models stop to move from 90% to 95% to finish the pre-merge Compose links; the 90% default returns next week.
