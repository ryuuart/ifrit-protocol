# Sigil, in Rust and Python

Sigil draws pages, typesets them and puts them on lit surfaces, live. This
tree is that written as a small set of Rust primitives and one Python
package. **Python is the language sketches are written in: it holds the
authoring vocabulary and builds the description of a frame.** Rust does
the work: rasterising, shaping, layout, GPU composition and 3D
rendering, in crates that know nothing of Python and nothing of each
other's authoring concerns.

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

- **`python/README.md`** is the canon for authoring: the sketch contract,
  every module of the package, the command line.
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

To work on the tree, `./setup.sh` does the steps below in one run and
`./setup.sh --help` says what it takes. By hand, from this directory:

```sh
python3 -m venv .venv
.venv/bin/pip install maturin pytest pyright numpy pillow
.venv/bin/maturin develop            # builds crates/sigil-python into the venv, for everyday work
.venv/bin/maturin develop --release  # the same, optimised: build this before measuring speed
(cd engines/blitz && cargo build --release)   # the page engine, built apart
(cd hosts/window && cargo build --release)    # the window that `watch` opens, built apart; optional
.venv/bin/python assets/fonts/install.py   # installs the tests' fonts for this user
.venv/bin/python -m pytest           # the Python package's tests
cargo test --workspace               # the primitives' tests
.venv/bin/python python/benches/elements.py   # what a frame of sigil.elements costs, stage by stage; needs the release build
.venv/bin/python -m sigil info       # what this machine draws with
```

`maturin develop` installs the package in place, so editing a `.py` file
needs no rebuild; editing a crate does. Tests that need a graphics device
skip themselves on a machine without one (Python) or when `SIGIL_NO_GPU`
is set (Rust). A software Vulkan such as llvmpipe is a device.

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
directory on Linux and macOS, and `--remove` deletes them again.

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
`sketches/pipeline.py` is this rule as a sketch.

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
piece does not do. A sketch from the C++ catalogue that needs one of
those is reproduced within the limit, and the limit is the work queue.

**The catalogue is the measure.** Every sketch under
`apps/grimoire/sketches` is to be drawable here, and `PARITY.md` counts
how far that is. A pass that changes what can be drawn moves the rows it
touches in the same commit, and a sketch written here that draws what one
of the catalogue's drew is entered there.

