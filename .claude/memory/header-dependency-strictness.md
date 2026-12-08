---
name: header-dependency-strictness
description: "Public headers never include heavy SDK headers (Vulkan, Diligent, Metal, Skia beyond forward decls, Ultralight, USD, Substance, Yoga) — forward-declare or use opaque handles; SDK includes live in the .cpp/.mm only"
metadata:
  type: feedback
---

Public headers under any `include/` carry forward declarations or
opaque handles (void*-style native handles, index+generation handles,
`Erased<Ops>` seam values) for anything heavy — Vulkan/volk, Diligent,
Metal/Foundation, Ultralight, OpenUSD, the Substance SDK. EXCEPTIONS
(user 2026-08-30): Skia is the currency and may appear in public
headers; Yoga is Compose's private layout backend — fine as long as no
Yoga type reaches a public header; if one must, interface it with our
own type. The SDK header is included only in the
translation unit that talks to it. A consumer that links a feature
must compile without the SDK's headers on its include path.

**Why:** the user (2026-08-30): "Be careful of dependency strictness.
Some interfaces might need external library like diligent or vulkan
but may be heavy. Try to use forward declares to help out. Or opaque
types maybe." Header leaks make every consumer pay the SDK's compile
cost and pin its dependency graph to it.

**How to apply:** in every brief for a library touching an SDK; audit
`include/` when moving headers (fixing a leak during a move is
behaviour-neutral). Related: [[library-granularity-campaign]],
[[human-chunked-code]].

2026-09-02 (user): "ensure that dependencies and libraries flow
consistently from how they're imported. When we need animation, we
will import SigilMotion." → a consumer includes the origin library's
headers and links its target, in its namespace; no cross-library
re-exports (compose core/Motion.h re-exporting motion verbs, kit
Silhouettes.h re-exporting geometry shapes:: are suspects); no reliance
on transitive includes. Survey: scratchpad/duplication/NAMESPACE-SURVEY.md
(agent running); a CLAUDE.md rule set is part of its output.

DECISIONS 2026-09-02 (namespace survey, scratchpad/duplication/
NAMESPACE-SURVEY.md): REMOVE both cross-library re-exports (compose/kit/
Silhouettes.h `using namespace geometry::shapes`; compose/core/Motion.h's
21 usings + namespace aliases) — consumers include/link geometry and
motion themselves (sketches in the final pass). FIX ALL link-graph
defects now (kit↔brush mutual; Color.h owned by two targets; Skia
graphite/device inversion; Sweep.h → kit/Solids.h cycle; geometry →
material quoted include; compose Env.h → core::detail; SigilSketches
links 2 / includes 41; kit/Strokes.h shadowing brush/spans/shapes;
geometry README false link claims). NAMES: apply all — pickFace →
pickTypeface; mul/lift → scaleRgb/lighten; type({..}) → †textStyle
(user did not name it; proposal); flatten seven one-member prefix
namespaces; hex keep-with-alias. DEPTH: no rule.

NAMESPACE PASS LANDED 2026-09-02 (0688e01e re-exports gone; 0d78bd0f
each link edge stated once — Color.h one owner (SigilMaterialColor leaf,
SigilMaterialOcio split out), Sweep forwarder deleted, PathBlend →
MaterialColor, env::Snapshot/capture/Restore published by core;
e1176557 kit links brush, no reopened words; e526bd4e names:
pickTypeface, scaleRgb/lighten, hexColor+hex, textStyle with
[[deprecated]] type, kit::termsSource, kit::englishHyphenationPatterns,
weave::features, scry::available, usd::available; 1dfab8f5 include→link
matrix: 84 transitive + 1 unlinked fixed, 3 unused links removed;
9feb109f testing/Checks.h re-export gone; 8855e024 motion/world/skia
boundary sentences). FINAL MATRIX: 0 transitive cross-library, 0
unlinked (matrix script scratchpad/nspass/matrix.py). 85/85 tests.
SKETCH-PASS REWRITES added (pickTypeface 87/34, textStyle 243/57,
scaleRgb 99/17, lighten 14/4, geometry::shapers 37/9, brush::presets
20/9, weave::features, englishHyphenationPatterns, scry::available,
material::pattern::Program, geometry::mesh::camera::Camera 4/4,
render:: 1 file, core::noise::hash 10/2, material::ocio 2 files,
measure::check 6/2, motion::ease 32/12).
