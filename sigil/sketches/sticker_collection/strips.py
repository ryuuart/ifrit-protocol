"""The frames of a file on their backing paper, one after another as they lie in the file.

A strip has a sticker to a frame and a row of holes to tear it by between two of them, and it is as long there as the
frame is held, by one scale for every strip. The frame that is stuck on the wall is gone from its strip: what is
left is the paper, with the line the knife made in it.
"""

import numpy as np

from sigil import Gradient, Graphics, Path, filters
from sigil.compositor import shader
from sticker_collection.sticker import MAGENTA

LEFT, HIGH = 238, 54        # where the strips begin, and how high one is
SCALE = 550                 # the units to a second
FACE = "Arial Rounded MT Bold, SF Pro Rounded, system-ui"
INK, PAPER, LIGHT = "#17171a", "#f3eedf", "#f8f8f4"
PICTURE, WHITE = 37, 2.2    # how wide a picture is on a strip, and the white round it
SIDE = PICTURE + 2 * WHITE + 2


# A few pixels of a picture round a place, each as a square.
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


def paper(pen: Graphics, left: float, top: float, width: float, high: float):
    """Paper with a glaze of silicone, lit from above."""
    pen.fill(PAPER)
    pen.rect(left, top, width, high)
    pen.fill(Gradient.linear(0, top, 0, top + HIGH, [("#ffffffb0", 0), ("#ffffff00", 0.22), ("#b9ad8c30", 1)]))
    pen.rect(left, top, width, high)


def held(pen: Graphics, file, index: int, right: float, top: float):
    """How many milliseconds a frame is held, in the corner of its piece."""
    pen.fill("#857a5f")
    pen.text_style(FACE, 7.5)
    pen.text_align("right", "alphabetic")
    pen.text(file.held(index), right - 4.5, top + HIGH - 3.5)


def strip(pen: Graphics, file, top: float):
    """The paper of a strip, with its holes and the time of every piece."""
    pen.no_stroke()
    end = LEFT + (file.starts[-1] + file.durations[-1]) * SCALE
    with pen.layer(shadow=(2, 3, 7, "#00000080")):
        paper(pen, LEFT - 12, top, end - LEFT + 12, HIGH)
        with pen.layer(blend_mode="destination-out"):
            pen.fill("black")
            edges = [start * SCALE + LEFT for start in file.starts[1:]] + [end]
            holes = np.array([(x, y) for x in edges for y in np.arange(top + 2.25, top + HIGH, 4.5)])
            pen.instances(Path.circle(0, 0, 1.15), holes)
    for index in range(len(file.images)):
        start, width, _ = place(file, index)
        held(pen, file, index, start + width, top)


def stickers(pen: Graphics, file, top: float, edge: tuple[float, float]):
    """Every frame of a file on its piece, and on the ticket the edge of the first at a few pixels."""
    for index, picture in enumerate(file.images):
        pen.image(outlined(picture), place(file, index)[2], top + 4, SIDE, SIDE)
    with pen.layer(clip=Path.rounded_rect(43, top + 2, HIGH - 4, HIGH - 4, 3)):
        pen.image(shader(PIXELS, file.images[0], at=edge, across=13.0), 43, top + 2, HIGH - 4, HIGH - 4)


def taken(pen: Graphics, file, time: float, top: float):
    """The place on the strip of the frame that is on the wall, and the moment itself."""
    at = LEFT + time % file.duration * SCALE
    index = file.index(time)
    pen.no_stroke()
    if index < len(file.images):
        start, width, left = place(file, index)
        paper(pen, start + 2, top, width - 4, HIGH)
        held(pen, file, index, start + width, top)
        # What the knife left in the paper is a line round where the sticker was.
        gone = outlined(file.images[index])
        with pen.layer(opacity=0.8):
            pen.image(filters.outline(gone, "#7d7257", width=0.9), left, top + 4, SIDE, SIDE)
            with pen.layer(blend_mode="destination-out"):
                pen.image(gone, left, top + 4, SIDE, SIDE)
        with pen.layer(opacity=0.06):
            pen.image(filters.brightness(gone, 0), left, top + 4, SIDE, SIDE)
    if at < 1080:
        pen.fill(MAGENTA)
        pen.rect(at - 1, top - 3, 2, HIGH + 6)
        pen.polygon([(at - 5, top - 7), (at + 5, top - 7), (at, top)])


def roll(pen: Graphics, left: float, top: float):
    """The rest of a strip, wound up."""
    pen.no_stroke()
    with pen.layer(shadow=(3, 5, 9, "#00000090")):
        pen.fill(Gradient.linear(left, 0, left + 90, 0, [("#b5ab90", 0), ("#f6f1e3", 0.28), ("#fffdf6", 0.42), ("#cfc6ac", 0.8), ("#8f866d", 1)]))
        pen.rect(left, top - 3, 90, HIGH + 6, 2)
    pen.fill("#0000001c")
    for turn in range(5):
        pen.rect(left + 9 + 13 * turn - turn ** 2, top - 3, 0.8, HIGH + 6)


def ticket(pen: Graphics, file, top: float):
    """What the file is, by its own numbers, and black and white for its edge to lie on."""
    pen.no_stroke()
    with pen.layer(shadow=(2, 3, 7, "#00000090")):
        pen.fill("white")
        pen.rect(40, top - 1, LEFT - 44, HIGH + 2, 5)
    with pen.layer(clip=Path.rounded_rect(43, top + 2, HIGH - 4, HIGH - 4, 3)):
        half = HIGH / 2 - 2
        for index in range(4):
            pen.fill(INK if index in (0, 3) else LIGHT)
            pen.rect(43 + half * (index % 2), top + 2 + half * (index // 2), half, half)
    pen.fill(INK)
    pen.text_align("left", "alphabetic")
    pen.text_style(FACE, 17)
    pen.text({".gif": "GIF", ".webp": "WebP", ".avif": "AVIF", ".webm": "WebM"}[file.path.suffix], 100, top + 19)
    pen.text_style(FACE, 9.5)
    pen.text(f"{file.count} frames in {file.duration:.2f} s", 100, top + 34)
    pen.text(file.fades, 100, top + 47)
    pen.text_align("right", "alphabetic")
    pen.text(f"{file.path.stat().st_size / 1000:.0f} kB", LEFT - 11, top + 19)


def ruler(pen: Graphics, top: float):
    """The scale of all the strips."""
    pen.no_stroke()
    pen.fill("#ffd400")
    pen.rect(LEFT - 12, top, 1080, 17)
    ticks = np.arange(0, 1.54, 0.01)
    pen.stroke(INK)
    for step, long in ((1, 3), (5, 5.5), (10, 8)):
        pen.stroke_width(0.7)
        at = LEFT + ticks[::step] * SCALE
        pen.lines(np.stack([at, np.full_like(at, top), at, np.full_like(at, top + long)], axis=1))
    pen.no_stroke()
    pen.fill(INK)
    pen.text_style(FACE, 8)
    pen.text_align("left", "alphabetic")
    for tenth in range(16):
        pen.text(f"{tenth / 10:.1f}" + (" seconds" if tenth == 0 else ""), LEFT + tenth * SCALE / 10 + 2.5, top + 14.5)
