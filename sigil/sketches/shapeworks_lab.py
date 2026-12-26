"""Geometry wearing a material: an outline that is worked and gilded, three bodies on a board, and one curve drawn four ways.

A star goes through three operations, each a short function from one outline to
the next: bloated about its middle, roughened along its normals, and offset. The
last outline is pushed into a solid, and what the solid wears follows the
outline, though nobody drew that by hand. It is gilded as wood is: red clay,
squares of leaf that lap and tear, a stone that rubs them smooth, and a punch
that grains the ground with thousands of small hollows, which is what glitters.

On the board a star, a turned disc and a disc of glass lie in one light. The gold
is grained, the metal has the grooves its tool left it, and the glass bends what
is under it where its rim is round. Where it gathers the lamp's light is traced
ray by ray, and laid on the board.

The loop is one closed curve, which turns and bobs. It is seen as a line, swept
into a tube, swept again as a band, and strewn with sparks. The band is cut long
and short by a word that never repeats itself: every A of it becomes AB, every B
becomes A.

Every twenty-two seconds the star is gilded anew and the loop is made again.

EDIT THESE FIRST
  RECIPE: the outline, one operation after another. Change a number, or put one more line in.
  shapeworks_lab/gilding.py: LEAF and STONE, how large the squares and the strokes are, and `grain`, how close the taps.
  shapeworks_lab/board.py: gold(), chrome() and glass(), what each body is made of, and the profile each is turned from.
  shapeworks_lab/loop.py: loop(), the curve that everything at the foot hangs from, and SPARKS, how many are strewn.
  shapeworks_lab/making.py: WHEN, the seconds at which each part of the making begins and ends.
"""

from collections.abc import Callable
from math import cos, hypot, sin

from sigil import Graphics, Path, kit, motion, paths, shapes, sketch, use_time
from sigil.elements import canvas, rule
from sigil.signals import computed
from sigil.world import camera, environment, lumens, material, model, plane, rect_light, spot_light

from shapeworks_lab import board, loop
from shapeworks_lab.gilding import Gilding, solid
from shapeworks_lab.making import PERIOD, WHEN, counted, room

INK, RED = kit.PALETTE.figure, kit.PALETTE.warm
ACROSS, BOUTS = 340, 60         # how wide a square the star is gilded on, and in how many bouts it is punched


# The outline. A unit is a millimetre.


def walked(outline: Path, spacing: float) -> list[tuple[float, float, float]]:
    """Places evenly round an outline, about ``spacing`` apart, each with the way the outline heads there."""
    count, length = round(outline.length() / spacing), outline.length()
    return [outline.point_at_length(length * step / count) for step in range(count)]


def bloated(outline: Path, amount: float, spacing: float = 6) -> Path:
    """Swells an outline toward the circle round it, by a power of how far out each place is; below 0 it is puckered."""
    places = walked(outline, spacing)
    reach = max(hypot(x, y) for x, y, _ in places)
    grown = [(hypot(x, y) / reach) ** (2 ** (-1.6 * amount) - 1) for x, y, _ in places]
    return shapes.curve([(x * by, y * by) for (x, y, _), by in zip(places, grown)], closed=True)


def roughened(outline: Path, reach: float, spacing: float, seed: int) -> Path:
    """Moves places of an outline in or out along its normal by chance, and draws the smooth curve through them."""
    moved = []
    for index, (x, y, heading) in enumerate(walked(outline, spacing)):
        out = motion.random(index, -reach, reach, seed=seed)
        moved.append((x + out * sin(heading), y - out * cos(heading)))
    return shapes.curve(moved, closed=True)


RECIPE: list[tuple[str, Callable[[Path], Path]]] = [
    ("A star", lambda _: shapes.star(7, inner_radius=0.55, radius=152)),
    ("Bloated", lambda star: bloated(star, 0.25)),
    ("Roughened", lambda star: roughened(star, 3.2, spacing=8, seed=3)),
    ("Offset", lambda star: paths.offset(star, 6, linejoin="round")),
]


def worked() -> list[Path]:
    """The outline after each line of the recipe."""
    outlines = [Path()]
    for _, operation in RECIPE:
        outlines.append(operation(outlines[-1]))
    return outlines[1:]


def difference(before: Path | None, after: Path, spacing: float = 8):
    """One operation: the outline it was given as a flat field, the one it answers in ink, and how each place moved."""
    def draw(pen: Graphics):
        pen.translate(pen.width / 2, pen.height / 2 + 4)
        zoom = pen.height / 350
        pen.scale(zoom)
        pen.no_stroke()
        pen.fill(kit.PALETTE.sky + "55")
        pen.path(before or after)
        pen.no_fill()
        pen.stroke(INK)
        pen.stroke_width(1.3 / zoom)
        pen.path(after)
        if before is None:
            pen.no_stroke()
            pen.fill(RED)
            for corner in paths.corners(after):
                pen.circle(*corner.point, 2.2 / zoom)
            return
        pen.stroke(RED)
        for x, y, _ in walked(before, spacing):
            to_x, to_y, *_ = after.nearest(x, y)
            pen.line(x, y, to_x, to_y)
    return draw


# The star, and the work on it.


def gilded(outline: Path, worn):
    """The body that the outline is pushed into, in whatever ``worn`` says it is made of now."""
    return model(solid(outline, depth=34, bevel=9, across=ACROSS), material=worn)


