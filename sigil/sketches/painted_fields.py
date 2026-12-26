"""Any mark in any pigment, on one sheet that any light falls on.

A mark is an outline, and one that a brush went along has its line and its
widths too. A pigment is a row of numbers: a colour, how thick it lies, how
rough, how much of a metal and how wet it is, what it gives off, and the brush
that lays it. The painting is a list that names one of each to a row, and the
same list is gone through once for every amount that a surface is told. So a
stroke is written into what the sheet is as well as into its colour: dry paint
stands up in a light that comes in low, wet paint mirrors a panel, metal
flashes as the lamp goes past, and a mark may be raised into a body that casts
a shadow and lights the paint round it.

Heights are added up, so no mark is told what it lies on, and the fine grain of
a face is filled by whatever covers it. A pigment that says None of an amount
leaves what is there, as a glaze does.

EDIT THESE FIRST, a word or a number each
  PAINTING: a row is a mark and a pigment, from the first laid to the last. Make the first "Ultramarine" "Copper", and its colour,
    height, roughness, metal and brush all follow. Its line, its widths, ``load``, which is how many times as thick as its pigment
    lies it is, and ``raised``, how far it stands off the sheet as a body, are each said once. A row more is a mark more, wherever
    it is put: PASS and WORD, which the foot of the page changes, are found by their marks.
  PIGMENTS: a number of one changes every mark in it, and an entry more is a row more of the crossing and one that any mark can
    wear. ``section`` is how high paint stands at a distance in from its edge, LOADED, ROUND or LEVEL, ``brush`` any brush of
    sigil.brush, or None, and ``tooth`` how high the grain of its face stands.
  MARKS: what the crossing sets against the pigments. Any path, any word, any face.
  RELIEF: how many times as high as it is the paint is lit. Below 0 it is sunk. COAT: how rough what is wet is.
  RING, LAP: how far off and how high the key goes round, and the seconds of a round. KEY, PANEL, ROOM: the lights and what
    surrounds the sheet. BENCH: the colour of what it lies on.
  EYE, EXPOSURE, BLOOM: where it is seen from, and how the picture is taken. SHEET, MARGIN: its size and what is left bare.
"""

from collections.abc import Callable, Sequence
from dataclasses import replace
from functools import cache
from json import dumps as json
from math import atan2, cos, degrees, pi, sin, sqrt, tau
from typing import Any, NamedTuple

import numpy as np

from sigil import Gradient, Graphics, Path, Session, brush, fills, kit, shapes, sketch, solids, use_time
from sigil.brush import Brush, Drive
from sigil.color import rgba
from sigil.compositor import layer, stack
from sigil.elements import box, image, rule, text
from sigil.filters import blur
from sigil.plot import dots, label, line, path, plot
from sigil.signals import computed
from sigil.surface import normal
from sigil.text import layout
from sigil.world import (
    camera, cuboid, environment, group, lumens, material, model, plane, point_light, rect_light, scene, spot_light, texture,
)

SHEET, MARGIN = (1600, 1000), 70


# A mark: what is covered, and where a brush went to cover it.

class Mark(NamedTuple):
    region: Path
    spine: Path | None = None
    widths: Sequence[float] = ()
    at: Sequence[float] = ()                    # how far along the spine each width stands
    angle: str = "50deg"                        # the way a brush goes over a mark that has no spine

    def moved(self, x: float, y: float) -> "Mark":
        way = (1, 0, 0, 1, x, y)
        return self._replace(region=self.region.transformed(way), spine=self.spine and self.spine.transformed(way))


def stroke(line: str, widths: Sequence[float], at: Sequence[float] | None = None) -> Mark:
    """A brush drawn along a line and pressed to these widths, spread evenly or at shares of its length."""
    spine = Path.from_svg(line)
    places = [share * spine.length() for share in at or np.linspace(0, 1, len(widths))]
    return Mark(brush.ribbon(spine, widths, at=places), spine, widths, places)


def letters(words: str, x: float, y: float, size: float, font_family="Georgia", font_weight=700, letter_spacing=0.0) -> Mark:
    return Mark(layout(words, font_family=font_family, font_size=size, font_weight=font_weight,
                       letter_spacing=letter_spacing).outline()).moved(x, y)


def field(size: tuple[float, float], margin: float = 0) -> Mark:
    return Mark(shapes.xywh(margin, margin, size[0] - 2 * margin, size[1] - 2 * margin), angle="0deg")


# A pigment. Lengths are in units of the sheet.

def quarter(reach: float) -> tuple:
    """A quarter of a circle, from an edge to ``reach`` in from it."""
    return tuple((reach * at / 8, sqrt(1 - (1 - at / 8) ** 2)) for at in range(9))


