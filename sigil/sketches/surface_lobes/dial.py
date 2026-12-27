"""The dial a lobe is drawn on: rings of light, the lamp's ray, and the surface cut through under them."""

from collections.abc import Callable
from dataclasses import replace
from math import acos, atan2, cos, degrees, pi, radians, sin, tau

import numpy as np

from sigil import Gradient, Graphics, kit
from sigil.compositor import Node
from sigil.elements import box
from sigil.world import Material

from surface_lobes.optics import ANGLES, LUMINANCE, in_plane, lobe, shown, unit, widths_of
from surface_lobes.reading import levels_of
from surface_lobes.things import LAMP, Thing

ROOM = kit.DARK
DECADES = (-3, 3)       # the middle and the outermost ring, as powers of ten: each ring is ten times the light
RINGS = 5               # how many rings a dial of even steps has
DEEP = 22               # how much of the surface is shown under a dial


def there(made: Material, drawn: dict[str, Node], place: tuple[float, float]) -> Material:
    """What a surface is made of at one place of its drawings, each of which is read there as the surface wears it."""
    for name, drawing in drawn.items():
        wide, high = 1024, 512
        level = levels_of(lambda: box(width=wide, height=high, background=drawing), wide, high)[int(place[1] * high), int(place[0] * wide)]
        made = replace(made, **{name: css(255 * level) if name == "color" else float(getattr(made, name) * level[0])})
    return made


class Reading:
    """A thing's ringed spot as an instrument has it: the lamp swings in one plane there, and the light is read all round that plane."""

    def __init__(self, thing: Thing):
        self.thing = thing
        self.made = there(thing.made, thing.drawn, thing.spot.place)
        self.bare = there(thing.bare, thing.drawn, thing.beside or thing.spot.place)
        out, along = thing.spot.out, thing.spot.along
        # The lamp goes from left to right, so its plane holds that way and the way the surface faces.
        level = unit(np.array([1.0, 0, 0]) - out[0] * out)
        self.axes = np.stack([along, np.cross(out, along), out])
        self.away = in_plane(ANGLES, atan2(*(self.axes @ level)[1::-1]))
        self.level = level

    def lamp(self, swing: float) -> np.ndarray:
        """Where the lamp stands, as the surface has it."""
        return self.axes @ unit((-swing, *LAMP))

    def leaning(self, swing: float) -> float:
        """How far from the normal the lamp stands, to the right of it."""
        toward = unit((-swing, *LAMP))
        return atan2(float(toward @ self.level), float(toward @ self.thing.spot.out))

    def lobes(self, swing: float) -> tuple[np.ndarray, np.ndarray]:
        """What the spot sends each way with the layer, and what it would without."""
        return tuple(lobe(made, self.lamp(swing), self.away) for made in (self.made, self.bare))

    def measured(self, swing: float) -> str:
        """The width of the lobe in words, or for fibres, which have no middle, which way they send most."""
        lamp = self.lamp(swing)
        one, two, strongest = widths_of(self.made, lamp)
        film = f"{self.made.iridescence_thickness:.0f} nm: " if self.made.iridescence else ""
        if self.thing.cut == "pile":
            slant = degrees(acos(min(strongest[2], 1)))
            return f"most at {slant:.0f}°, {'lamp' if strongest[:2] @ lamp[:2] >= 0 else 'far'} side" if slant > 5 else "most straight out"
        wide = [f"{each:.0f}°" if each >= 1 else "under 1°" for each in (one, two)]
        return film + (f"{wide[0]} by {wide[1]} wide" if self.made.anisotropy else f"{wide[0]} wide")


def far_out(sent: np.ndarray, reach: float, even: float | None = None) -> np.ndarray:
    """How far from the middle so much light is drawn."""
    strength = sent @ LUMINANCE
    if even:
        return reach * np.clip(strength / even, 0, 1)
    return reach * np.clip((np.log10(np.maximum(strength, 1e-9)) - DECADES[0]) / (DECADES[1] - DECADES[0]), 0, 1)


def rings(reach: float, even: float | None = None) -> np.ndarray:
    return np.linspace(0, reach, (RINGS if even else DECADES[1] - DECADES[0]) + 1)[1:]


def css(color) -> str:
    return "rgb({:.0f} {:.0f} {:.0f})".format(*color)


def outline(sent: np.ndarray, reach: float, even: float | None = None) -> np.ndarray:
    far = far_out(sent, reach, even)
    return np.stack([far * np.sin(ANGLES), -far * np.cos(ANGLES)], axis=1)


def field(pen: Graphics, reach: float, even: float | None = None):
    """The empty dial: its rings, and the normal."""
    pen.no_fill()
    pen.stroke(ROOM.rule)
    pen.stroke_width(0.75)
    for ring in rings(reach, even):
        pen.arc(0, 0, ring, ring, pi, tau)
    pen.line(0, 0, 0, -reach)


