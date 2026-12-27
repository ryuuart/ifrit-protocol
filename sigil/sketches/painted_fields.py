"""Paint is a body laid on another body: a panel of a wheat field, painted by one list of passes, under a lamp that swings over it.

Everything seen here follows from how thick paint lies, how stiff it was and
what it met. A full brush covers all, and a starved one breaks over the ridges
beneath. Laid into wet paint a stroke takes it up and carries it along; over dry
paint it does not. A clear paint lies thin on crests and deep in valleys. Leaf
is a mirror over red clay, and shows it where it is rubbed. So a pass is told a
tool, its paints and where it goes, and finds the rest under it.

The panel is worked as a painter's reconstruction is. Down its left side each of
the first coats stops a step further in than the one before, from bare oak to
finished paint. Its old varnish has been cleaned from one window of the sky,
where old holes are filled and matched, and low in the wheat a piece is lost.

The lists are worked through in ``painted_fields/``: how paint is laid in
``laying``, what leaf, varnish and years do in ``ageing``, where each stroke
goes in ``picture``, and what stands on the table in ``bench``.

EDIT THESE FIRST, a word or a number each
  PAINTS: a row is a paint. ``body`` is how high a full brush leaves it, ``stiff`` whether it keeps the mark of every hair or flows
    level, ``hides`` how much light it scatters, so that 0 is a glaze, and ``glow`` what it gives back under ultraviolet. Every
    stroke of it follows, on the panel and in the crossing.
  TOOLS: ``load`` how full it is and ``runs`` how far it goes on that, ``furrow`` how deep its hairs cut, ``lip`` what it shoves
    aside and ``pick`` how much wet paint it takes up.
  PASSES: from the wood up, a tool, its paints and where they go. Leave one out, or change one word of it.
  AGES: what has been done to a panel since. WINDOW, LOSS, FILLED: where the varnish is off, where the paint is gone too, and which holes are mended.
  CROSSED, STROKES: what the crossing sets against each other. CLOSE, PLACE, PASSAGE: what is seen close.
  LAMP, SWING: how far off and how low over the panel the lamp is, and the seconds from side to side and back.
  CUT: where the panel is cut through.
"""

from collections.abc import Callable
from dataclasses import dataclass, field
from functools import cache
from math import acos, atan2, cos, degrees, hypot, pi, radians, sin, sqrt, tau
from typing import NamedTuple

import numpy as np

from sigil import Gradient, Graphics, Image, Path, kit, shapes, sketch, use_time
from sigil.color import mix
from sigil.elements import box, image, row, rule, text
from sigil.plot import dots, line, path, plot
from sigil.signals import computed
from sigil.world import camera, cuboid, environment, group, lumens, material, model, plane, rect_light, scene, spot_light

from painted_fields import ageing, bench, picture
from painted_fields.ageing import disc, gild, planed
from painted_fields.laying import Mark, Paint, Sheet, Tool, bowed, encoded, glaze, lay, linear, noise, reached, scratch, smoothstep
from painted_fields.picture import BARE, HIGH, ROUND, SUN, WHOLE, WIDE, coats, ditch
from painted_fields.wearing import MAPS, body, maps, picture as drawn, worn

# A unit is half a millimetre, and the panel is 80 centimetres by 50.

PAINTS = {
    "Gesso": Paint("#e6dfcf", 1.4, stiff=0.3, hides=3, oil=0.05, glow="#4a5b80"),
    "Bone black": Paint("#1b1917", 0.07, stiff=0.5, hides=12, oil=0.1, carbon=1),
    "Thin umber": Paint("#d8b07c", 0.05, stiff=0, hides=0, oil=0.3),
    "Lead white": Paint("#f4f0e2", 3.3, stiff=0.97, hides=3.6, oil=0.35, lead=1.3, glow="#a7a7b8"),
    "Lead-tin yellow": Paint("#f3cf48", 3.3, stiff=0.92, hides=2.8, oil=0.35, lead=1.1, glow="#6e6140"),
    "Yellow ochre": Paint("#c1842c", 3.0, stiff=0.8, hides=2, oil=0.45, glow="#1c1206"),
    "Burnt sienna": Paint("#7d3216", 2.6, stiff=0.7, hides=1.2, oil=0.5, glow="#0e0503"),
    "Raw umber": Paint("#453326", 2.6, stiff=0.6, hides=1.6, oil=0.05, glow="#0c0805"),
    "Ultramarine": Paint("#1c3a9e", 2.6, stiff=0.6, hides=0.8, oil=0.6, glow="#05070f"),
    "Green earth": Paint("#3f6240", 2.2, stiff=0.6, hides=0.9, oil=0.5, glow="#070b08"),
    "Chalk white": Paint("#eadfca", 2.4, stiff=0.97, hides=3, oil=0, glow="#4a5b80"),
    "Egg tempera": Paint("#b9483a", 0.08, stiff=0.95, hides=14, oil=0.1, glow="#1a0c0a"),
    "Madder": Paint("#c4425a", 0.08, stiff=0, hides=0, oil=1, glow="#ff7a35"),
    "Brown glaze": Paint("#cfb27a", 0.1, stiff=0, hides=0, oil=1, glow="#4b3a1c"),
    "Bole": Paint("#8a2f1b", 0.1, hides=10, glow="#140504"),
    "Leaf": Paint("#ffd27a", 0.0002, hides=9, metal=True),
    "Old resin": Paint("#efd08a", 0.08, stiff=0, hides=0, glow="#86b596"),
    "Fresh resin": Paint("#fdfaf0", 0.05, stiff=0, hides=0, glow="#2b3658"),
}
TOOLS = {
    "Wide hog": Tool(74, hair=1.6, runs=2600, lip=0.25, furrow=0.5, ragged=0.012),
    "Rag": Tool(80, hair=2, runs=3000, lip=0, furrow=0.2, ragged=0.01),
    "Hog flat": Tool(27),
    "Starved hog": Tool(27, load=0.24),
    "Soft flat": Tool(27, lip=0.05, furrow=0.12),
    "Sable": Tool(3.4, hair=0.6, runs=3000, lip=0.1, furrow=0.3, ragged=0.01),
    "Palette knife": Tool(38, hair=2, runs=500, lip=1.0, furrow=0.1, streak=0.35, pick=0.004, ragged=0.13),
}