def before_a_wall(star, time):
    """A window goes slowly past it, and three small lamps stand still, for the hollows to mirror."""
    turn = computed(lambda: 0.5 * sin(0.35 * time()) - 0.3)
    return kit.studio(
        star, plane(1400, 1200, position=(0, 0, -26), material=material(kit.PALETTE.cell, roughness=1, specular=0)),
        rect_light(computed(lambda: (760 * sin(turn()), 160, 760 * cos(turn()))), width=170, height=480,
                   intensity=lumens(1100, 780, width=170, height=480)),
        [spot_light(place, radius=9, intensity=lumens(700, 900), inner_cone_angle=0.3, outer_cone_angle=0.4)
         for place in ((-500, 500, 700), (420, 330, 800), (60, -420, 820))],
        camera((0, 0, 1500), fov=0.235), reach=170, environment=environment(room(), intensity=900))


# The sheet.


def moment(time, parts: list[tuple[str, str]]):
    """A rail with the parts of a making on it, each where it begins, and where the work is."""
    begins, length = WHEN["away"][1], PERIOD - WHEN["away"][1]
    marks = [(max(WHEN[part][0] - begins, 0) / length, name) for part, name in parts]
    return kit.timeline([*marks, (1, "it stands")], at=computed(lambda: max(time() % PERIOD - begins, 0) / length or 1))


SHEET = [kit.STYLESHEET, rule(".title", font_size=52)]


@sketch(size=(1200, 2450), pixel_ratio=2, capture_at=18.3)
def shapeworks_lab():
    time = use_time()
    outlines = worked()
    gilding, light = Gilding(outlines[-1], across=ACROSS, rim=12), board.gathered()
    leaves = computed(lambda: counted(time(), "leaf", len(gilding.leaves)))
    strokes = computed(lambda: counted(time(), "stone", len(gilding.strokes)))
    taps = computed(lambda: counted(time(), "punch", BOUTS) * len(gilding.taps) // BOUTS)
    star = gilded(outlines[-1], computed(lambda: gilding.worn(leaves(), strokes(), taps())))

    def drawn(draw, **stated):
        return kit.well(draw, height=stated.pop("height", 140), padding=0, **stated)

    recipe = kit.comparison([kit.figure(drawn(difference(before, after), height=150), label=name, code=kit.source(call))
                             for (name, call), before, after in zip(RECIPE, [None, *outlines], outlines)], columns=2)
    measured = kit.table([(name, len(paths.corners(outline)), f"{outline.length():,.0f}", f"{abs(outline.area()) / 100:,.0f}")
                          for (name, _), outline in zip(RECIPE, outlines)], heads=("", "corners", "round, mm", "area, cm²"))
    work = kit.output({"leaves laid": computed(lambda: f"{leaves()} of {len(gilding.leaves)}"),
                       "weight, at 0.1 µm thick": computed(lambda: f"{gilding.gold[leaves()] * 1e-4 * 19.3:.0f} mg of gold"),
                       "strokes of the stone": computed(lambda: f"{strokes()} of {len(gilding.strokes)}"),
                       "taps of the punch": computed(lambda: f"{taps():,} of {len(gilding.taps):,}")})
    bodies = kit.comparison(
        kit.figure(drawn(board.profile(board.GRAINED, spacing=4)), label="Gold", code=kit.source(board.gold),
                   caption="Every hollow of the punch faces every way within its rim, so a few of them always show the lamp."),
        kit.figure(drawn(board.profile(board.TURNED)), label="Chrome", code=kit.source(board.chrome),
                   caption="240 grooves, one a turn. Each spreads light across itself and not along, so the window is drawn "
                           "out into two fans."),
        kit.figure(drawn(board.rays), label="Glass", code=kit.source(board.glass),
                   caption=f"Its flat face moves nothing. Its rim bends what is under it by up to "
                           f"{max(abs(board.bent(x) - x) for x in range(78)):.0f} mm, and gathers the lamp to "
                           f"{light.max():.1f} times what falls beside it."))
    return kit.stage(
        kit.columns(
            kit.section("A worked outline",
                        kit.figure(drawn(before_a_wall(star, time), height=640, place="stretch"), code=kit.source(gilded)),
                        moment(time, [("away", "clay"), ("leaf", "leaf"), ("stone", "the stone"), ("punch", "the punch")]),
                        index=1, note="The bevel, and all that the metal mirrors, follow it."),
            kit.section("The recipe, line by line", recipe, measured, work),
            spans=(8, 4)),
        kit.section("Gold, chrome and glass", drawn(board.board(time, light), height=400, place="stretch"), bodies,
                    index=2, note="One light. What differs is what each does with it, and which way it faces."),
        kit.columns(
            kit.section("One curve, four treatments",
                        drawn(loop.four_treatments(time), height=440, place="stretch", dark=True, position="relative"),
                        moment(time, [("line", "line"), ("tube", "tube"), ("band", "band"), ("sparks", "sparks")]), index=3),
            kit.section("One at a time", kit.comparison(
                [kit.figure(drawn(shown(call), height=160, place="stretch", dark=True), label=name, code=kit.source(call))
                 for name, call, shown in loop.TREATMENTS], columns=2)),
            spans=(8, 4)),
        kit.section("The word on the band", canvas(loop.descent, height=184), minor=True,
                    note="Every A becomes AB, every B becomes A. An A is as long as the two it becomes, "
                         "so no cut is ever moved. At the right, A to B."),
        title="Geometry wearing a material", subtitle="An outline, a surface and a moving curve meet on one sheet.",
        stylesheet=SHEET,
    )
