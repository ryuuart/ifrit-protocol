---
name: detached-builds
description: "How to run a long build from this harness without orphaning ninja: nohup + disown, then a Monitor polling the log — a backgrounded Bash call dies at its 10-minute cap and leaves ninja running as an orphan that races the next builder"
metadata:
  type: feedback
---

A full build of `apps/spell-circle-canvas` runs well past the Bash tool's
ten-minute ceiling. A `run_in_background` Bash that launches it is killed at
the cap, the shell dies, and ninja survives with parent 1 — the next launch
then runs a SECOND ninja in the same tree, twenty jobs on ten cores, both
writing the same objects and `.ninja_log`.

**Why:** seen on 2026-09-13: two `ninja -j 10` at once, both from the same
minute; the build had to be interrupted and relaunched.

**How to apply:** launch with `nohup zsh run-all.sh > out 2>&1 < /dev/null &
disown` from a foreground Bash, arm a `Monitor` (timeout up to an hour)
that polls the log for the done line and also fires when the builder
process vanishes, and before any launch `pgrep -f "ninja -j"` — interrupt
a stray one with SIGINT so it cleans its half-written outputs. One builder
per tree; `scratchpad/slot.py` serialises the agents' builds behind it.
Related: [[code-fast-verify-once]], [[agents-on-opus]].
