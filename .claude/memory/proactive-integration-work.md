---
name: proactive-integration-work
description: "User directive — proactively implement discovered improvements, benchmark new paths, keep code portable off Metal"
metadata: 
  node_type: memory
  type: feedback
  originSessionId: 00defbc6-5a14-4620-9de3-d3cc5935ffa7
  modified: 2026-07-18T23:33:25.908Z
---

For the ifrit-protocol integration work (2026-07-18, IfritWeb): as I
discover further integration paths or improvements, implement them
without waiting to be asked; benchmark new performance-relevant paths so
costs are known; and never hard-lock the codebase into Metal — the app
will one day port to Windows/Linux, so backend-specific code goes behind
swappable interfaces (see [[ifritweb-ultralight]]'s WebGpuDriver
pattern: neutral interface, per-API implementation, one factory seam).

**Why:** the user asked for all three explicitly ("as you discover these
options, you should implement them", "You should [benchmark]", "don't
lock our codebase so hard into Metal").

**How to apply:** when adding GPU features anywhere in this repo, define
the neutral contract first and keep platform types (id<MTLTexture> etc.)
out of shared headers — void* handles + per-backend TUs; add a
google-benchmark target when introducing a new runtime path; surface new
capabilities as implemented features with tests, not suggestions.
