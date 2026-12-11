# Repository guide

This tree is a set of Sigil libraries for a GPU-forward 2D renderer whose
pages are materials on 3D surfaces: a page is laid out, typeset and drawn
with Skia on the GPU, and the world renders it as the material of a lit
surface, live, at the pace of a game. The libraries are independent and
live under `src/common/`, `src/sigilweave/` and `src/sketch/`. Grimoire,
under `apps/grimoire/`, is the host: it runs a sketch live, renders it
headless, and publishes what it draws as a texture for another program.
Python is a first-class authoring language beside C++: a sketch is
written in either, and the `sigil` package binds the libraries to Python.

## The Rust and Python tree

`sigil/` is the same renderer written again as Rust primitives under one
Python package, and it is where new work goes. **Python is the language
sketches are written in and the place the authoring model lives**; Rust
holds only what must be native (rasterising, shaping, CSS layout, GPU
composition, 3D rendering), each a crate that knows nothing of the
others' authoring concerns; the compositor is the one place their
textures meet. `sigil/README.md` is the canon for how the pieces fit and
the rules new work follows, `sigil/python/README.md` for authoring, and
each crate's `README.md` for that primitive. The C++ tree described below
stays as the record of what was learnt and as the catalogue of sketches
still to be written in Python; nothing in `sigil/` builds against it.
`sigil/PARITY.md` is the ledger of that catalogue against the new tree:
what its sketches draw and whether `sigil/` says it, reaches it by hand
or lacks it. A pass that changes what can be drawn updates it.

From `sigil/`: `maturin develop` builds the extension into `.venv`,
`cargo build --release` in `engines/blitz` builds the page engine, a
library outside the workspace that pages load at run time and the tests
of pages need, `python assets/fonts/install.py` installs the fonts the
tests name, `python -m pytest` runs the package's tests,
`cargo test --workspace` the primitives', and
`python -m sigil render|watch|repl|plates|info` runs sketches. When a
dependency has what is needed but not quite, fork it and pin the fork;
never copy its source in. The documentation conventions below hold there
too.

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
reference site. `apps/grimoire/README.md` covers Grimoire, the stock
sketch host built on SigilSketch, with its catalogue of sketches and its
chapters beside it; it builds inside the library tree's one build.

Defects found while working go to `apps/spell-circle-canvas/FINDINGS.md`
— create it when needed. Each entry states what the code does, what it
was evidently intended to do, and what a test should assert once intent
is restored. It is a work queue: delete entries as they are fixed, and
delete the file when it is empty.

## Documentation conventions

Comments describe the code they sit next to, and must be evaluable by a
reader who has never opened any other document.

- **No citations.** No section numbers, no document names, no "see the
  design doc". State the constraint itself.
- **No performance measurements.** Benchmarks and ledgers own numbers. A
  behavioural constant is different: if only editing the code could
  falsify it, keep it; if re-running a benchmark could, cut it.
- **No history.** No dates, no "renamed", no "used to be", no campaign
  names. When a past attempt revealed a real constraint, state the
  constraint, never the attempt.
- **One marker is allowed**: a comment line beginning `workaround:`
  above a place where this repository compensates for a defect or gap in
  something it depends on, so `grep -r 'workaround:'` enumerates them.
- This applies to strings that ship too — assertion messages, runtime
  warnings, `#error` text.

## How to work

**Consult what exists before writing anything.** The dependencies
(Diligent with DiligentFX and DiligentTools, Skia, choreograph, glm,
HarfBuzz, ICU, OpenImageIO, Slang, CDT, Yoga), the code already
in this tree, and how other engines solved it. DiligentFX carries a PBR
renderer with image-based lighting, an environment-map renderer and
post-processing; Skia carries path ops, contour measures, runtime
effects and encoders; CDT carries the constrained Delaunay
triangulation. Read the dependency's headers and the docs under
`build/vcpkg_installed/.../share` first. A library that has what is
needed but is not in vcpkg gets a port in the sigil-vcpkg-registry,
never a vendored copy. What is still written here says in its comment
what was found and why it did not serve.

**Code as if the libraries are nascent, because they are.** A change is
made by editing, building the one target it touches, and looking at the
result. Commit freely; a pass of work carries several breaking changes
at once and fixes forward. No check, ledger, tidy or sanitizer runs
between changes. Verification is ONE refinement pass right before a
push or an integration point, which the owner calls: `sigil.py check`, the
tests, the plate tiers (rebasing the scenes a change was meant to move,
with the cause in the commit), the window lane, the sanitizers only
when memory ownership changed.

**The sketches come last.** Library work is expected to break them, so
a library pass builds the libraries and their tests, never
`SigilSketches` or Grimoire, and does not edit sketches to keep them
compiling; one final pass brings every sketch onto the new vocabulary.

**Import the origin.** A consumer includes a library's own headers,
links its target and spells its namespace; no library re-exports
another's vocabulary. A namespace groups a catalog with peers; a prefix
on one function is a name. Names say what they act on; a domain's own
word is allowed in the library that is that domain; no invented
abbreviations.

**Seams, kits, primitives.** A primitive is irreducible and lives in a
library's core; a stock value over a seam is kit; a device executor
stands beside the CPU executor of the seam it serves; GPU-focused mesh
and point work is a point operator. Motion primitives live in
SigilMotion, the paragraph engine in SigilWeave: if either cannot
express what a consumer needs, that library grows.

