---
name: gpu-first
description: "STANDING RULE 2026-10-21 (owner): composite and do any new painting work on the GPU first wherever possible; the CPU is a fallback for a machine with no device, never the design — the Python-held layer stack compositing on raster was the trigger"
metadata:
  type: feedback
---

Owner, 2026-10-21 18:15 CDT, on the layered stack whose Python-held form composited on the CPU: "We should composite and focus any work on GPU first where we can."

**Why:** the product is a GPU-forward renderer; a path that forms pixels on the host (a raster stack, a readback to learn a size, a CPU bake in a capture) is slow, differs from the device at the edges, and makes two pictures where there should be one.

**How to apply:** when a new mechanism needs a surface, form it on the device the process has (the window's, or the process device the sketch library stands up), read back only for a still or a notebook picture, and keep a raster path only where no device exists; a brief for any painting or compositing lane says "device first" and asks for the plates to prove the device picture. Related: [[root-causes-not-sketch-hacks]], [[2d-on-metal-graphite-study]], [[catalogue-merge-decisions-2026-10-21]].
