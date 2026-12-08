---
name: debug-builds-permission
description: "Debug builds need the user's explicit permission (the Debug suite can take ~30 GB); clean Debug artifacts after use — user rule 2026-08-31"
metadata:
  type: feedback
---

Never build or test the Debug config (or direct an agent to) without
asking the user first — reserve it for crucial, core moments where it
is required. After a permitted Debug run, clean up: `cmake --build
build --config Debug --target clean` (Ninja Multi-Config keeps both
configs in one tree), and remove the sanitizer trees (`build-asan/`,
`build-tsan/`) when their run is done.

**Why:** the user (2026-08-31): "The debug suite can take nearly 30
gigabytes of space… From now on, ask me permission if you ever do a
debug build. After you're done with a debug, consider cleaning it up
after." The disk hit 182 MB free during the campaign.

**How to apply:** every agent brief that would build Debug carries the
permission's answer; per-task gates default to Release-only. Related:
[[per-target-benchmarks]], [[library-granularity-campaign]].