class Pass(NamedTuple):
    name: str
    tool: str
    paints: tuple[str, ...] = ()
    marks: Callable[[], list[Mark]] | None = None
    does: Callable[[Sheet], None] | None = None     # what is done by no stroke of a brush
    dries: bool = True                              # before the next pass


def shaded(sheet: Sheet) -> np.ndarray:
    """Where the shadow of a cloud lies on the wheat."""
    away = np.hypot((sheet.x - 380) / 330, (sheet.y - 850) / 120) + 0.1 * noise(sheet.x, sheet.y, 60, 40, 71)
    return smoothstep(1.05, 0.75, away) * smoothstep(WHOLE - 6, WHOLE + 4, sheet.x)


def in_ditch(sheet: Sheet) -> np.ndarray:
    middle, half = ditch(sheet.y)
    return smoothstep(-0.5, 1, half - np.abs(sheet.x - middle)) * (sheet.y > 388)


PASSES = [
    Pass("Oak", "Plane", does=planed),
    Pass("Ground", "Wide hog", ("Gesso",), coats(100, 1, 62)),
    Pass("Drawing", "Sable", ("Bone black",), picture.drawing),
    Pass("Wash", "Rag", ("Thin umber",), coats(350, 3, 66, crossed=False)),
    Pass("Dead colour", "Wide hog", ("Lead white", "Ultramarine", "Yellow ochre", "Burnt sienna"), picture.dead),
    Pass("Sky", "Hog flat", ("Ultramarine", "Lead white", "Lead-tin yellow"), picture.sky, dries=False),
    Pass("Cloud", "Palette knife", ("Lead white", "Ultramarine", "Lead-tin yellow"), picture.cloud),
    Pass("Hills", "Hog flat", ("Ultramarine", "Lead white", "Green earth", "Yellow ochre"), picture.hills),
    Pass("Ridges", "Hog flat", ("Raw umber", "Burnt sienna", "Ultramarine"), picture.land(900, across=False)),
    Pass("Scumble", "Starved hog", ("Chalk white", "Burnt sienna"), picture.land(950, across=True)),
    Pass("Wheat", "Hog flat", ("Lead-tin yellow", "Yellow ochre", "Burnt sienna", "Lead white", "Green earth"), picture.wheat, dries=False),
    Pass("Stalks", "Brush handle", does=lambda sheet: [scratch(sheet, mark, 2.2) for mark in picture.stalks()]),
    Pass("Ditch", "Soft flat", ("Ultramarine", "Lead white", "Green earth"), picture.water),
    Pass("Its water", "Soft brush", ("Brown glaze",), does=lambda sheet: glaze(sheet, in_ditch(sheet), PAINTS["Brown glaze"], PAINTS["Brown glaze"].body)),
    Pass("Poplars", "Hog flat", ("Green earth", "Ultramarine", "Burnt sienna", "Lead-tin yellow"), picture.poplars),
    Pass("Sun", "Gilder's tip", ("Bole", "Leaf"),
         does=lambda sheet: gild(sheet, disc(sheet, *SUN, ROUND), SUN, ROUND - 15, PAINTS["Bole"], PAINTS["Leaf"], raised=9)),
    Pass("Shadow", "Soft brush", ("Madder",), does=lambda sheet: glaze(sheet, shaded(sheet), PAINTS["Madder"], PAINTS["Madder"].body)),
    Pass("Name", "Sable", ("Ultramarine",), picture.signature),
]

WINDOW = 852, 40, 236, 328                      # left, top, width and height of what has been cleaned
LOSS = 905, 868, 46
FILLED = [(958, 266, 9), (908, 66, 7), (980, 288, 4),           # old holes that have been mended, some of them along a crack
          *((1008 + 5 * sin(at * 1.7), 74 + 9 * at, 1.8 + 0.5 * sin(at * 2.6)) for at in range(8))]
STRATA = "Oak", "Ground", "Wash", "Dead colour"                                  # the coats that show, step by step, where a piece is lost


class Age(NamedTuple):
    cracks: float = 0
    resin: str | None = None
    damp: bool = False                          # stood in a wet corner, so the varnish there has bloomed
    lost: bool = False
    window: bool = False                        # cleaned and varnished afresh there alone


AGES = {
    "New": Age(),
    "Varnished": Age(resin="Fresh resin"),
    "Old": Age(cracks=1, resin="Old resin", damp=True, lost=True),
    "Cleaned": Age(cracks=1, resin="Fresh resin", lost=True),
    "Half cleaned": Age(cracks=1, resin="Old resin", damp=True, lost=True, window=True),
}


# The list, gone through once.

@dataclass
class Painting:
    sheet: Sheet
    told: list[tuple] = field(default_factory=list)         # of each pass: its strokes, the share it covers and how deep it lies
    cut: list[tuple] = field(default_factory=list)          # along the red line after each stroke: its heights and its colours


def face(sheet: Sheet) -> np.ndarray:
    """How high each cell stands with the clear layer that lies on it."""
    return sheet.height + sheet.film


def deep(units: float) -> str:
    return f"{units / 2:.2f} mm" if units >= 0.2 else f"{units * 500:.0f} µm" if units >= 0.002 else f"{units * 500:.1f} µm"


def put(sheet: Sheet, marks: list[Mark], tool: Tool, paints: list[Paint]) -> None:
    """Any marks, by any tool, in any paint: leaf goes on clay, a clear paint finds its level, and any other keeps the mark of the tool."""
    if paints[-1].metal:
        inside = 10 * (ageing.blurred(reached(sheet, marks, tool, [PAINTS["Gesso"]]), 1.2 * sheet.fine) - 0.35)
        gild(sheet, inside, (float(sheet.x.mean()), float(sheet.y.mean())), None, PAINTS["Bole"], paints[-1], raised=2.5, square=52)
    else:
        lay(sheet, marks, tool, paints)


