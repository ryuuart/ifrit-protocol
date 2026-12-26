"""The frames of a file on their backing paper, one after another as they lie in the file.

A strip has a sticker to a frame and a row of holes to tear it by between two of them, and it is as long there as the
frame is held, by the ruler under it. The frame that is on the wall is gone from its strip: what is left is the paper,
with the line the knife made in it.
"""

import numpy as np

from sigil import Gradient, Graphics, Path, filters
from sigil.compositor import shader
from sticker_collection.sticker import MAGENTA

LEFT, TOP, HIGH = 262, 1228, 60     # where a strip begins, and how high one is
SCALE = 530                         # the units to a second
FACE = "Helvetica Neue, Helvetica, Arial"
INK, PAPER, LIGHT, PLATE, SAID, BESIDE = "#17171a", "#f3eedf", "#f8f8f4", "#171b20", "#f1eee2", "#a4a9b2"
PICTURE, WHITE = 37, 2.2            # how wide a picture is on a strip, and the white round it
SIDE = PICTURE + 2 * WHITE + 2
LOOK = HIGH - 6                     # how wide the square is that shows an edge


# A few pixels of a picture round a place, each as a square. An image is drawn whole and smooth, and a frame of a video has
# no part that can be asked for, so the pixels are read here one by one.
PIXELS = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let size = vec2<f32>(textureDimensions(input0));
    return textureLoad(input0, vec2<i32>(floor(params.at * size) + floor((uv - 0.5) * params.across)), 0);
}
"""


def place(file, index: int) -> tuple[float, float, float]:
    """Where a frame begins on its strip, how wide its piece is, and the left side of the picture there."""
    start, width = LEFT + file.starts[index] * SCALE, file.durations[index] * SCALE
    return start, width, start + min(width, 58) / 2 - SIDE / 2


def outlined(picture) -> Graphics:
    alone = Graphics(SIDE, SIDE)
    alone.image(picture, WHITE + 1, WHITE + 1, PICTURE, PICTURE)
    return filters.outline(alone, "white", width=WHITE)


def paper(pen: Graphics, left: float, width: float):
    """Paper with a glaze of silicone, lit from above."""
    pen.fill(PAPER)
    pen.rect(left, TOP, width, HIGH)
    pen.fill(Gradient.linear(0, TOP, 0, TOP + HIGH, [("#ffffffb0", 0), ("#ffffff00", 0.22), ("#b9ad8c30", 1)]))
    pen.rect(left, TOP, width, HIGH)


def held(pen: Graphics, file, index: int):
    """How many milliseconds a frame is held, in the corner of its piece."""
    start, width, _ = place(file, index)
    pen.fill("#857a5f")
    pen.text_style(FACE, 8.5)
    pen.text_align("right", "alphabetic")
    pen.text(file.held(index), start + width - 4.5, TOP + HIGH - 4)


def strip(pen: Graphics, file):
    """The strip whole: its paper, with holes to tear it by and the time of every piece, and a frame on each."""
    pen.no_stroke()
    ends = [start * SCALE + LEFT for start in file.starts[1:]]
    ends.append(LEFT + (file.starts[-1] + file.durations[-1]) * SCALE)
    with pen.layer(shadow=(2, 3, 7, "#00000080")):
        paper(pen, LEFT - 6, ends[-1] - LEFT + 6)
        with pen.layer(blend_mode="destination-out"):
            pen.fill("black")
            holes = np.array([(x, y) for x in ends for y in np.arange(TOP + 2.25, TOP + HIGH, 4.5)])
            pen.instances(Path.circle(0, 0, 1.15), holes)
    for index, picture in enumerate(file.images):
        held(pen, file, index)
        pen.image(outlined(picture), place(file, index)[2], TOP + 4, SIDE, SIDE)
    ruler(pen, ends[-1])


def taken(pen: Graphics, file, time: float):
    """The place on the strip of the frame that is on the wall, and the moment itself."""
    at, index = LEFT + time % file.duration * SCALE, file.index(time)
    pen.no_stroke()
    if index < len(file.images):
        start, width, left = place(file, index)
        paper(pen, start + 2, width - 4)
        held(pen, file, index)
        # What the knife left in the paper is a line round where the sticker was.
        gone = outlined(file.images[index])
        with pen.layer(opacity=0.8):
            pen.image(filters.outline(gone, "#7d7257", width=0.9), left, TOP + 4, SIDE, SIDE)
            with pen.layer(blend_mode="destination-out"):
                pen.image(gone, left, TOP + 4, SIDE, SIDE)
        with pen.layer(opacity=0.06):
            pen.image(filters.brightness(gone, 0), left, TOP + 4, SIDE, SIDE)
    pen.fill(MAGENTA)
    pen.rect(at - 1, TOP - 3, 2, HIGH + 6)
    pen.polygon([(at - 5, TOP - 8), (at + 5, TOP - 8), (at, TOP)])


def ruler(pen: Graphics, end: float):
    """The scale that a strip is as long by, in seconds."""
    top, seconds = TOP + HIGH, (end - LEFT) / SCALE
    pen.no_stroke()
    pen.fill("#ffd400")
    pen.rect(LEFT - 6, top, end - LEFT + 6, 17)
    ticks = np.arange(0, seconds + 1e-6, 0.01)
    pen.stroke(INK)
    pen.stroke_width(0.7)
    for step, long in ((1, 3), (5, 5.5), (10, 8)):
        at = LEFT + ticks[::step] * SCALE
        pen.lines(np.stack([at, np.full_like(at, top), at, np.full_like(at, top + long)], axis=1))
    pen.no_stroke()
    pen.fill(INK)
    pen.text_style(FACE, 9)
    pen.text_align("left", "alphabetic")
    for tenth in range(int(seconds * 10)):
        pen.text(f"{tenth / 10:g}" if tenth else "0 s", LEFT + tenth * SCALE / 10 + 2.5, top + 14.5)


def ticket(pen: Graphics, file, edge: tuple[float, float]):
    """What the file is, by its own numbers, and an edge of its first frame, a few pixels of it on black and white."""
    pen.no_stroke()
    pen.fill(PLATE)
    pen.rect(40, TOP, LEFT - 52, HIGH + 17)
    half = LOOK / 2
    for index in range(4):
        pen.fill(INK if index in (0, 3) else LIGHT)
        pen.rect(43 + half * (index % 2), TOP + 3 + half * (index // 2), half, half)
    pen.image(shader(PIXELS, file.images[0], at=edge, across=13.0), 43, TOP + 3, LOOK, LOOK)
    pen.fill(SAID)
    pen.text_align("left", "alphabetic")
    pen.text_style(FACE, 17)
    pen.text({".gif": "GIF", ".webp": "WebP", ".avif": "AVIF", ".webm": "WebM"}[file.path.suffix], 106, TOP + 19)
    pen.fill(BESIDE)
    pen.text_style(FACE, 11)
    pen.text(f"{file.count} frames in {file.duration:.2f} s", 106, TOP + 36)
    pen.text(file.fades, 106, TOP + 51)
    pen.text_align("right", "alphabetic")
    pen.text(f"{file.path.stat().st_size / 1000:.0f} kB", LEFT - 22, TOP + 19)
