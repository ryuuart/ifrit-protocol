"""The frames of an animated GIF, each with how long it is held, over the frame that shows at eight moments.

A GIF says how long each picture stands and never when it begins, so a
moment is found by adding the durations up and going round again past the
end of the loop. The upper row is the file as it is decoded, every frame a
whole picture; the lower row asks for moments across three loops. The file
is a basketball turning once, drawn here and written by Pillow, which
reads it back too. Nothing moves.

EDIT THESE FIRST
  DURATIONS — how many milliseconds each frame is held; one more is one more frame.
  MOMENTS — the milliseconds the lower row asks for.
  CLIP — the bytes of the GIF; ``Path("your.gif").read_bytes()`` shows another as small.
"""

import io
import math
from bisect import bisect
from itertools import accumulate

import numpy
from PIL import Image, ImageSequence

from sigil import kit, motion, sketch
from sigil.elements import image, rule, text
from sigil.io import image as decoded

DURATIONS = [100, 100, 100, 100, 100, 100]
MOMENTS = [0, 150, 320, 480, 640, 900, 1150, 1420]
SIDE, ENLARGED = 40, 2.5  # the pixels along a side of the clip, and the units each is shown at
AXIS = numpy.array([0.36, 0.8, 0.48])  # what the ball turns about
LIT, SHADED = numpy.array([255, 116, 24]), numpy.array([255, 40, 0])

STYLESHEET = [
    kit.PLAIN_STYLESHEET,
    rule(":root", font_family="SF Pro Text, system-ui"),
    rule(".header.ruled", gap=9, margin_bottom=11),
    rule(".title", letter_spacing=-0.4),
    rule(".heading", font_size=12, letter_spacing=1.1),
    rule(".content", gap=24),
    rule(".section", gap=23),
    rule(".comparison", gap=16),
    rule(".figure", gap=7),
    rule(".well", height=116, background="#1f1f24", align_items="center", justify_content="center"),
]


def ball(turn: float) -> Image.Image:
    """A basketball turned by an angle, on nothing: each pixel is a point of a sphere, turned back to where it began."""
    pixels = numpy.mgrid[:SIDE, :SIDE]
    down, across = (pixels + 0.5) / (SIDE / 2) - 1
    away = numpy.hypot(across, down)
    point = numpy.stack([across, -down, numpy.sqrt(numpy.clip(1 - away**2, 0, 1))], axis=-1)
    x, y, z = numpy.moveaxis(
        math.cos(turn) * point + math.sin(turn) * numpy.cross(AXIS, point)
        + (1 - math.cos(turn)) * (point @ AXIS)[..., None] * AXIS, -1, 0)
    seam = numpy.minimum.reduce([abs(x), abs(y), abs(numpy.hypot(y / 0.62, z / 0.86) - 1)])
    maker = (z > 0) & (abs(y - 0.3) < 0.09) & (abs(x) > 0.1) & (abs(x) < 0.55) & (numpy.sin(38 * x) > -0.5)
    light = numpy.clip(seam / 0.06, 0.4, 1) * numpy.where(maker, 0.25, 1) * numpy.clip((1.04 - away) / 0.16, 0.2, 1)
    light *= motion.random(tuple(pixels), 0.92, 1)
    color = (LIT + (SHADED - LIT) * numpy.clip(0.5 + 0.8 * down, 0, 1)[..., None]) * light[..., None]
    return Image.fromarray(numpy.dstack([color, 255 * (away < 0.98)]).astype("uint8"), "RGBA")


def animated() -> bytes:
    """The ball turning once over as many frames as there are durations, as the bytes of a GIF that repeats for ever."""
    first, *rest = [ball(0.15 + math.tau * index / len(DURATIONS)) for index in range(1, len(DURATIONS) + 1)]
    written = io.BytesIO()
    first.save(written, "GIF", save_all=True, append_images=rest, duration=DURATIONS, loop=0, disposal=2)
    return written.getvalue()


CLIP = animated()


def shown(frame: Image.Image, label: str, code: str, caption: str):
    picture = image(decoded(frame), width=frame.width * ENLARGED, height=frame.height * ENLARGED,
                    image_rendering="pixelated")
    return kit.figure(kit.well(picture), label=label, code=code, caption=caption)


@sketch(size=(1120, 760), capture_at=0.05)
class GifFrames:
    def setup(self):
        with Image.open(io.BytesIO(CLIP)) as clip:
            header = f"{clip.format}, {len(CLIP)} bytes, {clip.width}×{clip.height}, {clip.n_frames} frames"
            times = clip.info.get("loop", "no")
            frames = ImageSequence.all_frames(clip, lambda frame: frame.convert("RGBA"))
        durations = [frame.info["duration"] for frame in frames]
        *starts, loop = accumulate(durations, initial=0)

        def frame_at(moment):
            return frames[bisect(starts, moment % loop) - 1]

        return kit.stage(
            kit.section("01  DECODE THE DOCUMENT", kit.comparison(
                shown(frame, f"FRAME {number}", f"{duration:.0f} ms duration", f"Starts at {start:.0f} ms")
                for number, (frame, duration, start) in enumerate(zip(frames, durations, starts), 1)
            ), note=f"{len(frames)} composited frames"),
            kit.section("02  ASK FOR A MOMENT", kit.comparison(
                shown(frame_at(moment), f"{moment} ms", "frame_at(moment)", f"Loop phase {moment % loop:.0f} ms")
                for moment in MOMENTS
            ), note=f"{loop:.0f} ms per loop"),
            text("Each frame already includes disposal and blend rules. "
                 "Playback selects among those complete images using their durations.", classes="caption", width=440),
            title="Frames are not timestamps",
            subtitle="A basketball drawn here and saved as a GIF · decoded images above, playback queries below · "
                     "nearest-neighbour enlargement",
            footer=f"Image.open — {header}, no pixels decoded   ·   "
                   f"decoded — {len(frames)} frames, {loop:.0f} ms a loop, "
                   + ("repeating forever" if times == 0 else f"{times} repetitions"),
            ruled=True, stylesheet=STYLESHEET,
        )
