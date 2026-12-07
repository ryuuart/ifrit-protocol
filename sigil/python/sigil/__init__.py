"""Sigil: sketches drawn, typeset, laid out and composited from Python.

The pieces, each a module that stands on its own:

``sigil.draw``
    A pen that records drawing into a picture.
``sigil.text``
    Text set into lines of positioned glyphs.
``sigil.compose``
    Pages described as trees of elements and styled with CSS.
``sigil.compositor``
    How finished surfaces are stacked, blurred, shaded and fed back.
``sigil.motion``
    Easing, springs and keyframes as functions of time.
``sigil.color``, ``sigil.geometry``
    Colours and transforms as values.
``sigil.io``
    Adapters from files, bytes, arrays and Pillow images.
``sigil.sketch``, ``sigil.session``
    What a sketch is, and one being run.

``python -m sigil`` renders a sketch file, watches one and shows it as it
is edited, and opens a prompt inside a running one.
"""

from __future__ import annotations

import os

from . import color, compose, compositor, geometry, io, motion, text
from ._native import (
    Gradient, Image, Path, Picture, compare_images, parse_color, parse_duration, render_cpu,
    set_reporter,
)
from .draw import Pen
from .geometry import Transform
from .loader import load
from .session import Context, Frame, Session, device, has_device
from .sketch import Settings, Sketch, configure, page, sketch

__version__ = "0.1.0"

__all__ = [
    "Context", "Frame", "Gradient", "Image", "Path", "Pen", "Picture", "Session", "Settings",
    "Sketch", "Transform", "color", "compare_images", "compose", "compositor", "configure",
    "device", "geometry", "has_device", "io", "load", "motion", "page", "parse_color",
    "parse_duration", "render", "render_cpu", "set_reporter", "sketch", "text",
]


def render(target: Sketch | str | os.PathLike, at: float | None = None, *, to: str = "auto",
           scale: float | None = None) -> Image:
    """A still of a sketch, given as a :class:`Sketch` or as the path of its file.

    ``at`` is the time on the sketch's clock, the sketch's own
    ``capture_at`` when left out; ``to`` is the render target, as
    :meth:`Frame.render` takes it.
    """
    if not isinstance(target, Sketch):
        target = load(target)
    return Session(target).render(at, to, scale)