Comments and documentation follow the repository's conventions: they
describe the code beside them, cite nothing, carry no measurements and no
history. A Python block in a README that begins with its imports and goes
on at the margin is a whole program, and `python/tests/test_readme.py`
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
.venv/bin/python -m sigil render sketches/plaque.py -o plaque.png
.venv/bin/python -m sigil render sketches/shadow_play.py -o shadows.mp4   # its duration, as a video
.venv/bin/python -m sigil render sketches/shadow_play.py -o shadows.webp --width 480 --max-size 2MB   # as a clip to share
.venv/bin/python -m sigil render sketches/foil_paragraphs.py -o sheet.png --region 40,160,1360,900   # a part of it
.venv/bin/python -m sigil watch sketches/hello_page.py     # live, reloads on save: in a window once hosts/window is built
.venv/bin/python -m sigil watch sketches/hello_page.py --no-window   # the same at an address for a browser
uv run --no-sync sigil watch sketches/hello_page.py        # with uv, which finds .venv by itself; --no-sync leaves it as it was built
.venv/bin/python -m sigil repl sketches/bounce.py             # live, with a prompt inside it
```

A sketch is a class under `@sketch`, whose `draw` is asked for every frame, or
a function, whose body runs once. A class that draws only with verbs draws on
the canvas the session lends and returns nothing; one that shows a page or a
world holds it and returns it.

| Sketch | What it shows |
| --- | --- |
| `hello.py` | the lent canvas: a circle and a greeting, the smallest sketch |
| `hello_function.py` | the same circle and greeting as a function: elements made once, and a canvas drawn in every frame because it reads the time |
| `turning_function.py` | a scene as an element: one component called twice for two rounded cubes that turn under a soft light, one of them as large as a value that follows the time, on a page that lays a scale and the zero of each dial where the scene shows the ground, and reads each cube's turns and size back in dials, a chart and a table |
| `finishes_function.py` | one board that is a plane with one material and wears eight drawings: metal brushed round, a rippled lacquer, a film that grows thicker across, and a word varnished in the black of its ground, seen where a lamp that goes to and fro is mirrored; and seven figures, each word of a surface or a light beside the picture without it: a body that casts or takes no shadow, surroundings weighed for what is scattered and what is mirrored, a coat, brushing, a film, glass that splits colours, a disc of light |
| `foil_function.py` | gold foil on paper, and nine other finishes of a printer and a gilder, each a few numbers of one material on one sheet: a card held over a table and turned before a lamp that goes to and fro, its sun stamped, gilded over red clay and ringed with embossed petals, its moon a foil under a clear film in rings of varnish, so that metal flashes and paper does not; the lines that lay foil on a word, whole; and one die filled ten ways, with a table of the amount each finish has in each drawing the sheet wears, and figures of the grain that foil breaks on, leaf from the clay up, a die and its counter in section, and a clear film |
| `foil_paragraphs.py` | paragraphs in gold foil: one sheet held before a long low lamp that goes up and down, so that its lines flash one after another and the paper does not, its lead in foil on a solid of dark ink, with a paragraph each in foil, ink and shell gold, a sentence in varnish, one left out of the solid, an initial in burnished leaf and a line pressed with no ink, all set by the text engine and printed by the colour they state; the lines that set a paragraph in foil, whole; type from 72 points to 4.5 on a smooth and a rough sheet; one paragraph printed four ways; and close to, the bite of a letter, the hairlines that go first and the counters that close |
| `arms_function.py` | a balanced drafting lamp of two double arms, each part held by the one before it, nine deep from the clamp to the bulb: it lights a live drawing of itself, is lifted out of its clamp and is led across to a bracket on the wall while its light stays where it was; and under it who holds whom, as frames in frames with what the scene answers of each, the arms without their second rod, what each joint adds, three turns held in three groups beside the same three told to one, all that it reaches as a body cut open and by what stops it, the springs that hold it up, five ways to give it to another holder, a camera, a pencil and a reading glass at its end, and every word of a holder by what it holds |
| `ray_function.py` | what is under a point of the page: in every frame the scene answers the bodies on that line of sight, hidden ones too, and the page rings the nearest on its own surface, colours it, lists them all with how far off each is and which way it faces, and charts the distance; the pointer moves the point |
| `press_function.py` | the first example of React Three Fiber: a component printed on the page as it is written, called twice for two cubes that turn, the one under the pointer pink, each grown by a click and shrunk by another, beside the list of what heard the last move and the last click, from the cube out to the page |
| `hello_cards.py` | three cards, a wave the pen draws every frame and a number that counts, on one page |
| `bounce.py` | data made in `setup`, moved a fixed step at a time in `update`, a click read as `just_pressed` |
| `alpha_ground.py` | a turning ring over a transparent frame, for another program to composite |
| `guest.py` | whatever another program publishes through Syphon, fitted in the frame, and a line of text while nothing is published |
| `import_native.py` | ten makers of pictures, each handed as itself to the one slot a surface has for its colour: a tree, a page of HTML, a pen, a scene, a program, a stack, an array, another sketch, a film it writes for itself and another program on this machine, a card in its place until that publishes; two side by side in one room, all of them by turns on one screen and each on five other bodies, with the road each comes to the graphics device by, and one road, for a texture that another engine holds, which is closed; then one picture in six other slots, at three densities and under three readings of its alpha |
| `text_flow.py` | a paragraph set every frame round a drifting disc, a line along the disc's rim, a title stroked on from its outlines |
| `text_columns.py` | one hyphenated, indented text through three columns and round a ring that crosses two of them, a balanced heading, an ellipsis where the page ends |
| `hello_page.py` | a page handed its tree in `draw`: cards laid out by CSS, entering on a tween |
| `hello_elements.py` | Sigil's own elements: cards laid out as boxes, each moved between layout and paint |
| `collisions_function.py` | pieces of several shapes that drift and turn as a function has them, each asked where it is seen and what it touches: red while two outlines overlap, what they share drawn in black and what only their boxes share hatched, a count of the pairs touching, a table of all the pairs, the meetings of the last seconds as bars, and a ring round the front one under a point that travels; a piece that is pressed goes with the pointer until it is let go |
| `rows_function.py` | a list whose rows come, go and change places by the clock, each a component that runs once, turns its own mark and rests on its way out |
| `fold_function.py` | two lists that fold open and shut and say so where they are empty, their rows numbered by the place they have, with equal tracks, and one whose component raises while the others go on |
| `effects_function.py` | a pretend line opened by its address and closed as that changes, a level that says so once as it is crossed, a rule as wide as the title it was measured by as the page was mounted, and a log of all that was done |
| `meters_function.py` | four meters that move by themselves, one of which fails and gives way to a fallback that names the error and offers to try again, while the others go on |
| `departures_function.py` | a board of departures fed by messages from a thread of the sketch's own, each a row that comes as it is heard and goes as others follow, with how many were heard and how many missed; one in a hundred cannot be read and costs itself alone, and the thread is told the time by the frames, so the picture is the same at every run |
| `listeners_function.py` | one feed that three components listen to, one of which leaves and is back later, counting from none |
| `tracks_function.py` | a list of tracks that grows as it plays, to be edited while it does: a save keeps every track there is; the one under the pointer is lit by a rule for `:hover` |
| `day_and_night.py` | one signal lays a second stylesheet over a page and takes it away: the background fades, the sun becomes a moon and moves over, the words change at once |
| `elements_specimen.py` | every paint declaration of an element on one sheet: the box, shadows, transforms, blends, gradients laid against the box, an image's fit, text shadows, spans |
| `shapes.py` | an element's shape and the steps that paint it: a star taken apart into its shadow, its fill, a hatch of the sketch's own and its border; three ways to say an outline; a path and a function of the box's size measured in three boxes; one step handed another shape; and a word cut to its circle |
| `page_of_time.py` | the whole tree as a function of time, handed to the page every frame |
| `document.py` | one document tree in two voices it inherits from a stylesheet |
| `kit_specimen.py` | six arrangements worked out in Python on one specimen sheet |
| `data_garden.py` | a table read with `csv`, ranked and plotted on canvases inside a page |
| `entrances.py` | staggered entrances on tweens, and a cursor a CSS transition carries |
| `timeline.py` | a title sequence on one timeline of labels, tweens and cues |
| `springs.py` | springs stepped by the session's clock, and oscillators read from it |
| `page_stamps.py` | pages painted once and placed on the canvas like shapes, one stamped along a line as a brush tip |
| `numpy_bridge.py` | arrays from NumPy drawn whole: a field as one path, a reaction stepped once a step as one image |
| `afterglow.py` | a composition: feedback of the frame before, a blur, a WGSL lens |
| `liquid_glass.py` | three shaders over two graphics: a field of lines, glass that bends it, filaments |
| `bloom_specimen.py` | a bloom built from shader passes over a graphics a cell, laid out by a page |
| `world_study.py` | three forms made in Python, lit by a rig, a page laid over |
| `plaque.py` | three pages worn by a world as colour, height and metal: raised copper lettering on a lit slab |
| `card_flip.py` | an element in depth, as a plane of a scene that wears it and is as large as it is: a card, a letter, a paragraph, a stencil and a running dial, each turned over, folded into a cube, hung on a hinge and stood in a rank, seen from one distance in units of the page; each turn and push alone, with the edges it makes measured; the distance drawn from above and seen from three eyes; a point of the page followed onto the element behind it; and six faces told by how far off they are |
| `scene_surfaces.py` | any page on any body: the desk of a bulletin about the sky, a live map, a board, a clock and a tape worn by its furniture, all from the sun of one day and one hour that is pressed, as the eye goes round it; the stand to scale and from eight sides; five pages crossed with eight bodies, each with how far it is stretched; what lies flat and what cannot; how many times a page goes round before its type is right; displays and prints in four halls, with the contrast that is left; what a polished desk shows and what a screen lights; pages with two sides; the lights of a screen from near and far; a room painted over two panels that holds from one place; and a press on a bowed face found again on its page |
| `pipeline.py` | a graphics worn by a world, the world shown as a figure in a page, the page stacked over the canvas |
| `signals.py` | every easing and signal of `sigil.motion`, plotted |
| `arrangements.py` | marks set round a ring, along a curve and in cells by `sigil.arrange` |
| `kit_pieces.py` | the house's pieces: a stage, a section, a comparison of figures, and one level in every piece that shows a value, a chart among them |
| `stock_materials.py` | every fill in the stock, each over the call that made it, with one red line that goes down all the swatches at once and under each what the fill answers along it, as a strip of colours and as a line that is high where they are light: noise built up octave by octave, tiles with how often they come round and how much of them is inked, distances from an outline as a circle that just touches a star, ramps, rings and rays; and two that are not in stock, a halftone that swells and a ripple, each beside the two fills it is made of |
| `wires_function.py` | a patched synthesiser whose panels are held out, turned, taken away and dragged while every cord stays in its jack and hangs by its own length, its patch worked out as it stands: a ball that comes to rest, and with one plug elsewhere a tap, a card in spokes and corn in a pan; then a box turned, leaned and round, held by its bounds, by its outline and by a jack made of two marks, with how far each misses; four kinds of wire by three ways to say their ends; a cord nearer and farther than it is long; the tangle drawn again by what feeds what; what ten of the jacks carry; and cords to panels that change places, go under a lid, hang in a turned holder or stand in a room |
| `glyph_effects.py` | a line of text per effect of `sigil.glyphs`, each caught in mid-flight |
| `filters.py` | one badge under every filter of `sigil.filters` |
| `masks_and_tiles.py` | a picture masked by a word and by a gradient, a tile repeated each way, a region cut from a sheet |
| `mesh_generators.py` | seven ways to make a mesh, on a table of what is made by them: a chair leg, a bottle and its cap, a tap with its plug on a chain, a spiral stair, chessmen on a board, an egg that stands and a soap; each way, pushed, turned, carried, carried and changing, lofted, by numbers and cut, from its drawing in red to the thing sawn through, and a body set out along a curve; five outlines crossed with six ways; six words of a call turned one at a time; the cases that are hard, a mitre, a tight bend and a chain among them; and every body with its points, its triangles and its volume, held against a rule from its drawing |
| `shapeworks_lab.py` | four words that make a thing, an outline, a rule, a body and a surface, none of which is told of the others: a bench of two frames with what hangs in them, a domed lid, a medal and its die, a salver, a star of an order and an escutcheon, each over its four words; one piece whose words change one at a time; every outline in every body, every body in every surface and three outlines under every rule; a chequer laid on four bodies by millimetres and by shares; a limb cut through at each kind of edge, with what of it mirrors a panel in red; enamel, gilding and bronze a step at a time; and twelve cases that are hard |
| `feed_sky.py` | a sky of drifting bands that comes as a message by three doors, a port, a region of shared memory and a file, and a fourth door whose bytes are shown as they are; another program, which the sketch starts and tells the time, sends to all but the file; beside each stand the call that opened it, what the feed says of itself, a mark for every message as it came and the numbers in it; one sky in twelve comes without its colours, which the port refuses and the region has drawn white |
| `control_surfaces.py` | a lighting designer's model box, six silks in a wind, a wash with a strobe, eight footlights and a spot that follows a figure, steered by an OSC desk, a pad controller and two lighting consoles, which another program plays, and which stand before it as they say they stand, with three tubes that hold what they were answered: the function whose words say what moves each value, and who moved it last; eight ways to take a message, each drawn over time; two hands on one value by three rules, on four kinds of control; for each device all that came on its wire, what went back and the lines that answer it; one pad on four wires of which three fail; any value by any control; and the box again with one word of its wiring changed |
| `phone_sky.py` | a wall of kites that a roomful of strangers flies, each from their own phone: a hand is given a form, a dye and a crest that nobody else has, and a share of the wind; three phones that wear the page they are handed, the middle one to be pressed; what a finger says and what becomes of it where it is lost; five states of the air crossed with four ways to take a message, for a value and again for an event; one loud hand among many by four ways to count; who is here, silent and gone, and the wall when nobody is; how late a kite is and what every phone is told; the wall with one word changed, one message drawn four ways, and the shortest page that would do; an audience that is not there plays first |
| `wardnet_live.py` | the wall of a watched network that nothing inside it drives: twelve wards on a plan, their lines, the alarms with what each waits for, the log, and what does not add up or could not be read, all from another program through four doors, a port, a line, a browser and a file, late, twice, out of order or never on purpose; a row is acknowledged by a press, and a tape under the wall stands in any moment again; every message from when it was made to when it was heard; six ways to keep a reading crossed with six ways it arrives; any kind by any door, and how each door stands; the states of an alarm with what moves it from one to the next; the same night with one word changed; and the messages beside the answers their senders are given |
| `flock.py` | a flock, a fountain and a cloth: points under forces, stepped from a seed |
| `routers_straight.py` | six wires joining the same two boxes, a chord, an elbow, an arc and runs through stops: over one another on a grid with the length of each, then one by one with the setting each goes by measured in red and three variations of it |
| `python_kit_pieces.py` | instruments built from the kit: a plot, a legend, meters, a ticker, a console, a panel |
| `flocking.py` | three flocks, each led by one of separation, alignment and cohesion |
| `noise_sheet.py` | noise against chance: a curve, a map and a walk |
| `sdf_star.py` | one distance field of a star dressed as a glow, a shadow and a border |
| `blur_falloff.py` | a blur whose strength a map decides, by four falloffs |
| `matte_luma.py` | one matte read by its coverage and by its brightness |
| `fibonacci.py` | a phyllotaxis and the spiral of squares |
| `grid_layouts.py` | the same twelve cards placed four ways: Gerstner's programme of 58 units stepping through its six divisions, a filled grid, a sheared stack and a baseline rhythm, each with the measure it goes by drawn and numbered |
| `text_paints.py` | paints that follow the type: the unit square of an ink ruled over a wordmark at four sizes, what one line of a word, a paragraph and a long run gets of it, and eight ramps and fields bare, on a word and on body type |
| `flow_fields.py` | one field of angles read four ways |
| `nine_slice.py` | a frame cut in nine that keeps its corners at any size |
| `plots.py` | a line over its area, bars on names and a scatter on a log axis, each one plot of layers |
| `strokes.py` | borders by side and style, outlines, and strokes with caps, joins and dashes, part of the way round |
| `stroke_atlas.py` | an atlas of strokes set as a type founder's specimen of rules and borders, each a list of layers over the words that made it: twenty rules that meet in one point, strokes along one bend, round rings and up to a tight turn, fields of lines and dots, frames whose sides each take a whole number of repeats with a piece of its own at each corner, and light by night; with how broad each is and how many repeats it came to, one of each section always being made again |
| `layout_rules.py` | boxes placed out of the flow by their containing block, and texts stood on one baseline |
| `repeats.py` | gradients that repeat and reflect, an image as a pattern, and hard pixels |
| `resource_hub.py` | a hub of the sketch's own asked for three files before and after they are written anew and after `poll()`, with what it holds at each step; and a picture on the network asked for under three policies, kept beforehand and not, each with the way its answer came |
| `border_weave.py` | a rule round a chamfered plaque five ways: whole, at the corners, between them, doubled, and on a circle, which has no corner; one corner enlarged with its measures, the five laid out straight, and the corner rule at other reaches and on other outlines |
| `data_scales.py` | eleven scales, each drawn as the curve it makes of its domain |
| `data_sources.py` | one table of cities asked three questions, as bars |
| `python_instrument_board.py` | three readings and an envelope of bars that enter on a stagger |
| `surface_layers.py` | things that are layers on one table: a lacquered jar and a drop of candy paint whose coats each stop a step short of the last, a tray whose red is worn through to its black, a tumbler of ruby over clear glass, a leaf whose veins are a second sheet, a jade disc and a candle; the first two cut through and built up a coat at a time; five grounds crossed with six coats; three pairs laid both ways round, and then told to one material, which has an order of its own; four amounts from little to much, the colour of a coat, a film, flakes and tracing paper; four things that light goes into, with one lamp before, behind and within them; nine words of a material, each on a thing beside the same thing without it; and a table of what is done by hand |
| `surface_lobes.py` | what a finish sends back and which way: a car door, a record, a spun pan, a satin ribbon, a velvet curtain, a peach, a soap bubble and an exhaust pipe under a lamp that swings, each finished on a part of it and bare beside, and under each the lobe of the ringed spot, worked out from the numbers of its material; how a lobe is read; the whole of one as a solid, for six finishes; the renderer read point by point against the formulas, and nine balls in an even white room; a board tipped away until it mirrors, a film by its thickness and the slant, and the record put together from its four drawings; eight finishes crossed with five forms; and pebbles dry, coated, wet and half dipped |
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
| `shadow_play.py` | bodies on a floor under a spot and a lamp, casting shadows |
| `paint_boxes.py` | which box a paint is stretched over: an element, its subtree, each glyph, the canvas |
| `text_wrap.py` | one passage set by four ways of wrapping and four of justifying |
| `document_styles.py` | one article in two voices, each from a stylesheet of its own |
| `presence.py` | elements that enter, leave and change by transitions |
| `flowing_text_function.py` | the same words asked how they are set: a marker behind phrases as a stone drifts through them and in columns, a number and a rule for each line, a box that opens to the height of its words, and a ring and an ink that follow the colour a card has come to |
| `instances.py` | ten thousand marks from one call on the pen, and a cloud of bodies in a world |
| `mesh_codecs.py` | a ring written as PLY in text and in bytes, points with named properties and a Houdini group, each beside what its file holds and as it is read back |
| `element_doors.py` | filters, a backdrop filter, masks, corner shapes and a motion path declared on elements |
| `brush_engine_atlas.py` | what a brush is made of and laid on: the ten tools in stock and seven made of them, at one pass and at six, with how much of the paper each pass hides; seven fields that turn every step of an outline, and the wash laid in what one makes of it; a square with a hole massed in swung strokes with a hatch over it in one line, and covered in eight other ways; and a tip and a paper made of two pictures, a shape and a grain, along one arc that is written while the passes are laid |
| `brush_live_tutorial.py` | any brush along any line through any field: six short scenes played one after another in a window, each beside its row and the body that draws it, and held by a click; ten fields that each bend straight runs, a curve, a ring and a letter; every tool on the outline of a letter with a hole, its hatch, its fill and its wash, with how much of the paper each hides; and six of the scenes with one word changed |
| `brush_botanical_study.py` | any outline under any stack of covers in any pigment: a sprig of ten leaves and seven berries painted from a list as its branch grows, some in washes that run past the edge and some rubbed and hatched dry; one stack taken apart a cover at a time; and five outlines, a letter among them, under each of six covers and three stacks, with how much of the paper each hides and how much lies outside the line |
| `path_booleans.py` | what a workshop does to an outline, each operation as something that is cut: a sheet of brass with its parts going down in turn into the openings they left, and what of it is part, dust and skeleton; a lock cut open with a key that turns it and two that do not; the bits of two keys under each of four words; a tool that has a width; a dovetail and its room; gears cut by a rolled rack; a stencil and its bridges; a bodice with an amount of cloth for each side; edges pinked, scalloped, torn and rolled; which edge is whose; a pocket cleared in passes; a gasket as a list of steps, in two orders; and every job on every thing, each asked whether it still does what it is for |
| `cascade.py` | what is inherited: a card's color on its way from ink to red, a chart of that way, the card's parts as a tree with where each value is stated and how far it is taken, variables a nearer element states again, a canvas in the type around it |
| `surface_components.py` | one card on five grounds and contents over the calls that made them, a live ground and a gel that is resized read as they go, and the pill of gel taken apart: its lengths as shares of its height, its seven steps of paint alone and together, and six heights in a row |
| `paint_shelf.py` | a gradient whose focus is off its centre, a sweep between two angles, and a raster of the sketch's own repeated |
| `pattern_sequence.py` | one striped sett as four patterns, moved, turned, enlarged and crossed with itself |
| `noise_shelf.py` | five integer mixers written in the sketch, each shown as a field in two colours |
| `field_shelf.py` | four fields asked about one point at a time, each beside itself with its numbers turned: a halftone, with one dot eight times as large and its radius worked out as it goes down the ramp; a ripple, with an arrow from each point to where in the picture it looks; noise and grain with their channels apart, plotted red against green and measured from their own pixels; then each put to the other's work, to push a grid and to light brown paper, over a noise summed octave by octave and the halftone's program whole |
| `shape_tour.py` | the stock shapes and every way of cutting their corners, each over the call that made it |
| `curve_shelf.py` | ten parametric curves, among them roses, spirals and trochoids, each the shape of an element |
| `python_layer_stack.py` | a stack of compositor layers, one of which erases what is beneath it and one masks |
| `frame_inputs.py` | one table of twelve values as six shader pictures |
| `slang_portable.py` | where the numbers of a program lie, asked of the compiler that compiles it: the call and the program, the type, byte, count and stride of every value as its refusals tell them, one draw written out byte by byte and laid again in each of the 120 orders its five values can be given in, with the holes each order leaves and the same picture out of all of them; four surfaces of one function each; and three programs refused in the compiler's own words |
| `video.py` | one looping video file, written by the sketch, fitted by an element two ways, drawn by a pen at eight times at once and worn by half a drum in a lit scene |
| `video_compose.py` | one hundred leaves of film from five open files, a sky and what lies over it in each of fifty pairs, under a panel where six more lie over one another: dust, thrown paint and a night sky filmed on black are added in light, and a dancer whose file has alpha stands over the sky as he is; a card says which frame each film is at, how many leaves show it and how many frames a second are decoded for all of them |
| `sticker_collection.py` | six moving stickers on a wall of black, white and pink that no edge can hide on, a GIF, an AVIF, three WebPs and a WebM with alpha: five lie bare while each in turn is printed on a sheet, cut a little outside its own alpha, freed of its waste and lifted by a corner round a cylinder, over the strip of its frames, each as long as it is held, and a few pixels of its edge |
| `encode_write.py` | one picture put through PNG, WebP and JPEG and back, over the bytes each took |
| `float_planes.py` | an OpenEXR file of four named planes, written by the sketch and read a line at a time: each plane with the curve of the row being read and that row as it lies in the file, the planes taken as a colour, as a roughness and as a material that glows, radiance of four times white kept in halves and in bytes and then taken down, and the header read alone |
| `cjk_rules.py` | Japanese columns over em-square cells under a house prohibition, a hanging full stop and trimmed brackets, with the room each leaves in ems, and a line at four letter spacings over a ruler |
| `optical_kerning.py` | one headline kerned by its face's table and by its letters' outlines |
| `python_bundled_type.py` | a font file carried beside the sketch and registered by its path: a word in its family beside an installed one, the letters of the word laid bar by bar over a grid of their units, the 43 characters with how many bars each takes, and what is set where the one style it has lacks a weight, a slant or a letter |
| `rich_slot_reserve.py` | a box standing in a line of text and room kept beside every line: six paragraphs with the room made in each, two lines over four times as large with what they measure, how deep a line is for every drop of the box, and a table of the depths |
| `python_type_atelier.py` | what a run of words can carry: one sentence with a span in italic, an object in its line and a range picked out, the width of every word under it; a story through two frames whose measure is drawn in and let out, with a thread to the word the second begins with and a chart of that word for every measure; and a run on a cubic with the turn of each letter plotted |
| `horizontal_flow.py` | lines that part round a star, and a paragraph opened by a large initial |
| `bullets_dropcap.py` | how a paragraph is opened: one passage over the same letter three lines tall, alone, with its first five words in small capitals and with all of it up to the first comma, while somebody edits the copy; the letter drawn large between the lines it stands on, with what its size comes to; the passage round a star that turns; and a list whose numbers stay out in the margin |
| `python_text_fx.py` | a title that decodes, a word that flashes, a tint that sings along a line, letters that drop and squash, and a rolling wave |
| `live_settling.py` | what every frame of a moving measure costs in four runs of one passage, weighed, reused or degraded, over the last frame of each and the ways the passage breaks between its two measures |
| `python_market_tape.py` | live data from two ordinary Python libraries, replayed from a recording: bitcoin's newest price across the page over its last trades by price and by size, a list of the newest, how many come each second, Chicago's temperature and wind, and each source over the lines that read it |
| `decay_step.py` | a held clock, a step count, a decay and three springs, plotted over three seconds |
| `set_stagger.py` | two rows of slabs dropping onto a lit floor, one from the left and one from both edges |
| `l_systems.py` | a curve that fills its panel and a branching tree, each a word rewritten by a rule and walked by a turtle |
| `packing.py` | circles grown until they touch one another or the wall, which is any path |
| `p5_hello.py` | a ball that drags a trail over a ground that is never cleared |
| `p5_mixed_forms.py` | balls adrift on a noise field over a fading trail, with type and a card |
| `p5_fractal_garden.py` | a night garden on dark water: six trunks that fork seven times round one seed head, breathing, each limb a bundle of threads, with blossoms that open as the ink's current passes, pollen and ripples |
| `brush_dynamics.py` | one wave drawn four times, by the pressure, the tilt, the barrel turn and the speed of a stylus |
| `python_botanical_study.py` | a botanical painter's field sheet, made while it is watched: a leaf taken with the dividers, a sprig of ten leaves drawn in pencil on a branch of charcoal and noted in colour numbers, a card of six cakes with a tick at every strength the numbers ask for, then seven leaves painted from their numbers in washes that bleed, dry with a dark edge and add up where they lie over one another, and three rubbed with a dry stick that touches only the hills of the paper; berries, one of them cut across, and at the foot each stage alone |
| `crossing_rule.py` | a star of chords, three rings and a braided plaque, each woven by four rules of who passes over |
| `text_on_path.py` | type on a ring, an arc and a spiral, each over its path pulled straight with a mark for every letter: placed by a share of the length, set off, flipped, stood along the radius and fitted; and a ladder of angles against the exact tangent, with the pixels that differ in red |
| `tategaki.py` | a Japanese paragraph in columns, upright characters, Latin on its side and two-digit numbers set across, settling a character at a time |
| `mawarikomi.py` | Japanese columns that part round a disc and a star into a head and a foot, with how many characters each piece has at the end of its column; the same star taken out as its outline and as its box, any silhouette, one side kept or neither, near and far, small and large, and lines across, with the room no character took in pale red, read from the columns as they were set; and columns cut short, which end in a mark set as the script it ends, upright or turned |
| `ruby_kenten.py` | readings and sesame marks beside Japanese columns, as a forme of metal type and as the page pulled from it, one drawing in the mirror of a fold: a reading for each character, one for a compound, one that stays whole at a column's end and one that parts there, pencilled out, set sort by sort, locked up in wood, inked and printed, with the room each column takes written in in points |
| `warichu_placeholder.py` | a long note set small and cut in two inside the line it interrupts, in room the sentence keeps open for it: the sentence with its note on one line and on two, and what the cut gives back; each of the seven places it may be cut with the lengths of its two lines, in a table and as two curves that cross where the room is least; and the same two calls with one word changed, a line more, another size, face or language, two notes, and down the page |
| `paragraph_sheet.py` | seven controls over a block of text: leading, room between blocks, indents, justification, tab stops, where a frame seats its lines, upright columns |
| `lines_and_forms.py` | lines under, over and through type and whose they are, letters leant, narrowed and thickened by hand, a face's other forms, case, raised spans, and a grade that swells letter by letter |
| `breaks_and_paragraphs.py` | where a word breaks and what holds a hyphen back, what is left of white space, which way a text reads, indents, tab stops and their leaders, lines kept to a step, and justifying within limits |
| `notes_and_initials.py` | readings over characters and words, on either side, spread and leaning over what is beside them, marks of stress, both beside columns, where a layout put them, initials several lines tall, and a font read from its file |
| `cjk_spacing.py` | the room between Chinese and Japanese characters: beside letters and digits, the blank half of a bracket by where on a line it is, a house's own tables of the room and of what hangs, and columns that part round a shape, start beneath a float and go on in rows |
| `annotated_margin.py` | numbers, notes, a rule and meters placed beside a text from the type as it was laid out |
| `elastic_type.py` | two elastic moves run letter by letter and on the whole word, over plots of their keyframes |
| `karaoke_wipe.py` | a sung line whose colour crosses letter by letter while a ball hops word by word |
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
| `severance_macrodata.py` | a desk of Macrodata Refinement: a cream and navy terminal, keys in two blues with their letters let in and a ball that rolls as far as the pointer goes, round a tube whose beam draws a file of 242 digits; seven of them swell, are fenced and fly to a bin, which opens and counts them by weight, and the bin and the file are as full as that makes them |
| `daemon_console.py` | a perimeter watch on a colour terminal of 80 columns and 25 lines, its letters out of a character generator drawn dot by dot: the log scrolls a scan line at a time between two margins, and a row arrives as its severity has it, on every other scan line first, typed, risen from the foot of its cells or slammed down in double width, while commands are typed at a prompt and answered; tab stops, a ruler of the columns and a line that tells where the cursor is stay on the screen, which three guns draw on the glass of a tube |
| `lantern_room.py` | a dark room with six lamps from one list: a pierced brass lantern that throws stars on the walls, a paper globe, a storm lantern, a signal lamp whose beam shows in the air, the moon through a window and a spot on white plaster; the same list as a lighting plot and a schedule, and the shades by day; the room by each lamp alone and those pictures added; a lantern of four coloured glasses; five shades over four sizes of flame, one lamp at five distances from a wall, and three coloured lanterns whose slides lay a tartan bow on a screen and a chessman's shadows in colours; what a wall gives back, and air from clear to fog; one flame that reaches four words; and the room again with one thing changed |
| `material_atlas.py` | one sheet of eight wedges cut into runs by position and by the JSON of two sprite tools, and a run that goes round past its end |
| `flipbook_fire.py` | two iron fire baskets in the dark, played from one sheet of 64 pictures of a flame that was solved in a box of air, in the colours of its heat: the left fire blends two cells, each carried along its motion, the right one stands on a cell and jumps, and the light on the stones is that of the pixels that are playing; the eye goes round to where the flames are seen to be flat cards; under them lies the sheet, with where each fire and each spark is on it |
| `python_flipbook_fire.py` | pictures that are data, each made in the sketch: two fires in iron bowls played from one sheet of 64 cells, the left mixing the two cells it is between, the right standing on one and jumping, with a lamp in each as strong as the cell that plays; a sheet of numbers that shows what chooses a cell, the clock, one number or a number for each copy; three sheets in four channels of a surface on a card, a panel, a ball and a box; and a mask taken apart into its three greys, one of them carried along three maps with no seam, over the three operators whole |

Some of them say what is not so. Each is to be put right in the sketch:

- `flocking.py` prints the three weights of each panel in braces,
  `{3, 0.4, 0.2}`, which is no call. A caption that names code was meant to
  name the call the sketch makes. `python/tests/test_sketches.py` refuses the
  names of another language and those that lead to nothing in this package,
  and sees no braces. It should assert that no text printed as `code` is a
  list in braces.
- `horizontal_flow.py` says that its line "becomes whole", and its passage
  ends beside the star. It was meant to run on beneath. A test should assert
  that the last line of the passage starts below the star's foot and spans
  the whole measure.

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
- The marks of `sketches/rows_function.py` do not turn at the pace of the
  turns counted beside them: it assigns `360 * turns()` to `rotate`, which
  is an angle in radians. They were meant to have turned as often as is
  counted. A test should assert that a mark at a whole number of turns
  stands upright. Its still is another once that is mended.
- A folder of parts beside a sketch, `sketches/arms_function/` beside `sketches/arms_function.py`,
  hides the sketch from `import`: with `sketches/` on Python's path `import arms_function` is
  the folder, which has the parts and no sketch. The one name was meant to be of the sketch,
  whose parts are its own. A test should assert that no folder in `sketches/` has the name of
  a file there. Until then a script that wants the sketch says `sigil.load("sketches/arms_function.py")`.
- Audio and capture devices are not adapted yet, and a video written of a
  sketch has no sound.