ROUND = quarter(18)
LEVEL = quarter(14)
LOADED = (0, 0.3), (8, 0.6), (20, 0.86), (36, 1)                    # low at its sides, so its hairs and no rim make its edge

# The hairs of a brush start and lift apart, so a stroke breaks up at both ends. It splays: pressed lightly it is still wide.
HOG = Brush(size=46, dab=0.24, roundness=0.14, spacing=0.26, bristles=38, scatter=0.01, streak=5, size_by=Drive("pressure", (0.42, 1)),
            dab_by=Drive("random", (0.6, 1.3)), density_by=Drive("progress", (0, 0.7, 1, 1, 1, 1, 1, 0.9, 0.55, 0)))
DRY = replace(HOG, density=0.75, streak=0.7, bristles=46, dab=0.16, scatter=0.03)


class Pigment(NamedTuple):
    color: str
    thick: float = 0
    roughness: float | None = 0.5
    metallic: float | None = 0
    wet: float = 0
    glow: str | None = None                     # the light it gives off
    section: Sequence[tuple[float, float]] = ROUND
    brush: Brush | None = None
    streak: float = 0.28                        # how much one hair of the brush carries more than another
    tooth: float | None = 0                     # how high the grain of its face stands, which what covers it fills


PIGMENTS = {
    "Steel": Pigment("#8c9097", roughness=0.36, metallic=0.9),
    "Gesso": Pigment("#d6cab0", thick=1.2, roughness=0.9, tooth=0.13),
    "Ultramarine": Pigment("#1f3f8f", thick=5, roughness=0.55, section=LOADED, brush=HOG),
    "Prussian": Pigment("#15304f", thick=4.5, roughness=0.5, section=LOADED, brush=HOG),
    "Rust": Pigment("#9a4425", thick=1.6, roughness=0.95, section=LOADED, brush=DRY, tooth=0.7),
    "Copper": Pigment("#c0703f", thick=3.5, roughness=0.3, metallic=0.92),
    "Medium": Pigment("#6a360080", thick=3, roughness=None, metallic=None, wet=1, section=LEVEL, tooth=None),
    "Gilt": Pigment("#e2b45c", thick=5, roughness=0.24, metallic=0.95),
    "Alloy": Pigment("#e8913a", thick=2, roughness=0.3, metallic=0.85, glow="#ff7214"),
    "Ink": Pigment("#3a3a36"),
}


# The painting: a mark and a pigment to a row, from the first laid to the last.

class Laid(NamedTuple):
    mark: Mark
    pigment: str
    load: float = 1                             # times as thick as its pigment lies
    raised: float = 0                           # how far it stands off the sheet, as a body


PASS = stroke("M130 190 C420 110 700 250 980 170 C1200 110 1360 160 1480 130", (10, 96, 128, 84, 12), (0, .08, .45, .8, 1))
SET = {"x": 110, "y": 636, "size": 190, "letter_spacing": 18}
WORD = letters("FIELDS", **SET)                 # this and the pass are changed further down the sheet

PAINTING = [
    Laid(field(SHEET), "Steel"),
    Laid(field(SHEET, MARGIN), "Gesso"),
    Laid(PASS, "Ultramarine"),
    Laid(stroke("M110 330 C380 260 660 390 930 320 C1150 260 1310 330 1490 290", (8, 80, 104, 62, 6), (0, .12, .5, .86, 1)), "Prussian"),
    Laid(stroke("M180 500 C460 440 760 560 1040 490 C1230 445 1360 480 1470 460", (6, 70, 96, 54, 8), (0, .1, .55, .9, 1)),
         "Ultramarine", load=0.8),
    Laid(stroke("M170 255 C520 225 900 260 1440 215", (4, 42, 10, 50, 11, 56, 12, 44, 4)), "Copper"),
    Laid(stroke("M150 650 C230 600 330 640 420 590", (4, 44, 32, 4), (0, .3, .7, 1)), "Rust"),
    Laid(stroke("M1120 600 C1210 555 1320 590 1450 540", (4, 38, 5), (0, .4, 1)), "Rust"),
    Laid(stroke("M1180 860 C1260 815 1350 845 1460 800", (3, 34, 4)), "Rust"),
    Laid(stroke("M700 410 C760 390 830 405 880 385", (3, 26, 3)), "Rust"),
    Laid(stroke("M380 505 C500 470 660 525 800 500", (20, 58, 84, 92, 90, 60, 18), (0, .1, .3, .5, .7, .9, 1)), "Medium"),
    Laid(stroke("M860 515 C940 490 1030 520 1120 500", (16, 76, 14)), "Medium"),
    Laid(stroke("M200 565 C270 548 350 568 420 556", (12, 48, 12)), "Medium"),
    Laid(stroke("M1180 470 C1240 455 1320 470 1380 462", (12, 40, 10)), "Medium"),
    Laid(WORD, "Gilt"),
    Laid(letters("PAINTED FIELDS", 96, 886, 15, "Helvetica", 400, 1.8), "Ink"),
    Laid(letters("dry ridges · wet pools · an alloy stroke that glows", 96, 908, 12, "Helvetica", 400, 1.4), "Ink"),
    Laid(stroke("M1020 830 C1090 760 1170 790 1250 720 C1310 670 1370 680 1430 640", (3, 24, 32, 16, 2), (0, .15, .55, .9, 1)),
         "Alloy", raised=16),
]

