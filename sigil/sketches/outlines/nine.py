"""One rule for a thing that is to be larger, said of one side of it: its ends keep and its middle gives.

Said twice, across and down, it cuts an outline or a picture into nine. A picture has a third number besides where it is cut and how large
it is drawn: how many of its pixels make a unit. Its edges may be stretched, or come again a whole number of times.
"""

from collections.abc import Callable, Iterator
from dataclasses import dataclass
from typing import Literal, NamedTuple

import numpy as np

from sigil import Image, Path
from sigil.compositor import shader

Repeat = Literal["stretch", "round", "space"]


def share(across: float, down: float, width: float, height: float) -> float:
    """How large the corners are in a box: 1 as they were made, or where two do not fit a side, less, and the same for all of them both ways."""
    return min(1, width / (2 * across), height / (2 * down))


def shared(corner: float, width: float, height: float) -> float:
    return corner * share(corner, corner, width, height)


def nine(outline: Path, across: float, down: float | None = None) -> Callable[[float, float], Path]:
    """An outline as a function of a box: each of its places by the rule across and by the rule down. A corner is as large as is said."""
    left, top, wide, high = outline.bounds()
    down = across if down is None else down

    def shape(width: float, height: float) -> Path:
        kept = share(across, down, width, height)

        def ruled(at, side, corner, room):
            return np.interp(at, (0, corner, side - corner, side), (0, corner * kept, room - corner * kept, room))
        return outline.transformed(lambda x, y: (ruled(x - left, wide, across, width), ruled(y - top, high, down, height)))
    return shape


class Part(NamedTuple):
    """A stretch of one side of a picture, in pixels, and where along the box it is drawn."""

    start: float
    long: float
    at: float
    room: float


def times(middle: float, room: float, repeat: Repeat) -> int:
    """How often a middle comes in the room there is for it."""
    return 1 if repeat == "stretch" else int(room // middle) if repeat == "space" else max(1, round(room / middle))


def along(side: float, cut: float, room: float, corner: float, repeat: Repeat) -> Iterator[Part]:
    """The parts of one side: an end, the middle as often as it comes, and an end."""
    yield Part(0, cut, 0, corner)
    long, free = side - 2 * cut, room - 2 * corner
    if free > 0:
        own = long * corner / cut               # the middle is as much smaller as the corners are
        count = times(own, free, repeat)
        each = own if repeat == "space" else free / max(1, count)
        gap = (free - count * each) / (count + 1)
        for turn in range(count):
            yield Part(cut, long, corner + gap + turn * (each + gap), each)
    yield Part(side - cut, cut, room - corner, corner)


def draw_nine(graphics, picture: Image, width: float, height: float, cut: float, density: float = 1, repeat: Repeat = "round",
              each_side_by_itself: bool = False) -> None:
    """A picture of a frame round a box, a rectangle of it at a time. Its middle is an opening, and is not drawn."""
    across = down = shared(cut / density, width, height)
    if each_side_by_itself:
        across, down = min(cut / density, width / 2), min(cut / density, height / 2)
    for column in along(picture.width, cut, width, across, repeat):
        for line in along(picture.height, cut, height, down, repeat):
            if column.start != cut or line.start != cut:
                graphics.image(picture, column.at, line.at, column.room, line.room,
                               source_rect=(column.start, line.start, column.long, line.long))


@dataclass(frozen=True)
class Framed:
    """The same as one fill for a ``background``. Each place of the box asks where in the picture it comes from, so no two parts meet.

    It is read half a pixel inside its own part at the least, since a place on the cut itself would be half of the pixel past it.
    """

    picture: Image
    cut: float
    density: float = 1
    repeat: Repeat = "round"

    def __call__(self, width: float, height: float):
        corner = shared(self.cut / self.density, width, height)
        middle = (self.picture.width - 2 * self.cut) * corner / self.cut
        count = [times(middle, room - 2 * corner, self.repeat) for room in (width, height)]
        return shader(NINE, self.picture, box=(width, height), corner=max(corner, 1e-3), cut=self.cut / self.picture.width, half=0.5 / self.picture.width, count=count)


NINE = """
fn along(at: f32, room: f32, count: f32) -> f32 {
    let corner = params.corner;
    let cut = params.cut;
    let half = params.half;
    if (at <= corner) { return clamp(at / corner * cut, half, cut - half); }
    if (at >= room - corner) { return 1.0 - clamp((room - at) / corner * cut, half, cut - half); }
    let middle = 1.0 - 2.0 * cut;
    return cut + clamp(fract((at - corner) / (room - 2.0 * corner) * count) * middle, half, middle - half);
}
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let at = uv * params.box;
    let place = vec2(along(at.x, params.box.x, params.count.x), along(at.y, params.box.y, params.count.y));
    return sample(input0, place);
}
"""
