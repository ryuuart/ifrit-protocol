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
``sigil.events``
    What the handler of a thing is given: a press or a move of the pointer, a turn of the wheel, a key.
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
``sigil.finishing``
    Paper that is printed, stamped with foil, gilded, varnished and embossed, imported on its own.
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
``sigil.sketch``, ``sigil.component``, ``sigil.frame``, ``sigil.session``
    What a sketch is, the one run of a function that is one, what that does in every frame, and either being run.
``sigil.live``, ``sigil.prompt``
    A sketch kept running while its file is edited, and a prompt inside it.
``sigil.testing``
    A sketch or a component mounted for a test: found, moved on in time and measured.
``sigil.plates``
    A sketch's still kept beside it, and checked against.
``sigil.sketchbook``
    Sketches kept by name in a folder of the user's.
``sigil.clock``, ``sigil.pointer``, ``sigil.keys``, ``sigil.size``, ``sigil.context``
    What a running sketch is given, each part on its own.

``python -m sigil`` renders a sketch file as a still or a video, watches
one and shows it as it is edited, and opens a prompt inside a running one.
"""

from __future__ import annotations

import os
from collections.abc import Callable

from . import _native, _region
from ._checked import count, number
from ._region import Region

# An engine library placed beside the extension is found there.
_native.set_page_engine_directory(os.path.dirname(_native.__file__))

from . import (
    arrange, color, compositor, curves, elements, feed, fills, filters, geometry, glyphs, guest, io, kit, masks,
    motion, page, physics, route, scales, shapes, sketchbook, solids, surface, text, video, world,
)
from ._native import (
    Gradient, Image, Path, Pattern, Picture, compare_images, has_page_engine, render_cpu, set_reporter,
)
from .component import use_bounds, use_time
from .context import Context
from .draw import Graphics
from .frame import Frame, use_frame
from .geometry import Transform
from .session import Session, device, has_device
from .signals.effects import effect, on_mount
from .signals.owner import on_cleanup
from .sketch import Settings, Sketch, as_sketch, declared, sketch

__version__ = "0.1.0"

__all__ = [
    "Context", "Frame", "Gradient", "Graphics", "Image", "Path", "Pattern", "Picture", "Session", "Settings",
    "Sketch", "Transform", "arrange", "color", "compare_images", "compositor", "curves", "device", "effect", "elements", "feed",
    "fills", "filters", "geometry", "glyphs", "guest", "has_device", "has_page_engine", "io", "kit", "load", "masks",
    "motion", "on_cleanup", "on_mount", "page", "physics", "render", "render_cpu", "render_video", "route", "scales", "set_reporter", "shapes", "sketch", "sketchbook",
    "solids", "surface", "text", "use_bounds", "use_frame", "use_time", "video", "world",
]


def load(path):
    """The sketch a file declares, given as the file, as a folder holding a file of its own name, or as
    the name of a sketch the sketchbook keeps. Raises whatever running the file raises."""
    return sketchbook.load(path)


def render(target, time: float | None = None, *, to: str = "auto", pixel_ratio: float | None = None,
           region: Region | None = None) -> Image:
    """A still of a sketch, given as it was declared or as the path of its file.

    ``time`` is in seconds on the sketch's clock, the sketch's own
    ``capture_at`` when left out; ``to`` is the render target, as
    :meth:`~sigil.session.ComposedFrame.render` takes it.

    ``region`` is the part of the sketch to write, all of it when left out:
    ``(x, y, width, height)`` in the sketch's units, or a selector such as
    ``".title"``, for where the box of the first element it finds is at that
    time. The still is as large as the part, at the same ``pixel_ratio``, and
    has the pixels the whole one has there.
    """
    if not declared(target):
        target = load(target)
    return Session(target).render(time, to, pixel_ratio, region)


def render_video(target, path: str | os.PathLike[str], time: float = 0.0, *, frames: int | None = None,
                 duration: float | None = None, fps: float | None = None, to: str = "auto",
                 pixel_ratio: float | None = None, width: int | None = None, quality: float | None = None,
                 max_size: int | str | None = None, region: Region | None = None,
                 progress_callback: Callable[[int, int], object] | None = None,
                 attempt_callback: Callable[[int], object] | None = None) -> video.Written:
    """Writes a sketch, given as :func:`render` takes one, as the video file ``path``, and says what it wrote.

    The video begins at ``time`` on the sketch's clock and is as long as the
    sketch says it runs, or ``duration`` seconds, or so many ``frames``, at
    ``fps`` of them a second, the sketch's own when left out. Each is the sketch
    at exactly its time. What the name ends in says the kind of file, as
    for :func:`sigil.video.save`: a ``.mov`` or a ``.webm`` can be seen
    through where the sketch can, and in an ``.mp4`` what the sketch
    leaves bare is black. What cannot be written is refused before the
    sketch runs.

    A clip to share is a name that ends in ``.webp``, which can be seen
    through as well, or ``.gif``, and is small unless told otherwise. Where
    ``fps`` is left out it has every second frame of a sketch that runs at
    60, or as many as make at most 30 a second; where neither ``width`` nor
    ``pixel_ratio`` is said it is at most 640 pixels wide; and of a sketch
    that does not say how long it runs it has 4 seconds, where any other
    video has to be told. ``width`` is how many pixels wide the video is,
    instead of a ``pixel_ratio``; the sketch is drawn at that size.
    ``region`` is the part of the sketch to write, as :func:`render` takes
    it, and ``width`` is then how wide the part is. An ``.mp4`` has an even
    number of pixels each way, so of a part with an odd one it shows a row
    or a column more. A selector stands for where the box of its element is
    in the first frame, and the video stays there. To find that out the
    sketch is run up to that frame once more, before, which takes as long
    again as running up to it does: a video that begins late is written
    sooner by four numbers.
    ``quality``, from 0 to 1, and ``max_size``, such as ``"2MB"``, are said
    of a clip and mean what they do to :func:`sigil.video.save`.

    ``to`` is the render target, as :meth:`~sigil.session.ComposedFrame.draw` takes it, but that
    ``auto`` is the graphics device for every frame where the machine has
    one, and the frames then stay on it as far as the kind of file lets
    them. ``progress_callback`` is called after each frame with how many
    are written and of how many. A clip with a ``max_size`` is then coded
    again and again until it is small enough, which takes a while, and
    ``attempt_callback`` is called as each time begins, with 1, 2 and so on.
    """
    chosen = as_sketch(target if declared(target) else load(target))
    if fps is not None:
        chosen = chosen.replace(fps=fps)
    settings = chosen.settings
    # Between two frames that are written the sketch runs on through those that are not, as it would live.
    usual_step, most_width, usual_duration, even = video._usual(path, settings.fps)
    step = 1 if fps is not None else usual_step
    if frames is None:
        if duration is not None and not number("duration", duration, "more than 0 seconds", least=0.0):
            raise ValueError("'duration' takes more than 0 seconds")
        if duration is None:
            duration = usual_duration if settings.duration is None else settings.duration
        if duration is None:
            raise ValueError(f"the sketch '{chosen.name}' does not say how long it runs, so a video of it is told: with "
                             "duration=4, which is --duration 4 at the command line, for 4 seconds, or with a number of "
                             "frames, or in the sketch itself, as in @sketch(duration=4)")
        frames = max(round(duration * settings.fps / step), 1)
    elif duration is not None:
        raise ValueError("'frames' and 'duration' both say how long a video is: give one of them")
    total = count("frames", frames, least=1)
    if to == "auto" and has_device():
        to = "device"
    if region is not None:
        region = _region.read(region, settings.size)
        if isinstance(region, str):
            looking = Session(chosen)
            region = looking.run_to(time)._rectangle(region)
            looking.finish()
    shown = arrange.Rectangle(0.0, 0.0, *settings.size) if region is None else region
    if width is None and pixel_ratio is None and most_width is not None:
        _, (across, _) = _region.filled(shown, settings.size, settings.pixel_ratio, False)
        width = most_width if across > most_width else None
    if width is not None:
        if pixel_ratio is not None:
            raise ValueError("'width' and 'pixel_ratio' both say how large a video is: give one of them")
        width = count("width", width, least=1)
        pixel_ratio = _native.scale_for_width(shown.x, shown.width, width)
    pixel_ratio = settings.pixel_ratio if pixel_ratio is None else pixel_ratio
    shown, pixels = _region.filled(shown, settings.size, pixel_ratio, even)
    if region is not None:
        region = shown

    def drawn():
        for index, frame in enumerate(Session(chosen).frames((total - 1) * step + 1, time, pixel_ratio)):
            # One that is not written is drawn all the same, for the next may read it.
            made = frame.draw(to, pixel_ratio, region)
            if index % step:
                continue
            yield made
            if progress_callback is not None:
                progress_callback(index // step + 1, total)

    return video._save(drawn(), path, settings.fps / step, pixels, width, quality, max_size, total, attempt_callback)
