# Sigil, in Rust and Python

Sigil draws pages, typesets them and puts them on lit surfaces, live. This
tree is that written as a small set of Rust primitives and one Python
package. **Python is the language sketches are written in and the place the
authoring model lives.** Rust holds only what must be native: rasterising,
shaping, CSS layout, GPU composition and 3D rendering, each as a crate that
knows nothing of the others' authoring concerns.

```
sketch.py ── sigil (Python): pen, elements, scenes, compositions, motion,
     │        the sketch contract, sessions, live reload, prompt, plates
     │
     └─ sigil._native (crates/sigil-python): one thin class a primitive
           │
           ├─ sigil-picture     a drawing as a value; CPU and GPU rasterisers
           ├─ sigil-text        fonts and text set into positioned glyphs
           ├─ sigil-page        a CSS document painted into a picture
           ├─ sigil-compositor  named textures combined into one frame
           ├─ sigil-world       a lit 3D scene rendered into a texture
           └─ sigil-core        colour, time, errors, reporting
```

## Where the documentation is

- **`python/README.md`** is the canon for authoring: the sketch contract,
  every module of the package, the command line.
- **Each crate's `README.md`** is the canon for that primitive: what it
  owns, what it refuses to own, and its known limits.
- This file is the canon for how the pieces fit, how to build and verify
  them, and the rules new work follows.

## Build and test

Rust 1.97 or newer and Python 3.11 or newer. From this directory:

```sh
python3 -m venv .venv
.venv/bin/pip install maturin pytest numpy pillow
.venv/bin/maturin develop            # builds crates/sigil-python into the venv
.venv/bin/python -m pytest           # the Python package's tests
cargo test --workspace               # the primitives' tests
.venv/bin/python -m sigil info       # what this machine draws with
```

`maturin develop` installs the package in place, so editing a `.py` file
needs no rebuild; editing a crate does. Tests that need a graphics device
skip themselves on a machine without one (Python) or when `SIGIL_NO_GPU`
is set (Rust). A software Vulkan such as llvmpipe is a device.

## The rules new work follows

**Rust is primitives, Python is the frontend.** A primitive is something
that cannot be written in Python at the pace of a frame. It takes plain
values and returns plain values or pixels. What an element is, what a
sketch is, how a tree is reconciled, how surfaces are named and stacked,
how time runs: all of that is Python, and a new authoring feature starts
there. A crate grows only when Python cannot express what is needed
through it.

**The binding is thin.** `crates/sigil-python` wraps each primitive in one
class whose methods are that primitive's verbs. It holds no model of its
own. If a binding method needs a paragraph of logic, the logic belongs in
a primitive or in Python.

**The compositor stands between libraries.** A drawing library ends at a
texture and never reaches into another: a picture, a page and a world
each produce one, and a composition (a Python value, lowered to a
`sigil-compositor` node) is the only place they meet.

**Use what exists; fork when it falls short.** Vello rasterises, Parley
shapes and breaks lines, Stylo parses and cascades CSS, Taffy lays out,
Blitz joins those into a document, wgpu drives the device, Bevy renders
3D. Read the dependency before writing code. When a crate has what is
needed but not quite, the fix is a fork pinned in `Cargo.toml` and offered
upstream, never a copy of its source in this tree. What is written here
anyway says in its comment what was found and why it did not serve.

**IO is Python's.** Files, images, arrays, tables and network data come
in through Python libraries and cross into Sigil as bytes, `Image`s and
numbers (`sigil.io`). No crate opens a data file an author named.

**Verification is by transcript and by pixel, on any machine.** Every
drawing is a `Picture`, which prints as a transcript and compares with
`==`. The reference rasteriser runs on the CPU with scalar arithmetic and
gives the same pixels everywhere, so a frame it can draw is checked
exactly. A frame that needs a device (a shader, a blur, feedback, a
world) is checked within a tolerance and its transcript exactly.

**Limits are stated, not papered over.** Each README lists what its
piece does not do. A sketch from the C++ catalogue that needs one of
those is reproduced within the limit, and the limit is the work queue.

Comments and documentation follow the repository's conventions: they
describe the code beside them, cite nothing, carry no measurements and no
history. `unsafe` is denied across the workspace.

## The sketches

`sketches/` holds sketches written against this package, each one file,
run by its path:

```sh
.venv/bin/python -m sigil render sketches/plaque.py -o plaque.png
.venv/bin/python -m sigil watch sketches/hello_compose.py     # live, reloads on save
.venv/bin/python -m sigil repl sketches/bounce.py             # live, with a prompt inside it
```

| Sketch | What it shows |
| --- | --- |
| `hello.py` | a function under `@sketch`: a pen, a circle, a greeting |
| `bounce.py` | plain `setup`/`update`/`draw` functions, state, a pointer hook |
| `hello_compose.py` | a page under `@page`: cards laid out by CSS, entering on a tween |
| `page_of_time.py` | a bare `describe(ctx)` |
| `letters.py` | text set once and moved glyph by glyph on springs |
| `afterglow.py` | a composition: feedback of the frame before, a blur, a WGSL lens |
| `world_study.py` | three forms made in Python, lit by a rig, a page laid over |
| `plaque.py` | a page painted as colour, height and metal: raised copper lettering on a lit slab |
| `pipeline.py` | a pen drawing worn by a lit slab, the rendered scene laid out as a figure in a page, the page stacked over a pen backdrop |

## What stands where the C++ tree's libraries stood

The C++ libraries under `apps/spell-circle-canvas/src` remain the record
of what was learnt. This tree keeps their ideas where they proved out
and drops their machinery:

| Idea | Here |
| --- | --- |
| a drawing recorded as a comparable value, replayed by a CPU and a GPU executor | `sigil-picture` |
| paragraphs as values, per-glyph positions an author can move | `sigil-text` |
| a retained tree reconciled by key, then position | `sigil.compose` over `sigil-page` |
| a page as the material of a lit surface | `sigil.world` over `sigil-world` |
| passes, feedback and shader effects over finished frames | `sigil.compositor` over `sigil-compositor` |
| motion as functions of time on the caller's clock | `sigil.motion` |
| one sketch contract, hosted live, headless and against plates | `sigil.sketch`, `sigil.session`, `sigil.live`, `sigil.plates` |
| resource access and image meaning | Python's own libraries, through `sigil.io` |

## Known limits of the whole

- A world's frame and what a world wears travel between the two GPU
  stacks through the CPU: Bevy opens its own device. Sharing one device
  (`sigil_compositor::Gpu::from_device` takes a host's) removes the copies.
- The live host is a browser preview over a local socket and a file that
  is rewritten each frame. There is no native window yet.
- Pointer and key input reach a sketch's hooks; nothing hit-tests a page
  or a surface in a world.
- Audio, video and capture devices are not adapted yet.