def painted(region=(0, 0, WIDE, HIGH), fine: float = 1.0, passes=PASSES, paints=PAINTS, tools=TOOLS) -> Painting:
    """The panel, or a part of it as finely as it is to be seen. Each stroke falls as it does on the whole."""
    sheet = Sheet(*region, fine)
    made, column = Painting(sheet), round((CUT - sheet.left) * fine)
    edge = np.minimum(np.minimum(sheet.x, WIDE - sheet.x), np.minimum(sheet.y, HIGH - sheet.y))
    sheet.bare = smoothstep(-0.4, 0.4, edge - BARE + 0.5 * noise(sheet.x, sheet.y, 5, 5, 83))       # tape round the edge

    def cut_through() -> None:
        if 0 <= column < sheet.shape[1] and (not made.cut or np.abs(sheet.height[:, column] - made.cut[-1][0]).max() > 0.02):
            made.cut.append((sheet.height[:, column].copy(), sheet.color[:, column].copy()))

    for each in passes:
        before, marks = face(sheet), each.marks() if each.marks else []
        if each.does:
            each.does(sheet)
        else:
            lay(sheet, marks, tools[each.tool], [paints[name] for name in each.paints], cut_through)
        cut_through()
        if each.dries:
            sheet.dry()
        if each.name in STRATA:
            sheet.strata.append((sheet.height.astype(np.float16), sheet.color.astype(np.float16)))
        rise = face(sheet) - before
        left = rise > 0.004
        made.told.append((len(marks), left.mean(), rise[left].mean() if left.any() else 0))
    return made


def aged(new: Sheet, age: Age, paints=PAINTS) -> Sheet:
    sheet = new.copy()
    sheet.dry()
    ageing.crack(sheet, age.cracks)
    where = smoothstep(WHOLE - 8, WHOLE + 2, sheet.x + 3 * noise(sheet.x, sheet.y, 20, 30, 82)) * sheet.bare
    left, top, wide, high = WINDOW
    inside = np.minimum(wide / 2 - np.abs(sheet.x - left - wide / 2), high / 2 - np.abs(sheet.y - top - high / 2))
    where *= 1 - smoothstep(-2, 0, disc(sheet, *SUN, ROUND))           # leaf is left bare, for a varnish would dull it
    cleaned = smoothstep(-1.5, 1.5, inside + 2 * noise(sheet.x, sheet.y, 9, 9, 81)) * where * age.window
    if age.resin:
        damp = smoothstep(1.1, 0.2, np.hypot((sheet.x - WHOLE) / 210, (sheet.y - HIGH) / 170)) if age.damp else None
        ageing.varnish(sheet, paints[age.resin], where - cleaned, paints[age.resin].body, age.resin == "Old resin", damp)
    if age.window:
        ageing.varnish(sheet, paints["Fresh resin"], cleaned, paints["Fresh resin"].body)
        ageing.retouched(sheet, np.max([size - np.hypot((sheet.x - x) * 0.8, sheet.y - y) for x, y, size in FILLED], 0))
    if age.lost:
        ageing.lost(sheet, LOSS[2] - np.hypot((sheet.x - LOSS[0]) * 0.8, sheet.y - LOSS[1]))
    return sheet


@cache
def whole() -> tuple[Painting, Sheet]:
    made = painted(fine=1.5)
    return made, aged(made.sheet, AGES["Half cleaned"])


# The studio. The panel stands on a table and leans back from the viewer. Its lamps are its own, for the key light of kit.studio
# stands in one place and is broad, and relief is seen by a small one that rakes.

UNIT = 998                                      # the exposure at which a lux on white shows as a part in pi of white
STAGE = 1360, 780
LEAN = radians(18)
LAMP, SWING = (2500, 560), 16.0
AROUND, UP, AWAY, AIM = radians(-13), radians(15), 3020, (25, 412, -60)     # the eye, from the panel
DAY = {"position": (1500, 1000, 2540), "width": 380, "height": 1200, "color": "#dfeaff"}        # where the wet ditch mirrors it to the eye
WARM = "#ffeedb"


def on_panorama(direction) -> tuple[float, float]:
    x, y, z = direction
    return (0.5 + atan2(x, -z) / tau) % 1, acos(y / sqrt(x * x + y * y + z * z)) / pi


def room(screen) -> Graphics:
    """What is round the table: a dim warm room, the window that DAY lights it by, the wall behind where the lamp falls on it, with
    a dark ledge and a slot of light over it for the knife and the glass to mirror, and a white screen with a light on it, the way that leaf looks."""
    pen = Graphics(512, 256)
    pen.scale(0.5)
    pen.no_stroke()
    pen.fill(Gradient.linear(0, 0, 0, 512, [("#5f5041", 0), ("#524538", 0.48), ("#77675a", 0.52), ("#5f4f3e", 1)]))
    pen.rect(0, 0, 1024, 512)
    for direction, wide, high, stops in (((-0.15, 0.3, -0.95), 330, 110, [("#6f6150", 0), ("#dcc9ac", 0.4), ("#524538", 1)]),
                                         ((0.25, 0.14, -0.96), 330, 44, [("#241910", 0), ("#1c130c", 1)]),
                                         ((0.03, 0.42, -0.96), 118, 32, [("#8f8068", 0), ("#ffffff", 0.2), ("#ffffff", 0.97), ("#8f8068", 1)]),
                                         (DAY["position"], 26, 66, [("#ffffff", 0), ("#eef4ff", 1)])):
        x, y = on_panorama(direction)
        for turn in (-1024, 0, 1024):
            left = 1024 * x + turn - wide / 2
            pen.fill(Gradient.linear(left, 0, left + wide, 0, stops))
            pen.rect(left, 512 * y - high / 2, wide, high)
    x, y = on_panorama(screen)
    pen.fill(Gradient.radial(1024 * x, 512 * y, 74, [("#ffffff", 0), ("#fff6e4", 0.3), ("#c9b18c", 0.62), ("#5a4a38", 1)]))
    pen.circle(1024 * x, 512 * y, 74)
    return pen


ROOM = environment(room((0.22, 0.5, 0.83)), intensity=1.1, diffuse=0.55)
NEAR = environment(room((-0.09, 0.3, 0.95)), intensity=1.5, diffuse=0.35)             # round a sheet seen close, where a mirror has little of it to show


def lit(*things, **said):
    return scene(*things, **{"environment": ROOM, "exposure": UNIT, "tonemap": "neutral", "background": "#77736c", **said})


def lamp_at(time: float) -> float:
    """The lamp's angle round the panel, in degrees up from the left: it swings over the top to the right and back."""
    return 90 - 78 * cos(tau * time / SWING)


def lamp(angle, lux: float = 5.4):
    """A lamp low over the panel, in the panel's own space."""
    away, out = LAMP
    return spot_light(computed(lambda: (-away * cos(radians(angle())), away * sin(radians(angle())), out)), (0, 0, 0), color=WARM, radius=16,
                      intensity=lumens(lux, hypot(away, out)), inner_cone_angle="26deg", outer_cone_angle="50deg", shadows=True)


