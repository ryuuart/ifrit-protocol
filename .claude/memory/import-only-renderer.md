---
name: import-only-renderer
description: No baking/export to proprietary material models (Substance texture sets); exporting to open 3D formats that house our data — ideally USDC — is welcome when easy
metadata:
  type: project
---

SigilWorld's job is to bring assets IN and render them live. Do NOT build
bakes of layered materials to texture sets or other proprietary material
models (Substance-shaped export). Exporting our OWN data to open 3D
formats that can hold it — USD, ideally binary USDC; the existing PLY
writer stays — is fine "if it's easy".

**Why:** the user, offered a CPU material bake (Aug 2026): "I don't want to
export anything... only import"; then clarified: "Export restrictions
applied to substance designer and other proprietary material models. I'm
not opposed to exporting to USDC or other 3d formats that can house our
data if it's easy. Ideally, it'd be USDC."

**How to apply:** materials compose live in the shader (its one executor);
scene/model export, if done, targets USD (vcpkg has `usd` 26.3, core deps
tbb+zlib only) — meshes, GeomSubsets for slots, UsdPreviewSurface with
texture references, PointInstancer for stamps.