PATCH = 320, 200                                # the sheet of one cell of the crossing
MARKS = {
    "Long drag": lambda: stroke("M26 120 C100 62 196 148 294 78", (8, 58, 74, 46, 6)),
    "Banded press": lambda: stroke("M26 112 C100 84 220 124 294 92", (4, 34, 10, 38, 12, 42, 12, 34, 4)),
    "Short scrub": lambda: stroke("M86 130 C130 100 180 118 234 72", (6, 58, 44, 5)),
    "Pool": lambda: Mark(shapes.curve([(70, 104), (128, 56), (206, 66), (262, 108), (196, 148), (120, 142)], closed=True)),
    "A letter": lambda: letters("B", 88, -10, 190),
}
GROUND = PAINTING[1].pigment                    # what every cell is laid on. Every other pigment that has a thickness is crossed
CROSSED = [name for name, pigment in PIGMENTS.items() if pigment.thick and name != GROUND]


# How a row is written into one amount of the sheet.

RELIEF, SPREAD, COAT = 2, 40, 0.04
CUTS = 1.6                                      # how much deeper a hair cuts than it colours
HAIRS = (1, -1), (0.55, 0), (0.3, 1)            # what share of the hairs goes over the mark, and whether they carry less or more


def grey(amount: float | None):
    return None if amount is None else (amount, amount, amount)


def reach(mark: Mark, by: Brush | None) -> Path:
    """What a mark covers: its region, or all that the brush goes over that is drawn along its line."""
    if by is None or not mark.spine:
        return mark.region
    widest = max(mark.widths)
    return brush.ribbon(mark.spine, widest, width_by=by.size_by, pressure=np.divide(mark.widths, widest), at=mark.at)


@cache
def grain(high: float):
    """Short hairs one way over short hairs the other, as a ground is brushed and rubbed down, white where it is ``high``."""
    def hairs(color, angle: str):
        return fills.turbulence(("black", 0.3), (color, 0.7), type="fractalNoise", base_frequency=(0.1, 0.3), num_octaves=2, angle=angle)

    return stack(hairs(grey(high), "24deg"), layer(hairs("white", "-52deg"), blend_mode="multiply")) if high else "black"


def covered(pen: Graphics, mark: Mark, by: Brush | None, coat: int) -> None:
    """A mark in white: filled, or drawn along its line. What has no line is filled first, and gone over from side to side after."""
    if by is None or not (mark.spine or coat or by.density < 1):
        pen.path(mark.region)
    elif mark.spine:
        widest = max(mark.widths)
        brush.paint(pen, mark.spine, by, color="white", size=widest, seed=coat, pressure=np.divide(mark.widths, widest), at=mark.at)
    else:
        # It is no wider than the mark is on the whole, and loaded anew for every line it goes along, so it does not run dry.
        broad = min(by.size, 2 * abs(mark.region.area()) / mark.region.length())
        brush.fill(pen, mark.region, replace(by, density_by=()), color="white", size=broad, seed=coat, angle=mark.angle)


def drawn(rows: list[Laid], paint: Callable[[Laid, Pigment, float], Any], size=SHEET, pigments=PIGMENTS, blend_mode="normal") -> Graphics:
    """One amount of the sheet: every row in what ``paint`` answers for it, on black. None leaves what is there.

    ``paint`` is told the row, its pigment and how much more than the others a hair of the brush carries.
    """
    pen = Graphics(*size)
    pen.no_stroke()
    pen.fill("black")
    pen.rect(0, 0, *size)
    for row in rows:
        pigment = pigments[row.pigment]
        plain = paint(row, pigment, 0)
        if plain is None:
            continue
        # What every hair lays alike is laid once.
        hairs = HAIRS if pigment.brush and paint(row, pigment, pigment.streak) != plain else HAIRS[:1]
        left, top, wide, high = reach(row.mark, pigment.brush).bounds()
        with pen.layer(blend_mode=blend_mode):
            for coat, (share, more) in enumerate(hairs):
                with pen.layer():
                    pen.fill("white")
                    covered(pen, row.mark, pigment.brush and replace(pigment.brush, density=share * pigment.brush.density), coat)
                    with pen.layer(blend_mode="source-in"):
                        pen.fill(paint(row, pigment, more * pigment.streak) if len(hairs) > 1 else plain)
                        pen.rect(left - 9, top - 9, wide + 18, high + 18)      # a hair strays a little out of its mark
    return pen


