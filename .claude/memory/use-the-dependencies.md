---
name: use-the-dependencies
description: "User 2026-09-02: don't reinvent logic the dependencies provide — DiligentFX has a PBR renderer with IBL precompute, EnvMapRenderer, PostFX; DiligentTools has texture loaders; Skia has path ops, runtime effects, encoders, SkParagraph; read the headers/docs under build/vcpkg_installed/.../share first"
metadata:
  type: feedback
---

User (2026-09-02): "make sure you're not reinventing logic already
handled by other libraries. I bet diligent has a lot please look
through their docs" and "diligent has a PBR renderer already exposed".

**Why:** agents were hand-writing prefilters, sky passes, mip uploads,
timers, encoders that a dependency ships; the diligent-engine port is
installed with features core, fx, tools, vulkan.

User (2026-09-02, the rule): "Before you implement any feature, make it
a rule to always consult existing libraries, code, engines before
implementing it from scratch."

**How to apply:** before writing a mechanism, read the dependency's
headers and shipped docs; use it unless ours must differ on a stated
point. Baked into CLAUDE.md's How to work. Audit of hand-written logic
vs dependencies: scratchpad/duplication/DEPENDENCY-AUDIT.md.
Related: [[real-sdk-integrations]], [[code-fast-verify-once]].

AUDIT DECISIONS 2026-09-02 (scratchpad/duplication/DEPENDENCY-AUDIT.md):
DISPATCHED — delete owned-Vulkan bring-up (~505 lines, no product site;
hardware agent); real hyphenation (port `hyphen` or hyph-utf8 via
loader) + seven ICU rows (text agent); simdjson for .geo, miniply/
tinyply port for PLY, glm::inverseTranspose (hardware/pop agent); mip
chains on uploaded maps + Slang NoContraction re-probe (hardware agent).
CHOSEN LATER THE SAME DAY (both, after the hardware pass): DiligentCore helpers in world/diligent (~150 lines) and
TONE MAPPING (the half-float sky is clipped by saturate in Surface.slang
— a missing term); registry diligent port does not install DiligentFX
PostProcess headers (bloom/SSR/TAA cannot compile). DiligentFX
PrecomputeCubemaps: kept ours (user).
