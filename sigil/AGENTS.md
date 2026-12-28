# sigil: Rust crates under one Python package

Python is the language a sketch is written in; Rust does the work. This
file is the canon for where new code goes, how code is divided into
crates, modules and files, and how to build and check it. `README.md`
here is the canon for how the crates fit, with the map of them, and it
lists where the tree still departs from what is below. New code follows
the rules and does not extend a departure.

For an API harvest, [the review](API_HARVEST.md) and
[the design studies](DESIGN_API_HARVEST.md) list candidates.
[The extension SDK proposal](SIGIL_EXTENSION_SDK.md) covers what an
independent package can do through public APIs and where it needs help
from the host. These are design notes.

## Commands

From `sigil/`. Run the narrowest one that covers the change.

```sh
uv run set_up.py                                                  # makes .venv and builds everything, the window included: on a new clone, and after a pull; the same on Windows
.venv/bin/python -m pytest python/tests/test_shapes.py            # one module's tests
.venv/bin/python -m pytest python/tests/test_shapes.py -k star    # one test
cargo test -p sigil-layout                                        # one crate
cargo test -p sigil-layout a_grid_places                          # one test, by name
cargo test -p sigil-picture --features gpu                        # the tests that need a device
cargo clippy -p sigil-layout --all-targets                        # one crate's lints
VIRTUAL_ENV=$PWD/.venv .venv/bin/maturin develop                  # rebuild the extension
.venv/bin/python -m sigil render sketches/plots.py -o plots.png   # draw one sketch
.venv/bin/python -m sigil plates --help                           # check sketches against their stills; sigil --help names the other commands
(cd engines/blitz && cargo test)                                  # the page engine, a workspace of its own
(cd hosts/window && cargo test)                                   # the window host, a workspace of its own
```

Without `uv`, `python3 set_up.py` does the same, or `python set_up.py` on
Windows. On Windows the programs of `.venv` are in `.venv\Scripts`, as in
`.venv\Scripts\python.exe -m pytest`, and `README.md` has the lines that set a
variable as PowerShell takes them.

Once, before a push: `.venv/bin/python -m pytest python/tests -q` and
`cargo test --workspace`.

A report says what ran: the CPU executor, the page engine and a device
are three coverages, named apart. A test that needs a device and finds
none is skipped by name, never passed over in silence. A still a change
produced is not the reference it is checked against.

- Editing a `.py` file needs no rebuild. Editing a crate needs
  `maturin develop` before Python sees it.
- Speed is measured only on `maturin develop --release`, with
  `.venv/bin/python python/benches/elements.py`. The everyday build
  compiles these crates at a low optimisation level, so never time it.
- Tests that make a page need the engine, built apart:
  `(cd engines/blitz && cargo build --release)`.
- `python assets/fonts/install.py` installs the fonts the tests name.
- Do not run `cargo fmt` or `ruff format`. The tree is not kept in their
  style, and either rewrites files you did not touch.

## Where new code goes

| You are adding | It goes in |
| --- | --- |
| A word an author writes: an element, a style, a shape, a motion | a Python module under `python/sigil/`; a loop under it over the points, glyphs or elements of a frame goes in a crate |
| Work done for every element, glyph, point or pixel of a frame | a Rust crate under `crates/` that does not depend on PyO3 |
| The crossing between the two | `crates/sigil-python`, which translates and holds no logic |
| An optional extra: a plot, a kit piece, a data adapter | a Python module of its own; a third-party package it needs is an extra in `pyproject.toml` |
| The page engine; the window host | `engines/blitz`; `hosts/window`, each a workspace of its own |
| A sketch | `sketches/` |
| A test | `python/tests/test_<module>.py`, or in Rust beside the code |

## Rust and Python

- **Python says what; Rust does it.** Python holds the authoring
  vocabulary and builds the description of a frame. A loop of the
  library's own over the elements, glyphs, points or pixels of a frame
  belongs in Rust. A handful of values worked out once, such as the five
  points of a star, is not such a loop.
- **A crate is a backend that Python drives.** The structures and the
  algorithms of the engine live in a crate and are designed as Rust:
  what holds the rules and what each element comes to by them, the tree
  of what is painted and the walk over it. Python reaches them by calls
  that make sense from Python: it hands over what changed, holds a
  handle to what the crate keeps between frames, gives a whole batch in
  one call, and is called back where the thing to run is an author's own
  (a kind, a step, a layout). A crate is not a Python module rewritten
  line for line: its interface is a Rust one for a backend, and the
  binding is where the two shapes meet.
- **Cross once.** A hot path hands Rust a whole description or a whole
  array in one call, never one call for each item, because each crossing
  has a cost of its own. Bulk numbers cross through the buffer protocol.
  Long-lived state stays in a Rust object that Python holds by handle.
- **`sigil-python` is the only crate that names PyO3.** It converts
  values, turns each crate's error into a Python exception that keeps the
  message, and releases the interpreter around long work. A binding
  method that needs a paragraph of logic has found logic that belongs in
  a crate that does not name PyO3 or, when it is a word an author writes,
  in Python.
- **A decision another host would need lives outside the binding.** What
  counts as unchanged, what is kept between frames and where an output
  is drawn are decided in a crate, where a Rust test reaches them. The
  binding keeps Python borrows, object identity and the turning of
  errors into exceptions.