def filled(pen: Graphics, sent: np.ndarray, away: np.ndarray, reach: float, even: float | None = None, upto: float | None = None):
    """A lobe in the colours it has from each side. With ``upto``, only what an eye that goes round has passed is bright."""
    edge, colors = outline(sent, reach, even), shown(sent, away)
    pen.no_stroke()
    pen.fill(Gradient.conic(0, 0, -pi, 0, [(css(color), at / 90) for at, color in enumerate(colors[::len(ANGLES) // 90])]))
    if upto is None:
        pen.polygon([(0, 0), *edge.tolist()])
    else:
        with pen.layer(opacity=0.35):
            pen.polygon([(0, 0), *edge.tolist()])
        pen.polygon([(0, 0), *edge[ANGLES <= upto].tolist(), (0, 0)])
    pen.no_fill()
    pen.stroke(ROOM.ash)                                # a dark lobe would be lost on a dark ground without it
    pen.stroke_width(0.75)
    pen.polygon(edge, closed=False)


def dashed(pen: Graphics, sent: np.ndarray, reach: float, even: float | None = None):
    pen.no_fill()
    pen.stroke([(ROOM.foreground, 1), (ROOM.background, 2.4)])
    pen.stroke_dasharray((3, 2.5))
    pen.polygon(outline(sent, reach, even), closed=False)
    pen.stroke_dasharray(None)


def ray(pen: Graphics, lamp: float, reach: float):
    pen.stroke(ROOM.warm)
    pen.stroke_width(1.25)
    pen.line(reach * sin(lamp), -reach * cos(lamp), 0, 0)
    pen.no_stroke()
    pen.fill(ROOM.warm)
    pen.circle(reach * sin(lamp), -reach * cos(lamp), 3.5)


def dial(pen: Graphics, reading: Reading, swing: float, reach: float, reader: float | None = None):
    """A spot's lobe over the surface that sends it back, and dashed the one it would have without its layer."""
    thing = reading.thing
    pen.translate(reach + 4, reach + 6)
    field(pen, reach, thing.even)
    sent, bare = reading.lobes(swing)
    filled(pen, sent, reading.away, reach, thing.even, reader)
    dashed(pen, bare, reach, thing.even)
    ray(pen, reading.leaning(swing), reach)
    CUTS[thing.cut](pen, reach, np.random.default_rng(2))


# The surfaces, cut along the plane the lamp swings in. Zero is their top, and DEEP how much of them is seen.

def _ground(pen: Graphics, reach: float, color: str, top: float = 0):
    pen.no_stroke()
    pen.fill(color)
    pen.rect(-reach, top, 2 * reach, DEEP - top)


def _flakes(pen, reach, chance):
    """A level coat, and under it flakes that lie nearly flat in coloured resin."""
    _ground(pen, reach, "#0e3f9e", 7)
    pen.fill("rgb(255 255 255 / 0.2)")
    pen.rect(-reach, 0, 2 * reach, 7)
    pen.stroke("#c9dcff")
    pen.stroke_width(1.1)
    for x in np.arange(-reach + 4, reach - 3, 4.5):
        lean, y, long = chance.normal(0, 0.16), chance.uniform(9.5, DEEP - 2), chance.uniform(2.5, 4.5)
        pen.line(float(x) - long * cos(lean), float(y) - long * sin(lean), float(x) + long * cos(lean), float(y) + long * sin(lean))
    pen.stroke(ROOM.foreground)
    pen.stroke_width(0.8)
    pen.line(-reach, 0, reach, 0)


def _grooves(pen, reach, chance):
    """Two walls to a groove, as steep as one another, and level vinyl between."""
    pen.no_stroke()
    pen.fill("#4a4843")
    edge = [(-reach, 0.0)]
    x = -reach + 3
    while x < reach - 14:
        wide = 11 + chance.uniform(-1.5, 1.5)
        edge += [(x, 0), (x + wide / 2, wide / 2), (x + wide, 0)]
        x += wide + 2.5
    pen.polygon([*edge, (reach, 0), (reach, DEEP), (-reach, DEEP)])


def _scratches(pen, reach, chance):
    along = np.arange(-reach, reach + 1, 2.0)
    height = np.abs(np.convolve(chance.normal(0, 4.2, len(along) + 2), (0.25, 0.5, 0.25), mode="valid"))
    pen.no_stroke()
    pen.fill("#b9bbc0")
    pen.polygon([*zip(along.tolist(), height.tolist()), (reach, DEEP), (-reach, DEEP)])


def _floats(pen, reach, chance):
    """Long threads side by side, seen on their ends, over the one that ties them."""
    _ground(pen, reach, "#3a0812", 9)
    pen.no_fill()
    pen.stroke("#7c1d2f")
    pen.stroke_width(3)
    along = np.arange(-reach, reach + 1, 2.0)
    pen.polygon([(float(x), 14 + 2.5 * sin(x / 9)) for x in along], closed=False)
    pen.stroke("#ffb3bd")
    pen.stroke_width(0.7)
    pen.fill("#b3223b")
    for x in np.arange(-reach + 3, reach, 6.0):
        pen.ellipse(float(x), 4.6 + float(chance.uniform(-0.4, 0.4)), 3.2, 4.4)


def _pile(pen, reach, chance):
    _ground(pen, reach, "#54246a", 16)
    x = np.arange(-reach + 1, reach, 1.7)
    lean = chance.normal(0, 0.10, len(x)) * 15
    _hairs(pen, "#8a5cae", x, 17.0, x + lean, chance.uniform(0, 1.4, len(x)))
    _hairs(pen, "#f0e0ff", x + 0.75 * lean, 4.0, x + lean, chance.uniform(0, 1.4, len(x)))


def _fuzz(pen, reach, chance):
    _ground(pen, reach, "#d9793a", 10)
    pen.fill("#f0b070")
    pen.rect(-reach, 10, 2 * reach, 1.6)
    x = np.arange(-reach + 2, reach, 3.4)
    _hairs(pen, "#ffe6cc", x, 10.0, x + chance.normal(0, 3.4, len(x)), chance.uniform(0, 4, len(x)))


def _hairs(pen, color, x, foot, tips, tops):
    pen.stroke(color)
    pen.stroke_width(0.8)
    pen.lines(np.stack([x, np.broadcast_to(foot, x.shape), tips, tops], axis=1))


def _film(pen, reach, chance):
    """Water between two faces, and air on either side."""
    pen.no_stroke()
    pen.fill("rgb(160 215 255 / 0.28)")
    pen.rect(-reach, 0, 2 * reach, 5)
    pen.stroke(ROOM.foreground)
    pen.stroke_width(0.8)
    pen.line(-reach, 0, reach, 0)
    pen.line(-reach, 5, reach, 5)


def _oxide(pen, reach, chance):
    """Oxide that thickens toward the weld, over steel."""
    _ground(pen, reach, "#8f8b86", 1.5)
    pen.fill(Gradient.linear(-reach, 0, reach, 0, [("#c9a45a", 0), ("#8a4a2a", 0.45), ("#4a2a6a", 0.75), ("#2a4a9a", 1)]))
    pen.polygon([(-reach, 0), (reach, 0), (reach, 9), (-reach, 2)])


CUTS: dict[str, Callable] = {"flakes": _flakes, "grooves": _grooves, "scratches": _scratches, "floats": _floats, "pile": _pile,
                             "fuzz": _fuzz, "film": _film, "oxide": _oxide}


def explained(pen: Graphics, reading: Reading, swing: float, reader: float):
    """The car door's lobes, large, with a name to each part and an eye that goes round them and reads."""
    reach = 186
    pen.translate(12, 8)
    dial(pen, reading, swing, reach, reader)
    sent, bare = reading.lobes(swing)
    lamp = reading.leaning(swing)

    def tip(lobe: np.ndarray, angle: float) -> tuple[float, float]:
        far = float(np.interp(angle, ANGLES, far_out(lobe, reach)))
        return far * sin(angle), -far * cos(angle)

    # The eye on the outermost ring, and what it reads from there.
    pen.stroke(ROOM.foreground)
    pen.stroke_width(1)
    pen.line(*tip(sent, reader), reach * sin(reader), -reach * cos(reader))
    pen.fill(ROOM.background)
    pen.circle(reach * sin(reader), -reach * cos(reader), 5)
    pen.no_stroke()
    pen.fill(ROOM.foreground)
    pen.circle(reach * sin(reader), -reach * cos(reader), 2)

    read = float(np.interp(reader, ANGLES, sent @ LUMINANCE))
    ring = rings(reach)[-2]
    pen.text_style(font_family=kit.SANS, font_size=12)
    for down, part, says in (
        (-170, tip(sent, -lamp), ("The coat mirrors the lamp: narrow, and", "white, since varnish mirrors every wave alike")),
        (-122, (ring * sin(1.0), -ring * cos(1.0)), ("Each ring is ten times", "the light of the one within")),
        (-74, tip(bare, radians(48)), ("The flakes: broad, and blue, since they mirror", "through the resin. At a slant hardly any do")),
        (-26, tip(bare, radians(80)), ("Dashed: the same paint past the tape,", "which has no coat")),
        (22, (reach, 14), ("Cut through: flakes a few degrees from flat",)),
    ):
        pen.no_fill()
        pen.stroke(ROOM.ash)
        pen.stroke_width(0.75)
        pen.polygon([part, (206, down - 4), (214, down - 4)], closed=False)
        pen.no_stroke()
        pen.fill(ROOM.foreground)
        for line, words in enumerate(says):
            pen.text(words, 219, down + 15 * line)
    pen.text_style(font_family=kit.MONO, font_size=11)
    pen.fill(ROOM.ash)
    pen.text(f"at {round(degrees(reader))}°", -reach, -reach + 4)
    pen.text(f"{read:.3f}", -reach, -reach + 19)