def panel(sheet: Sheet, *more, apart: float = 2):
    """The painted face, on a board as thick as an old one, standing in the groove of a ledge."""
    return group(
        model(body(sheet, apart), material=worn(maps(sheet), specular=0.8)),
        cuboid(WIDE, HIGH, 24, position=(0, 0, -12.6), material=material("#7d6243", roughness=0.7)), *more,
        position=(0, 35 + HIGH / 2 * cos(LEAN), -HIGH / 2 * sin(LEAN)), rotation=(-LEAN, 0, 0))


def table():
    return (
        cuboid(WIDE + 40, 40, 60, radius=5, position=(0, 20, 12), material=material("#7b5a34", roughness=0.55)),
        plane(9000, 5000, rotation=(-pi / 2, 0, 0), material=material("#c9c2b4", roughness=0.85)),
        plane(9000, 5000, position=(0, 2500, -900), material=material("#8f8a82", roughness=1)),
        bench.hog(PAINTS["Ultramarine"], position=(-440, 16, 190), rotation=(0, 0.14, 0)),
        bench.knife(PAINTS["Lead white"], position=(-60, 0, 370), rotation=(0, -0.16, 0)),
        bench.heaps(PAINTS["Ultramarine"], PAINTS["Lead-tin yellow"], position=(420, 0, 300), rotation=(0, 0.1, 0)),
        bench.corner(PAINTS["Bole"], PAINTS["Leaf"], position=(780, 0, 160), rotation=(-0.2, -0.35, 0)))


def eye(nearer: float = 1):
    away = AWAY * nearer
    x, y, z = AIM
    return camera((x + away * sin(AROUND) * cos(UP), y + away * sin(UP), z + away * cos(AROUND) * cos(UP)), AIM, fov="24deg", near=100)


def daylight(lux: float = 0.7):
    return rect_light(**DAY, target=(0, 400, 0), intensity=lumens(lux, 2900, width=DAY["width"], height=DAY["height"]))


def studio(angle):
    return lit(panel(whole()[1], lamp(angle)), *table(), daylight(), eye(), height=STAGE[1])


def close(sheet: Sheet, *lights, height: float, apart: float = 1.0, tilt: float = 0.2):
    """A sheet by itself, upright and filling its picture, from a little below its middle."""
    away = 3.2 * sheet.wide
    return lit(model(body(sheet, apart), material=worn(maps(sheet), specular=0.8)), *lights,
               camera((0, -tilt * away, away), (0, 0, 0), fov=2 * atan2(0.485 * sheet.high * (1 - 0.14 * tilt) / hypot(1, tilt), away * hypot(1, tilt)), near=1),
               height=height, environment=NEAR)


def raking(sheet: Sheet, lux: float = 6.8, angle: float = 156, low: float = 0.27, shadows=True):
    """A lamp as low over a small sheet as the large one is over the panel."""
    away = 2.6 * sheet.wide
    return spot_light((away * cos(radians(angle)), away * sin(radians(angle)), low * away), (0, 0, 0), color=WARM, radius=0.02 * away,
                      intensity=lumens(lux, away * hypot(1, low)), inner_cone_angle="26deg", outer_cone_angle="50deg", shadows=shadows)


# What is said of the panel.

CUT = 1010
KEY = kit.PALETTE.warm


