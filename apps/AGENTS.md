# The C++ tree

`apps/` holds the first Sigil: C++ libraries under
`apps/spell-circle-canvas/src/` and Grimoire, their sketch host, under
`apps/grimoire/`. Library work goes in `sigil/`, not here. This tree
stays because Grimoire still runs the sketches under
`apps/grimoire/sketches/`, and because that catalogue is the measure of
what `sigil/` must draw.

**Reading a sketch here to write it again in `sigil/`?** Take what it
draws and nothing of how this tree is built. The vocabulary, the layering
and every rule below belong to this tree and are not carried over.

The rest of this file applies when you change this tree. The repository
guide at the root still holds here: its rules on comments, commits and
dependencies are not repeated. A path below that does not begin with
`apps/` is from `apps/spell-circle-canvas`.

## What it is

A set of Sigil libraries for a GPU-forward 2D renderer whose pages are
materials on 3D surfaces: a page is laid out, typeset and drawn with Skia
on the GPU, and the world renders it as the material of a lit surface,
live, at the pace of a game. The libraries are independent and live under
`src/common/`, `src/sigilweave/` and `src/sketch/` of
`apps/spell-circle-canvas`. Grimoire runs a sketch live, renders it
headless, and publishes what it draws as a texture for another program.
A sketch is written in C++ or Python; the `sigil` package under
`apps/python/sigil` binds these libraries to Python.

## Where the documentation is

**Each library's `README.md` is the canon for that library.** It is
written for someone with no prior context and is verified against the
code. Read the one next to the code you are changing before changing it;
do not reconstruct a library's rules from another library's document.

**Every library's README is compile-checked**, itself and its chapters:
every qualified API name they spell must exist in a header, and a bullet
that opens with a header path is an index of that header, so its bare
names must exist there too. `sigil_doc_probes()` in `cmake/Sigil.cmake`
is the one place the build knows a probe;
`apps/spell-circle-canvas/scripts/README.md` states exactly what the
guard checks and what it cannot see.

Every library under `apps/spell-circle-canvas/src/` has a `README.md`
beside its code, some with `FEATURES.md`, `PARITY.md` or `TYPOGRAPHY.md`
chapters beside it; `apps/spell-circle-canvas/scripts/README.md` covers
`sigil.py`, and `docs/README.md` with `docs/REFERENCE.md` the API
reference site. `apps/grimoire/README.md` covers Grimoire, with its
catalogue of sketches and its chapters beside it; it builds inside the
library tree's one build. Everything renderable is a sketch: one file or
one directory under `apps/grimoire/sketches/`, addressed by its stem;
`src/sketch/README.md` is the canon for the framework, SigilSketch, and
the `grimoire` skill holds the host's flags for sweeps, stills, benches,
video, plate comparison and thumbnails. Grimoire is a consumer of the
framework's public targets and headers alone.

Defects found while working go to `apps/spell-circle-canvas/FINDINGS.md`
(create it when needed). Each entry states what the code does, what it
was evidently intended to do, and what a test should assert once intent
is restored. It is a work queue: delete entries as they are fixed, and
delete the file when it is empty.

## How to work

**Consult what exists before writing anything.** The dependencies are
Diligent with DiligentFX and DiligentTools, Skia, choreograph, glm,
HarfBuzz, ICU, OpenImageIO, Slang, CDT and Yoga. DiligentFX carries a PBR
renderer with image-based lighting, an environment-map renderer and
post-processing; Skia carries path ops, contour measures, runtime effects
and encoders; CDT carries the constrained Delaunay triangulation. Read
the dependency's headers and the docs under
`build/vcpkg_installed/.../share` first. A
library that has what is needed but is not in vcpkg gets a port in the
sigil-vcpkg-registry, never a vendored copy.

**Build one target; verify the tree once.** A change builds the one
target it touches, runs that library's tests and is looked at. The pass
before a push or an integration point is `sigil.py check`, every test,
the plate tiers (rebasing the scenes a change was meant to move, with the
cause in the commit), the window lane, and the sanitizers only when
memory ownership changed. Speed is measured with `--bench` or
`--window-bench` when something feels slow, not gated on each change.

**The sketches come last.** Library work is expected to break them, so a
library pass builds the libraries and their tests, never `SigilSketches`
or Grimoire, and does not edit sketches to keep them compiling; one final
pass brings every sketch onto the new vocabulary.