def in_color(row: Laid, pigment: Pigment, more: float):
    red, green, blue, alpha = rgba(pigment.color)
    return *(min(1, max(0, 1 + more) * each) for each in (red, green, blue)), alpha


def tallest(rows: list[Laid], pigments=PIGMENTS) -> float:
    """As high as the paint may come to: a row and all that was laid before it where it lies, each at its most, and a grain on them."""
    tops = [(reach(row.mark, pigment.brush).bounds(), pigment.thick * row.load * (1 + CUTS * pigment.streak * bool(pigment.brush)))
            for row in rows for pigment in (pigments[row.pigment],)]

    def meet(one, other) -> bool:
        return all(abs(2 * (one[at] - other[at]) + one[at + 2] - other[at + 2]) < one[at + 2] + other[at + 2] for at in (0, 1))

    highest = max((sum(top for under, top in tops[:at + 1] if meet(under, here)) for at, (here, _) in enumerate(tops)), default=0)
    return highest + max((pigments[row.pigment].tooth or 0 for row in rows), default=0) or 1


def heights(rows: list[Laid], size=SHEET, pigments=PIGMENTS) -> tuple[Any, float]:
    """How high the paint stands, each mark from its edge inward by the section of its pigment, and the height that white is."""
    white = tallest(rows, pigments)

    def in_height(row: Laid, pigment: Pigment, more: float):
        high = pigment.thick * row.load * max(0, 1 + CUTS * more) / white
        across = ((grey(high * share), -inward) for inward, share in reversed(pigment.section))
        return fills.distance(reach(row.mark, pigment.brush), *across) if high else None

    tooth = drawn(rows, lambda row, pigment, more: None if pigment.tooth is None else grain(pigment.tooth / white), size, pigments)
    return stack(drawn(rows, in_height, size, pigments, blend_mode="plus-lighter"), layer(tooth, blend_mode="plus-lighter")), white


def told(rows: list[Laid], size=SHEET, pigments=PIGMENTS, relief: float = RELIEF) -> dict[str, Any]:
    """All that the sheet's material is told of a painting, each by the word it is told by."""
    def of(paint):
        return drawn(rows, paint, size, pigments)

    high, white = heights(rows, size, pigments)
    wet, level = heights([row for row in rows if pigments[row.pigment].wet], size, pigments)
    glow = of(lambda row, pigment, more: pigment.glow or "black")
    return {
        "color_texture": of(in_color),
        "normal_texture": normal(blur(high, 0.8), depth=relief * white),
        "roughness_texture": of(lambda row, pigment, more: grey(pigment.roughness)),
        "metallic_texture": of(lambda row, pigment, more: grey(pigment.metallic)),
        "clearcoat_texture": blur(of(lambda row, pigment, more: grey(pigment.wet)), 1),
        "clearcoat_normal_texture": normal(blur(wet, 3), depth=relief * level),
        "emissive_texture": stack(blur(glow, SPREAD), layer(blur(glow, SPREAD / 4), blend_mode="plus-lighter")),
    }


def surface(drawings: dict[str, Any], density: float = 1, glow=1.0):
    """The material of a sheet: one, whatever is painted on it."""
    return material(**{word: texture(drawing, density=density) for word, drawing in drawings.items()},
                    clearcoat_roughness=COAT, emissive="white", emissive_strength=computed(lambda: glow_of(glow) * 0.95 / LIT))


def glow_of(glow) -> float:
    return glow() if callable(glow) else glow


# The studio, in units of the sheet. The sheet lies level, its middle at the origin.

EXPOSURE, BLOOM = 0.78, 0.05
LIT = 998 * EXPOSURE                            # at which a lux on white shows as a part in pi of white
RING, LAP = (1350, 300), 16.0
KEY = {"color": "#fff0dc", "inner_cone_angle": "26deg", "outer_cone_angle": "40deg", "radius": 20, "shadows": True}
PANEL = {"position": (350, 900, -980), "target": (413, 230, -240), "width": 1900, "height": 70, "color": "#e8f0ff"}
EYE = {"position": (-420, 1000, 1120), "target": (20, -100, 140), "fov": "41deg"}
BENCH = "#141312"
WIDE, HIGH = 1360, 740                          # the large picture
SMALL = 325 * HIGH / WIDE                       # how high one a quarter of the sheet wide is


