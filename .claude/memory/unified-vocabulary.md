---
name: unified-vocabulary
description: The user wants ONE deduplicated vocabulary across the Sigil libraries; DCC-borrowed words (Blender/Houdini "surface", "layer", "group") carry split connotations and are rejected as API names
metadata:
  type: feedback
---

Naming across SigilWorld / SigilShape / SigilSubstance must be one unified,
deduplicated vocabulary: one noun per concept, one verb per action, the
same word at every layer (World, Scene, Easel, pop). Borrowing DCC words
because they are familiar is NOT acceptable when their connotations split
("surface" = a placed thing here but a shader elsewhere; "layer", "group",
"points" already mean several things in the codebase).

**Why:** the material-composition design review (Aug 2026) stalled on
`world::Layered`, `addSurface`, `Scene::surface`, `Easel::place`,
`pop::Group` vs `scene::group`, `addInstanced`/`swarm`/`stamps`/`instance`
all naming overlapping ideas — the user: "we are splitting definitions and
APIs on what's what… deduplicate our terminology and ensure the API is
unified."

**How to apply:** before adding a public name, grep the existing vocabulary
across the libraries and reuse or unify; propose a glossary with rationale
and let the user pick (see [[animation-grammar-priority]]); never introduce
a second noun for a thing that already has one.

2026-08-31: corollary from the cache-tier call — a term framed by one host's renderer (e.g. Skia's "Picture") never names a shared/core concept; it stays in the host library that speaks that renderer.

POP RULE (user 2026-09-02, TouchDesigner's word): POPs are where GPU-
focused mesh and point work lives. "If we truly do GPU focused mesh
work, it's gotta move to POPs since that's how they're perceived in
TouchDesigner." Home: SigilGeometryPop (mesh/pop/ feature) with the
Diligent executors. Survey of CPU/GPU mesh duplication:
scratchpad/duplication/MESH-SURVEY.md (agent running).

NAMESPACE-AS-NAME (user 2026-09-02): "we use namespaces as function
names when they should be used to group functionality and make them
available ... I just don't want to start mangling so many names and
contexts." Families like sel::/fx::/shapes::/place::/patterns::/styles::
are namespaces standing in for the first half of a name. The rule to
settle (survey section f, then a prompt): a family earns a namespace
when it is a catalog over a seam with peers; a prefix on one or two
functions is a mangled name; nesting depth a caller spells should stop
somewhere stated.

HIDDEN-FUNCTIONALITY NAMES (user 2026-09-02): "we annotate: pickFace
instead of pickTypeface which abstracts some names ... We shouldn't be
hiding functionality too much." Rule to settle (survey section g, then
a prompt): names say what they do; a domain's own word is allowed when
the library IS that domain; no invented abbreviations; keep-with-alias
where call-site density argues for a short spelling.

**Addendum 2026-09-14 (user):** "Don't be afraid of breaking changes for the
sake of unified code and consistent mental model." Breaking changes are
welcome when they unify vocabulary across libraries: rename the API, sweep
every call site, let the plate ledger judge. Decided the same day: the
material library's `child(name, …)` is `slot(name, …)` (a slot is not
composition), and `world::Element` composes only through `children({…})`.
