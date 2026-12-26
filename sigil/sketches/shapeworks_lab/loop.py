"""One closed curve that turns and bobs, and four things made of it: a line, a tube, a band with a word on it, and sparks."""

from dataclasses import replace
from math import cos, sin, sqrt, tau

import numpy as np

from sigil import Gradient, Graphics, curves, kit, motion
from sigil.compositor import shader
from sigil.elements import canvas
from sigil.signals import computed
from sigil.world import (camera, directional_light, environment, instances, lumens, material, model, plane, quaternion,
                         rect_light, scene)

from shapeworks_lab.making import room, stretch

CYAN, PINK, NIGHT = "#40dcff", "#ff78dc", "#0a0c18"
SPARKS = 220
GOLDEN = (1 + sqrt(5)) / 2      # how long a cell for A is, where one for B is 1


def words(longest: int) -> list[str]:
    """The word A, and what it becomes when every A of it is written AB and every B is written A, over and over."""
    grown = ["A"]
    while len(grown[-1]) < longest:
        grown.append("".join("AB" if letter == "A" else "A" for letter in grown[-1]))
    return grown


WORDS = words(144)


def eye():
    """The camera that everything of the loop is seen by."""
    return camera((0, 620, 900), (0, -12, 0), fov="32deg")


def loop(time: float, radius: float, bob: float) -> curves.Curve:
    """A closed curve through eight points of a ring that turns, and rises and falls twice on its way round."""
    around = np.arange(8) * tau / 8 + 0.25 * time
    return curves.curve([(radius * cos(angle), bob * sin(2 * angle + 0.4 * time), radius * sin(angle))
                         for angle in around], closed=True)


def inner(time: float) -> curves.Curve:
    return loop(time, 210, 80)


def outer(time: float) -> curves.Curve:
    return loop(time, 265, 96)


def cells(pen: Graphics, word: str, x: float, y: float, length: float, height: float, gap: float):
    """A word as a row of cells, long and cyan for each A, short and pink for each B."""
    unit = length / (word.count("A") * GOLDEN + word.count("B"))
    pen.no_stroke()
    for letter in word:
        wide = unit * (GOLDEN if letter == "A" else 1)
        pen.fill(CYAN if letter == "A" else PINK)
        pen.rect(x, y, wide - gap, height)
        x += wide


def printed() -> Graphics:
    """The band before it is bent: the whole word, once round."""
    pen = Graphics(outer(0).length(), 30)
    pen.clear(NIGHT)
    cells(pen, WORDS[-1], 0, 0, pen.width, 30, 3)
    return pen


# A texture has no offset or repeat of its own, and one on a ribbon that stops short is squeezed to its length. So the band
# is drawn again for each frame, moved on, from the share of the loop where the ribbon begins to the share where it ends.
RUNNING = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let along = mix(params.begins, params.ends, uv.x);
    return sample(input0, vec2<f32>(fract(along - params.run), uv.y));
}
"""


def glow() -> Graphics:
    """A point of light: white in the middle, and gone at its edge with no edge to be seen."""
    pen = Graphics(32, 32)
    pen.no_stroke()
    pen.fill(Gradient.radial(16, 16, 16, [("white", 0), ("#fffffff0", 0.14), ("#ffffff48", 0.42), ("#ffffff12", 0.7),
                                          ("#ffffff00", 1)]))
    pen.rect(0, 0, 32, 32)
    return pen


class Strewn:
    """Points of light by the curve: each at its own place along it, and off it by a noise that drifts."""

    def __init__(self, reach: float = 26):
        self.index, self.share, self.reach = np.arange(SPARKS), np.arange(SPARKS) / SPARKS, reach
        self.size = motion.random(self.index, 7, 34, seed=9)
        ends = np.array([[0.42, 0.86, 1.0], [1.0, 0.5, 0.9]])
        self.color = ends[0] + (ends[1] - ends[0]) * self.share[:, None]

    def places(self, time: float) -> np.ndarray:
        stations = curves.along(inner(time), SPARKS)
        up, right = (motion.noise((self.index * 7.3, 0.3 * time), -self.reach, self.reach, seed=seed) for seed in (1, 2))
        return (np.array([station.position for station in stations])
                + np.array([station.up for station in stations]) * up[:, None]
                + np.array([station.right for station in stations]) * right[:, None])


STRIP, STREWN = printed(), Strewn()
STEEL = material("#9fb3d6", metallic=0.2, roughness=0.3)
PAPER = material(color_texture=STRIP, unlit=True, double_sided=True)    # its own light: lit by nothing, as bright all round
FACING = quaternion(-np.arctan2(632, 900), 0, 0)    # turns what faces along z to face the camera


def spark():
    """A small sheet that is to face the camera, and what is painted on it is light."""
    return plane(1, 1, material=material("white", color_texture=glow(), unlit=True, alpha_mode="blend"))


# Each treatment at a time, over the part of the loop from one share of it to another.


def between(begins: float, ends: float) -> dict[str, str]:
    """Two shares of a curve as where a sweep along it starts and ends, never quite nothing, which is refused."""
    return {"start": f"{100 * min(begins, 0.995)}%", "end": f"{100 * max(ends, 0.005)}%"}


def tube(time: float, begins: float = 0, ends: float = 1):
    return curves.tube(inner(time), 7, **between(begins, ends))


def band(time: float, begins: float = 0, ends: float = 1):
    return curves.ribbon(outer(time), 30, segments=24, **between(begins, ends))


def running(time: float, begins: float = 0, ends: float = 1):
    """What the band wears: its strip, which runs round the loop once in nine seconds."""
    return shader(RUNNING, STRIP, run=0.11 * time, begins=begins, ends=ends)


def line(pen: Graphics, seen_by, time: float, begins: float = 0, ends: float = 1):
    """The curve as the camera sees it."""
    seen = curves.project(inner(time), seen_by, pen.width, pen.height)
    whole = seen.length()
    pen.stroke_dasharray((0, begins * whole, (ends - begins) * whole, 2 * whole))
    pen.path(seen)
    pen.stroke_dasharray(None)


# What stands in the dark.


def in_the_dark(*things):
    """Things made of the curve, before the camera, lit from over the viewer's shoulder and from behind."""
    return scene(*things, eye(),
                 directional_light((-0.5, -0.8, -0.4), intensity=2600),
                 rect_light((-300, 500, 300), width=500, height=120, intensity=lumens(1600, 600, width=500, height=120)),
                 environment=environment(room(), intensity=700), tonemap="neutral", bloom=0.08)