def strokes(marks: list[Mark]) -> Path:
    return Path.polygons([mark.line[:: max(1, len(mark.line) // 12)] for mark in marks], closed=False)


def list_drawn():
    """Every stroke of the panel by the line it goes along, darker where it carries more, and the cut."""
    ink, ash = kit.PALETTE.figure, kit.PALETTE.ash
    return plot(
        *(path(strokes(each.marks()), stroke=ash if each.name in ("Ground", "Wash", "Dead colour") else ink,
               stroke_width=0.35 if each.name in ("Ground", "Wash", "Dead colour") else 0.55) for each in PASSES if each.marks),
        path(strokes(picture.stalks()), stroke=ink, stroke_width=1),
        path(Path.circle(*SUN, ROUND), stroke=ink, stroke_width=1.2), path(shapes.xywh(*WINDOW), stroke=ink, stroke_width=1.2, stroke_dasharray=(4, 3)),
        path(Path.circle(*LOSS), stroke=ink, stroke_width=1.2, stroke_dasharray=(4, 3)),
        path(shapes.xywh(0, 0, WIDE, HIGH), stroke=ink, stroke_width=0.8),
        path(Path.line(CUT, 0, CUT, HIGH), stroke=KEY, stroke_width=1.5), view_box=(-4, -4, WIDE + 8, HIGH + 8))


ENLARGED, TALL = 8, 14                          # how many times as high as they are long the coats are drawn, and the units there is room for
THICKER = 5                                     # and how much thicker again the varnish, which would be a hair otherwise


def cross_section() -> Image:
    """The panel cut through, as a conservator mounts a sample: every coat in its own colour and as deep as it was left."""
    made, old = whole()
    across, down = 2720, round(2720 * TALL * ENLARGED / HIGH)
    places = np.clip((np.arange(across) * old.shape[0] / across).astype(int), 0, old.shape[0] - 1)
    level = TALL - 3 - (np.arange(down)[:, None] + 0.5) * TALL / down
    shown = np.empty((down, across, 3))
    shown[:] = linear(kit.PALETTE.cell)
    heights = np.array([np.convolve(high, np.ones(5) / 5, "same")[places] for high, _ in made.cut])
    tops = np.minimum.accumulate(heights[::-1])[::-1]                                # what was ploughed away later is gone
    oak = linear(ageing.OAK) * (0.85 + 0.15 * np.sin(level * 5.1 + 0.9 * np.sin(np.arange(across) / 90)))[..., None]
    shown = np.where((level < tops[0])[..., None], oak, shown)
    for under, over, (_, colors) in zip(tops, tops[1:], made.cut[1:]):
        laid = np.nonzero(over - under > 0.02)[0]
        inside = (level >= under[laid]) & (level < over[laid])
        edge = (over[laid] - level < 0.12) & (over[laid] - under[laid] > 0.4)           # a line where each stroke ends
        shown[:, laid] = np.where(inside[..., None], colors[places[laid]][None] * np.where(edge, 0.5, 1)[..., None], shown[:, laid])
    column = round(CUT * old.fine)
    film, aged_there = old.film[places, column], old.old[places, column] > 0.5
    resin = (level >= tops[-1]) & (level < tops[-1] + THICKER * np.maximum(film, 0.05) * (film > 0.01))
    shown = np.where(resin[..., None], np.where(aged_there[:, None], linear("#6e3d08"), linear("#fffef8")), shown)
    return drawn(encoded(shown))


def along_cut():
    """What the cut goes through, from top to foot, drawn over it to the same scale."""
    _, top, _, high = WINDOW

    def part(start: float, end: float, words: str):
        return box(text(words, classes="caption"), width=f"{(end - start) / HIGH:.2%}", border_top=f"1.5px solid {kit.PALETTE.figure if words else 'transparent'}", padding=(4, 0, 0, 0))

    return row(part(0, top, ""), part(top, top + high, "Cleaned window: fresh varnish, a pale line"), part(top + high, top + high + 6, ""),
               part(top + high + 6, HIGH - BARE, "Old varnish, brown"))


def listed():
    made, _ = whole()
    return kit.table([(kit.tag(at + 1, each.name), each.tool, each.paints[0] + (f" +{len(each.paints) - 1}" if len(each.paints) > 1 else "") if each.paints else "",
                       f"{count:,}" if count else "", "" if not each.paints else f"{share:.0%}" if share >= 0.01 else "<1%", deep(thick) if each.paints else "")
                      for at, (each, (count, share, thick)) in enumerate(zip(PASSES, made.told))],
                     heads=("", "tool", "paints", "strokes", "covers", "deep"), left=[1, 2])


def swing(angle):
    """The lamp's way round the panel, as the panel faces you."""
    away = 1350                                 # nearer than it is, or the panel would be small
    way = Path.polygon([(-away * cos(radians(at)), -away * sin(radians(at))) for at in range(12, 169, 2)], closed=False)

    def now():
        x, y = -away * cos(radians(angle())), -away * sin(radians(angle()))
        return line([(0, 0), (x, y)], stroke=KEY, stroke_width=1.5), dots([(x, y)], radius=6, fill=KEY)

    return plot(path(way, stroke=kit.PALETTE.ash, stroke_width=0.8, stroke_dasharray=(4, 3)),
                path(shapes.xywh(-WIDE / 2, -HIGH / 2, WIDE, HIGH), stroke=kit.PALETTE.figure, stroke_width=1),
                path(Path.circle(SUN[0] - WIDE / 2, SUN[1] - HIGH / 2, ROUND), fill=kit.PALETTE.figure),
                path(Path.line(-WIDE / 2 + WHOLE, picture.AWAY[1] - HIGH / 2, WIDE / 2 - BARE, picture.AWAY[1] - HIGH / 2), stroke=kit.PALETTE.figure, stroke_width=0.8),
                computed(lambda: now()[0]), computed(lambda: now()[1]), view_box=(-1450, -1450, 2900, 2010))


# Any tool with any paint.

CARD = 200, 122
CROSSED = ["Lead white", "Ultramarine", "Burnt sienna", "Egg tempera", "Madder", "Old resin", "Leaf"]
STROKES = {
    "Hog flat, full": ("Hog flat", lambda: [Mark(bowed(102, 62, -0.06, 150, 0.05), 7, size=1.7)]),
    "The same, starved": ("Starved hog", lambda: [Mark(bowed(102, 62, -0.06, 150, 0.05), 7, size=1.7)]),
    "Sable, nine strokes": ("Sable", lambda: [Mark(bowed(102, 34 + 7 * at, -0.03, 150, 0.03 * (at % 3 - 1)), 70 + at) for at in range(9)]),
    "Palette knife": ("Palette knife", lambda: [Mark(bowed(102, 62, 0.05, 146, 0.02), 7, size=1.2)]),
    "Through a stencil, five": ("Hog flat", lambda: [Mark(bowed(102, 26 + 19 * at, 0.04, 130), 80 + at) for at in range(5)]),
}


def stencil(sheet: Sheet) -> np.ndarray:
    """1 where an F is cut out of a card, so that a brush reaches the sheet through it."""
    corners = np.array([(-30, -46), (34, -46), (34, -27), (-8, -27), (-8, -9), (28, -9), (28, 9), (-8, 9), (-8, 46), (-30, 46)])
    x, y = sheet.x - sheet.left - sheet.wide / 2, sheet.y - sheet.top - sheet.high / 2
    inside = np.zeros(sheet.shape, bool)
    for (from_x, from_y), (to_x, to_y) in zip(corners, np.roll(corners, -1, 0)):
        if from_y != to_y:
            inside ^= ((from_y > y) != (to_y > y)) & (x < from_x + (to_x - from_x) * (y - from_y) / (to_y - from_y))
    return ageing.blurred(inside.astype(np.float32), 0.8)


def weave(sheet: Sheet) -> np.ndarray:
    """How a ground laid once along and once across stands."""
    return 0.07 * noise(sheet.x, sheet.y, 60, 1.6, 11) + 0.05 * noise(sheet.x, sheet.y, 1.8, 40, 12)


@cache
def card(fine: float = 2.4) -> Sheet:
    """A paint maker's contrast card, made by hand: white gesso with two bands of black dry across it, ridged by the brush."""
    sheet = Sheet(0, 0, *CARD, fine)
    sheet.color[:] = linear(PAINTS["Gesso"].color)
    sheet.rough[:] = 0.85
    sheet.glow[:] = linear(PAINTS["Gesso"].glow)
    sheet.height[:] = weave(sheet)
    black = PAINTS["Bone black"]._replace(body=1.8, stiff=0.95, hides=4)
    lay(sheet, [Mark(bowed(x, CARD[1] / 2, pi / 2, CARD[1] + 60), at, size=1.0) for at, x in enumerate((62, 86))], Tool(27, runs=900), [black])
    sheet.dry()
    return sheet


def tried(paint: str, stroke_name: str) -> tuple[Sheet, str]:
    """One paint by one tool on the card, and what is measured of it."""
    sheet, (tool, marks) = card().copy(), STROKES[stroke_name]
    if "stencil" in stroke_name:
        sheet.bare = stencil(sheet)
    before, ground = face(sheet), sheet.color.copy()
    put(sheet, marks(), TOOLS[tool], [PAINTS[paint]])
    rise = face(sheet) - before
    there = rise > 0.004
    light = sheet.color @ np.array([0.2126, 0.7152, 0.0722])
    dark = ground.mean(-1) < 0.1
    hides = min(1, light[there & dark].mean() / light[there & ~dark].mean()) if (there & dark).any() else 0
    return sheet, f"covers {there.mean():.0%}, {deep(rise.max())}, hides {hides:.0%}"


def written(entry, word: str) -> str:
    """An entry of a list as it is written there, without what it leaves unsaid."""
    said = []
    for name, value in entry._asdict().items():
        if name not in entry._field_defaults or value != entry._field_defaults[name]:
            shown = f'"{value}"' if isinstance(value, str) else str(value) if isinstance(value, bool) else f"{value:g}"
            said.append(f"{name}={shown}" if name in entry._field_defaults else shown)
    return f"{word}({', '.join(said)})"


def crossing():
    def cell(paint: str, name: str):
        sheet, measured = tried(paint, name)
        return box(close(sheet, raking(sheet, low=0.42), height=134), text(measured, classes="caption"), gap=5)

    return box(
        text(""), *(box(text(name, classes="label"), text(written(TOOLS[tool], "Tool"), classes="code")) for name, (tool, _) in STROKES.items()),
        *(part for paint in CROSSED for part in (
            box(text("Leaf, over raised gesso" if paint == "Leaf" else paint, classes="label"), text(written(PAINTS[paint], "Paint"), classes="code")),
            *(cell(paint, name) for name in STROKES))),
        classes="crossing", grid_template_columns=f"170px repeat({len(STROKES)}, 1fr)")


# What a stroke meets, and one value through its settings.

def primed(wide: float, high: float, fine: float) -> Sheet:
    sheet = Sheet(0, 0, wide, high, fine)
    sheet.color[:], sheet.rough[:] = linear("#cfc6b2"), 0.85
    sheet.height[:] = weave(sheet)
    return sheet


def met(under: str | None, upper: str, dry: bool = False, loaded=(1.0,), load: float = 1) -> Sheet:
    """Four strokes down over a patch laid across."""
    sheet = primed(200, 150, 2.6)
    paints = {"blue": [PAINTS["Ultramarine"]], "yellow": [PAINTS["Lead-tin yellow"]], "glaze": [PAINTS["Ultramarine"]._replace(hides=0, body=0.08)],
              "both": [PAINTS["Lead-tin yellow"], PAINTS["Ultramarine"]],
              "lights": [PAINTS["Lead-tin yellow"]._replace(color=mix(PAINTS["Lead-tin yellow"].color, PAINTS["Ultramarine"].color, 0.5))]}
    if under:
        lay(sheet, [Mark(bowed(100, 24 + 20.5 * at, 0.02, 176), 20 + at) for at in range(6)], TOOLS["Hog flat"], paints[under])
    if dry:
        sheet.dry()
    lay(sheet, [Mark(bowed(50 + 33 * at, 76, pi / 2 + 0.03, 124, 0.02), 40 + at, size=1.1, parts=loaded) for at in range(4)], TOOLS["Hog flat"]._replace(load=load), paints[upper])
    return sheet


MEETINGS = (
    ("Mixed on the slab", "parts=(0.5, 0.5)", "Half and half, hair by hair, not quite stirred. A green.", dict(under=None, upper="both", loaded=(0.5, 0.5))),
    ("Yellow into wet blue", "dries=False", "Yellow where it starts, and greener the farther it has gone.", dict(under="blue", upper="yellow")),
    ("Blue into wet yellow", "dries=False", "Blue has the stronger voice: it stays itself for longer.", dict(under="yellow", upper="blue")),
    ("Yellow over dry blue", "dries=True", "Nothing is taken up. It is yellow to the end.", dict(under="blue", upper="yellow", dry=True)),
    ("The blue as a glaze, on dry yellow", "hides=0, body=0.08, load=0.35", "The same blue let down with oil. Light goes through it, off the yellow and out again.", dict(under="yellow", upper="glaze", dry=True, load=0.35)),
    ("The two mixed as lights", "color.mix(yellow, blue, 0.5)", "Half and half again, as a screen does it: a grey. These two paints cannot reach it.", dict(under=None, upper="lights")),
)


def pulled(paint: Paint, tool: Tool) -> Sheet:
    sheet = primed(230, 84, 3)
    lay(sheet, [Mark(bowed(22 + 17 * at, 42, pi / 2 - 0.12, 80), 60 + at, load=0.9) for at in range(12)], TOOLS["Hog flat"], [PAINTS["Burnt sienna"]])
    sheet.dry()
    lay(sheet, [Mark(bowed(114, 42, 0.03, 190, -0.05), 9)], tool, [paint])
    return sheet


def cut_across(sheet: Sheet, at: float = 112):
    """The stroke cut across, as high as it is wide."""
    high = sheet.height[:, round(at * sheet.fine)]
    return kit.well(plot(line([(place / sheet.fine, value) for place, value in enumerate(high)], stroke=KEY, stroke_width=1.2), x=(0, sheet.high), y=(-0.5, 15.5),
                         width="100%", height=47), padding=(5, 8), place="stretch")


# One place under six lamps, and one passage at four ages.

PLACE = 850, 44, 430, 300
PASSAGE = 868, 96, 220, 150


@cache
def place() -> Sheet:
    return aged(painted(PLACE, 2.6).sheet, AGES["Half cleaned"])


EVEN = Graphics(8, 4)
EVEN.clear("white")


def even(sheet: Sheet, height: float):
    """The same light from every side, seen through crossed polarisers, which stop what a surface mirrors and pass what comes from within."""
    return lit(model(body(sheet, 2), material=worn({word: maps(sheet)[word] for word in ("color_texture", "roughness_texture", "metallic_texture")}, specular=0)),
               camera((0, 0, 1000), orthographic=sheet.high * 0.97), environment=environment(EVEN, intensity=1.05, specular=0), height=height)


def under_ultraviolet(sheet: Sheet, **said):
    """What each surface gives back. An emissive colour glows whatever falls on it, so here it is lit all over."""
    told = {"emissive_texture": drawn(encoded(sheet.glow * 0.9 + linear("#150d3a"))), "normal_texture": maps(sheet)["normal_texture"]}
    return scene(model(body(sheet, 2), material=worn(told, color="#120a30", emissive="white", emissive_strength=1 / UNIT)),
                 raking(sheet, 1), camera((0, 0, 1000), orthographic=sheet.high * 0.97), exposure=UNIT, ambient_intensity=0, tonemap="none", **said)


def under_infrared(sheet: Sheet) -> Image:
    """Paint but no carbon lets it through, so the drawing on the ground is seen."""
    pale = 0.62 + 0.1 * ageing.blurred(sheet.color.mean(-1), 2) + 0.02 * np.clip(sheet.height, 0, 12)
    return drawn(pale * (1 - 0.72 * np.clip(sheet.carbon, 0, 1)) * (1 - 0.25 * sheet.metal))


def under_x_rays(sheet: Sheet) -> Image:
    """White where lead stops them, by how much of it there is. Leaf is too thin to tell."""
    return drawn(0.13 + 0.16 * (sheet.grain - 0.5) + 0.8 * (1 - np.exp(-0.11 * sheet.lead)))


def six_lamps():
    sheet, high = place(), 300
    wide = sheet.wide

    def flat(shown: Image):
        return box(image(shown, width="100%", height=high))

    yield kit.figure(close(sheet, raking(sheet, 7), height=high), label="Raking", code="raking(sheet, low=0.27)",
                     caption="Relief: which stroke lies on which, the curled edges of the cracks, and the dents of the punch.")
    yield kit.figure(even(sheet, high), label="Even light, crossed polarisers", code="environment(EVEN, specular=0)",
                     caption="Colour alone, with every shadow and gleam gone. The window that was cleaned is plain, its right edge between the cloud and the sun. Leaf is nearly all gleam, so it goes dark.")
    yield kit.figure(close(sheet, rect_light((0, 1.5 * wide, 2.3 * wide), (0, 0, 0), width=1.7 * wide, height=0.9 * wide,
                                             intensity=lumens(1.9, 2.75 * wide, width=1.7 * wide, height=0.9 * wide)), height=high, tilt=0.45),
                     label="A panel, mirrored", code="rect_light(...)", caption="Gloss: fresh varnish and leaf show the panel, each where it faces it. Old resin has gone dull.")
    yield kit.figure(under_ultraviolet(sheet, height=high), label="Ultraviolet", code="emissive_texture=glow",
                     caption="Old resin glows green, and is gone from the window. Dark in there are old holes, filled, and matched so well that by day they hardly show. Leaf is dark too, for it was never varnished.")
    yield kit.figure(flat(under_infrared(sheet)), label="Infrared", code="under_infrared(sheet)",
                     caption="A picture of the carbon. Under the paint the sun was first drawn lower and to the left.")
    yield kit.figure(flat(under_x_rays(sheet)), label="X-ray", code="under_x_rays(sheet)",
                     caption="A picture of the lead, by its thickness: the knife's white is the densest. The filled holes have none, and through the sun, where there is none either, comes the grain of the oak.")


def four_ages():
    new = painted(PASSAGE, 3.4).sheet
    said = {"New": "Every colour as it was mixed, and each as dull or bright as its oil.",
            "Varnished": "One shine over all of them, but where the paint is lean and drinks it.",
            "Old": "The lead white has cracked in a net, dirt is in it, and the resin is brown.",
            "Cleaned": "The colour comes back. The cracks do not go."}
    for name, words in said.items():
        sheet = aged(new, AGES[name])
        yield kit.figure(close(sheet, raking(sheet, 5.6), rect_light((0, 1.6 * sheet.wide, 2.2 * sheet.wide), (0, 0, 0), width=0.8 * sheet.wide, height=0.5 * sheet.wide,
                         intensity=lumens(0.7, 2.7 * sheet.wide, width=0.8 * sheet.wide, height=0.5 * sheet.wide)), height=224), label=name, code=f'aged(new, AGES["{name}"])', caption=words)


CLOSE = (
    ("A scumble", (1300, 600), 'Pass("Scumble", "Starved hog", ...)', "A nearly dry brush of pale earth, dragged across dark furrows. It breaks on their crests. "
     "There is little oil in it, so the varnish sank in and it is matt."),
    ("A glaze", (520, 790), 'glaze(sheet, shaded(sheet), madder, ...)',
     "Clear red madder ends in the wheat. The strokes beneath go on through it, and it is darkest between them."),
    ("A scratch", (660, 730), "scratch(sheet, mark, 2.2)", "The wrong end of the brush through wet yellow, down to what had dried."),
    ("A loss", (LOSS[0] - 100, LOSS[1] - 68), "ageing.lost(sheet, ...)", "A step for each of the first coats: dead colour, wash, ground and the oak."),
)


def near_by():
    for name, (left, top), code, caption in CLOSE:
        sheet = aged(painted((left, top, 200, 136), 3.6).sheet, AGES["Half cleaned"])
        yield kit.figure(close(sheet, raking(sheet, 6.4, low=0.33), height=224), label=name, code=code, caption=caption)


def told():
    """All that the material of the panel is told, and all of it worn."""
    _, sheet = whole()
    low, top = float(np.quantile(sheet.height, 0.001)), float(np.quantile(sheet.height, 0.9995))
    kept = {"height": drawn((sheet.height - low) / (top - low)), **maps(sheet),
            "lead": drawn(sheet.lead / np.quantile(sheet.lead, 0.999)), "carbon": drawn(sheet.carbon), "glow": drawn(encoded(sheet.glow))}
    used = {"height": "body(sheet)", "lead": "under_x_rays(sheet)", "carbon": "under_infrared(sheet)", "glow": "under_ultraviolet(sheet)"}
    for word, told_so in kept.items():
        yield kit.figure(kit.thumbnail(image(told_so, width=WIDE, height=HIGH), size=(WIDE, HIGH), width=325), label=word.removesuffix("_texture").replace("_", " "),
                         code=used.get(word, word), caption=f"{MAPS[word]} {(top - low) / 2:.1f} mm" if word == "height" else MAPS[word])
    yield kit.figure(close(sheet, raking(sheet, 6, 140, 0.5), height=203, apart=4, tilt=0), label="All of them worn", code="worn(maps(sheet))", caption="On a mesh of the same heights, which casts.")


def changed():
    def seen(name: str, code: str, caption: str, sheet: Sheet, angle: float = 12.0):
        return kit.figure(lit(panel(sheet, lamp(lambda: angle), apart=3), cuboid(WIDE + 40, 40, 60, position=(0, 20, 12), material=material("#7b5a34")),
                              plane(9000, 5000, rotation=(-pi / 2, 0, 0), material=material("#c9c2b4")), daylight(),
                              plane(9000, 5000, position=(0, 2500, -900), material=material("#8f8a82")),
                              camera((-560, 760, 3000), (0, 500, -150), fov="19.6deg", near=100), height=420), label=name, code=code, caption=caption)

    fine = 0.8
    hogs = "Hog flat", "Starved hog", "Soft flat", "Wide hog"
    knives = [each._replace(tool="Palette knife") if each.tool in hogs and each.name != "Ground" else each for each in PASSES]
    red = [each._replace(paints=("Burnt sienna",) * 4) if each.name == "Dead colour" else each for each in PASSES]
    long = {name: paint._replace(stiff=0) for name, paint in PAINTS.items()}
    old = AGES["Half cleaned"]
    yield seen("Every hog a knife", 'each._replace(tool="Palette knife")', "From the dead colour up, the same strokes, broad and flat. The scumble is gone, for a full blade covers all.",
               aged(painted(fine=fine, passes=knives).sheet, old))
    yield seen("A red dead colour", 'each._replace(paints=("Burnt sienna",) * 4)', "It looks through wherever a stroke stops short of the next, and sets the blues off.",
               aged(painted(fine=fine, passes=red).sheet, old))
    yield seen("Every paint long", "paint._replace(stiff=0)", "The same strokes in paint let down with oil until it flows. The colour of each stays, and of its relief the broad swell.",
               aged(painted(fine=fine, paints=long).sheet, old, long))
    yield seen("Another hour", "lamp(lambda: 90)", "The lamp over the top edge. Strokes that lay hidden stand up and the others lie down.", whole()[1], 90.0)


@sketch(size=(1440, 7600), capture_at=0, pixel_ratio=2)
def painted_fields():
    time = use_time()
    angle = computed(lambda: lamp_at(time()))
    made, _ = whole()
    thickest = max(high.max() for high, _ in made.cut[-1:])
    broad = TOOLS["Hog flat"]._replace(width=36)
    loads = [(load, pulled(PAINTS["Lead white"], broad._replace(load=load))) for load in (1.2, 0.7, 0.45, 0.3, 0.2)]
    stiff_ones = [(stiff, pulled(PAINTS["Lead white"]._replace(stiff=stiff), broad)) for stiff in (0, 0.25, 0.5, 0.75, 1)]

    def patch(sheet: Sheet, height: float, *more, **said):
        return kit.figure(close(sheet, raking(sheet, low=0.36), height=height), *more, **said)

    return kit.stage(
        studio(angle),
        kit.columns(
            kit.section("The list, drawn", kit.well(list_drawn(), padding=10, height=446, place="stretch"),
                        text(f"Each of its {sum(count for count, *_ in made.told):,} strokes by the line it goes along, over the tape at the edge where it goes so far, and the {len(picture.stalks())} scratches of the handle. Broken lines: the window that was cleaned, "
                             "and the loss. The red line is where it is cut.", classes="caption")),
            kit.section("The list", listed()),
            kit.section("The lamp", kit.numeral(computed(lambda: f"{angle():.0f}"), "°", caption=f"round the panel, from its left edge over the top. It swings to the right and back in {SWING:g} seconds. Drawn nearer than it is."),
                        kit.well(swing(angle), padding=6, height=170, place="stretch"),
                        kit.table([("Height above its face", f"{degrees(atan2(LAMP[1], LAMP[0])):.1f}°"), ("Away", f"{hypot(*LAMP) / 2000:.2f} m")])),
            spans=(6, 4, 2)),
        kit.section("The panel cut through", image(cross_section(), width=1360, height=round(1360 * TALL * ENLARGED / HIGH)), along_cut(),
                    text(f"Along the red line, from top to foot, heights {ENLARGED} times as large as lengths. Up from the oak: ground, wash and dead colour, "
                         f"then stroke on stroke, each as deep as it was left, {thickest / 2:.1f} mm over the oak at the most. The varnish, {deep(PAINTS['Old resin'].body)}, is drawn {THICKER} times too thick, to be seen.",
                         classes="caption")),
        kit.section("On the panel, close", kit.comparison(near_by()), note="Four things done to paint besides a full stroke of it. Each picture is 10 centimetres across."),
        kit.section("Any tool with any paint", crossing(), note="One tool and one paint each on a contrast card, white with dry black bands across it. "
                    "Under each, measured: how much it covers, how deep it is at the most, and how near over black it comes to over white."),
        kit.section("What it meets", kit.comparison(patch(met(**words), 168, label=name, code=code, caption=caption) for name, code, caption, words in MEETINGS),
                    note="One blue and one yellow, laid by one brush, six ways. Any two of PAINTS meet by the same call."),
        kit.section("One stroke, two values", kit.comparison(
            patch(sheet, 98, cut_across(sheet), label=f"stiff={stiff:g}", caption=words)
            for (stiff, sheet), words in zip(stiff_ones, ("Long: the hairs are gone, and the broad swell stays.", "The hairs go first.", "The broad ridges stay.", "Most of the hairs are kept.", "Short: it keeps the mark of every hair."))),
            kit.comparison(patch(sheet, 98, cut_across(sheet), label=f"load={load:g}", caption=words)
                           for (load, sheet), words in zip(loads, ("Full: it fills the hollows and covers all.", "Its furrows open.", "It runs out before its end.", "Half of it is gaps.", "Starved: it touches the ridges alone, which is a scumble."))),
            note="One stroke of white lead over dry ridges of sienna. Under each, the stroke cut across, at one scale up and along."),
        kit.section("One place, six lamps", kit.comparison(six_lamps(), columns=3), note="The sun, the end of the cloud and the edges of the window that was cleaned."),
        kit.section("One passage, four ages", kit.comparison(four_ages())),
        kit.section("One sheet, every amount", kit.comparison(told(), columns=4), note="All that the list leaves behind, each part over what is made of it: the mesh, a word of the material, or a lamp."),
        kit.section("One thing changed", kit.comparison(changed(), columns=2), note="In the list, in the paints or in the lamp, and the whole panel laid again."),
        title="Painted fields",
        subtitle="Paint is a body laid on another body. One list of passes makes a panel, and each stroke finds what it lies on.",
        footer="Not shown: a varnish that darkens as it is seen more aslant. The renderer has a clear coat and no coloured one, so the colour of a glaze or a varnish "
               "is worked into the paint beneath it, and only its shine is a layer. "
               "Nor a shadow under ultraviolet: what glows here glows whether or not a lamp reaches it.",
        stylesheet=[
            kit.STYLESHEET,
            rule(".crossing", display="grid", gap=(14, 10)),
            rule(".code", font_size=10), rule(".caption", font_size=11), rule(".table", font_size=11),
        ])
