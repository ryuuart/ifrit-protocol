"""The frames of an animated GIF, each with how long it is held, over the frame that shows at eight moments.

A GIF says how long each picture stands and never when it begins, so a
moment is found by adding the durations up and going round again past the
end of the loop. The upper row is the file as it is decoded, every frame a
whole picture; the lower row asks for moments across three loops. The file
is a stand-in for a clip of a real basketball: one turning once, painted at
the end of this file and written as a GIF by Pillow, which reads it back.
Nothing on the sheet moves.

EDIT THESE FIRST
  CLIP — the bytes of the GIF; ``Path("your.gif").read_bytes()`` shows another as small.
  MOMENTS — the milliseconds the lower row asks for.
  DURATIONS — how many milliseconds each frame of the stand-in is held; one more is one more frame.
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
ENLARGED = 2.5  # the units each pixel of the clip is shown at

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


def shown(frame: Image.Image, label: str, code: str, caption: str):
    picture = image(decoded(frame), width=frame.width * ENLARGED, height=frame.height * ENLARGED,
                    image_rendering="pixelated")
    return kit.figure(kit.well(picture), label=label, code=code, caption=caption)


@sketch(size=(1120, 760), capture_at=0.05)
class GifFrames:
    def setup(self):
        with Image.open(io.BytesIO(CLIP)) as clip:
            header = f"{clip.format.lower()}, {len(CLIP)} bytes, {clip.width}×{clip.height}, {clip.n_frames} frames"
            times = clip.info.get("loop", "no")
            frames = ImageSequence.all_frames(clip, lambda frame: frame.convert("RGBA"))
        durations = [frame.info["duration"] for frame in frames]
        *starts, loop = accumulate(durations, initial=0)

        def frame_at(time):
            return frames[bisect(starts, time % loop) - 1]

        return kit.stage(
            kit.section("01  DECODE THE DOCUMENT", kit.comparison(
                shown(frame, f"FRAME {number}", f"{duration:.0f} ms duration", f"Starts at {start:.0f} ms")
                for number, (frame, duration, start) in enumerate(zip(frames, durations, starts), 1)
            ), note=f"{len(frames)} composited frames"),
            kit.section("02  ASK FOR A MOMENT", kit.comparison(
                shown(frame_at(moment), f"{moment} ms", "frame_at(time)", f"Loop phase {moment % loop:.0f} ms")
                for moment in MOMENTS
            ), note=f"{loop:.0f} ms per loop"),
            text("Each frame already includes disposal and blend rules. "
                 "Playback selects among those complete images using their durations.", classes="caption", width=440),
            title="Frames are not timestamps",
            subtitle="A stand-in basketball.gif · decoded images above, playback queries below · "
                     "nearest-neighbour enlargement",
            footer=f"Image.open() — {header}, no pixels decoded   ·   "
                   f"decoded — {len(frames)} frames, {loop:.0f} ms a loop, "
                   + ("repeating forever" if times == 0 else f"{times} repetitions"),
            ruled=True, stylesheet=STYLESHEET,
        )


# The stand-in: a basketball painted from the points of a sphere.

SIDE = 40  # the pixels along a side of it
TIP, ROLL = -0.25, 0.23  # how the ball leans on the upright it turns about, in radians
ORANGE, DEEP = numpy.array([255, 108, 16]), numpy.array([255, 50, 0])  # what it is at the top, and at the bottom


def spun(first, second, angle):
    """Two coordinates turned about the third."""
    return (first * math.cos(angle) - second * math.sin(angle), first * math.sin(angle) + second * math.cos(angle))


def ball(turn: float) -> Image.Image:
    """The ball turned about its upright by an angle, as seen from the front on a clear ground."""
    row, column = numpy.mgrid[:SIDE, :SIDE]
    across, up = (column - 19) / 19.5, (19 - row) / 19.5
    away = numpy.hypot(across, up)
    toward = numpy.sqrt(numpy.clip(1 - away**2, 0, 1))

    # Where each pixel lies on the ball itself, whose markings hold still in these coordinates.
    x, z = spun(across, toward, turn)
    y, z = spun(up, z, TIP)
    x, y = spun(x, y, ROLL)

    # Two seams halve the ball. A third goes round either end of the x axis as an oval, 0.82 radians
    # from that end one way and 1.29 the other.
    aside = numpy.hypot(y, z)
    oval = abs(numpy.arctan2(aside, abs(x)) - aside / numpy.hypot(y / 0.82, z / 1.29))
    seam = numpy.minimum.reduce([abs(x), abs(y), oval])
    # The maker's name is a broken band beside one of them.
    name = (y > 0) & (abs(x - 0.23) < 0.11) & (abs(z - 0.1) < 0.6) & (numpy.sin(26 * z) > -0.7)

    leather = ORANGE + (DEEP - ORANGE) * numpy.clip(0.6 - 0.7 * up, 0, 1)[..., None]
    grain = motion.random((column // 2, row // 2), 0.93, 1)
    light = numpy.interp(away, [0.8, 0.92, 1], [1, 0.82, 0.2]) * numpy.interp(seam, [0.01, 0.06], [0.5, 1])
    light = light * numpy.where(name, 0.3, 1) * grain
    return Image.fromarray(numpy.dstack([leather * light[..., None], 255 * (away < 1)]).astype("uint8"), "RGBA")


def animated() -> bytes:
    """The ball turning once over as many frames as there are durations, as the bytes of a GIF that repeats for ever."""
    first, *rest = [ball(0.83 + math.tau * index / len(DURATIONS)) for index in range(len(DURATIONS))]
    written = io.BytesIO()
    first.save(written, "GIF", save_all=True, append_images=rest, duration=DURATIONS, loop=0, disposal=2)
    return written.getvalue()


CLIP = animated()
