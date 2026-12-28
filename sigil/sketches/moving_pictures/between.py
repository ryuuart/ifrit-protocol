"""A shot handed over by another program: read as it is meant and as it is not, and a picture made between two of its pictures."""

from functools import cache

import numpy as np

from sigil import Graphics, kit
from sigil.compositor import shader
from sigil.elements import Element, image
from sigil.fills import region
from sigil.io import image as picture
from sigil.masks import mask
from sigil.video import Video

from . import films
from .films import FRAMES
from .look import RED, numbers, pen, shown, still
from .passes import EVERY, PLANES, SIZE, handed_over, read_planes

GROUND = "#d9d3c4"
MENDED = "fn shade(uv: vec2<f32>) -> vec4<f32> { let seen = sample(input0, uv); return vec4(seen.rgb / max(seen.a, 0.001), seen.a); }"
LOOKED_AT = 1007                                # the picture that is taken apart
EDGE = 350, 66, 60, 30                         # a piece of it, in its own pixels: the edge of a wing


def ways(across: np.ndarray, up: np.ndarray, there: np.ndarray) -> np.ndarray:
    """Distances as a colour: more red the further right, more green the further up, and grey where nothing goes."""
    shown_ = np.stack([0.5 + across / 90, 0.5 + up / 90, np.full_like(across, 0.5), there.astype(float)], -1)
    return np.clip(shown_, 0, 1)


def as_it_is_read() -> Element:
    folder = handed_over()
    straight, twice, colour, matte = (picture(folder / f"{name}.{LOOKED_AT}.png") for name in ("darter", "darter_multiplied", "darter_colour", "darter_matte"))
    planes = read_planes(folder / f"darter.{LOOKED_AT}.exr")
    there = numbers(straight)[..., 3] > 0.02
    moved = picture(ways(planes["Vector.X"], planes["Vector.Y"], there))
    furthest = np.hypot(planes["Vector.X"], planes["Vector.Y"]).max()

    def one(maker, name, code, caption, wrong=False, ground=GROUND):
        whole = still(image(maker, width=SIZE[0], height=SIZE[1]), *SIZE, ground=ground)
        return kit.figure(shown(whole, 236, 133, ground=None), image(region(whole, *EDGE), width=236, height=118, image_rendering="pixelated", outline=(2, "solid", RED) if wrong else None, outline_offset=1 if wrong else None),
                          label=name, code=code, caption=caption)

    return kit.comparison(
        one(straight, "Straight", f"darter.{LOOKED_AT}.png", "The colour is the thing's own, and coverage stands beside it. This is what a picture is taken for."),
        one(twice, "Multiplied, read as straight", f"darter_multiplied.{LOOKED_AT}.png", "The colour was multiplied by its coverage before it was written, and here it is multiplied again. Edges and clear skin go dark. Nothing says so.", True),
        one(shader(MENDED, twice), "Multiplied, mended", "seen.rgb / seen.a", "A line of a shader divides it. No word of the reader takes it as it is."),
        one(mask(colour, matte, mode="luminance"), "Coverage by itself", "darter_colour, darter_matte", "A picture that covers all, and a second that is white where the thing is. By its light the second cuts the first."),
        one(moved, "How far each pixel goes", f"darter.{LOOKED_AT}.exr", f"Planes of numbers by the names {PLANES[0]} to {PLANES[3][-1]}. Redder goes right, greener up, and at most {furthest:.0f} pixels in a frame. No reader here takes the file: twenty lines of Python do.", ground="#808080"))


def multiplied(image_) -> np.ndarray:
    seen = numbers(image_)
    return np.concatenate([seen[..., :3] * seen[..., 3:], seen[..., 3:]], -1)