**Import the origin.** A consumer includes a library's own headers, links
its target and spells its namespace; no library re-exports another's
vocabulary. A namespace groups a catalog with peers; a prefix on one
function is a name.

**Seams, kits, primitives.** A primitive is irreducible and lives in a
library's core; a stock value over a seam is kit; a device executor
stands beside the CPU executor of the seam it serves; GPU-focused mesh
and point work is a point operator. Motion primitives live in
SigilMotion, the paragraph engine in SigilWeave: if either cannot express
what a consumer needs, that library grows.

**Boundaries are deliberate** and each README states its own. Two that
are easy to get backwards: SigilIO owns resource *access* while
SigilMedia owns what an image's or a video's bytes *mean*; SigilWorld
consumes SigilGeometry's
types, never the reverse. Every library, target, QML module and namespace
carries the `Sigil` prefix (`sigil::` in C++).

Two concurrent builders per build tree at most; a third configures its
own tree over the shared `vcpkg_installed/`. A Debug build is large: ask
before making one.

## Build and test

From `apps/spell-circle-canvas`:

```sh
python3 scripts/sigil.py setup --config Release
cmake --build build --config Release
ctest --test-dir build -C Release --output-on-failure
ctest --test-dir build -C Release -R '^<lib>\.'          # one library
ctest --test-dir build -C Release -R '^<lib>\.Suite$'    # one suite
build/bin/Release/tests/<lib>_test --gtest_filter='Suite.Case'   # one case
```

Every workflow is also a mise task (`mise tasks`; arguments after `--`
are forwarded); mise is optional. The build's administration is one
command, `python3 scripts/sigil.py <verb>`, with the verbs setup, check,
plates, bench, sanitize, docs, assets, flags and workspace.
`apps/spell-circle-canvas/scripts/README.md` is the canon for what each
does, and `--help` on a verb for its flags.

- `sigil.py setup` discovers Qt 6.11+ and vcpkg and writes the
  uncommitted `CMakeUserPresets.json`. A library whose SDK is a licensed
  download carries its own find module, which looks under
  `~/.local/opt/<name>/<version>/`.
- Ports for `choreograph`, `skia`, `diligent-engine`, `shader-slang` and
  `syphon` come from the sigil-vcpkg-registry (checked out at
  `~/REI/sigil-vcpkg-registry`). A port change is pushed there and the
  `baseline` in `vcpkg-configuration.json` bumped, together with the
  `version>=` on `skia` that the sanitizer pin names. The overlay triplet
  builds release only, and oneTBB shared, the one linkage oneTBB
  supports.
- Each library has one test binary and one benchmark binary, `<lib>_test`
  under `build/bin/<config>/tests/` and `<lib>_bench` under
  `.../benches/`, built from every feature directory's `test/` and
  `bench/`. ctest lists one entry per suite, named `<lib>.<Suite>`. A
  suite that needs something a machine may not have carries a label
  (`gpu`, `fonts`).
- A test states one promise of the library, at the lowest layer that can
  break it. A table is one case, never one case per row. Integration goes
  through the library's harness, one case per scenario, and the device
  plates are the end-to-end. Time belongs in a bench arm, not a test.
- `CMAKE_AUTOMOC` is off: a target that declares Qt types calls
  `sigil_qt_target()` right after it is created, before any
  `qt_add_qml_module()`.
- Use a Release build for any performance work. Ultralight-dependent
  targets disable themselves without the SDK, GPU cases need Metal, and
  the world's device suites skip without a Vulkan runtime
  (`brew install molten-vk vulkan-loader`). Demo assets come from
  `mise run assets`.
- A library's own build module lives with the library; `cmake/` at the
  app root holds only what the whole tree shares.

## Generated files: never hand-edit

- **A directory sketch's wire schema**, `<stem>/<stem>.fbs`. The sketch's
  side is generated by the build (`<stem>_generated.h` for a C++ sketch,
  `<stem>.bfbs` for a Python one, neither committed): edit the schema and
  rebuild. A sender's Python modules are committed and regenerated by
  hand, because a sender runs without a build in reach: run
  `flatc --python` beside the schema, as the sketch's README shows, and
  commit what it writes.
- **The `sigil` package's declarations** are generated when the extension
  links, into `build/python/sigil`, and are never files in the checkout.
  Its own modules are generated from the same pass and committed: edit
  the bindings, `apps/python/sigil/typing/surface.py`,
  `typing/refinements/` or `typing/additions/`, then run
  `apps/python/sigil/typing/generate.py` against the matching extension
  and commit what it writes.