def room() -> Graphics:
    """What surrounds the sheet and metal mirrors: grey above, dark below, with a warm window and a cool one."""
    pen = Graphics(1024, 512)
    pen.no_stroke()
    pen.fill(Gradient.linear(0, 0, 0, 512, [("#747a8a", 0), ("#363a42", 0.49), ("#141417", 0.52), ("#141417", 1)]))
    pen.rect(0, 0, 1024, 512)
    for color, *place in (("#fff0d8", 204, 113, 102, 82), ("#c4d6f4", 712, 107, 51, 123)):
        pen.fill(color)
        pen.rect(*place)
    return pen


ROOM = environment(room(), intensity=0.5, diffuse=1.1)


def key_at(turn: float) -> tuple[float, float, float]:
    """Where the key stands on its ring, a share of the way round from before the sheet."""
    across, high = RING
    return across * sin(tau * turn), high, across * cos(tau * turn)


def key(turn, **said):
    """The travelling lamp, turned to the middle of the sheet. It knows nothing of what is painted there."""
    return spot_light(computed(lambda: key_at(turn())), (0, 0, 0), intensity=lumens(9, RING[0]), **{**KEY, **said})


def panel(lux: float = 1.2, **said):
    """A lit panel behind and over the sheet, which only what is wet and level mirrors whole."""
    said = {**PANEL, **said}
    size = {"width": said["width"], "height": said["height"]}
    return rect_light(**said, intensity=lumens(lux, 1000, **size))


def middle(row: Laid, size=SHEET) -> tuple[float, float]:
    left, top, wide, high = row.mark.region.bounds()
    return left + wide / 2 - size[0] / 2, size[1] / 2 - top - high / 2


def solid(pigment: Pigment, **said):
    """A pigment all the way through, for what is modelled and not painted."""
    return material(pigment.color, metallic=pigment.metallic or 0, roughness=0.5 if pigment.roughness is None else pigment.roughness,
                    clearcoat=pigment.wet, clearcoat_roughness=COAT, **said)


def body(row: Laid, pigment: Pigment, glow, size=SHEET):
    """Any mark raised off the sheet, where it is painted and in its own pigment."""
    outline = row.mark.region.transformed((1, 0, 0, 1, -size[0] / 2, -size[1] / 2))
    return model(solids.extrude(outline, row.raised, bevel_size=min(3, row.raised / 3)), position=(0, 0, row.raised / 2), material=solid(
        pigment, emissive=pigment.glow or "black", emissive_strength=computed(lambda: 0.6 * glow_of(glow) / LIT)))


def lamp(row: Laid, pigment: Pigment, glow, size=SHEET):
    """The light that a mark gives the paint round it, from over its middle, as far up as half the way across it."""
    _, _, wide, high = row.mark.region.bounds()
    up = max(wide, high) / 2
    return point_light((*middle(row, size), row.raised + up), radius=0.1 * up, range=5 * up, color=pigment.glow,
                       intensity=computed(lambda: lumens(0.9 * glow_of(glow), up)))


def sheet(rows: list[Laid], size=SHEET, pigments=PIGMENTS, relief=RELIEF, density: float = 1, glow=1.0, worn=None):
    """A painting on a plate of its first pigment, with what of it is raised and what gives light. It stands upright, facing the viewer."""
    named = [(row, pigments[row.pigment]) for row in rows]
    return group(
        plane(*size, position=(0, 0, 0.5), material=worn or surface(told(rows, size, pigments, relief), density, glow)),
        cuboid(*size, 46, radius=5, position=(0, 0, -23), material=solid(pigments[rows[0].pigment])),
        *(body(row, pigment, glow, size) for row, pigment in named if row.raised),
        *(lamp(row, pigment, glow, size) for row, pigment in named if row.raised and pigment.glow))


def shown(*things, **said):
    return scene(*things, **{"environment": ROOM, "exposure": LIT, "tonemap": "neutral", "bloom": BLOOM, "background": "#0c0d0f", **said})


def studio(rows=PAINTING, turn=lambda: 11 / LAP, lights=None, eye=EYE, height: float = HIGH, **said):
    """The sheet on a bench under the key and the panel."""
    laid = sheet(rows, **said)
    laid.rotation = -pi / 2, 0, 0
    return shown(laid, *(lights or (key(turn), panel())), camera(**eye, near=40),
                 plane(9000, 6000, position=(0, -46, 0), rotation=(-pi / 2, 0, 0), material=material(BENCH, roughness=0.85)), height=height)


# The pieces of the page.

NAMES = {id(each): name for name, each in (("HOG", HOG), ("DRY", DRY), ("LOADED", LOADED), ("ROUND", ROUND), ("LEVEL", LEVEL))}
CUT = 558                                       # how far across the sheet its heights are read, from its top to its foot
PLACE = {"position": (640, 530), "height": 330}   # the place that is seen under three lights
CELL = {"position": (0, -300, 560), "target": (0, -5, 0), "fov": "15deg"}


