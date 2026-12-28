# The `sigil` package

Sketches drawn, typeset, laid out, lit and composited from Python.

Everything an author writes with is in this package and is Python: a graphics,
elements, scenes, compositions, motion, the sketch contract, the session
that runs one, live reload, the prompt, plates. Under it `sigil._native`
holds the Rust primitives, one thin class each. This file and the pages
under `docs/` are the canon for the package; every dotted `sigil.` name they
spell is checked against the package by `tests/test_readme.py`.

This file is the way in: a first sketch, how it is run, and which page tells of
what.

## A first sketch

A sketch is a class or a function under `@sketch`. A function takes no argument
and returns the one element that fills the frame. Its body runs once. It makes
the elements and the functions that belong to them, and from then on only what
follows something that changed runs again:

```python
from math import sin

from sigil import Graphics, sketch, use_time
from sigil.elements import box, canvas, text

@sketch(size=(640, 360))
def hello():
    time = use_time()

    def swing(pen: Graphics):
        pen.no_stroke()
        pen.fill("#efb87e")
        pen.circle(pen.width / 2 + 140 * sin(time()), 60, 30)

    return box(
        text("Hello", font_size=32),
        canvas(swing, height=120),
        background="#101820", color="#e6edf3", padding=40, gap=16,
    )
```

`use_time()` answers the time on the sketch's clock as a live value: `time()` is
another in every frame, so the canvas, which reads it, is drawn in every frame.
[A sketch that is a function](docs/sketch/function.md) goes on from here.

## Running it

With the sketch in a file `hello.py`:

```sh
python -m sigil watch hello.py                    # show it, and read it again at each save
python -m sigil render hello.py -o hello.png      # a still
python -m sigil render hello.py -o hello.mp4      # a video
python -m sigil info                              # what this machine has for a sketch, and what is missing
```

`python -m sigil --help` says where to begin. From Python the same is
`sigil.render("hello.py", time=2.0)`. In a clone
`uv run set_up.py`, from `sigil/`, builds all of it, the window that `watch` opens
included; [`sigil/README.md`](../README.md) tells the rest of how the package is built
and installed.

## The pages

### A sketch, and what reaches it

| Page | Module | What is in it |
| --- | --- | --- |
| [A sketch](docs/sketch/sketch.md) | `sigil.sketch` | the class and its lifecycle, the settings of `@sketch`, `self.context`, a description, what else `draw` shows, time and input |
| [A sketch that is a function](docs/sketch/function.md) | `sigil.component` | what runs when, things that are assigned to, `use_frame`, rows, `effect`, `on_mount`, `error_boundary`, how a mistake is told |
| [Where a thing is, and what it touches](docs/sketch/measuring.md) | `sigil.elements` | `bounds`, `shape`, `intersects`, `use_bounds`, where words stand and what a style has come to |
| [What a thing hears](docs/sketch/events.md) | `sigil.events` | clicks, drags, the pointer and the keys, `:hover`, in a page and in a scene |
| [Values that change](docs/signals.md) | `sigil.signals` | `signal`, `computed`, `Readable`, `untrack`, and reading them on the thread of the sketch |
| [Messages from outside](docs/messages.md) | `sigil.feed` | what a controller, another program or a server sends: addresses, sources of your own, what a save does to them |

### Elements

