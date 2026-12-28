# Sigil, in Rust and Python

Sigil draws pages, typesets them and puts them on lit surfaces, live. This
tree is that written as a small set of Rust primitives and one Python
package. **Python is the language sketches are written in: it holds the
authoring vocabulary and builds the description of a frame.** Rust does
the work: rasterising, shaping, layout, GPU composition and 3D
rendering, in crates that know nothing of Python and nothing of each
other's authoring concerns.

On a new clone, one command run from this directory builds everything, the
native window that shows a sketch included. It is the same on macOS, Linux and
Windows, and [Build and test](#build-and-test) says what it needs:

```sh
uv run set_up.py        # without uv: python3 set_up.py, or on Windows python set_up.py
```

```
sketch.py ── sigil (Python): graphics, elements, scenes, compositions, motion,
     │        the sketch contract, sessions, live reload, prompt, plates
     │
     └─ sigil._native (crates/sigil-python): one thin class a primitive
           │
           ├─ sigil-picture     a drawing as a value; CPU and GPU rasterisers
           ├─ sigil-text        fonts and text set into positioned glyphs
           ├─ sigil-path        paths united, cut, offset and moved, and where they cross
           ├─ sigil-brush       the dabs a natural-media brush lays along a path, bands and hatching
           ├─ sigil-layout      boxes laid out by Taffy: styles in, rectangles out
           ├─ sigil-elements    what a tree of elements keeps: the texts in its boxes, and what is painted for each
           ├─ sigil-page        a CSS document painted into a picture
           │     └─ sigil-page-interface ─ the page engine, a library
           │                                built apart (engines/blitz)
           ├─ sigil-compositor  a frame's surfaces made and combined on one device
           ├─ sigil-world       a lit 3D scene rendered into a texture
           ├─ sigil-syphon      frames shared with other programs as textures, out and in (macOS)
           ├─ sigil-video       a video file's frames as textures, found by their time, and frames written as a file or a clip
           └─ sigil-core        colour, time, errors, reporting
```

The page engine is the one piece outside the workspace. Blitz, which joins
Stylo, Taffy and Parley into a web document, depends on releases of its
own, among them its own Parley; Cargo builds one release of some of those
crates per build, so Blitz linked in would fix them for every crate here.
It is built instead as its own dynamic library under `engines/blitz`
(`sigil-page-blitz`), with its own lock file, and `sigil-page` loads it at
run time. The two meet only in `crates/sigil-page-interface`: C-layout
values and tables of C functions, which both compile from the same source.
Blitz is in none of the workspace's builds.

The diagram is the tree as it stands. Where it departs from the rules
below is listed under *What does not follow the rules yet*.

## Where the documentation is

- **`python/README.md`** and its pages, one a subject under `python/docs/`,
  are the canon for authoring: the sketch contract, every module of the
  package, the command line and, at the end of a page, the known limits of its
  subject.
- **Each crate's `README.md`** is the canon for that primitive: what it
  owns, what it refuses to own, and its known limits.
- This file is the canon for how the pieces fit, how to build and verify
  them, and the rules new work follows.
- **`AGENTS.md`** beside this file is the canon for the commands, where
  new code goes, and how code is divided into crates, modules and
  files.
- **`PARITY.md`** is the ledger of what the catalogue of sketches under
  `apps/grimoire/sketches` draws against what this tree says: which of
  its words are said here, which a sketch reaches by hand, and which are
  absent, with the sketches each one stands in the way of.
- **`TRADITIONS.md`** is the record of the made things outside the screen
  that sketches construct, a tiled wall, a book of hours, an astrolabe:
  for each the rule it is built by, its tools and its material, and how
  its sketch says it.

## Build and test

Rust 1.97 or newer and Python 3.11 or newer.

To use the package from a project of your own, install it from this
directory or from its repository; the build compiles the extension and
the page engine, and the wheel carries both:

```sh
uv pip install /path/to/ifrit-protocol/sigil
uv pip install "sigil-sketch @ git+https://github.com/ryuuart/ifrit-protocol#subdirectory=sigil"
```

`pyproject.toml` names a build backend of this tree's own,
`packaging/sigil_build.py`: it builds `engines/blitz`, stands the library
beside the extension and hands the rest to maturin.

To work on the tree, run `uv run set_up.py` from this directory, on a new clone
and again after a pull, on macOS, Linux and Windows alike. It makes `.venv`,
builds the extension, the page engine and the window that `sigil watch` opens,
installs the tests' fonts, except on Windows, and ends with `sigil info`, so
that nothing is left to be built by hand. Without `uv`, a Python new enough runs
it as well: `python3 set_up.py`, or on Windows `python set_up.py`. It needs Rust
and a C compiler, which on Windows is that of Visual Studio's C++ build tools,
and on Linux `pkg-config` and the headers of fontconfig. What is missing it
names, with how to get it. `--no-window` leaves the window out, `--no-fonts` the
fonts, `--test` runs the tests as well, and `--help` says the rest. By hand,
from this directory:

```sh
uv venv --python '>=3.11' .venv      # or: python3 -m venv .venv
uv pip install 'maturin>=1.9,<2' pytest pyright numpy pillow   # or: .venv/bin/pip install, and the same; an environment that uv made has no pip
VIRTUAL_ENV=$PWD/.venv .venv/bin/maturin develop            # builds crates/sigil-python into the venv, for everyday work
VIRTUAL_ENV=$PWD/.venv .venv/bin/maturin develop --release  # the same, optimised: build this before measuring speed
(cd engines/blitz && cargo build --release)   # the page engine, built apart
(cd hosts/window && cargo build --release)    # the window that `watch` opens, built apart
.venv/bin/python assets/fonts/install.py   # installs the tests' fonts for this user
.venv/bin/python -m pytest           # the Python package's tests
cargo test --workspace               # the primitives' tests
.venv/bin/python python/benches/elements.py   # what a frame of sigil.elements costs, stage by stage; needs the release build
.venv/bin/python -m sigil info       # what this machine draws with
```

On Windows the programs of the environment are in `.venv\Scripts` and not in `.venv/bin`,
and a variable is set on a line of its own:

```powershell
uv venv --python '>=3.11' .venv
uv pip install 'maturin~=1.9' pytest pyright numpy pillow tzdata   # tzdata: Python on Windows comes without the time zones that zoneinfo reads
$env:VIRTUAL_ENV = "$PWD\.venv"; .venv\Scripts\maturin.exe develop
$env:PYTHON3 = "$PWD\.venv\Scripts\python.exe"          # what the build of the page engine runs, where python is not on the PATH
Push-Location engines\blitz; cargo build --release; Pop-Location
Push-Location hosts\window; cargo build --release; Pop-Location
.venv\Scripts\python.exe -m sigil info
```

`maturin develop` installs the package in place, so editing a `.py` file
needs no rebuild; editing a crate does.

NumPy and Pillow are the extra `io` of the package, and it draws without them. Where
something needs one that is not there it says how to install it.

Tests that need a graphics device skip themselves on a machine without one
(Python) or when `SIGIL_NO_GPU` is set (Rust). A software Vulkan such as llvmpipe is a device.

Two tests read the package as an editor does and need pyright; they skip
themselves where it is not installed. `python/tests/test_typing.py` has it
check the lines of `python/tests/typed.py` and programs of the guide, and
`python/tests/test_editor.py` asks its language server what it completes and
marks while a line is written.

Tests that make a page need the engine library. Without it they skip
themselves (Python) or fail saying how to build it, unless
`SIGIL_NO_PAGE_ENGINE` is set, which skips them (Rust). The package finds
an engine library placed beside its extension, `SIGIL_PAGE_ENGINE` names
one anywhere, and a checkout finds the one `engines/blitz` builds. A
wheel carries the engine library beside its extension; `maturin develop`
builds the extension alone, which is why the engine is built beside it
above. Without an engine, a sketch that makes a page fails with where the
engine was looked for, and `sigil.has_page_engine()` says beforehand
whether it is there.

A test that reads exact advances names an instrument family, a font in
`assets/fonts` made to have one known property, and fails with the
command to run when the machine does not have it.
`assets/fonts/install.py` copies those fonts into the current user's font
directory on Linux and macOS, and `--remove` deletes them again. On Windows
they are installed by hand: select the files in the Explorer and choose
Install.

## The rules new work follows

**Makers stay separate and meet as pictures.** Nothing unifies how things
are drawn. A graphics, a web page, an element tree, a lit scene, another
program's picture and anything else a sketch brings from outside are each
a maker: it draws in its own way and
hands over a picture of itself for a size and a time. A picture is
pixels, which every maker can give, or a texture on a device the taker
shares, which costs no copy. A maker may take another's picture as its
input, so makers form a pipeline: a scene wears a graphics' drawing, a page
shows a scene as a flat figure. No maker reaches into another, and a new
way of drawing is a new maker, never a change to an existing one.
The last chapter of `sketches/cascade.py` is this rule as a sketch.

**A composition is a maker with no size of its own.** It is made at the
size of whatever shows it: the frame, when a sketch returns it, or the
rectangle a drawing gives it. So a program over a drawing is not a
feature of the thing it decorates. A generated fill, a filter, a mask
are each a composition shown where the drawing wants it, or painted
with as a colour is, and the library that offers one offers a
composition and needs nothing from the drawing library.

**The compositor is independent, and it is the centre.** It owns the
order of layers, their placement, blend, opacity and masks, the shader
passes over them, feedback, and the finished frame. It knows nothing of
how a layer was drawn and depends on no maker and on no maker's engine:
`sigil-compositor` is a wgpu library that takes surfaces, and a host
presents what it makes.

**The compositor drives the frame on the graphics device.** A frame is a
set of surfaces by name: a texture, a composition, or anything that can
draw itself into a target on the compositor's device
(`sigil_compositor::Draw`, which says what it reads and records its own
drawing). The compositor works out what reads what, makes each surface
after the ones it reads, and composes the frame on the device. Pixels
leave the device once, when someone asks for the finished frame. A crate
that makes textures joins by implementing `Draw` against the device it
is handed; it does not learn of the other makers, and the compositor
does not learn of it. Once all of them have handed over a frame, the
program waits until the device is done with the frame before it, so no maker
waits by itself and the device is never more than two frames behind.

**One device, opened once, and every maker is started on it.** The
session's device is the one the pictures are rasterised on, the one the
compositor composes on and the one each world's renderer is started on.
So whatever one maker made, another reads as a texture: a world wears a
drawing, a composition or another world, and a drawing shows a world,
with no copy off the device between them.

**A drawing is told the room it is drawn in.** Whatever draws itself is
handed its target's size in pixels, the pixels a unit it is drawn at,
and the time, and a shader pass reads the same three. A measure given in
units (a blur, a relief's depth, a line's weight) is the same on the
page however many pixels the room has.

**What has not changed is not made again.** A surface that can tell what
it was made from keeps its texture between frames, and so does whatever
reads only such surfaces. A picture can tell; a composition can, with
the time counted where a shader in it reads the clock; a world can, by
its scene and what it wears. A picture with a size of its own is kept
as a texture that size while it stands, or as that many pixels of one
that holds other small ones beside it, which is how the parts of an
element tree that did not change are drawn from textures in a frame
drawn live, where their pixels land on the frame's one for one.

**A frame leaves as it entered, a texture.** The finished frame is a
texture on the one device, and that is what a host is handed. A host
that shows textures takes it as it is; a host that shows pixels asks
for them, which reads the texture back once however many ask. A frame
whose pixels nobody wants is never read back. `sigil-syphon` is the
first host of the first kind: it shares the texture with every program
on a Mac that reads Syphon.

**A picture from outside enters as a texture too.** A library that
brings one onto the one device hands it over as a texture, and it is a
surface of the frame like any other: stretched by a composition, shown
in a drawing, worn by a world. `sigil.guest` is one, another program's
frames read through `sigil-syphon`. What another program draws is not a
function of the sketch's clock, so it arrives only in a live run, and a
still shows what the sketch draws without it. `sigil.video` is the other, a
file's frames read through `sigil-video`. Which of them is shown is a
function of the clock, so a still has exactly that one, and waits for it;
a live frame waits for no decoder and has the newest there is.

**wgpu is where the libraries meet.** What crosses between two of the
Rust libraries on the device is a wgpu texture and nothing wraps it. A
library built on another graphics stack joins through a texture shared
with it or through pixels. Code that is unsafe, which reaching under
wgpu or talking to a system framework is, lives only where the rule on
`unsafe` below allows it.

**The session is the stage and the clock.** A `Session` owns a sketch's
time and state and turns a moment into a frame. It reads no clock of its
own. A host (a headless render, the browser preview, a Bevy window)
drives it at the host's pace and presents what comes back, so no host
owns a sketch's time and the same calls give the same frames under any
of them.

**Python says what; Rust does it.** Python is the language of authoring:
what an element, a sketch, a style and a surface are called, and the
description of a frame. Work done for every element, glyph, point or
pixel of a frame (keeping a tree, resolving its styles, comparing two
descriptions, stepping transitions, setting text) belongs in Rust crates
that do not depend on PyO3. Python hands them a whole description or a
whole array in one call and holds what they keep by handle, because each
crossing has a cost of its own. A new authoring word starts in Python,
and the work under it is written in Rust.

**The binding is thin.** `crates/sigil-python` wraps each primitive in one
class whose methods are that primitive's verbs. It is the only crate
that names PyO3, and it holds no model of its own: it converts values,
turns a crate's error into a Python exception and releases the
interpreter around long work. If a binding method needs a paragraph of
logic, the logic belongs in a crate that does not name PyO3 or, when it
is a word an author writes, in Python.

**Use what exists; fork when it falls short.** Vello rasterises, Parley
shapes and breaks lines, Stylo parses and cascades CSS, Taffy lays out,
Blitz joins those into a document, wgpu drives the device, Bevy renders
3D. Read the dependency before writing code. When a crate has what is
needed but not quite, the fix is a fork of our own pinned in `Cargo.toml`,
never a copy of its source in this tree and never a pull request to the
crate's own repository. What is written here
anyway says in its comment what was found and why it did not serve.

**A system library is used when it does more.** Where a library
installed on the machine does more than a self-contained crate (a
decoder that seeks in process, the machine's fonts, a platform's media
stack), it is the dependency, and the README of the crate that needs it
says what to install. Being self-contained is no reason to do less. A
library someone must install is kept optional: it sits in a crate of its
own, behind a feature that only adds or loaded at run time, so the
package builds and imports on a machine without it, and using what needs
it there raises an error naming the library and how to install it.

**A type a proven crate already has is used as it is,** in signatures
too: colours from `color`, curves from `kurbo`, brushes and images from
`peniko`, a recorded drawing from `anyrender`, cameras, lights, meshes
and materials from Bevy, errors through `thiserror`, reports through
`tracing`. A type of our own beside one of those needs its reason
written next to it.

**Drawings are `anyrender` scenes, rasterised by classic Vello.** A
drawing is painted through `anyrender`'s scene trait and kept, when it
must be kept, as `anyrender::Scene`, which compares, appends, replays and
serialises. There is no drawing format of our own and no recorder of our
own. On a device the rasteriser is classic Vello (`vello`), which
`bevy_vello` puts inside a Bevy app; the CPU reference is `vello_cpu`
through the same trait. Classic Vello's `anyrender` backend ignores a
layer's filter, so blur and shadow are compositor passes over a layer,
not effects inside a drawing.

**Bevy is the window host and the 3D.** Windows, input and 3D are
Bevy's. A scene description maps onto Bevy's components. Bevy's own
facilities are used before a plugin, and a plugin before code here:
readback and screenshots, fullscreen and 2D materials, post-processing,
environment lighting, parallax for relief, camera controllers.

**`bevy_ui` is the controls and nothing else.** The sliders, toggles and
pickers a host shows for a scene or a sketch are Bevy's own UI. Sigil
builds no UI framework and none on top of it: no maker draws through
`bevy_ui`, and a sketch's picture never depends on it.

**Blitz is for web content.** HTML and CSS documents go through Blitz,
and `sigil.page` is the Python model over it. Sigil's own components,
`sigil.elements`, are a different maker whose vocabulary is Python's: a
sketch describes a tree of elements in Python, and each element's style
resolves, by rules of our own, to plain box values; boxes are laid out
on Taffy directly (`sigil-layout`), which returns rectangles, or another
layout a sketch gives the tree places them by its own rule; each element
then paints at its rectangle through the drawing verbs.
Layout, style and paint are separate steps with plain values between
them, never one object that owns all three, so a sketch can move an
element between where layout put it and where it is painted.

**Assets that end on the GPU load in Rust; text and data load in
Python.** Images and the like are decoded and uploaded natively, through
the host's asset loading, and video is read through a Rust crate,
`sigil-video`, which leaves each frame on the device it was decoded on,
and uploads those of files that only the program ffmpeg opens. It writes
video in the same two ways, and an animated WebP by itself.
Text, tables, arrays and network data come in through Python libraries
and cross as bytes and numbers.

**A sketch names font families, and may bring a font of its own.** Fonts
are installed on the machine and each engine finds them by its own search:
a page through the one collection `sigil-page` opens over the machine's
fonts and gives every Blitz document, the drawing verbs and `sigil.elements`
by the same search in `sigil-text`, Bevy's controls by Bevy's. A font a sketch
registers, by `sigil.text.register_font` from its file or its bytes, is found
beside those by the drawing verbs and `sigil.elements` alone. The CSS of a page
finds only what the machine has, so a machine that must reproduce a page's
type has the page's fonts installed. The tests' own fonts are installed too.

**The drawing verbs are ours.** The Processing-style verbs of
`sigil.Graphics` live in `sigil.draw` and are maintained here.
libprocessing offers the same over Bevy but pins a fork of Bevy and an unreleased pyo3, so its crates cannot
join an app built on released ones. Its Python package can still be a
maker in a sketch, by drawing offscreen and handing over pixels.

**How code is divided into crates, modules and files is in `AGENTS.md`**
beside this file, for Rust and for Python.

**Verification is by transcript and by pixel, on any machine.** Every
drawing is a `Picture`, which prints as a transcript and compares with
`==`. The reference rasteriser runs on the CPU with scalar arithmetic and
gives the same pixels everywhere, so a frame it can draw is checked
exactly. A frame that needs a device (a shader, a blur, feedback, a
composition shown in a drawing, a world) is checked within a tolerance
and its transcript exactly.

**Limits are stated, not papered over.** Each README lists what its
piece does not do, and so do the pages under `python/docs/`. A sketch from
the C++ catalogue that needs one of those is reproduced within the limit,
and the limit is the work queue.

**The catalogue is the measure.** Every sketch under
`apps/grimoire/sketches` is to be drawable here, and `PARITY.md` counts
how far that is. A pass that changes what can be drawn moves the rows it
touches in the same commit, and a sketch written here that draws what one
of the catalogue's drew is entered there.

Comments and documentation follow the repository's conventions: they
describe the code beside them, cite nothing, carry no measurements and no
history. A Python block in a README, or in a page under `python/docs/`,
that begins with its imports and goes on at the margin is a whole program, and `python/tests/test_readme.py`
runs it as written; one that goes on indented is part of a sketch's
class, and its imports say where its names come from.

`unsafe` is denied across the workspace and allowed in three places, each
made for it. `sigil-syphon` allows it in the whole crate, which talks to
Objective-C and reaches the Metal objects under wgpu's. `sigil-page`
allows it in the modules that cross into the page engine (its loader,
the safe wrapper over the engine's table, and the functions the engine
calls back), where each `unsafe` block names the interface rule it
relies on. `sigil-video` allows it in its module `apple`, which reads and
writes files through AVFoundation and lays wgpu textures over the
surfaces its coders use, and in the tests that write clips with the same
framework. The page engine itself is outside the workspace.

## What does not follow the rules yet

These parts of the tree depart from the rules above and in `AGENTS.md`.
Each is work to do, in no fixed order. New work follows the rules and does not extend what is
listed here.

- `sigil-picture` keeps its own operation list, a replay walk and two
  sparse-strip executors. The page engine reduces Blitz's `anyrender`
  calls to the interface's, and `sigil-page` builds a `Picture` from
  them. The rule puts `anyrender::Scene` and classic Vello there.
- `sigil-core`'s colour, `sigil-world`'s scene values and `sigil-text`'s
  layout structs stand beside types that `color`, Bevy and Parley already
  have.
- `sigil-world` runs Bevy headless as one library among others, each
  world a Bevy app of its own on the shared device. With Bevy as the
  host, the world is a plugin in the host's app.
- The words of a text style whose whole value is one name, such as
  `line_break` and `text_decoration_style`, are read by tables in
  `sigil-python`, and `white_space`, `text_decoration` and `text_emphasis` are
  taken apart in Python. `sigil-text` reads the rest by a `parse` of the type that
  holds the value, and should read these too, so that a host without Python has
  them: a Rust test should assert that each name parses to its value and that a
  shorthand states its longhands.
- `sigil.io` decodes images in Python.
- The window host, `hosts/window`, reads a sketch's frames as textures
  only on a Mac with Syphon, and is sent pixels everywhere else; nothing
  in it is a control over a sketch.
- Another program's picture comes in only through Syphon, on a Mac, and
  its colour is taken to be multiplied by its alpha, as Syphon's
  publishers leave it. A texture another engine holds has no way in from
  Python.
- The window host turns a publication's frame the right way up with a
  pass of its own, beside the one `sigil-syphon`'s reader has.
- Sigil's own components, `sigil.elements` over `sigil-layout`, have boxes,
  text, images and canvases, painted with fills, borders, rounded
  corners or a shape of their own, gradients laid against the box,
  borders by side, outlines and strokes, shadows, blends, filters, masks
  and transforms, by a list of steps a sketch restates or adds to, and
  text whose spans state their own type and ink, whose letters are outlined
  and move piece by piece, and which flows round floats, in columns and on
  through a chain of elements. Their
  declarations change over time by a transition, and an element enters
  from and leaves to styles of its own. Their style rules are matched by
  kind, class and `:root` alone: no selector names where an element
  stands among others. Text holds
  no element among its spans; an image a box is filled with is not
  fitted to the box; an element moved by layout is not carried to its
  new place; and an element is stroked with a brush only by a step of the
  sketch's own. A shape is painted and
  cut to, not laid out or hit: those read the box.
- `sigil.elements` resolves styles and steps transitions in Python, one
  element at a time. The rule has a crate hold the rules and what each
  element comes to by them, as `sigil-elements` holds the tree of what is
  painted, with Python handing it what changed and called
  back for what is an author's own. Each changed text is handed to its
  crate by calls of its own, where the rule has one batch. A text is
  measured in `sigil-elements`, with no call into
  Python, but for one that runs round something, stands in columns, goes on
  through a flow or is lined up by its baseline. `sigil.solids` triangulates, `sigil.physics` steps its
  links, `sigil.glyphs` visits each glyph, as a text element whose pieces
  move does through it, and `sigil.shapes` builds long outlines in Python
  loops too.
- Every crate returns `sigil_core::Error`, one struct that carries a
  message, but for the `Tree` of `sigil-elements` and for `sigil-video`.
  The rule has each crate name its failures in an error type of its own.
- `sigil-compositor`, `sigil-world` and `sigil-syphon` take and return
  `wgpu` types and do not re-export `wgpu`. The functions the page engine
  calls back in `sigil-page` are `unsafe` and state no `# Safety`.
- `sigil/__init__.py` holds two functions and sets the page engine's
  directory when it is imported. Many public functions are not fully
  annotated, and `python/tests/test_typing.py` holds the stub of
  `sigil._native` to the names of the module and to what it says of each,
  and not to their parameters.
- `python/tests/test_imports.py` reads the `import` statements of a module
  and does not see an import made through `importlib.import_module`. It was
  meant to hold every import to the order of the layers. A test should
  assert that a module which imports a higher one that way is named.
- Neither `cargo fmt` nor `ruff format` is applied to this tree, and the
  repository's `ruff.toml` is written for the C++ tree's package.
- `elements/tree.py` and `solids.py` of `python/sigil`,
  `crates/sigil-picture/src/gpu/headless.rs` and
  `python/tests/test_elements.py` are the longest files, and each holds more
  than one subject.

## Decisions still open

- Whether Sigil's own components, which take style as Python values and
  as rules and stylesheets written in Python, also take stylesheet text that
  a Rust parser reads.

## The sketches

`sketches/` holds sketches written against this package, each one file,
run by its path:

```sh
.venv/bin/python -m sigil render sketches/hello_function.py -o hello.png
.venv/bin/python -m sigil render sketches/flipbook_fire.py -o fire.mp4   # its duration, as a video
.venv/bin/python -m sigil render sketches/flipbook_fire.py -o fire.webp --width 480 --max-size 2MB   # as a clip to share
.venv/bin/python -m sigil render sketches/gilding_and_foil.py -o book.png --region 40,124,1360,800   # a part of it
.venv/bin/python -m sigil watch sketches/hello_function.py # live, reloads on save: in a window
.venv/bin/python -m sigil watch sketches/hello_function.py --no-window   # the same at an address for a browser
uv run --no-sync sigil watch sketches/hello_function.py    # with uv, which finds .venv by itself; --no-sync leaves it as it was built
.venv/bin/python -m sigil repl sketches/hello_function.py     # live, with a prompt inside it
```

A sketch is a class under `@sketch`, whose `draw` is asked for every frame, or
a function, whose body runs once. A class that draws only with verbs draws on
the canvas the session lends and returns nothing; one that shows a page or a
world holds it and returns it.

| Sketch | What it shows |
| --- | --- |
| `hello_function.py` | the smallest sketch, a body that runs once and makes a text, a canvas and a foot: a greeting as large as the page is wide, whose ink is measured, and a ball that is let go over it, by itself or by the pointer, and thrown from letter to letter until it lies as the full stop, with where it was at each flash left standing, since the canvas reads the time and is drawn in every frame |
| `point_and_press.py` | what a line of sight meets, who is told of a touch and what is kept of it: a surveyor's yard with a theodolite on its stand, where what is pointed at is ringed on its own face, a click plants a pole and the head is dragged round, with a table of all that is on the line, the nearest first; the yard cut through along that line, and the five things a scene is asked; the same asked from the telescope, with what it cannot see hatched on the ground; eight things under five touches, with everyone that heard and in what order, a click that is told once for each body it goes through, and what is met beside what hears; three ways to keep an angle, written by a hand, added to in every frame and worked out from the time, held, late and asked for in the middle; what rides on what; and six mistakes, each beside the way that holds |
| `gilding_and_foil.py` | one book as a bindery hands it over, printed in all the ways metal, ink and varnish go on cloth and paper: a case with a rounded spine, an open title, a wrapper on its folds and the used foil, turned before a window and three lamps; the three sheets flat, with what each colour is printed with; the lines that lay foil on a word, whole; ten finishes on six stocks, two of them laid, over the twelve amounts each is made of and the eight drawings a sheet wears; six finishes over six; how hot a die is and how long it stays; four cuts through a sheet; type from 72 points to 4.5 on a smooth and a rough sheet, with how much of a letter breaks, and eight letters close to; one paragraph printed four ways; leaf from the gesso up; a clear film by how thick it is and how far it is turned; and what comes back before four things and as a lamp goes round |
| `arms_function.py` | a balanced drafting lamp of two double arms, each part held by the one before it, nine deep from the clamp to the bulb: it lights a live drawing of itself, is lifted out of its clamp and is led across to a bracket on the wall while its light stays where it was; and under it who holds whom, as frames in frames with what the scene answers of each, the arms without their second rod, what each joint adds, three turns held in three groups beside the same three told to one, all that it reaches as a body cut open and by what stops it, the springs that hold it up, five ways to give it to another holder, a camera, a pencil and a reading glass at its end, and every word of a holder by what it holds |
| `import_native.py` | ten makers of pictures, each handed as itself to the one slot a surface has for its colour: a tree, a page of HTML, a pen, a scene, a program, a stack, an array, another sketch, a film it writes for itself and another program on this machine, a card in its place until that publishes; two side by side in one room, all of them by turns on one screen and each on five other bodies, with the road each comes to the graphics device by, and one road, for a texture that another engine holds, which is closed; then one picture in six other slots, at three densities and under three readings of its alpha; and a wide and a tall picture fitted whole by their own size, beside four fields that wait for another program's, asked for by name, by program, by both or by neither, each shown whole and named once it is there |
| `page_makeup.py` | a spread of Moby-Dick made up again as an engraved whale is dragged across it, a red thread going from the foot of each column to the word the next begins with; where a column begins, and one story in three frames whose measures are moved; what may stand alone at a foot, and what no rule keeps; a picture in the way, by its box, by its outline, how far off and over a gutter; words poured through a shape and set along a line that moves; an initial by how deep it stands and how much of the passage its shape holds off, an ornament that holds its letter, and how large the letter is; the voice after it, small capitals, marks and a stamp among the words, kept as the copy is edited; and what is done with words that have no room |
| `collisions_function.py` | pieces of several shapes that drift and turn as a function has them, each asked where it is seen and what it touches: red while two outlines overlap, what they share drawn in black and what only their boxes share hatched, a count of the pairs touching, a table of all the pairs, the meetings of the last seconds as bars, and a ring round the front one under a point that travels; a piece that is pressed goes with the pointer until it is let go |
| `lists.py` | what a row keeps while the list it is in changes: the timing tower of a race of twelve cars that pass, stop, come back and are out, beside a score that every row writes of itself; five things a row is known by, before and after a change; where a row stands, in the flow, by its place or by a card over a slot; one that is called back on its way out; one name twice, and a row that fails with something in its place and without; a list folded shut from outside and from within, and an empty one; a row dragged up its list and into another; five saves and a restart of a small tower that runs; and what is left of a row, six things by ten events |
| `live_values.py` | everything that moves because of one value and nothing that does not: twelve levers of a railway signal box, each a `signal`, that are pulled by the pointer or a key and held by one another, with the graph of what was worked out for each pull; eight ways to shape one number crossed with seven things that follow it; what is done once as a value changes, a telephone that is hung up as its call goes, a crossing told by one mark or by two; a circuit that fails under four boundaries, with a press that tries it again; what lies under a point, asked of nine shapes; and a panel of tiles that is made again or stays, by the tree's own count |
| `feed_doors.py` | what comes to a sketch from outside, by any door and in any encoding: a model of an island with fourteen aircraft over it, moved by the frames of 112 bits that another program calls out, some of them spoiled on the way and thrown away by their parity, and the split-flap board of a hall that turns by the same feed; one frame opened bit by bit; one report by the byte in the air's own frames, as JSON, as OSC and as a FlatBuffer, with the reader of each and what each comes to; those four through a port, a region of shared memory, a file, a thread and a library on an event loop, with what each feed says of itself and the pairs that lose messages in red; a recording that is played again, a file that is saved again, and the newest of two doors; six things wrong with one message, as three readers take them, and what is wrong and raises nothing; how long a reading is good for; three components that listen to one feed, one of which leaves and is back counting from none; and what it costs a drum of letters to go round |
| `moving_pictures.py` | one beat of a dragonfly's wings, filmed, and which picture of it stands at which moment: twelve moments laid on one plate, over all the frames side by side; the beat in seven stores, a film, a GIF, a sheet of equal cells, a packed sheet and others, each asked for the same moments, with how long a frame of the GIF is held, the tags of a sprite tool and a run that goes round past the end; how long the shutter is open, in what order frames come, how often one is taken and where a film joins itself; eight players of one file, one of them pressed and pulled by the pointer; where a film goes in a room wider or taller than it is, by every `object_fit`, at its own size, drawn by a pen, worn by the drum of a zoetrope, and fifty of them over fifty more, by alpha or by light; a film that is playing as the mask of another picture; and what another program hands over, read as it is and as it was meant, with a picture made between two |
| `finish_on_outline.py` | a finish is a list of coats, each laid by the edge of the one beneath: one emblem in chrome, resin, enamel, neon and pressed paper, the first three in the light of one room; chrome and gel a step at a time, a step handed another shape, and an outline said in three ways; seven finishes crossed with outlines; which box a paint is stretched over; one distance read as a border, a glow, a shadow and a slope, with the room each needs; a badge lifted off its card, and every word for a shadow; edges wider than the stroke they are on; the edge of a picture too faint to have one; letters that join; and a gel at any height and on one that changes |
| `entrances.py` | who comes on when: a film's titles on one playhead that is dragged, held and stepped, over the book of their cues, each placed by a time, a label or the cue before it; one cue moved, and what goes with it; who of a company starts, and orders of one's own handed over as a list; five moves on cards, rows, letters and lit bodies, any of them in any order; dolls that rise through a stage and lanterns let down over it, two orders at two paces; how far apart many are; nine ways a row comes on and goes off its list; five ways one credit gives place to another; and one that stays and is told only where to be next |
| `timing.py` | when a thing is where, and so how fast it goes: every frame of a ball that is thrown and caught, standing at once; one way with seven spacings, and any curve on anything; what a clock is made into, held, stepped, looped or run to and fro; moves told to go elsewhere on the way, by a transition, a tween and a spring; springs by period and damping; what is left of a hit; a shake with its seeds; one car on five settings of a path; and every easing and wave of `sigil.motion`, plotted |
| `noise_and_flow.py` | one number at every place, read as a height and as a heading: the chart of a sea that does not exist, with its soundings, rocks, streams, lights and the way told to a ship all worked out from one noise, and floats let go on it, one more at each press; the layers it was drawn in, and the same sea as four other offices would draw it; a number as a lightness, a height, a heading, a push and a delay, an array drawn as one image or as one path; noise against chance as a line, a map and a walk, by octaves and by how soon neighbours stop agreeing; chance that has an address, seven mixers with what each lets through, and a key folded from words; four headings each drawn five ways, one of them laid in pigment on what was there before; floats carried by the water beside floats only pushed; and one mark at ten thousand places in one call, on the page, by night in light that adds, and as pins and vanes in a world |
| `liquid_glass.py` | three shaders over two graphics: a field of lines, glass that bends it, filaments |
| `card_flip.py` | an element in depth, as a plane of a scene that wears it and is as large as it is: a card, a letter, a paragraph, a stencil and a running dial, each turned over, folded into a cube, hung on a hinge and stood in a rank, seen from one distance in units of the page; each turn and push alone, with the edges it makes measured; the distance drawn from above and seen from three eyes; a point of the page followed onto the element behind it; and six faces told by how far off they are |
| `scene_surfaces.py` | any page on any body: the desk of a bulletin about the sky, a live map, a board, a clock and a tape worn by its furniture, all from the sun of one day and one hour that is pressed, as the eye goes round it; the stand to scale and from eight sides; five pages crossed with eight bodies, each with how far it is stretched; what lies flat and what cannot; how many times a page goes round before its type is right; displays and prints in four halls, with the contrast that is left; what a polished desk shows and what a screen lights; pages with two sides; the lights of a screen from near and far; a room painted over two panels that holds from one place; and a press on a bowed face found again on its page |
| `scene_through_a_camera.py` | one Italian square and a camera put anywhere in it: six shots, still with a raised lens, round, along, up, on the back of a swift and holding a tree at one height, each a camera of one scene that `camera=` goes between, beside the same square from outside with the camera, its cone and its path in red; what changes while the tree is held; how far against how long a lens, each cell with what the lens leaves out; the front, a section and the plan with no perspective, to one scale; what a tilt and a roll do to a tower, and a ball at the edge of a wide picture; a drawing at its own size by `fit_camera`; what `near=` takes away beside `visible=`; what is in focus, by the mean of many pictures and as it is guessed from one; and what each move tells that a still does not |
| `arrangements.py` | the plan of an invented theatre, worked out by the calls of `sigil.arrange` and `sigil.route` that answer places: rows struck from one centre, boxes on an ellipse, a balcony along a curve, every chair turned to one point of the stage, and each way out as wide as those who come by it need, under a ticket that is looked up; four calls that deal a run, and what each can be told; a thing by its order or by its name; marks, names, a band and an outline built on places that are there; every wire from a box to a door, over one another and each by its settings; the ways again with a door shut; a drawing that asks each card whom it calls; checks that wait for each other, with an arrow from each to the one that waits; places off their place, chairs moved after layout, and the plan in two sets of colours |
| `fills.py` | rules that cover a surface, each as the thing it stands for: wallpaper as it comes off its roll, by its block, its repeat, its ground and its grain; how a repeat is stepped, turned and hung on a wall; setts of thread moved, turned, enlarged and crossed to cloth; screens of dots that print a picture; noise in one number and in four, which shades or pushes, and paper marbled by such pushes; wood sawn three ways, terrazzo, and an enamelled sign laid by the distance from an outline; gradients past their ends, with a focus or between two angles, and mixed in three spaces; an image by its pixels; and every fill in stock over its call, read along one line |
| `wires_function.py` | a patched synthesiser whose panels are held out, turned, taken away and dragged while every cord stays in its jack and hangs by its own length, its patch worked out as it stands: a ball that comes to rest, and with one plug elsewhere a tap, a card in spokes and corn in a pan; then a box turned, leaned and round, held by its bounds, by its outline and by a jack made of two marks, with how far each misses; four kinds of wire by three ways to say their ends; a cord nearer and farther than it is long; the tangle drawn again by what feeds what; what ten of the jacks carry; and cords to panels that change places, go under a lid, hang in a turned holder or stand in a room |
| `moving_type.py` | what a letter does and whose turn it is, told apart: a song of 1904 sung off its notes, the colour crossing each syllable for as long as it is held while a ball comes down on the beats and the next line comes up; every move in every order, with how far each letter is through its turn; one letter of each move with all its frames; the point a move holds still, and time that comes in frames; an elastic move on the letters and on the whole word, over plots of its stops; what one letter is; two moves at once and one after another; moves that have no end, one round a ring and one along a flight; how a line goes and the next one comes; and every move of `sigil.glyphs` by its call |
| `filters.py` | what a filter can do to a picture and what none can know, on a street at night that is built and photographed as the sheet opens: the photograph put through a chain that is taken apart frame by frame, before and after on either side of a line that is dragged; every filter of `sigil.filters` over its own call, and the same few on what has an edge and on what has none; how much light was lost past white, and what comes back of it; softness by how far off a thing is, by discs and by a map, over one bell for a whole picture; light that spreads, by threshold and knee, near and broad, under letters and over them, round a tube, on a monitor and thrown back by the film; pairs of filters both ways round, and a list of them on one element; the last exposure left in the gate, by what it is made of and how long it lasts; and squares of glass, dragged, that filter what is behind them |
| `layers_and_mattes.py` | one shot in eight strips, a winter cherry burning in its husk over still water by night: laid whole, and stood apart so that a strip is pressed out of it; what cuts a strip, a matte by its coverage, its light or its colour, kept or removed, from a blue wall to the night, by anything that has an edge and as a mask declared of an element; the edge of a matte that is too large or too small, enlarged; every blend on three grounds; what is said of a group and what of each in it, a dissolve beside two fades, and what makes a group; which lies on top, what spills, and what is put about a point, hidden or sent along a path; five strips in another order; the shot with nothing beneath it, over the pictures of others, and what they must know who lay it down; and a page with no ground over a lit scene, in one stack |
| `mesh_generators.py` | nine ways to make a mesh, on a table of what is made by them: a chair leg, a bottle and its cap, a tap with its plug on a chain, a spiral stair, chessmen on a board, an egg that stands, a soap, a coiled shell on its ring and a numbered die; each way, pushed, turned, carried, carried and changing, lofted, by numbers, by a function, by its corners and cut, from its drawing in red to the thing sawn through, and a body set out along a curve; five outlines crossed with six ways; six words of a call turned one at a time; the cases that are hard, a mitre, a tight bend and a chain among them; and every body with its points, its triangles and its volume, held against a rule from its drawing |
| `along_a_curve.py` | which way is up on a line in space, on a model coaster whose rails, ties, bents, banner and train are all set along one closed curve, the train as fast as its height gives it: the line carried, held upright and banked, with what each does to a rider; how far a bend is leaned, and what about; even distances against even steps, in ties and in lettered cloth; five sections along four curves, each one call; things dealt along a curve by count and by spacing, gates each rolled further than the last with a dart flying through them, and a track that is laid as it is watched; the ride from the front car, the line drawn over its picture by `curves.project`, and where that is parted; and where a curve gives: a pipe in a bend too tight for it, upright on a line that stands on end, what is left over round a closed line, and a circle given by a few points |
| `shapeworks_lab.py` | four words that make a thing, an outline, a rule, a body and a surface, none of which is told of the others: a bench of two frames with what hangs in them, a domed lid, a medal and its die, a salver, a star of an order and an escutcheon, each over its four words; one piece whose words change one at a time; every outline in every body, every body in every surface and three outlines under every rule; a chequer laid on four bodies by millimetres and by shares; a limb cut through at each kind of edge, with what of it mirrors a panel in red; enamel, gilding and bronze a step at a time; and twelve cases that are hard |
| `control_surfaces.py` | a lighting designer's model box, six silks in a wind, a wash with a strobe, eight footlights and a spot that follows a figure, steered by an OSC desk, a pad controller and two lighting consoles, which another program plays, and which stand before it as they say they stand, with three tubes that hold what they were answered: the function whose words say what moves each value, and who moved it last; eight ways to take a message, each drawn over time; two hands on one value by three rules, on four kinds of control; for each device all that came on its wire, what went back and the lines that answer it; one pad on four wires of which three fail; any value by any control; and the box again with one word of its wiring changed |
| `phone_sky.py` | a wall of kites that a roomful of strangers flies, each from their own phone: a hand is given a form, a dye and a crest that nobody else has, and a share of the wind; three phones that wear the page they are handed, the middle one to be pressed; what a finger says and what becomes of it where it is lost; five states of the air crossed with four ways to take a message, for a value and again for an event; one loud hand among many by four ways to count; who is here, silent and gone, and the wall when nobody is; how late a kite is and what every phone is told; the wall with one word changed, one message drawn four ways, and the shortest page that would do; an audience that is not there plays first |
| `wardnet_live.py` | the wall of a watched network that nothing inside it drives: twelve wards on a plan, their lines, the alarms with what each waits for, the log, and what does not add up or could not be read, all from another program through four doors, a port, a line, a browser and a file, late, twice, out of order or never on purpose; a row is acknowledged by a press, and a tape under the wall stands in any moment again; every message from when it was made to when it was heard; six ways to keep a reading crossed with six ways it arrives; any kind by any door, and how each door stands; the states of an alarm with what moves it from one to the next; the same night with one word changed; and the messages beside the answers their senders are given |
| `forces.py` | one wind over a harbour, which a wall, washing on a line, the spray of a wave, a rope and a flock each show in their own way and at their own delay, with the last seconds of it kept on the face of the quay, and what is near the pointer drawn to it or pushed away: every force of `sigil.physics` on every body, one more at a time; what a wind is, by the speed that things in it come to; the three weights of a flock, what one bird sees and a rule of one's own; how far a cloth gives by its weave and its passes; a fountain by the ages of its drops; balls that a noise places beside rings that a force draws after them; what the length of a step does; and one flock over five grounds that are not cleared |
| `growth.py` | five rules by which things grow, each with what other numbers make of it and what it makes broken: a seed head by its angle, a tenth of a degree to either side, and leaves up a stem; plants and lines that fill a square, words rewritten and read by a turtle whose memory is laid beside it; circles that grow in any wall until they touch, then pressed flat, beside discs that are only dropped; two substances that spread and react, on a map of their two numbers that is pressed, on hides by their size and along a lip that lays down a shell; and shells by how much a turn widens and how far it climbs, with the squares that each add the two before; at the head four of them stand on one table and grow by the clock; and last the curves that a rule draws and nothing grows, swings, dying swings, roses and circles that roll |
| `page_layout.py` | a report on 58 units that is taken through one to six columns while each piece on it finds its place, and then put under strain, half as wide, in German, with a value missing and on a dark field; four sizes of type on one baseline; every way to share a room, on few things, many and unequal ones, with the gaps it came to; how much each of a row grows and shrinks, summed; what is placed out of the flow, by its containing block or none; twelve cards by the programme, filled, sheared and on a baseline; and every piece of `sigil.kit` over its call |
| `text_paints.py` | paints that follow the type: the unit square of an ink ruled over a wordmark at four sizes, what one line of a word, a paragraph and a long run gets of it, and eight ramps and fields bare, on a word and on body type |
| `outlines.py` | things that are die-cut, and what of each keeps its size when it is made larger: a sheet of labels that is cut again as it grows; the steel that cuts them; a stamp, a ticket, a tag and a balloon at four sizes and made larger four ways; a count of whole teeth, and a tail that points; a picture cut into nine, its edges stretched or come again; six words for a corner that are places on one number, mixed and moved; a second line round a thing four ways; outlines graded between two others; boxes too small for what they were asked; and every outline of `sigil.shapes` over its call |
| `plots.py` | forty-three worlds from one table, each choice of a plot beside what it gets wrong: their days against their distances, on even scales that turn into logarithmic ones; every scale with the question it answers and the same data on one that answers another; every mark crossed with every sort of data; one row told five ways, and a share to be guessed by dragging; four sets with one summary; axes as they narrow, a gap, a limit with a cause and a bar whose nought is owed; and the table itself, asked in SQL and in Python |
| `stroke_atlas.py` | one cover of a book tooled in nothing but strokes, its corner ten times as large and the order it was laid in; what a stroke is, a list of layers of which one kind takes away; a rack of fillets, seen end on; any stroke on any line, with how many repeats it came to; a count made to come out whole along a side and round a ring; what of the way round a frame is drawn, and what counts as a corner; who passes over whom, by five rules, and any stroke woven; shapes filled with lines; the lines an element has of its own, border, outline and stroke, each on the thing that wants it; and a sign in light by night |
| `resource_hub.py` | a hub of the sketch's own asked for three files before and after they are written anew and after `poll()`, with what it holds at each step; and a picture on the network asked for under three policies, kept beforehand and not, each with the way its answer came |
| `surface_layers.py` | things that are layers on one table: a lacquered jar and a drop of candy paint whose coats each stop a step short of the last, a tray whose red is worn through to its black, a tumbler of ruby over clear glass, a leaf whose veins are a second sheet, a jade disc and a candle; the first two cut through and built up a coat at a time; five grounds crossed with six coats; three pairs laid both ways round, and then told to one material, which has an order of its own; four amounts from little to much, the colour of a coat, a film, flakes and tracing paper; four things that light goes into, with one lamp before, behind and within them; nine words of a material, each on a thing beside the same thing without it; and a table of what is done by hand |
| `surface_lobes.py` | what a finish sends back and which way: a car door, a record, a spun pan, a satin ribbon, a velvet curtain, a peach, a soap bubble and an exhaust pipe under a lamp that swings, each finished on a part of it and bare beside, and under each the lobe of the ringed spot, worked out from the numbers of its material; how a lobe is read; the whole of one as a solid, for six finishes; the renderer read point by point against the formulas, and nine balls in an even white room; a board tipped away until it mirrors, a film by its thickness and the slant, and the record put together from its four drawings; a house number in steel, bare, brushed one way and brushed along its own outline; eight finishes crossed with five forms; and pebbles dry, coated, wet and half dipped |
| `surface_lab.py` | ten things a maker would name on one table, crackled celadon, lacquer with gold laid on, bronze under verdigris, iron from the forge, heat-blued steel, hammered copper, turned aluminium, polished steel, blasted glass and cut velvet, that differ only by what one kind of surface is told, in a studio whose one list of panels makes both the lamps and the panorama that the smooth bodies mirror; each over the drawings it was told and its call, the bronze built up a word at a time, two of them in this light and in a light with no size, eight words turned one at a time along a row, the table again with one thing changed, and the studio unrolled with what the camera sees marked on it |
| `ceramic_glaze.py` | what glass on clay looks like by how deep it lies: nine named pots on one table, a copper red that has lost its colour at the lip, wood ash that ran, crystals of zinc, two celadons, hare's fur, a Jun, a Shino and a honey bowl turned over, each of which runs down its walls, thins over an edge, stops in a roll over the foot and pools, with its colour worked out at every place from that depth, a recipe and the clay under it; one jar a layer at a time, and after 0, 3, 8 and 45 minutes, cut through; eight glazes crossed with six forms, each with its recipe, over the library's own glass of one thickness; what the air of the kiln and the clay change; a firing of a day on its curve, with six cups drawn out of it and one still in the heat; how a glaze cracks, each crack stopped square on an older one and the joints counted; six flaws close to and cut through; six numbers turned one at a time; and a bottle and a jar in six lights |
| `metal_linework.py` | any line in any plating and any section, each a body with a cut end: on a bench a circuit board, a silver brooch, the guard of a sword and six lengths of wire, under a light that swings; the nine ways a line is held, in ink over the same line lit; five lines crossed with six platings, each over its crown laid out straight and how much of its way is lit; five sections crossed with five finishes; what happened to one line as one drawing of three causes, and the words of its surface that read it; how bright a ring of each metal is by the way it runs; a joint of solder by the angle at which it wets; the hard cases, a crossing, a tight bend, an end, a narrow gap; and the board again with one word changed |
| `metal_instrument.py` | metal by the list of what was done to it: a level meter that nobody makes, milled, blasted, dyed, chamfered, engraved and filled, with a needle, two knobs, lamps and a readout that follow what is played, and eight labels that follow the places they name; one corner of its case an operation at a time, and with two of them changed about; six cuts crossed with six finishes, each with how dark and how bright its middle is, read off the picture; seven widths of an edge; the bright fan on a turned face, which stays toward the lamp as the knob turns, and five knurls; words cut by a tool that has a width, printed, cut and filled; the meter bare, under glass, with a window to mirror and from aside, with the needle against what was played; gaps, screws and corners; all of it drawn apart into fourteen numbered parts; and the whole again with one thing changed |
| `carved_marks.py` | one letter by what is done along its edge and in what: a cutter's bench under a lamp that swings, with an inscription in limestone whose last line is at seven stages from the brush to the red lead, a gilt number in slate, a bronze plaque, a die and the silver struck by it, a seal under celadon, an enamelled medal and a stencil that lays its letter on a card, all read out of how far each place is from an outline; eight works on one R, each cut through and with a number for what it does; the R lit from eight sides, and a cut that stands up once it is upside down; six heights of the lamp and four angles of the V, with how much of the far wall is lit; six works crossed with six matters; six marks; the seven maps that one depth tells; a glaze and an enamel that have a top and a bottom; an edge as it wears; what five tools leave; and a relief that is only lit beside a cut that goes down |
| `painted_fields.py` | a panel of a wheat field painted by one list of passes, each stroke of which finds what it lies on, under a lamp that swings over it: its first coats stop a step apart down to bare oak, its old varnish is cleaned from one window, and a piece is lost; the list drawn and numbered, with a cut through the paint; seven paints crossed with five tools, each measured; a blue and a yellow that meet in six ways; one stroke from stiff to flowing and from full to starved; one place under six lamps, ultraviolet and X-rays among them, and at four ages; the twelve amounts the surface is told; and the panel again with one thing changed |
| `environment_maps.py` | six places worked out as light, a dried lake, a room, a yard, a quay at dusk, a street at night and a studio, each on one sheet round seven things from a chrome ball to a glass of tea: the lake with its sheet unrolled and what is lost of it if the sun stays on; any place over any surface, each with how bright and how one-sided it is, worked out and read back; one studio drawn by five makers, and what each maker is good for; a sheet from six faces, from a chrome ball and from an angular map; white made to stand for more and more light, until nothing else is left; the ground laid a step at a time and the walls of a room stood up; metal from smooth to dull over a sheet blurred as far; and eight words said of a place, three values each |
| `soft_boxes.py` | any light over any surface: a head, a steel flask, a satin bottle, a glass one, a lacquered pot and a velvet cushion under a small soft box that goes round them, beside the same set from a ladder with its six lamps; seven lights, each with its face and its housing, crossed with seven finishes, the mark each leaves and the edge of its shadow measured; one box near and far; its size as an angle; slats and flags before it; a face under six portrait lights, with what the eye mirrors of four; glass by a bright field, a dark one and from the side; what gels add and what they cost; and the set again with one word changed |
| `glass_forms.py` | any glass on any body before any page: a reading lens, a tumbler with a rod broken at the water, a flask, a paperweight, a ball, a stopper and a prism on a table before a page lit from behind that goes by, under a wet pane, with their shades and the light they gather swinging as the sun does; the light is followed through each body from surface to surface, and eight figures say what glass does to it, each over a cut; one body in three fields, so that its edge is dark, bright or both; eight glasses on eight bodies, with the glass that the library has by itself under them; four of the bodies before paper, HTML, a program and a scene; five words of that glass, one turned at a time; and the angle past which no light gets out |
| `compute_variant.py` | a maple that loses its leaves over a moss garden, live, with a post for each five hundred that are down: every part is one body at many places, a rule asked of each place picks some of them, and what it picks is drawn otherwise; the leaves placed, in the frame and seen, the last counted from the picture; how a place is made, a word at a time; five rules crossed with five surfaces, each cell over how bright what it picked became; six things done with those picked, held out and their shadow alone among them; four sources of places crossed with four bodies; the leaves swept by a gust that a program on the graphics device works out, held to the same rule in NumPy; the garden in flat colours that number its parts and tell its depth, with two pictures made from those; what a maker is caught out by, in pairs; and the garden again with one word changed |
| `paragraph_setting.py` | where the white of a line goes: two pages of William Morris in one measure, a proof filled line by line and a revise weighed as a whole, with what each line had to spare drawn where it went and a map of the cost at every measure; where a line ends, and what may break; who pays for a straight edge, and in what order; what holds a hyphen back, and what is kept whole; how far a measure moves before the paragraph is another; leading, a step two columns keep, and where a few lines stand in a deep frame; what tells one paragraph from the next; tab stops and leaders; and marks let out past the edge, with the way a line is read |
| `marked_text.py` | the last page of the Origin of Species with every change of its later editions marked on it, while a fern uncoils through the lines and the measure is drawn in and out or dragged by a ruler: every highlight, ring, brace, number, insertion and note asks the text where its phrase is, and so follows it; what a text answers, the boxes of a range, every line, the place of a word, where it stopped and how tall it would be; one phrase under eight marks, whole, over a line, over a column and parted by the coil; three notes that take no room and three that make it, by a slip in the line, a band beside every line and a block with its drop, with a table of the depths; eight notes that crowd, kept apart; bars and strokes that come with their words, a box that opens to the height of its words, and a ring that has the colour its card has come to; and the readings of six editions, each with the line it stands on now |
| `mesh_codecs.py` | a stone in five files: a broken Greek palmette put together from a `.glb`, an `.obj`, an `.stl` and two `.ply`, one of them points alone, each written by the sketch and read back; what each kind keeps, all that is in the file beside what is read of it; one file as it is read, brought to a length, turned up, stood, dressed and sawn, and by how far two faces turn before there is an edge between them; a volute with fewer and fewer triangles, and with a drawing of what went; the same numbers as digits and as bytes; points before they are a surface; a stone painted in another program, with the colours that are left in its file; and what goes wrong, each case beside the picture it gives |
| `brushes.py` | one pear and one jug in one light, drawn stroke by stroke beside the list they are drawn from: the pear in sixteen tools, each meeting a paper of its own hills in its own way, with how much a pass hides; five things a hand does, each by nine settings of a brush, and which of the crossings are real tools; eight tips, a page of elements among them, by no grain, a grain on the tip and a grain in the paper; a tree of elements put down like a stamp, moved by a pen and laid by a brush, and a tree made for every stamp from one function; ten ways to cover a jug with a hole in its handle, in ten tools; five covers over one another in both orders; five lines through ten fields, moving; light on a dark ground, where strokes add; paint thick enough to be lit; and a sheet that is drawn on with the pointer and keeps what is drawn |
| `path_booleans.py` | what a workshop does to an outline, each operation as something that is cut: a sheet of brass with its parts going down in turn into the openings they left, and what of it is part, dust and skeleton; a lock cut open with a key that turns it and two that do not; the bits of two keys under each of four words; a tool that has a width; a dovetail and its room; gears cut by a rolled rack; a stencil and its bridges; a bodice with an amount of cloth for each side; edges pinked, scalloped, torn and rolled; which edge is whose; a pocket cleared in passes; a gasket as a list of steps, in two orders; and every job on every thing, each asked whether it still does what it is for |
| `cascade.py` | how a look that is said above a text comes down to it: one article in five voices, each a stylesheet over the one that all share, with what each may leave unsaid, and other texts in the same voices; a part that is pressed, with who states each of its words and who takes it, and which of two rules is obeyed; a harbour that a second stylesheet turns to night and back, with what goes over in time and what at once, and what is drawn again; and the same article as HTML and CSS, with a drawing and a lit clock in its flow, laid under the tree, driven, and asked what each of the two understands |
| `shaders.py` | one function asked at every pixel: a sundial above the sea through a day, all of it one program, whose hour lines and whose shadow are worked out apart and agree; one pixel followed through it line by line, in true numbers; where it is asked, by three rulers, at four sizes and densities; a whole day across one picture; what it is told, one word changed at a time, and three programs over three sets of values; a number looked up in a table of colours, one of them swapped live; brass let into stone by a mask, constant, a ramp, turned round or stretched; one program’s answer read by another, which lights it, and what is lost on the way; where the numbers lie, byte by byte, in each of the 120 orders of five values; and what the compiler refuses, in its own words, and what it lets by |
| `sticker_collection.py` | six moving stickers on a wall of black, white and pink that no edge can hide on, a GIF, an AVIF, three WebPs and a WebM with alpha: five lie bare while each in turn is printed on a sheet, cut a little outside its own alpha, freed of its waste and lifted by a corner round a cylinder, over the strip of its frames, each as long as it is held, and a few pixels of its edge |
| `float_planes.py` | what a file of light holds: a church with a rose window a hundred times brighter than paper, kept in one OpenEXR file of eleven named planes and all drawn out of it, two prints on one sheet with a meter that lies on it; what bytes would hold of it at nine exposures; the light kept four ways and asked for more and for less; the file read a row at a time, with its row under each plane; a plane given to the picture as mist, as focus, as a lamp and as another glass, and to a slab as its colour, its metal, its roughness, its glow and its relief; one sum done on the light and on the picture of it; the picture through five formats and back, and by a table of 64 colours that Pillow makes, with what each costs and loses; and the same file as Blender lays it out, taken for a picture and read as it is meant |
| `type_specimen.py` | a specimen of one face carried in a file beside the sketch, from the letter outward: how a letter is made, and one that is only bars; the white between two, by the face and by the outlines, every pair in one field, and where measuring does harm; thirteen axes, which of them move the line, and a grade that runs along a word and moves nothing; five cuts brought to one height; figures, small capitals, raised forms, every form a face holds, and case by language; lines with letters, each line in each style, where it stands, what it lets through and whose it is; and where the face ends, a weight, a slant and a narrowness made up, the families that stand in for the writing of the world, one character in four countries, and what whole pixels leave of a letter |
| `python_market_tape.py` | live data from two ordinary Python libraries, replayed from a recording: bitcoin's newest price across the page over its last trades by price and by size, a list of the newest, how many come each second, Chicago's temperature and wind, and each source over the lines that read it |
| `flower_moon.py` | a crescent of gold vines, curling tendrils and flowers. A hidden weighted Voronoi diagram guides the sweep of the vines and gives each petal room to open |
| `p5_fractal_garden.py` | a night garden on dark water: six trunks that fork seven times round one seed head, breathing, each limb a bundle of threads, with blossoms that open as the ink's current passes, pollen and ripples |
| `python_botanical_study.py` | a botanical painter's field sheet, made while it is watched: a leaf taken with the dividers, a sprig of ten leaves drawn in pencil on a branch of charcoal and noted in colour numbers, a card of six cakes with a tick at every strength the numbers ask for, then seven leaves painted from their numbers in washes that bleed, dry with a dark edge and add up where they lie over one another, and three rubbed with a dry stick that touches only the hills of the paper; berries, one of them cut across, and at the foot each stage alone |
| `text_on_path.py` | type on a ring, an arc and a spiral, each over its path pulled straight with a mark for every letter: placed by a share of the length, set off, flipped, stood along the radius and fitted; and a ladder of angles against the exact tangent, with the pixels that differ in red |
| `japanese_page.py` | two pages of a magazine set by all the rules of a Japanese column at once, characters landing in the order they are read, a grid laid over them by the pointer, and then each rule by itself: how a character stands, upright, turned or two across; what may not open or close a column, who pays for it, and how a cut column says so; the room between two characters; readings, marks of stress, lines at the side and a note in the margin; columns that part round a shape, by its outline or its box, on one side or both; a note in two small lines within its column, cut at every place it may be; and what moves once a column is set, a number let out past its square and a text that comes in a character or a column at a time, a line at its side standing first |
| `ruby_kenten.py` | readings and sesame marks beside Japanese columns, as a forme of metal type and as the page pulled from it, one drawing in the mirror of a fold: a reading for each character, one for a compound, one that stays whole at a column's end and one that parts there, pencilled out, set sort by sort, locked up in wood, inked and printed, with the room each column takes written in in points |
| `zellige.py` | a dado of cut and glazed tile: three panels of woven eight-fold strapwork, each built from one contact angle that its frieze says and a drawing under it sets out, laid again piece by piece every few seconds |
| `armillary.py` | a brass sky above a walnut table, its zodiac turning around a painted Earth beside a print of Apian's dragon. Drag to look through the rings or press N to carry the Moon to the next node |
| `spell_sphere.py` | the seven wanderers in a sphere of gold wire and blue light above an engraved plate. A spark visits the planets in the order of the days. Drag to orbit or press S to see the seven-pointed star |
| `borges_well.py` | the endless library of a tale by Jorge Luis Borges, straight down its well: painted iron floors that stand up one by one on rings ruled to the point under the eye, with a volume whose leaves the wind holds apart and one of the dead in his linen falling past a red line, a card going down it beside them that says how deep they are, and on the boards the rule and what it comes to |
| `borges_survey.py` | one floor of the same library as an engraved map: cut in copper the wrong way round, inked, printed, mounted in twelve squares on linen and coloured by brush, over which a man plots his way room after room and letters it in a pen hand of his own, always on the one print, his old walks fading and every tenth named in the margin, until his figures have him in a row that no door leads to; then it is folded away on the table as the next is brought |
| `borges_plate.py` | a row of rooms of the same library cut through, and in a roundel their well seen straight down, all running to one point: drawn line by line on smoked copper, as wide as the lamps leave each place dark and the wrong way round, then bitten, inked with a dabber, wiped by hand and printed, and the sheet turned over; the four measures of its setting-out stand at the ends of their lines, the corners were never finished, and the number in pencil says which print it is of how many |
| `borges_volume.py` | one volume of the same library open on a slate desk, with the rooms of its row out of focus behind it, one within another: its quires come down over their cords and throw up its back while the section of it is chalked beside them, the pages light each other in the fold, a reading stone is carried to the one word the reader knows, and the leaves go over as paper of that thickness bends; the pointer takes the stone, turns a leaf either way or asks for another volume, and the number of all the books, worked out to its last figure, runs off its reel over the edge |
| `rota_draconis.py` | a dragon on a turning paper wheel above a town that darkens at eclipse. Click a phase in the illuminated margin, drag the Moon, press E or L for an eclipse, or press S to turn the wheel over and pick one of 223 new moons. The blackletter font travels in the adjacent `rota_draconis/` folder |
| `penrose_paving.py` | a Penrose paving in limestone and slate, chalked, sawn and laid sett by sett through six cuts, its matching rules let in as strips of brass and steel that mirror the sky, its clouds, the trees at the head and the building at the foot, under a sun that crosses; an iron drain and a kerb bound it, and at the foot a slate threshold, its slabs cut by the same golden ratio and laid one to a cut, carries the register, the name in brass and a measure of brass and steel, over a step that throws its shadow on the flags below |
| `cosmati.py` | the Great Pavement at Westminster as it is laid: lines struck on the mortar, then every slab, roundel, small stone and brass letter in its turn, along one band that loops five roundels over and under itself inside a turned square, rubbed down, walked on until some of it is gone and mended, and crossed by the light of a window; beside it a black slab with the setting-out, the quarries and how many stones each gave, and the age of the world that the verses add up to |
| `kumiko_asanoha.py` | a transom of kumiko, the hemp leaf on a square grid, joined strip by strip by daylight: a frame of keyaki, uprights and rails notched into one another and seven leaves of hinoki to a cell, each cut to its place; paper is pasted behind it, the day goes and a lamp low behind the paper lights every strip by its depth; under it lies the board it is planned on, with the rod that carries each upright, one cell at twice the size that is taken apart, the steel square, the blocks for the three angles and what has to be cut |
| `black_watch.py` | the Government tartan woven on a hand loom seen from above: a shuttle goes through the open shed, the reed beats each pick home, and every thread has the colour that the count gives its number, so that three colours cross to make six; red linen marks the threads the pattern turns about, and the warp of the next of five shade cards comes down tied to the end of the last; beside it a page of a pattern book holds the draft, painted as those picks go in, the crossings, the cards and ten claims worked out from the threads, and under it lie the cuttings and the count of the Campbell of Argyll |
| `shahnameh_folio.py` | a page of the Shahnameh made while it is watched, the first fire kept as a feast: the threads of a ruling board press furrows into a leaf flecked with gold, sixteen half-lines are written from right to left, the picture is drawn in red and laid one pigment at a time over the whole page, then gilded, and finished with the fine brush from the rocks in to the faces round the fire; a lamp passes over it that the gold answers, and a slip under it gives the setting-out, the measure of the pen, one face in four states and how often each pigment was laid |
| `chevreul_circle.py` | the colour circle of 1864 as its printer pulls it on a leaf of India paper: seventy-two hues, each worked out as bites of acid on a yellow, a red and a blue plate, printed over one another through aquatint grain and held to their places by two needles, with a fourth plate for the rims, the tints and the letters, and nine more circles whose inks thin as their black deepens |
| `chladni_tab1.py` | the first plate of Chladni's sound figures, 1787: discs of brass are strewn with sand, or bowls filled with water, and bowed at the corner of a table while each figure is cut in copper beside them, the wrong way round; the plate is inked and wiped, a sheet is pulled from it and turned, and the discs are rung again beside the print; a sheet of notes has the curves that say how far each star reaches, the tones on a stave and a table of them, all from the equation of a round plate with a free edge |
| `minard_1869.py` | Minard's map of Napoleon's Russian campaign as the lithograph it is, set out while it is watched: a pencil marks the widths ahead of the army, a flat red from a stone of its own grows to Moscow and a black band comes back, each as wide as its men in millimetres of the sheet, over the shaded curve of the cold, with the title and legend in a ronde written letter by letter with a broad pen |
| `voyager_instruction_plate.py` | the cover of the Voyager record in scrubbed gold on black cloth, and a sheet that reads it: the plate is scrubbed, varnished, set out, opened line by line, bitten and washed, every number on it counted in two digits from the time a hydrogen atom takes to change its state, and its map from fourteen pulsars; then the lamp goes to what the sheet reads, the unit, the groove, the picture and the place, each worked out there in figures |
| `hitman_verlet.py` | the dead man of a game of 2000 and the paper that says how he falls: sixteen particles and 24 sticks shot, blown over a ridge and dragged through a tiled room, with a towel and plants by the same method and the solver's own lines drawn over them; one step opened round by round with how far each stick is out; and a printed sheet of the method whose wrong signs a reader corrects in red ballpoint |
| `world_hud.py` | a fight in a voxel valley under the game's status display: country worn by rain into ridges and a river, its blocks loaded chunk by chunk, a troll and a hero who trade blows by one clock, the blade leaving its light behind it, and over them flat pixels on dark glass, with bars, a belt, finds, names and a map that turns the way he looks; now and then the developers' display shows how all of it is cut and set out |
| `passive_tree.py` | the passive skill screen of a game with its making set out round it on one sheet: 4,469 skills grown from six gates, and thirteen numbered figures, each with its number at the place of the screen that it explains, that show how the tree is grown, divided, set out, pictured and struck, how its ring is plaited and painted, how the nearest way to a skill is searched for, and what each point of a build has bought until all is given back |
| `twoadvanced_v4.py` | the front page of a studio in 2003 as the movie it was: maroon plate and teal glass that fly in as outlines, load, turn to plate and are typed, a harbour at night whose pods and gate stand again in the water, a navigator that shuts the window with slats and opens it on the same harbour from another place, and along the foot the timeline of the movie itself with its playhead, beside a plan of the stage |
| `spacejam_1996.py` | the page of a film in the browser and on the desktop of 1996, a pixel to a pixel and in 216 colours: its planets stand where a table of five columns puts them, its pictures are GIFs that come down a modem's line four at a time and are shown as far as their bytes unpack, and beside it are the source with that table, what was asked for and when it came, and one file opened; then the table's border is drawn |
| `interface_gloss.py` | one invented program about the tide open six times over moving water, in candy gel, brushed metal, glass, moulded plastic, a translucent shell and the gloss of the web: the same buttons, ticks, sliders, tabs and fields in each, worked by the pointer and the keys, their shine from a few lamps that are named once, so that a window dragged under them keeps the light where it was; among them one music player open in six skins of the sketch's own, steel, lit plastic, a chequer of cut pixels, walnut and brass, resin and phosphor, all on one skeleton of 275 by 116 pixels and all running one program in step, where a skin is twelve small pictures and two lists of colours cut by rectangles that never move, and a press on a name changes the paint and nothing else; under them two of the skins laid open as their files with every rectangle drawn and the window put together a piece at a time, and the gel, the metal and the glass taken apart a layer at a time, each layer with what causes it |
| `severance_macrodata.py` | a desk of Macrodata Refinement: a cream and navy terminal, keys in two blues with their letters let in and a ball that rolls as far as the pointer goes, round a tube whose beam draws a file of 242 digits; seven of them swell, are fenced and fly to a bin, which opens and counts them by weight, and the bin and the file are as full as that makes them |
| `daemon_console.py` | a perimeter watch on a colour terminal of 80 columns and 25 lines, its letters out of a character generator drawn dot by dot: the log scrolls a scan line at a time between two margins, and a row arrives as its severity has it, on every other scan line first, typed, risen from the foot of its cells or slammed down in double width, while commands are typed at a prompt and answered; tab stops, a ruler of the columns and a line that tells where the cursor is stay on the screen, which three guns draw on the glass of a tube |
| `lantern_room.py` | a dark room with six lamps from one list: a pierced brass lantern that throws stars on the walls, a paper globe, a storm lantern, a signal lamp whose beam shows in the air, the moon through a window and a spot on white plaster; the same list as a lighting plot and a schedule, and the shades by day; the room by each lamp alone and those pictures added; one body left out of the shadows of one lamp, or of all, or with nothing in its way; a lantern of four coloured glasses; five shades over four sizes of flame, one lamp at five distances from a wall, and three coloured lanterns whose slides lay a tartan bow on a screen and a chessman's shadows in colours; what a wall gives back, and air from clear to fog; one flame that reaches four words; and the room again with one thing changed |
| `flipbook_fire.py` | two iron fire baskets in the dark, played from one sheet of 64 pictures of a flame that was solved in a box of air, in the colours of its heat: the left fire blends two cells, each carried along its motion, the right one stands on a cell and jumps, and the light on the stones is that of the pixels that are playing; the eye goes round to where the flames are seen to be flat cards; under them lies the sheet, with where each fire and each spark is on it |
| `python_flipbook_fire.py` | pictures that are data, each made in the sketch: two fires in iron bowls played from one sheet of 64 cells, the left mixing the two cells it is between, the right standing on one and jumping, with a lamp in each as strong as the cell that plays; a sheet of numbers that shows what chooses a cell, the clock, one number or a number for each copy; three sheets in four channels of a surface on a card, a panel, a ball and a box; and a mask taken apart into its three greys, one of them carried along three maps with no seam, over the three operators whole |

## What stands where the C++ tree's libraries stood

The C++ libraries under `apps/spell-circle-canvas/src` remain the record
of what was learnt. This tree keeps their ideas where they proved out
and drops their machinery:

| Idea | Here |
| --- | --- |
| a drawing recorded as a comparable value, replayed by a CPU and a GPU executor | `sigil-picture` |
| paragraphs as values, per-glyph positions an author can move | `sigil-text` |
| a retained tree reconciled by key, then position | `sigil.elements` over `sigil-layout`; for web content, `sigil.page` over `sigil-page` |
| a page as the material of a lit surface | `sigil.world` over `sigil-world` |
| passes, feedback and shader effects over finished frames | `sigil.compositor` over `sigil-compositor` |
| another program's picture as a texture a sketch draws with | `sigil.guest` over `sigil-syphon` |
| a video's frame as a function of the sketch's time | `sigil.video` over `sigil-video` |
| motion as functions of time on the caller's clock | `sigil.motion` |
| a value that knows what reads it, so that a change reaches only that | `sigil.signals`, followed by the elements of `sigil.elements` |
| one sketch contract, hosted live, headless and against plates | `sigil.sketch`, `sigil.session`, `sigil.live`, `sigil.plates` |
| resource access and image meaning | Python's own libraries, through `sigil.io` |

## Known limits of the whole

- The live hosts are a browser preview over a local socket, a file that
  is rewritten each frame, a Syphon publication on a Mac, and a window
  (`hosts/window`), a program that `watch` opens at a terminal where it was built and that follows a sketch over the same socket. The
  preview and the file show pixels, so a frame they show is read back
  from the device; the window is sent pixels too wherever it cannot read
  the publication.
- In a sketch that is a class, pointer and key input are the state of a frame,
  `self.context.pointer`, and call no function of what they are over. A sketch asks
  what is at a point of its elements and, where it is a function, of its scenes;
  nothing answers that of a page the browser engine lays out, or of a scene a class
  renders in a world.
- A folder of parts beside a sketch, `sketches/arms_function/` beside `sketches/arms_function.py`,
  hides the sketch from `import`: with `sketches/` on Python's path `import arms_function` is
  the folder, which has the parts and no sketch. The one name was meant to be of the sketch,
  whose parts are its own. A test should assert that no folder in `sketches/` has the name of
  a file there. Until then a script that wants the sketch says `sigil.load("sketches/arms_function.py")`.
- A sheet that prints `guest.width` as code is told by `python/tests/test_sketches.py` that the
  name leads to nothing. The test reads what is before the dot as the module of the package of that
  name, and `guest` is also what a sketch calls the `Guest` it holds. It was meant to take
  the names that such a value has as well, as it does for `frame`. A test should assert that
  `guest.publishing`, `guest.publication`, `guest.width` and `guest.height` are found and that
  `guest.wide` is not. Until then print the name of the attribute alone, as
  `sketches/import_native.py` does.
- What `set_up.py` runs on Windows, and the lines for Windows above, are written from
  what the build does elsewhere, and have been run on no Windows machine.
- `assets/fonts/install.py` refuses to run on Windows, so the tests that name an
  instrument family fail there until the fonts are installed by hand. It was meant to
  install them as it does elsewhere: a copy in `%LOCALAPPDATA%\Microsoft\Windows\Fonts`,
  a value of the registry for each under
  `HKEY_CURRENT_USER\Software\Microsoft\Windows NT\CurrentVersion\Fonts` that holds its path,
  and word to the session that there is a new font. A test should assert that a program
  started afterwards answers true to `sigil.text.installed("Sigil Instrument Sans")`, and
  false after `--remove`.
- Audio and capture devices are not adapted yet, and a video written of a
  sketch has no sound.