def carried(seen: np.ndarray, across: np.ndarray, down: np.ndarray, share: float) -> tuple[np.ndarray, np.ndarray]:
    """Every pixel put where it is after a share of its way, spread over the four it falls between, and how much fell on each."""
    height, width = seen.shape[:2]
    y, x = np.indices((height, width), float)
    x, y = x + across * share, y + down * share
    total, weight = np.zeros((height * width, 4)), np.zeros(height * width)
    left, top = np.floor(x).astype(int), np.floor(y).astype(int)
    for right in (0, 1):
        for low in (0, 1):
            much = (x - left if right else 1 - x + left) * (y - top if low else 1 - y + top)
            column, line = left + right, top + low
            inside = (column >= 0) & (column < width) & (line >= 0) & (line < height) & (seen[..., 3] > 0.01)
            place = (line * width + column)[inside]
            for channel in range(4):
                total[:, channel] += np.bincount(place, (seen[..., channel] * much)[inside], height * width)
            weight += np.bincount(place, much[inside], height * width)
    return total.reshape(height, width, 4), weight.reshape(height, width)


@cache
def halfway() -> dict[str, np.ndarray]:
    """The picture between two that were handed over, got four ways, and as it is in the film that has ten times as many. All on black."""
    folder, first = handed_over(), 1001 + EVERY
    one, other = (multiplied(picture(folder / f"darter.{number}.png")) for number in (first, first + 1))
    onward, back = read_planes(folder / f"darter.{first}.exr"), read_planes(folder / f"darter.{first + 1}.exr")
    from_one, on_one = carried(one, onward["Vector.X"], -onward["Vector.Y"], 0.5)
    from_other, on_other = carried(other, back["Vector.Z"], -back["Vector.W"], 0.5)
    # Where many fell on one pixel they are its mean, and where less than one did the rest of it is clear.
    from_one, from_other = (total / np.maximum(weight, 1)[..., None] for total, weight in ((from_one, on_one), (from_other, on_other)))
    true = numbers(still(Video(films.fine()).frame((EVERY + 0.5) / FRAMES * 4 + 1e-3), *SIZE))
    return {"nearest": one[..., :3], "dissolved": (one + other)[..., :3] / 2, "carried": (from_one + from_other)[..., :3] / 2, "true": true[..., :3]}


def between_two() -> Element:
    made = halfway()
    true = made["true"]
    there = true.max(-1) > 0.03
    for name in ("nearest", "dissolved", "carried"):
        there |= made[name].max(-1) > 0.03
    part = 168, 60, 300, 225                    # of the picture, with all of the insect in it

    def one(name, label, caption):
        x, y, wide, high = part
        shown_ = picture(np.clip(made[name][y:y + high, x:x + wide], 0, 1))
        off = np.abs(made[name] - true)[there].mean()
        said = caption if name == "true" else f"{caption} Off by {off:.1%} of white on the mean."

        def ringed(graphics: Graphics):
            graphics.image(shown_, 0, 0, graphics.width, graphics.height)
            if name == "carried":
                # The block of the picture that is furthest from what was there.
                apart = np.abs(made[name] - true).mean(-1)[y:y + high, x:x + wide]
                blocks = apart[:high // 25 * 25, :wide // 25 * 25].reshape(high // 25, 25, wide // 25, 25).mean((1, 3))
                line, column = np.unravel_index(blocks.argmax(), blocks.shape)
                graphics.no_fill()
                graphics.stroke("#ff2f4e")
                graphics.stroke_width(2)
                graphics.circle((column + 0.5) * 25 * graphics.width / wide, (line + 0.5) * 25 * graphics.height / high, 24)

        return kit.figure(pen(ringed, 305, 229), label=label, caption=said)

    return kit.comparison(one("nearest", "The nearest", "A film played slower than it was taken shows this: the same picture, longer."),
                          one("dissolved", "Dissolved", "Half of each. Every edge that moved is there twice."),
                          one("carried", "Carried", "Each pixel put half its way on, from both sides, and the two mixed. It fails where a wing that was behind another comes out, and worst in the ring."),
                          one("true", "As it was", "From the film with ten times as many frames."))