**Several hands share one index.** Stage by explicit path and commit
with `git commit --only -m <message> -- <paths>`; a bare commit takes whatever
another pass left staged. Never rewrite the shared branch: no `reset`,
`amend` or `rebase` while another hand may have committed after you. Two concurrent builders per build tree at
most; a third configures its own tree over the shared
`vcpkg_installed/`.

**Too integrated to change locally means split it.** A change that
cannot be made without the whole tree re-verifying is a design signal,
never a reason for more checking. Performance is designed in while
writing and measured with `--bench` or `--window-bench` when something
feels slow, not gated per change.

## Build and test

From `apps/spell-circle-canvas`:

```sh
python3 scripts/sigil.py setup --config Release
cmake --build build --config Release
ctest --test-dir build -C Release --output-on-failure
```

Every workflow is also a mise task (`mise tasks`; arguments after `--`
are forwarded); mise is optional. `sigil.py setup` discovers Qt 6.11+ and
vcpkg and writes the uncommitted `CMakeUserPresets.json`; a library
whose SDK is a licensed download carries its own find module
(`src/common/material/cmake`, `src/common/scry/cmake`), which looks
under `~/.local/opt/<name>/<version>/`. Ports for `choreograph`,
`skia`, `diligent-engine`, `shader-slang` and `syphon` come from
https://github.com/ryuuart/sigil-vcpkg-registry (checked out at
`~/REI/sigil-vcpkg-registry`); a port change is pushed there and the
`baseline` in `vcpkg-configuration.json` bumped, together with the
`version>=` on `skia` that the sanitizer pin names. The overlay triplet
builds release only, and oneTBB shared, the one linkage oneTBB supports.

Each library has ONE test binary and ONE benchmark binary — `<lib>_test`
under `build/bin/<config>/tests/`, `<lib>_bench` under `.../benches/` —
built from every feature directory's `test/` and `bench/`. ctest
discovers one entry per SUITE of each binary, named `<lib>.<Suite>`, so
`ctest -R '^<lib>\.'` selects a library and `ctest -R '^<lib>\.Suite$'`
one suite with no target behind either, and a suite's cases run in one
process; one case runs through the binary itself,
`build/bin/Release/tests/<lib>_test --gtest_filter='Suite.Case'`. A case
that needs something a machine may not have carries a label (`gpu`,
`fonts`, …) on its suite.

A test states one promise of the library, at the lowest layer that can
break it. A table is one case, never one case per row. Integration goes
through the library's harness, one case per scenario, and the device
plates are the end-to-end. Time belongs in a bench arm, not a test.

Qt's moc runs only where Qt is: `CMAKE_AUTOMOC` is off, and a target
that declares Qt types calls `sigil_qt_target()` right after it is
created, before any `qt_add_qml_module()`. Use a Release build for any
performance work. Some targets are conditional: Ultralight-dependent
ones disable themselves without the SDK, GPU cases need Metal, and the
world's device suites skip without a Vulkan runtime (`brew install
molten-vk vulkan-loader`). Demo assets come from `mise run assets`.

The build's administration is one command with nine verbs —
`python3 scripts/sigil.py <verb>`: setup, check, plates, bench,
sanitize, docs, assets, flags, workspace — documented in
`apps/spell-circle-canvas/scripts/README.md`, which is the canon for
what each does; `--help` on a verb is the canon for its flags. A
library's own build module lives with the library
(`src/common/material/cmake/Slang.cmake`,
`src/sketch/cmake/SketchLinkSurface.cmake`); `cmake/` at the app root
holds only what the whole tree shares: `cmake/Sigil.cmake`, the calls
every Sigil library is built from, `cmake/EmbedShaders.cmake`, which
embeds a feature's `shaders/` directory, `cmake/Docs.cmake`,
`cmake/SigilTestSuites.cmake`, which ctest runs to list each test
binary's suites and to run one, the overlay triplet and the Skia
sanitizer pin, with the helpers' own test under `cmake/test/`.

### Visual work

Everything renderable is a **sketch**: one file (or one directory) under
`apps/grimoire/sketches/`, addressed by its stem, in one registry;
`src/sketch/README.md` is the canon for the framework, SigilSketch, and
`apps/grimoire/README.md` for **Grimoire**, the application built on it
that carries the catalogue and drives all of it — a consumer of the
framework's public targets and headers alone; the
`grimoire` skill holds its flags for headless sweeps, stills, benches,
video, plate comparison and thumbnails.

## Layout

**Naming**: the tree is Sigil throughout: every library, target, QML
module and namespace carries the `Sigil` prefix (`sigil::` in C++).
**Boundaries are deliberate** and each README states its own. Two that
are easy to get backwards: SigilIO owns resource *access* while
SigilImage owns image *meaning*; SigilWorld consumes SigilGeometry's
types, never the reverse.

## Generated files — never hand-edit

A directory sketch's wire schema, `<stem>/<stem>.fbs`, generates for two
consumers. **The sketch's side is generated by the build**: the host's
build runs `flatc` into `<stem>_generated.h` for a C++ sketch or
`<stem>.bfbs` for a Python one, neither committed; edit the schema and
rebuild. **A sender's Python modules are committed and regenerated by
hand**, because a sender runs without a build in reach: after editing the
schema run `flatc --python` beside it, as the sketch's README shows, and
commit what it writes.

The `sigil` package's declarations are generated from the compiled bindings
and typed refinements when the extension links, into `build/python/sigil`,
and are never files in the checkout. Its own modules are generated from the
same pass and committed, because the wheel ships them: edit the bindings,
`apps/python/sigil/typing/surface.py`, `typing/refinements/` or
`typing/additions/`, then run `apps/python/sigil/typing/generate.py` against
the matching extension and commit what it writes.