def treated(time, part: str, mesh, material):
    """A body swept along as much of the curve as there is of that part."""
    there = computed(lambda: stretch(time(), part))
    return model(computed(lambda: mesh(time(), *there())), material=material,
                 visible=computed(lambda: there()[1] - there()[0] > 0.005))


def sparks(time):
    def sizes():
        begins, ends = stretch(time(), "sparks")
        return STREWN.size * ((STREWN.share >= begins) & (STREWN.share < ends))
    return instances(spark(), computed(lambda: STREWN.places(time())), rotation=FACING, scale=computed(sizes),
                     color=STREWN.color)


def four_treatments(time) -> list:
    """All of them on one curve, and the curve itself as a line over them."""
    seen_by = eye()

    def over(pen: Graphics):
        pen.no_fill()
        pen.stroke("#ffffff60")
        line(pen, seen_by, time(), *stretch(time(), "line"))

    moving = computed(lambda: replace(PAPER, color_texture=running(time(), *stretch(time(), "band"))))
    return [in_the_dark(treated(time, "tube", tube, STEEL), treated(time, "band", band, moving), sparks(time)),
            canvas(over, position="absolute", inset=0)]


def seen_as_a_line(call):
    """The curve as a line, with the eight points it goes through and how far each stands off the ring."""
    seen_by = eye()

    def draw(pen: Graphics):
        def seen(points, closed=False):
            return call(curves.curve(points, closed=closed), seen_by, pen.width, pen.height)

        points = inner(0).points
        pen.no_fill()
        pen.stroke(kit.DARK.ash)
        pen.stroke_width(0.8)
        pen.path(seen([(x, 0, z) for x, _, z in points], closed=True))
        uprights = [seen([(x, -0.01, z), (x, y, z)]) for x, y, z in points]
        for upright in uprights:
            pen.path(upright)
        pen.stroke(kit.DARK.foreground)
        pen.stroke_width(1.5)
        pen.path(call(inner(0), seen_by, pen.width, pen.height))
        pen.no_stroke()
        pen.fill(kit.DARK.warm)
        for upright in uprights:
            x, y, _ = upright.point_at_length(upright.length())
            pen.circle(x, y, 3)
    return canvas(draw)


# Each treatment by itself: its name, the call that makes it, and what is shown of what that answers for the curve at the start.
TREATMENTS = [
    ("A line", lambda curve, camera, width, height: curves.project(curve, camera, width, height), seen_as_a_line),
    ("A tube", lambda curve: curves.tube(curve, 7), lambda call: in_the_dark(model(call(inner(0)), material=STEEL))),
    ("A band", lambda wider: curves.ribbon(wider, 30, segments=24),
     lambda call: in_the_dark(model(call(outer(0)), material=PAPER))),
    ("Sparks", lambda places: instances(spark(), places, scale=STREWN.size, color=STREWN.color, rotation=FACING),
     lambda call: in_the_dark(call(STREWN.places(0)))),
]


def descent(pen: Graphics):
    """The word from A on, every row drawn to one length: each cell above is cut in the golden ratio, or taken whole."""
    pen.text_style(kit.MONO, 11)
    for row, word in enumerate(WORDS):
        y, a, b = 17 * row, word.count("A"), word.count("B")
        cells(pen, word, 62, y, pen.width - 62 - 132, 13, min(2, 220 / len(word)))
        pen.fill(kit.PALETTE.ash)
        pen.text_align("right")
        pen.text(f"{len(word)}", 46, y + 11)
        pen.text(f"{a} : {b}", pen.width - 56, y + 11)
        pen.text(f"{a / b:.3f}" if b else "", pen.width, y + 11)
        pen.text_align("left")
