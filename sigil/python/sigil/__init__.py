"""Sigil: sketches drawn, typeset, laid out and composited from Python.

The pieces, each a module that stands on its own:

``sigil.draw``
    A graphics: a surface and the verbs that draw on it.
``sigil.text``
    Text set into lines of positioned glyphs.
``sigil.page``
    Pages described as trees of elements and styled with CSS.
``sigil.elements``
    Sigil's own components: elements laid out in boxes and painted by the drawing verbs.
``sigil.world``
    Lit scenes in three dimensions whose surfaces wear what other makers made.
``sigil.video``
    A video file, played by a sketch's clock, and frames written out as one.
``sigil.guest``
    Another program's picture, read where it is on the graphics device.
``sigil.compositor``
    How what the makers made is stacked, blurred, shaded and fed back.
``sigil.motion``
    Easings, springs, keyframes, waves, envelopes and chance as functions of time.
``sigil.shapes``
    Stock shapes as paths: CSS's basic shapes, stars, sectors, blobs, arrows, spirals.
``sigil.paths``
    Paths made of other paths: united, cut, offset, and woven where they cross.
``sigil.brush``
    A path painted as a stroke of a brush: ink, pencil, charcoal, watercolour.
``sigil.arrange``
    Where a run of things goes: along a path, round a ring, in the cells of a rectangle.
``sigil.route``
    A wire from one box to another or through a run of stops, as a path.
``sigil.scales``
    A value of the data carried to a place: linear, log, power, time, band and point, with round ticks.
``sigil.plot``
    Data drawn as lines, areas, bars and dots against axes, imported on its own.
``sigil.fills``
    Generated fills: stripes, rings, dots, noise, grain, the distance field of a path.
``sigil.glyphs``
    A set text split into glyphs, words or lines, each moved on its own.
``sigil.filters``, ``sigil.masks``
    A drawing filtered in CSS's and SVG's words, and one shown only where another lets it.
``sigil.solids``, ``sigil.surface``
    Meshes from paths and files, and a drawing that states its own relief for a scene's light.
``sigil.curves``
    Curves through points in space: places along one, and a tube or a ribbon that follows it.
``sigil.physics``
    Points under forces and constraints, stepped by the sketch.
``sigil.feed``
    Messages from outside, read without a frame waiting.
``sigil.color``, ``sigil.geometry``
    Colours and transforms as values.
``sigil.io``
    Adapters from files, bytes, arrays and Pillow images.
``sigil.kit``
    The house look: a palette, the pieces of a sheet of specimens, a page's frame, a light rig.
``sigil.sketch``, ``sigil.session``
    What a sketch is, and one being run.
``sigil.live``, ``sigil.prompt``
    A sketch kept running while its file is edited, and a prompt inside it.
``sigil.plates``
    A sketch's still kept beside it, and checked against.
``sigil.sketchbook``
    Sketches kept by name in a folder of the user's.
``sigil.clock``, ``sigil.pointer``, ``sigil.keys``, ``sigil.size``, ``sigil.context``
    What a running sketch is given, each part on its own.

``python -m sigil`` renders a sketch file, watches one and shows it as it
is edited, and opens a prompt inside a running one.
"""

from __future__ import annotations

import os

from . import _native

# An engine library placed beside the extension is found there.
_native.set_page_engine_directory(os.path.dirname(_native.__file__))

from . import (
    arrange, color, compositor, curves, elements, feed, fills, filters, geometry, glyphs, guest, io, kit, masks,
    motion, page, physics, route, scales, shapes, sketchbook, solids, surface, text, video, world,
)
from ._native import (
    Gradient, Image, Path, Pattern, Picture, compare_images, has_page_engine, render_cpu, set_reporter,
)
from .draw import Graphics
from .geometry import Transform
from .session import Frame, Session, device, has_device
from .sketch import Settings, Sketch, as_sketch, declared, sketch

__version__ = "0.1.0"

__all__ = [
    "Frame", "Gradient", "Graphics", "Image", "Path", "Pattern", "Picture", "Session", "Settings",
    "Sketch", "Transform", "arrange", "color", "compare_images", "compositor", "curves", "device", "elements", "feed",
    "fills", "filters", "geometry", "glyphs", "guest", "has_device", "has_page_engine", "io", "kit", "load", "masks",
    "motion", "page", "physics", "render", "render_cpu", "route", "scales", "set_reporter", "shapes", "sketch", "sketchbook",
    "solids", "surface", "text", "video", "world",
]


def load(path):
    """The sketch a file declares, given as the file, as a folder holding a file of its own name, or as
    the name of a sketch the sketchbook keeps. Raises whatever running the file raises."""
    return sketchbook.load(path)


def render(target, time: float | None = None, *, to: str = "auto", pixel_ratio: float | None = None) -> Image:
    """A still of a sketch, given as a declared class or as the path of its file.

    ``time`` is in seconds on the sketch's clock, the sketch's own
    ``capture_at`` when left out; ``to`` is the render target, as
    :meth:`Frame.render` takes it.
    """
    if not declared(target):
        target = load(target)
    return Session(target).render(time, to, pixel_ratio)