def said(pigment: Pigment) -> str:
    """What an entry of PIGMENTS states, as it is written there."""
    stated = {word: value for word, value in pigment._asdict().items() if value != Pigment._field_defaults.get(word, ...)}
    return f'Pigment("{stated.pop("color")}", ' + ", ".join(
        f"{word}={NAMES.get(id(value)) or (json(value) if value is not None else None)}" for word, value in stated.items()) + ")"


def read(maps: list[tuple[Graphics, float]], size) -> list[np.ndarray]:
    """The heights that stand in each map, a number to a unit of the sheet."""
    across, down = size

    @sketch(size=(across, down * len(maps)))
    def pile():
        return box(image(high, width=across, height=down) for high, _ in maps)

    seen = np.frombuffer(Session(pile).frame(0).draw("device", pixel_ratio=1).image().rgba8(), np.uint8)
    return [each * white / 255 for each, (_, white) in zip(seen.reshape(len(maps), down, across, 4)[..., 0], maps)]


def cell(row: Laid, height: float):
    """One mark in one pigment, on the ground. The key comes in as low as it does over the painting, and a panel stands behind."""
    laid = sheet([Laid(field(PATCH), GROUND), row], PATCH, density=1.4)
    across, high = RING
    lamp = spot_light((-0.8 * across, 0.6 * across, high), (0, 0, 0), intensity=lumens(7.5, across), **{**KEY, "shadows": False})
    return shown(laid, lamp, panel(0.12, position=(0, 330, 560), target=(0, 0, 0), width=260, height=26), camera(**CELL), height=height)


def measured(high: np.ndarray) -> str:
    """How much of its sheet a mark covers, how high it stands and how steep its paint is, from its heights."""
    steep = np.hypot(*np.gradient(RELIEF * high))[high > 0]
    return f"{(high > 0).mean():.0%} of it, {high.max():.1f} high, {degrees(np.arctan(np.percentile(steep, 95))):.0f}° steep"


def crossing():
    marks = {name: call() for name, call in MARKS.items()}
    rows = [Laid(mark, pigment) for pigment in CROSSED for mark in marks.values()]
    height = 0.615 * ((WIDE - 196) / len(marks) - 10)            # as high to its width as a cell is, however many stand in a row
    cells = [box(cell(row, height), text(measured(high), classes="caption"), gap=5)
             for row, high in zip(rows, read([heights([row], PATCH) for row in rows], PATCH))]
    return box(
        text(""), *(box(text(name, classes="label"), text(kit.source(call), classes="code")) for name, call in MARKS.items()),
        *(part for at, pigment in enumerate(CROSSED) for part in (
            box(text(pigment, classes="label"), text(said(PIGMENTS[pigment]), classes="code")),
            *cells[at * len(marks):(at + 1) * len(marks)])),
        classes="crossing", grid_template_columns=f"196px repeat({len(marks)}, 1fr)")


def outlined():
    """The painting as it is written: every mark by its outline, with the line of its brush and its place in the list."""
    ink, ash = kit.PALETTE.figure, kit.PALETTE.ash
    rows = list(enumerate(PAINTING))
    return plot(
        *(path(row.mark.region, stroke=ink, stroke_width=0.8) for _, row in rows),
        *(path(row.mark.spine, stroke=ash, stroke_width=0.8, stroke_dasharray=(4, 3)) for _, row in rows if row.mark.spine),
        path(Path.line(CUT, 0, CUT, SHEET[1]), stroke=kit.PALETTE.warm, stroke_width=1.5),
        *(label(str(at + 1), *numbered(row.mark), text_align="right" if row.mark.spine else "left", offset=(-4, 4) if row.mark.spine else (3, 2),
                font_weight=700) for at, row in rows),
        view_box=(0, 0, SHEET[0] + 50, SHEET[1]))


def numbered(mark: Mark) -> tuple[float, float]:
    """Where the number of a mark stands: before a stroke, and at the corner of what has no line to begin at."""
    left, top, wide, _ = mark.region.bounds()
    return mark.spine.point_at_length(0)[:2] if mark.spine else (left + wide, top)


def under_the_cut(rows: list[Laid]) -> dict[int, str]:
    """The marks that the cut goes through, by the middle of where it does. Two that lie on one another are named together."""
    met: dict[int, str] = {}
    for at, row in enumerate(rows):
        inside = [down for down in range(0, SHEET[1], 2) if row.mark.region.contains(CUT, down)]
        if not inside or PIGMENTS[row.pigment].thick < 2:
            continue
        middle = sum(inside) // len(inside)
        near = next((down for down in met if abs(down - middle) < 45), middle)
        met[near] = f"{met[near]}, {at + 1}" if near in met else str(at + 1)
    return met


