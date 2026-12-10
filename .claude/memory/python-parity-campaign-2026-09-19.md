---
name: python-parity-campaign-2026-09-19
description: "2026-09-19 session — resolve FINDINGS.md, finish Python parity (115 binding packages, ~69K lines planned), hide raw _sigil from editors, MDN-style reference site; plans, tools, decisions taken autonomously and resume map — read FIRST when resuming Python/docs work"
metadata: 
  node_type: memory
  type: project
  originSessionId: 1b414adc-4f51-4daa-8d77-51c98d3a3bad
  modified: 2026-09-20T04:33:52.367Z
---

User request (2026-09-19, branch `codex/python-ui-refinement`, ultracode on): resolve
every entry of `apps/spell-circle-canvas/FINDINGS.md`; finish the Python sync in
`apps/python/sigil/PARITY.md` so ANY sketch can be expressed as is in Python; make the
Doxygen setup good AND add an overview + reference "like MDN" (discover what the Elements
are, what object to create for an argument); hide the raw `_sigil` package from
intellisense (duplicate names, `material.skia` vs `skia`); and the question "a Skia Color
should boil down to a Material, right?".

**Answer to the type question (design-type-model report):** No — containment runs the
other way. Compose's top is `compose::SurfacePaint` (variant of `Animatable<Fill>` and
`material::skia::Paint`); a Material enters only as `Paint::recipe(material)`. A colour
boils down to `Fill` (cheap, comparable, carries `currentInk`/`var` tree references a
recipe cannot hold). The real defect: about half the Python colouring parameters accepted
something narrower than SurfacePaint for no modelled reason.

**Constraints found:** disk ~12–18 GiB free → NO per-agent build trees; one shared
`build/`, serialised by `scratchpad/tools/buildslot.py` (detached runner + flock; exit 75 =
still running → `wait <job>`); `scratchpad/tools/syntaxcheck.py` compiles one source with
`-fsyntax-only` from compile_commands.json (parallel-safe; `--like` for new files). Git
worktrees are cheap (25 MB tracked) and are used for comment-only header work. 98 sketch
files + mise.toml + apps/python/sigil/pyproject.toml hold ANOTHER HAND's uncommitted edits
(09-16/17): never stage or commit them.

**Plans:** 22 reports under the session scratchpad `plan/` (finding-*.md, parity-*.md,
design-*.md, understand-result.json with 115 packages: id, newFiles, sharedFileEdits,
estimatedBindingLines, dependsOn, nativeChangesNeeded). Scratchpad is session-specific —
if resuming in a new session, copy anything still needed out of
`/private/tmp/claude-501/-Users-long-REI-ifrit-protocol/1b414adc-4f51-4daa-8d77-51c98d3a3bad/scratchpad/plan/`.

**Decisions taken autonomously (for the user to amend — naming is their call):**
- Paint-role union named `SurfacePaintLike`; unions are ColorLike / FillLike / SurfacePaintLike.
- ONE Python colour class `material.Color`; `skia.Color` removed via a `type_caster<SkColor4f>`.
- `sigil.native` removed; raw `_sigil` stubs stay in the checkout, never installed; public
  `sigil/**.pyi` generated self-contained; bound classes report public `__module__`.
- `material::skia::{Paint, Effect, Fit, bloom, BloomParameters}` spelled `sigil.material.*`
  (no public `material.skia`), so one module named `skia` remains (raw Skia values).
- Native `material::skia::Paint(Material)` constructor stays EXPLICIT; Python converts implicitly.
- NOT taken: renaming `document.rule` → `divider`, wider snake_case renaming, Sk-prefixed raw names,
  moving the extension to `sigil/_native`.
- Docs: own static-HTML generator in `scripts/sigil/reference/` run by `sigil.py docs`; pages
  beside each library under `src/<library>/reference/`; type-page sections "Make one / Pass it
  to / Also returned by"; per-library Doxygen sites kept.

**Waves:** 0 understand (done) → 1 findings fixes + Python foundation (python findings →
type unions → packaging) + Doxygen pipeline + reference generator + first reference slice +
header comments in 3 worktrees (each fix adversarially reviewed then repaired) → 2 binding
skeleton (registration order, stub files, globbed CMake, refinement fragments, manifest) →
3..N binding packages in dependency order, authors use syntaxcheck only, one integrator
builds → proof ports of sketches to Python → whole-tree build, PARITY.md/FINDINGS.md update.

All subagents run `model: opus` ([[agents-on-opus]]); [[code-fast-verify-once]] applies;
commit by explicit paths ([[commit-as-you-go-with-sketches]]). Related:
[[documentation-canon]], [[unified-vocabulary]], [[full-words-in-everything]].

**Progress log.**
- 2026-09-20 03:05 — WAVE 1 DONE (workflow wf_25760c19-dc1, 40 commits on `codex/python-ui-refinement`
  up to 9a9975c7): 16 of 19 findings resolved with reviewed regressions; three partly (group ruby:
  library has the Selection unit, `ruby_kenten` still asks for word units → sketch pass; CRT: recipe
  slot seam landed, three-recipe composition pending; pipeline precompile: library seam landed, host
  wiring pending). One colour class + ColorLike/FillLike/SurfacePaintLike landed (efd011b1 + repair).
  Doxygen pipeline repaired, XML pass, reference generator (34 tests), Compose reference slice, value
  pages, overview/guides/glossary landed. Digest: scratchpad `plan/wave1-result.json`.
- The packaging agent died on a network error AFTER writing most of its work UNCOMMITTED into the tree
  (typing/surface.py, generate.py, refinements/ and additions/ directories, PublicNames.cpp, deleted
  re-export .pyi and sigil/native.py). I wrongly told the user the tree was clean; corrected later.
- 03:20–03:25 — merged the three comment-only header branches (4ba77a9f, 0f594ca9, eec0ffa2); conflicts
  only in Element.h (took the branch side, kept main's varDefaults; code proven identical with comments
  stripped) and four one-line header hunks. Worktrees and branches removed. Whole-tree rebuild started
  through the slot (`cmake --build build --config Release -- -k 0`).
- 03:26 — WAVE 2 launched (wf_de8163f4-212): packaging continuation with generated declarations as BUILD
  PRODUCTS (user: the committed .pyi "seem like build artifacts"; stubs/ deleted, nothing generated
  tracked, generator runs after sigil_python links) → binding SKELETON (per-library directories, empty
  bind function per package, extension helper, CMake lists, surface rows, refinement fragments,
  `plan/manifest.json` + `check_manifest.py`, foundation packages and per-library nativeChanges) ;
  in parallel: CRT as three recipes, Sketchbook precompile wiring; then the LEDGERS agent (sole editor of
  FINDINGS.md / PARITY.md). Lesson applied: never `git commit --only -- <directory>`; shared READMEs have
  one named owner per pass.
- NEXT: wave 3 = one native-changes agent per library + foundation packages one at a time; waves 4+ =
  binding packages by manifest level, authors syntax-check only, one integrator builds; then proof ports,
  whole-tree build, ledgers. After the Python upgrade: [[css-selectors-and-verbs-request]].
- 04:35 — DURABLE COPY of every plan report, the result digests and the two tools (buildslot.py with its
  per-job limit, syncheck) under `memory/reports/2026-09-20-parity-architecture/` — the session scratchpad
  under /private/tmp is volatile; refresh the copy after each wave (manifest.json joins it after wave 2).