| Page | Module | What is in it |
| --- | --- | --- |
| [Components](docs/elements/elements.md) | `sigil.elements` | what an element declares: layout, paint and type, lengths, rules and their selectors, variables |
| [How an element is painted](docs/elements/painting.md) | `sigil.elements` | borders, outlines and strokes, backgrounds, shadows, corners and shapes, filters, masks, transforms |
| [A text among elements](docs/elements/text.md) | `sigil.elements` | strings and spans, how a text is broken, floats, columns, text that flows from one element to the next |
| [The tree](docs/elements/tree.md) | `sigil.elements` | what is kept from frame to frame and what is drawn anew, `find`, `measure`, `placed.set` |
| [Painting steps, layouts and kinds of your own](docs/elements/extending.md) | `sigil.elements` | `paint=` and its steps, a layout by another rule, a kind of element, `canvas` |
| [An element over time](docs/elements/over-time.md) | `sigil.elements` | `transition`, entering and leaving, signals as values and children, conditions, `each` and `when` |
| [The house's pieces](docs/kit.md) | `sigil.kit` | a stage, sections, figures, charts, listings and a studio in one look, and how it is restyled |
| [Plots](docs/plots.md) | `sigil.plot` | data drawn by two scales: lines, bars, axes, rules, and drawings to measure |

### Drawing and type

| Page | Module | What is in it |
| --- | --- | --- |
| [Drawing](docs/drawing.md) | `sigil.draw` | a `Graphics` and its verbs, thousands of marks in one call, gradients, paths, transforms |
| [Text](docs/text.md) | `sigil.text` | a text set into glyphs: spans, flows, columns, vertical text, ruby, faces, line breaking, fonts |
| [The glyphs of a text](docs/glyphs.md) | `sigil.glyphs` | a text parted into letters, words or lines, each moved by itself |
| [Shapes](docs/shapes.md) | `sigil.shapes` | the paths CSS names and the ones it has no word for, and rounding any of them |
| [Paths made of paths](docs/compound-paths.md) | `sigil.paths` | areas united and cut, lines moved sideways, corners, weaving, crossings |
| [Curves and wires](docs/routes.md) | `sigil.route` | a smooth curve through points, and a line from one box to another |
| [Arranging](docs/arranging.md) | `sigil.arrange` | where a run of things goes: along a path, in a grid, round a ring |
| [Brushes](docs/brushes.md) | `sigil.brush` | natural media along a path, the hand that draws it, bands, hatching and washes |
| [Fills](docs/fills.md) | `sigil.fills` | patterns, noise, grain, and colours laid by how far a shape is |

### Numbers and time

| Page | Module | What is in it |
| --- | --- | --- |
| [Motion](docs/motion.md) | `sigil.motion` | functions of time: tweens, springs, staggers, easings, chance; and `sigil.color`, which mixes colours |
| [Scales](docs/scales.md) | `sigil.scales` | a value of the data carried to a place or a colour, and the ticks between |
| [Points under forces](docs/forces.md) | `sigil.physics` | particles, a flock, a rope and a cloth, stepped over arrays |

### In space

| Page | Module | What is in it |
| --- | --- | --- |
| [Worlds](docs/worlds.md) | `sigil.world` | shapes, materials and their layers, lights and their shadows, surroundings |
| [A scene in a sketch that is a function](docs/scenes.md) | `sigil.world` | `scene(...)` as an element, bodies that are assigned to, where they are and what a ray meets |
| [Solids](docs/solids.md) | `sigil.solids` | a mesh from a path or from numbers, or read from a file |
| [Curves in space](docs/curves-in-space.md) | `sigil.curves` | a curve through points in space, places along it, and tubes and bands swept round it |
| [A drawing as a surface](docs/surfaces.md) | `sigil.surface` | relief and the other maps of a material, made from the drawing it wears |
| [A sheet that is finished](docs/finishing.md) | `sigil.finishing` | ink, foil, leaf, varnish and embossing on paper |

### Pictures, joined and brought in

| Page | Module | What is in it |
| --- | --- | --- |
| [Composition](docs/composition.md) | `sigil.compositor` | layers, shaders, the frame before, and a composition as a paint |
| [Filters](docs/filters.md) | `sigil.filters` | a drawing in, a drawing out: blurs, colour, displacement and the rest |
| [Masks and tiles](docs/masks.md) | `sigil.masks`, `sigil.fills` | a drawing shown where another lets it, a drawing repeated, a part of an image |
| [A video file](docs/video.md) | `sigil.video` | a file's frames by their time, and frames written as a file |
| [Another program's picture](docs/guest-pictures.md) | `sigil.guest` | what a program on the same machine publishes, as a picture |
| [Pages](docs/pages.md) | `sigil.page` | a document in HTML's elements and CSS, laid out by the page engine |
| [Data in and out](docs/data.md) | `sigil.io` | images read and written, arrays, where a relative path starts, two pictures compared |

### Running and keeping

| Page | Module | What is in it |
| --- | --- | --- |
| [Running one](docs/running.md) | `sigil.session` | stills, sessions, targets, a part of a sketch, videos and clips |
| [Testing a sketch](docs/testing.md) | `sigil.testing` | a component run in a test, found by its words, clicked and looked at |
| [Live](docs/live.md) | `sigil.live`, `sigil.prompt` | `watch` and `repl`, what a save runs again and what goes on, windows and browsers |
| [The sketchbook](docs/sketchbook.md) | `sigil.sketchbook` | sketches kept by name |
| [Plates](docs/plates.md) | `sigil.plates` | a sketch checked against its still |
| [The command line](docs/command-line.md) | `sigil.cli` | every command and its options |
| [Known limits](docs/known-limits.md) |  | what belongs to no one page |

## Where the limits are written

What the package does not do, or does otherwise than it was meant to, is
written down with what to do until then. A limit of one
subject is at the end of its page, under *Known limits*, and one that belongs to
several is in [Known limits](docs/known-limits.md). A defect that is found and not
mended is written down in the same place.