def section_of(high: np.ndarray):
    """The paint cut through, its heights enlarged against its width."""
    return kit.chart(
        line(list(enumerate(high[:, CUT])), stroke=kit.PALETTE.warm, stroke_width=1.2),
        *(label(name, down, 13, font_weight=700) for down, name in under_the_cut(PAINTING).items()),
        x=(0, SHEET[1]), y=(0, 16), y_ticks=(0, 5, 10), x_ticks={0: "top", 250: "250", 500: "500", 750: "750", 1000: "foot"}, width="100%", height=128)


def ring(turn):
    """The key on its ring, from above: the sheet, the way round and the light it sends in."""
    across, _ = RING
    left, down = -SHEET[0] / 2, -SHEET[1] / 2

    def ray():
        x, _, z = key_at(turn())
        return line([(0, 0), (x, z)], stroke=kit.PALETTE.warm, stroke_width=1.5), dots([(x, z)], radius=6, fill=kit.PALETTE.warm)

    return plot(
        path(Path.circle(0, 0, across), stroke=kit.PALETTE.ash, stroke_width=0.8, stroke_dasharray=(4, 3)),
        path(shapes.xywh(left, down, *SHEET), fill=kit.PALETTE.background, stroke=kit.PALETTE.figure, stroke_width=1),
        *(path(row.mark.region.transformed((1, 0, 0, 1, left, down)), fill=kit.PALETTE.figure) for row in PAINTING[2:]),
        computed(lambda: ray()[0]), computed(lambda: ray()[1]),
        view_box=(-across - 90, -across - 90, 2 * across + 180, 2 * across + 180))


def listed():
    """The rows of the painting, each as long, as wide and as thick as it was found to be."""
    def size_of(row: Laid) -> str:
        if row.mark.spine:
            return f"{row.mark.spine.length():,.0f} long, {max(row.mark.widths):g} wide"
        _, _, wide, high = row.mark.region.bounds()
        return f"{wide:,.0f} by {high:,.0f}"

    return kit.table([(kit.tag(at + 1, row.pigment), size_of(row), f"{PIGMENTS[row.pigment].thick * row.load:g}")
                      for at, row in enumerate(PAINTING)], heads=("", "its mark", "thick"), left=[1])


def whole(drawing):
    """A map of the sheet, shown small."""
    return kit.thumbnail(image(drawing, width=SHEET[0], height=SHEET[1]), size=SHEET, width=325)


def from_the_side(x: float, y: float):
    """A light as low over the sheet as the key is."""
    return spot_light((x - 1250, y + 500, RING[1]), (x, y, 0), intensity=lumens(7, 1380), color="#fff0dc")


def close(*lights, worn, height: float = 258):
    """One place of the painting from straight above, a little from its foot."""
    x, y = PLACE["position"]
    x, y = x - SHEET[0] / 2, SHEET[1] / 2 - y
    return shown(plane(*SHEET, material=worn), *(lamp(x, y) for lamp in lights),
                 camera((x, y - 420, 900), (x, y, 0), fov=2 * atan2(PLACE["height"] / 2, 993)), height=height)


def replaced(laid: Mark, **words) -> list[Laid]:
    """The painting with the row that lays a mark told otherwise. A mark that no row lays changes nothing."""
    return [row._replace(**words) if row.mark is laid else row for row in PAINTING]


