---
name: weekday-0830-quiet-rule
description: "STANDING RULE 2026-09-22: on weekdays everything must be stabilised with NO agents running by 08:30 local — the user takes the laptop to work; plan launches backwards from that deadline"
metadata: 
  node_type: memory
  type: feedback
  originSessionId: d108eb71-8ec8-4b99-990c-ef1e0c7e4b4b
  modified: 2026-09-22T13:31:23.537Z
---

On weekdays (Monday–Friday), have the tree stabilised and NO agents or workflows running by
08:30 local time. The user unplugs the laptop and goes to work then; a running agent would be cut
off mid-edit and leave the shared checkout broken.

**Why:** the laptop leaves the desk at 08:30 on weekdays; sleep and travel kill background agents
the same way a usage limit does.

**How to apply:** before launching any link or agent, estimate its duration (a reviewed reshape
link has taken 1.5–3 hours, an unreviewed one 30–60 minutes) and do not launch if it would still be
running at 08:30 on a weekday; use the remaining time for the stabilisation check (whole-tree build,
`ctest -LE 'gpu|window'`, `ctest -R '^python_'`), commits and the hand-off memory instead. A
one-shot cron that resumes overnight work must check the clock and the weekday before launching.
Sits beside [[five-hour-window-rule]] (usage) and [[pace-against-plan-limits]] (weekly).
