---
name: sketch-framework-and-grimoire
description: "DECIDED 2026-10-04 — no prebuilt sketch plugins or build-identity sync; SigilSketch is the framework, the stock host app is renamed Sketchbook → Grimoire and is \"an example using the framework\"; sketches reach a host compiled-in, as source, or as Python"
metadata:
  node_type: memory
  type: project
  originSessionId: 388249f9-b075-4711-be2b-0425fb90e973
  modified: 2026-10-04T20:18:21.911Z
---

Owner decisions, 2026-10-04:

- **No prebuilt binary plugins.** The owner found the build-identity synchronisation "odd"; once it was explained that a C++ plugin cannot be independent of its host (the boundary is the whole C++ vocabulary; C plugin systems work because the boundary is C), the owner concluded sketches are either baked into the app, compiled from source by the host, or Python. The plugin path, `SketchSDK` package, identity header and sidecar were removed.
- **Framing:** Sigil = the suite of libraries (the SDK). SigilSketch = the FRAMEWORK. The host app is one example built on it "with our sketches as is".
- **Rename:** the owner wants Sketchbook renamed **Grimoire** (owner-chosen name — do not propose alternatives).
- **Workspaces** (`sigil.py workspace new`, `--workspace <dir>`) are how sketches live outside the repo. A "framework workspace" (an outside CMake project building its own host with sketches compiled in) is a stated direction, NOT built — it is the extraction work, much later. Open question I asked and the owner has not answered: do outside sketches need their own extra libraries? That is what would pull the framework workspace forward.

**How to apply:** never reintroduce a separately compiled sketch module or any identity/ABI-sync scheme without the owner asking. Documents present source compilation as THE way a C++ sketch outside the host loads, not as a convenience.

Related: [[compose-planar-lighting-boundary]].