- **The native module is private.** `sigil._native` is presented only
  through the package's Python modules, and a sketch never imports it.
  The package ships `py.typed` and a `.pyi` stub for `sigil._native`.
- **The Python surface is Python's.** Keyword arguments, snake_case,
  CSS's own name for what CSS names. It does not mirror a Rust builder.
- **Each side is tested where it lives**: a crate with `cargo test` and
  no Python, the package with pytest against the built extension.

## What is kept between frames

- **A kept result equals a fresh one.** Whatever a tree, a device or a
  world keeps from the frame before, it draws the frame a new one would
  draw from the same description. A change to kept state is tested
  against a fresh build: after an edit, after a removal, after the same
  description given again, and for motion against a replay of the same
  history.
- **A cache states its terms** in its doc comment: what identifies an
  entry, which inputs make it stale, how long it lives and what lets it
  go.

## Crates

- **Start with a module.** A crate is added when it does at least one of
  these: isolates a heavy, optional or platform dependency; has a second
  user; is a component a person can understand and test alone; shortens
  rebuilds. Say which in the first lines of its README. A crate with one
  user that always changes with it is a module of that user.
- **Functionality stays in the crate that owns the data.** An operation
  on paths lives with paths, an effect on glyphs with text.
- **The workspace is flat**: `crates/<name>/` with the directory named as
  the crate, every crate prefixed `sigil-`, a manifest at the root that
  is only a workspace. Versions, lints, `[patch]` and `[profile]` are
  stated once there, and a member inherits with `workspace = true`.
- **Crates depend one way**, dev-dependencies included. `sigil-core`
  stays small and free of heavy dependencies, since everything rebuilds
  with it.
- **A crate names its own failures** in an error type of its own that
  implements `std::error::Error`. What a caller can cause is an `Err`,
  never a panic. A crate gains that type in the change that needs to
  tell its failures apart, not in a sweep of the workspace.
- **A proven crate's type is used as it is** in a signature when it is
  the language the crates share (`kurbo`, `peniko`, `color`, `wgpu`), and
  the crate that does so re-exports that dependency at its root so a
  caller gets the matching version. A dependency that is only how the
  work is done stays out of the signature.
- **Cargo features only add.** Alternatives that exclude each other are
  separate crates or a choice made at run time.
- **`unsafe` is denied for the workspace** and lives only in
  `sigil-syphon`, in the modules of `sigil-page` that cross into the page
  engine, and in the module `apple` of `sigil-video` and that crate's
  tests, which talk to the system's video framework. Each `unsafe` block
  carries a `// SAFETY:` line and each `unsafe fn` a `# Safety` section.

## Inside a crate

- `lib.rs` holds the crate's `//!` documentation, its `mod` lines and the
  `pub use` list that is its public surface. Logic lives in modules.
- A module is `name.rs` with `name/` beside it for its children. A crate
  that uses `mod.rs` keeps to it until it is converted whole. Shared test
  helpers are `tests/common/mod.rs`.
- Each public item has one path. Fields are private unless the type is
  plain data.
- A public type implements whichever of `Clone`, `PartialEq`, `Default`
  and `Hash` apply.
- Unit tests sit in a `#[cfg(test)]` module beside the code, in a sibling
  `tests.rs` when long. Tests of the crate's public interface are in its
  `tests/`, benches in its `benches/`.
- The crate opens with `//!` saying what it is and naming its main types,
  and each public item has a doc comment. The README says what the crate
  owns, what it refuses to own and its limits.

## The Python package

- **One class to a file is not a rule here**: a module holds its subject,
  with the classes and functions that belong to it. A module becomes a
  package when it holds concerns that a reader of its main subject can
  skip; its `__init__.py` then holds the docstring, `__all__` and the
  re-exports, and no logic.
- **Every public module declares `__all__`.** An internal module, and an
  internal name in a public module, starts with an underscore.
- **Imports are at the top of the file**: one dot for a sibling
  (`from .length import resolved`), the full path for anything further
  (`from sigil.color import Color`), never two dots and never a star.
- **Inside the package a name is imported from the module that defines
  it.** A sketch and an example import it from its one documented home.
- **Importing a module only defines its names.** A heavy or optional
  third-party import happens inside the function that needs it, and its
  absence raises an error naming the extra to install.
- **A lower module never imports a higher one**, at the top of the file
  or inside a function. What several modules share (a length, an angle, a
  colour) lives below them all, and no module of the core imports an
  extra.
- **One spelling for each name and no alias.** A CSS property keeps its
  CSS name, in snake_case.
- **The public surface is annotated and documented**: type annotations on
  every public function and class, a docstring on each, and a module
  docstring that says what the module is for.

## Generated and built files

The fonts in `assets/fonts/*.ttf` are generated and committed: edit
`assets/fonts/make_instruments.py`, run it (it needs fonttools) and
commit what it writes. `python/sigil/elements/_declared.py`, the
declarations as keywords and as attributes, is generated and committed:
edit `python/sigil/elements/declarations.py`, run
`python python/make_declared.py` and commit both. `target/`, `.venv/` and
the extension in `python/sigil/` (`_native.*`) are built, ignored by git,
and never edited.