@sketch(size=(1440, 4480), capture_at=11, pixel_ratio=2)
def painted_fields():
    time = use_time()
    turn = computed(lambda: time() / LAP % 1)
    glow = computed(lambda: 0.85 + 0.25 * sin(2 * tau * turn()))
    drawings = told(PAINTING)
    worn = surface(drawings, density=0.75)
    high, = read([heights(PAINTING)], SHEET)

    def map_of(word: str, code: str, caption: str):
        return kit.figure(whole(drawings[word]), label=word, code=code, caption=caption)

    def changed(name: str, code: str, caption: str, **words):
        return kit.figure(studio(height=SMALL, density=0.3, **words), label=name, code=code, caption=caption)

    def seen_close(name: str, code: str, caption: str, **words):
        return kit.figure(close(from_the_side, worn=surface(told(PAINTING, **words), density=0.5), height=SMALL),
                          label=name, code=code, caption=caption)

    # What the first edit changes the long pass to: the first of these that it is not in already.
    other = next((name for name in ("Copper", *CROSSED) if replaced(PASS, pigment=name) != PAINTING), "Copper")

    return kit.stage(
        studio(turn=turn, glow=glow, worn=worn),
        kit.columns(
            kit.section("The list, drawn", kit.well(outlined(), padding=10, height=360, place="stretch"),
                        kit.well(section_of(high), padding=(8, 12), place="stretch"),
                        text(f"The heights along the red cut, read from the map: {high[:, CUT].max():.1f} units at the most, where "
                             "one mark lies on another. Each is told how thick it is and not what is under it.", classes="caption")),
            kit.section("The list", listed()),
            kit.section("The key", kit.numeral(
                computed(lambda: f"{360 * turn():.0f}"), "°", caption=computed(lambda:
                    f"round the sheet. The alloy gives {glow():.2f} of its light to itself and to the paint.")),
                kit.table([("Once round", f"{LAP:g} s"), ("From the middle", f"{RING[0]:,}"), ("Over the sheet", RING[1]),
                           ("So it comes in at", f"{degrees(atan2(RING[1], RING[0])):.1f}°")]),
                kit.well(ring(turn), padding=6, height=208, place="stretch")),
            spans=(5, 4, 3)),
        kit.section("Any mark in any pigment", crossing(), note=f"Each cell is one row laid on {GROUND.lower()}, by one call and under one light. "
                    "Under it, how much is covered, how high it stands over the ground and how steep it is where it is steepest."),
        kit.section("One list, every amount", kit.comparison(
            map_of("color_texture", "drawn(PAINTING, in_color)", "The hairs of a brush carry more or less."),
            map_of("normal_texture", "normal(heights(PAINTING))", "Which way it faces. Heights are added up."),
            map_of("roughness_texture", "pigment.roughness", "White is dull. A glaze leaves what is there."),
            map_of("metallic_texture", "pigment.metallic", "Steel, copper, gilt and alloy.")),
            kit.comparison(
            map_of("clearcoat_texture", "pigment.wet", "Where medium is still wet."),
            map_of("clearcoat_normal_texture", "normal(...)", "Its own face, level over the ridges."),
            map_of("emissive_texture", "blur(..., SPREAD)", "What glows, and the paint it reaches."),
            kit.figure(shown(plane(*SHEET, material=worn), spot_light((-900, 900, 900), (0, 0, 0), intensity=lumens(4, 1560), color="#fff0dc",
                                                                     outer_cone_angle="50deg"),
                             camera((0, 0, 1000), orthographic=SHEET[1]), height="auto", aspect_ratio=1.6),
                       label="material(...)", code="surface(told(PAINTING))", caption="All of them worn at once.")),
            note="The list is gone through once for each word of the material."),
        kit.section("Three lights on one place", kit.comparison(
            kit.figure(close(from_the_side, worn=worn),
                       label="From the side", code="spot_light(...)", caption="Paint that stands up has a bright side and a dark one."),
            kit.figure(close(lambda x, y: spot_light((x, y + 200, 1300), (x, y, 0), radius=80, intensity=lumens(3, 1315), color="#fff0dc"),
                             worn=worn),
                       label="From above", code="spot_light(...)", caption="The colours are left, and the relief is gone."),
            kit.figure(close(lambda x, y: panel(2, position=(x - 60, y + 470, 900), target=(x, y, 0), width=420, height=110), worn=worn),
                       label="A panel, mirrored", code="rect_light(...)", caption="What is wet and level shows it whole. Metal shows it in its edges."))),
        kit.section("One word changed",
            kit.comparison(
                changed("As it is", "PAINTING", "The list as it stands."),
                changed("Another pigment", f'pigment="{other}"', "The first edit. All that a pigment says comes with it.",
                        rows=replaced(PASS, pigment=other)),
                changed("Another word", 'letters("R&B", ...)', "Holes and all.",
                        rows=replaced(WORD, mark=letters("R&B", **SET))),
                changed("Raised", "raised=46", "The word is a body, and casts.", rows=replaced(WORD, raised=46))),
            kit.comparison(
                changed("Another ground", 'Pigment("#1c1c1e", ...)', "Every mark as it was.",
                        pigments={**PIGMENTS, GROUND: PIGMENTS[GROUND]._replace(color="#1c1c1e")}),
                changed("Another hour", "turn=0.3", "The key five seconds round from where it starts.", turn=lambda: 0.3),
                seen_close("Laid without a brush", "brush=None", "Close, and from the side. No hair, and no end that breaks up.",
                           pigments={name: pigment._replace(brush=None) for name, pigment in PIGMENTS.items()}),
                seen_close("Sunk", "relief=-2", "Close, and from the side. Every ridge is a groove.", relief=-2)),
            note="The same studio, made again by the same call."),
        title="Painted fields",
        subtitle="Any mark in any pigment, on one sheet that any light falls on. A stroke is written into what the sheet is, "
                 "as well as into its colour.",
        footer="Heights are held in 256 levels, so a long gentle slope is a stair in a low light. What is painted casts no shadow, however "
               "thick it is said to be: only what is raised does.",
        stylesheet=[
            kit.STYLESHEET,
            rule(".crossing", display="grid", gap=(14, 10)),
            rule(".code", font_size=10), rule(".caption", font_size=11), rule(".table", font_size=11.5),
        ])
