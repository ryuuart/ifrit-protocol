# The `sigil` package

Sketches drawn, typeset, laid out, lit and composited from Python.

Everything an author writes with is in this package and is Python: a graphics,
elements, scenes, compositions, motion, the sketch contract, the session
that runs one, live reload, the prompt, plates. Under it `sigil._native`
holds the Rust primitives, one thin class each. This file is the canon
for the package; every dotted `sigil.` name it spells is checked against
the package by `tests/test_readme.py`.

## The pages

- [A sketch](docs/sketch/sketch.md)
- [A sketch that is a function](docs/sketch/function.md)
- [Where a thing is, and what it touches](docs/sketch/measuring.md)
- [What a thing hears](docs/sketch/events.md)
- [Drawing: `sigil.draw`](docs/drawing.md)
- [Text: `sigil.text`](docs/text.md)
- [The glyphs of a text: `sigil.glyphs`](docs/glyphs.md)
- [Pages: `sigil.page`](docs/pages.md)
- [Values that change: `sigil.signals`](docs/signals.md)
- [Components: `sigil.elements`](docs/elements/elements.md)
- [How an element is painted](docs/elements/painting.md)
- [A text among elements](docs/elements/text.md)
- [The tree: `sigil.elements.Tree`](docs/elements/tree.md)
- [Painting steps, layouts and kinds of your own](docs/elements/extending.md)
- [An element over time](docs/elements/over-time.md)
- [The house's pieces: `sigil.kit`](docs/kit.md)
- [Plots: `sigil.plot`](docs/plots.md)
- [Worlds: `sigil.world`](docs/worlds.md)
- [A scene in a sketch that is a function](docs/scenes.md)
- [Solids: `sigil.solids`](docs/solids.md)
- [Curves in space: `sigil.curves`](docs/curves-in-space.md)
- [Composition: `sigil.compositor`](docs/composition.md)
- [A video file: `sigil.video`](docs/video.md)
- [Another program's picture: `sigil.guest`](docs/guest-pictures.md)
- [Messages from outside: `sigil.feed`](docs/messages.md)
- [Arranging: `sigil.arrange`](docs/arranging.md)
- [Scales: `sigil.scales`](docs/scales.md)
- [Motion: `sigil.motion`](docs/motion.md)
- [Points under forces: `sigil.physics`](docs/forces.md)
- [Shapes: `sigil.shapes`](docs/shapes.md)
- [Brushes: `sigil.brush`](docs/brushes.md)
- [Paths made of paths: `sigil.paths`](docs/compound-paths.md)
- [Curves and wires: `sigil.route`](docs/routes.md)
- [Fills: `sigil.fills`](docs/fills.md)
- [A drawing as a surface: `sigil.surface`](docs/surfaces.md)
- [A sheet that is finished: `sigil.finishing`](docs/finishing.md)
- [Filters: `sigil.filters`](docs/filters.md)
- [Masks and tiles: `sigil.masks`, `sigil.fills`](docs/masks.md)
- [Running one: `sigil.session`](docs/running.md)
- [Testing a sketch: `sigil.testing`](docs/testing.md)
- [Live: `sigil.live`, `sigil.prompt`](docs/live.md)
- [The sketchbook: `sigil.sketchbook`](docs/sketchbook.md)
- [Plates: `sigil.plates`](docs/plates.md)
- [Data in and out: `sigil.io`](docs/data.md)
- [The command line](docs/command-line.md)
- [Known limits](docs/known-limits.md)
