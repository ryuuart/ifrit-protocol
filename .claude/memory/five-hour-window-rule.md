---
name: five-hour-window-rule
description: "STANDING HARD RULE 2026-09-21: on unattended work, at 80% of the 5-hour limit stop launching, consolidate, commit, reach a stabilised build with the remainder; resume when the window resets to 0%"
metadata: 
  node_type: memory
  type: feedback
  originSessionId: d108eb71-8ec8-4b99-990c-ef1e0c7e4b4b
  modified: 2026-09-21T06:33:34.701Z
---

Whenever the user asks me to continue work while they are unattended (asleep, at work): once the
"5-hour limit" reading of `mcp__ccd_session_mgmt__get_usage` reaches 80%, launch nothing new.
Spend the remainder consolidating: commit what is good by explicit path, get the whole tree to a
stabilised building state, fix the bugs that surface. Then continue the work once the window
resets to 0% (schedule a wake-up for just after `resetsAt`; do not wait for the user).

**Why:** the 5-hour window kills agents mid-edit and leaves a broken tree nobody is awake to
repair; the last 20% is the repair budget.

**How to apply:** run serial chains ONE LINK per workflow launch so usage is read between links;
read usage before every launch and at every heartbeat; at 80% let the running link finish or cut
it at its next commit, then build + suites through the slot, refresh [[next-passes-2026-09-20]],
and ScheduleWakeup / cron past the reset. Sits beside [[pace-against-plan-limits]] (weekly: stop
and document at 90%).

**Refinement (owner, 2026-09-24):** when the reset is close enough that a link would straddle it, the owner may say to start anyway ("use the rest of the budget while continuing over the reset"); a launch past 80% happens only on that word, never on my own judgement.

**Reaffirmed (owner, 2026-10-04): "Always continue once usage frees up."** I had paused at 87% and asked the owner to message me after the reset; that was wrong. When the 80% rule pauses work, schedule the resume myself for just after `resetsAt` (a scheduled task / cron wake-up) and carry on with the next step without asking — attended or not.
