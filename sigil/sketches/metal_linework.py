"""Any line wears any plating, and stands in any section: a line is a body with a cut end, not a stripe of paint.

A line is a path, a width, a section and the name of a plating, and none of the
four knows another. The section is what the line shows where it is cut. Swept
along the path it is a body, which has walls, throws a shadow and hides what is
behind it, and it decides where the light goes: a flat strip is lit all at once
or not at all, a round wire along one thin line whichever way it runs, two
wires twisted in a row of beads. The plating decides the colour.

What has happened to a line is one drawing, as long as the line and as wide as
the way over its section. In it are three causes: the scratches of the brush,
the hollows no thumb reaches, and the heat of the joints. Every word of the
material reads its own answer out of those, so tarnish that darkens a foot
roughens it too, and where solder ran the scratches are gone.

On the bench are a circuit board, a brooch and the guard of a sword, with six
lengths of wire before them, every one of them made of lines, under a light
that swings from side to side. Beneath are the ways a line is held, every line
in every plating and every section in every finish, each read from its own
pixels, one drawing taken apart, a solder joint by the angle at which it wets,
the hard cases, and the board made again with one word changed.

UNITS are millimetres. EDIT THESE FIRST, a word or a number each
  CROSSED: a line is a path, a width, a section and a plating. Change a word. An entry more is a row more of the crossing.
  SWING and LOOP: how far the light turns, and in how many seconds.
  In the folder beside this file:
  PLATINGS, in platings: a colour, the colour it tarnishes to and how rough it is brushed. An entry more is a column more.
  FINISHES, in platings: what was done to a line. ``age``, ``joints``, ``heated`` and ``tin`` of worked() are what happened to it after.
  SECTIONS, in lines: pairs of how far across and how far up, for a width. The names in STRANDS are of several bodies.
  BOARD, in board: the lines of the board on the bench, by name. PANELS, in light: the lamps, and what there is to mirror.
"""

from math import cos, pi, radians, sin, tau

import numpy as np

from sigil import Frame, Graphics, Path, io, kit, paths, route, shapes, sketch, solids, use_frame, use_time
from sigil.compositor import shader
from sigil.elements import box, canvas, image, rule, text
from sigil.plot import line as plotted
from sigil.signals import computed, signal
from sigil.world import camera, cuboid, group, instances, lumens, material, model, point_light

from metal_linework.board import BOARD, HISTORY, RUN, board, joined
from metal_linework.brooch import brooch
from metal_linework.guard import leaning
from metal_linework.holds import HOLDS, held_body, section_drawing
from metal_linework.light import MORNING, PANELS, felt, lit, shade
from metal_linework.lines import SECTIONS, bowed, edged, etched, swept
from metal_linework.pictures import LOW, Shot, light, read_at, shown
from metal_linework.platings import DRAWN, FINISHES, PLATINGS, Route, bends_of, causes, girth_of, plain, worked, wrought
from metal_linework.solder import fillet, grainy, joint

SWING, LOOP = 34, 14.0
HIGH = 800                                      # of the large picture
WARM = kit.PALETTE.warm


# Every line in every plating, and every section in every finish.

def height_of(section) -> float:
    return max(up for _, up in section)


def unrolled(each: Route, shot: Shot, pixels: np.ndarray):
    """The crown of a line laid out straight, as it was read, over how much of its way is at least half as bright as its brightest part."""
    line = each.path.subpaths()[0]
    far = np.arange(0.3, line.length() - 0.3, 0.12)
    up = height_of(SECTIONS[each.section](each.width)) + (each.told["rise"](far) if "rise" in each.told else 0)
    places = np.array([line.point_at_length(at) for at in far])
    colors = read_at(pixels, shot.spot(np.stack([places[:, 0], np.broadcast_to(up, len(far)), places[:, 1]], 1)))
    amounts = light(colors)
    share = (amounts > 0.5 * np.percentile(amounts, 98)).mean()
    straight = np.column_stack([colors, np.full(len(colors), 255)])[None].astype(np.uint8)
    return image(io.image(straight), width="100%", height=7), \
        text("the same all along" if share > 0.95 else f"lit for {share:.0%} of its way", classes="caption")


def riding(line: Path, width: float):
    """How high a wire is lifted along its way, so that it goes over itself wherever its turn to do so comes."""
    over = [crossing.over.distance for crossing in paths.crossings(line, width=width)]
    long = line.length()

    def rise(far):
        apart = np.abs(np.asarray(far)[:, None] - over)
        return 1.02 * width * np.exp(-(np.minimum(apart, long - apart) / (1.9 * width)) ** 2).max(1)
    return rise


TILE = 29, 19
KNOT = shapes.trochoid(3, 1, 4, radius=8.4)
BENT = route.through([(-14.5, -5), (6.5, -5), (6.5, 9.5)], corner_radius=10)
CROSSED = {
    "Bus": Route(joined(*(route.through([(-14.5, -6.6 + 2.9 * at), (-4.4 - 1.2 * at, -6.6 + 2.9 * at), (0.1 - 1.2 * at, -2.1 + 2.9 * at),
                                         (14.5, -2.1 + 2.9 * at)], corner_radius=2) for at in range(4))), 1.5, "etched", "Copper"),
    "Meander": Route(route.through([(-14.5, -5.5), *((-10 + 4 * run, 5.5 * (1 if (run + end) % 2 else -1)) for run in range(6) for end in (0, 1)),
                                    (14.5, -5.5)], corner_radius=1.95), 1.6, "etched", "Copper"),
    "Coil": Route(shapes.spiral(3, inner_radius=0.2, radius=8.6), 1.6, "half round", "Silver"),
    "Run": Route(route.through([(-14.5, 4), (-3, 4), (6, -4), (14.5, -4)], corner_radius=6), 6, "etched", "Copper"),
    "Knot": Route(KNOT, 1.5, "round", "Gold", {"rise": riding(KNOT, 1.5), "step": 0.4}),
}
TILED = material("#363b36", roughness=0.75)
MASKED = material("#0d4630", roughness=0.5, clearcoat=1, clearcoat_roughness=0.08)


def tile(*things, wide=TILE[0], deep=TILE[1], made=TILED):
    return [cuboid(wide, LOW, deep, radius=0.1, position=(0, -LOW / 2, 0), material=made), *things]


def crossing():
    shot = Shot(len(PLATINGS), 206, 122, 30.6, up=50)
    for name, each in CROSSED.items():
        said = f"{each.width:g} wide, {each.section},\n{each.path.length():.0f} long"
        yield box(text(name, classes="label"), text(said, classes="caption"))
        wears = [each._replace(plating=plating) for plating in PLATINGS]
        for worn, pixels in zip(wears, shot.taken([tile(wrought(worn, cut=True)) for worn in wears])):
            yield box(shown(pixels), *unrolled(worn, shot, pixels), gap=4)


SHAPED = {"Flat strip": "etched", "Half round": "half round", "Round wire": "round", "Chased channel": "chased", "Knife edge": "knife edge"}


def across_it(section, shot: Shot, pixels: np.ndarray, width: float) -> np.ndarray:
    """How bright a line is from one side to the other, half way round its bend."""
    turn = paths.corners(BENT, threshold_angle="10deg")[0]
    x, y, way = BENT.point_at_length(turn.distance)
    side = np.linspace(-0.49, 0.49, 60) * width
    outline = edged(section, step=0.04).at
    up = np.array([outline[np.abs(outline[:, 0] - across) < 0.05, 1].max() for across in side])
    return light(read_at(pixels, shot.spot(np.stack([x - np.sin(way) * side, up, y + np.cos(way) * side], 1))))


def profile(amounts: np.ndarray):
    """Brightness across a line, as an outline over a base as wide as the line."""
    def draw(pen: Graphics):
        x = np.linspace(0, pen.width, len(amounts))
        y = pen.height - 1 - amounts.clip(0, 1) * (pen.height - 3)
        pen.no_stroke()
        pen.fill(kit.PALETTE.rule)
        pen.rect(0, 0, pen.width, pen.height)
        pen.fill(kit.PALETTE.figure)
        pen.polygon([(0, pen.height), *zip(x, y), (pen.width, pen.height)])
    return canvas(draw, width=58, height=44)


def shaped():
    shot = Shot(len(FINISHES), 184, 112, 26, up=50)
    for name, section in SHAPED.items():
        yield text(name, classes="label")
        each = Route(BENT, 5, section, "Silver")
        for pixels in shot.taken([tile(wrought(each, cut=True, age=0, **finish), wide=25, deep=17) for finish in FINISHES.values()]):
            amounts = across_it(SECTIONS[section](5), shot, pixels, 5)
            share = (amounts > 0.5 * amounts.max()).mean()
            yield box(shown(pixels), box(profile(amounts), text(f"{share:.0%} lit", classes="tiny"), gap=3, width=58),
                      display="grid", grid_template_columns="minmax(0, 1fr) 58px", gap=6, align_items="end")


# One line and what happened to it.

def drawings_of_the_run():
    """The causes, each as it is drawn, and what the words of the material read out of them."""
    long, girth = RUN.length(), girth_of(etched(6))
    cause = {word: HISTORY[word] for word in ("reach", "spread", "joints")} | {"bends": bends_of(RUN)}
    made = worked("Copper", long, girth, **{"age": HISTORY["age"], "heated": 1, "tin": 1} | cause)
    one = "fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4(vec3(sample(input0, uv).%s), 1.0); }"
    happened = causes(long, girth, **cause)
    show = lambda drawing: image(drawing, width="100%", height=round(440 * girth / long))
    return (kit.figure(show(drawing), label=label, code=code, caption=said) for label, code, drawing, said in (
        ("Scratch", "red", shader(one % "r", happened), 
         "Chance, drawn out along the line. It follows every bend, since the drawing is as long as the line."),
        ("Hollow", "green", shader(one % "g", happened), "White at both feet and inside a bend, where no thumb rubs it bright."),
        ("Heat", "blue", shader(one % "b", happened), "White at the joint, and less by a third every 3.6 mm."),
        ("Color", "color_texture", made.color_texture.source, "Duller where it is hollow, and the colour of tin where the solder ran."),
        ("Roughness", "roughness_texture", made.roughness_texture.source, 
         "More in every scratch and every hollow. Tin ran over both and is even."),
        ("Thickness of the film", "iridescence_thickness_texture", made.iridescence_thickness_texture.source,
         "Heat and tarnish both grow oxide, whose colour goes by how thick it is.")))


ROLLED = {"age": 0, "brush": 0, "drawn_out": 0, "rough": 0.34}
LIFE = [("As it was etched", "brush=0", "Dull and even.", ROLLED),
        ("Brushed", "brush=1", "It shines where it lies across the light.", {"age": 0}),
        ("Soldered", "heated=1, tin=1", "Bands of colour before the tin.", {"age": 0, "heated": 1, "tin": 1}),
        ("Left for a year", "age=0.8, reach=30", "Tarnished all over.", {"heated": 1, "tin": 1, "age": 0.8, "reach": 30}),
        ("Rubbed", "reach=1.1", "Bright on the crown, dark at the feet.", {"heated": 1, "tin": 1, "age": 0.8, "reach": 1.1}),
        ("Cleaned the wrong way", "across=1", "Scratched across: lit where it was dark.",
         {"heated": 1, "tin": 1, "age": 0.8, "reach": 1.1, "across": 1})]


def life():
    shot = Shot(len(LIFE), 220, 170, 33, up=46)
    line = RUN.transformed((1, 0, 0, 1, -65, -44.6))
    run = Route(line, 6, "etched", "Copper", {"joints": (line.length(),), "spread": 9, "reach": 1.1})
    held = lambda told: [joint(10.5, -4.6, pin=1.4, wets=24, volume=30, tall=5.4, pad=3.9, up=0.45)] if "tin" in told else []
    shots = shot.taken([tile(wrought(run, **told), *held(told), wide=33, deep=24, made=MASKED) for *_, told in LIFE])
    return (kit.figure(shown(pixels), label=label, code=code, caption=said) for (label, code, said, _), pixels in zip(LIFE, shots))


# Every way at once.

RINGS = {
    "Silver, half round": Route(Path.circle(0, 0, 8), 3.2, "half round", "Silver", {"age": 0} | DRAWN),
    "Silver, flat": Route(Path.circle(0, 0, 8), 3.2, "etched", "Silver", {"age": 0}),
    "Copper, flat": Route(Path.circle(0, 0, 8), 3.2, "etched", "Copper", {"age": 0}),
    "Gold, brushed across": Route(Path.circle(0, 0, 8), 3.2, "etched", "Gold", {"age": 0, "across": 1}),
    "Steel, flat": Route(Path.circle(0, 0, 8), 3.2, "etched", "Steel", {"age": 0}),
}
KEY = PANELS[0].around


def by_the_way():
    """Each ring, and how bright it is by the way it runs there: at 0 it lies across the light, which stands straight behind it."""
    shot = Shot(len(RINGS), 128, 128, 22, up=90)
    ways = np.arange(-90, 91, 5)
    for (name, each), pixels in zip(RINGS.items(), shot.taken([[wrought(each)] for each in RINGS.values()], turn=radians(KEY))):
        turn = np.linspace(0, tau, 720, endpoint=False)
        up = height_of(SECTIONS[each.section](each.width))
        amounts = np.mean([light(read_at(pixels, shot.spot(np.stack([radius * np.cos(turn), np.full(720, up), radius * np.sin(turn)], 1))))
                           for radius in np.linspace(6.9, 9.1, 9)], 0)
        way = np.degrees(turn) % 180 - 90
        near = np.abs((way - ways[:, None] + 90) % 180 - 90) < 4
        yield name, pixels, [(float(at), float(amounts[among].mean())) for at, among in zip(ways, near)]


def summed_up(name: str, pixels: np.ndarray, read: list) -> tuple:
    ways, amounts = np.array(read).T
    most, least = amounts.max(), amounts.min()
    even = most < 2.5 * least
    return box(box(shown(pixels), width=34), text(name), display="flex", flex_direction="row", gap=8, align_items="center"), \
        "any way" if even else "across it" if abs(ways[amounts.argmax()]) < 45 else "along it", \
        "" if even else f"±{5 * (amounts[:-1] > most / 2).sum() / 2:.0f}°", f"{most / least:.1f}"


# Solder, by the angle at which it wets.

WETS = 12, 25, 40, 60, 90, 120, 150


def solders():
    pin, volume, pad = 0.6, 7.0, 2.8
    shot = Shot(len(WETS) + 2, 144, 150, 9.6, up=26, over=1.7)
    held = [[joint(0, 0, pin=pin, wets=wets, volume=volume, tall=5.4, pad=pad)] for wets in WETS]
    held.append([joint(0, 0, pin=pin, wets=66, volume=9, tall=5.4, pad=pad, solder=grainy(4))])
    held.append([*(joint(x, 0, pin=pin, wets=30, volume=3, tall=5.4, pad=1.7) for x in (-1.9, 1.9)),
                 model(swept(Path.line(-2, 0, 2, 0), bowed(1.7, 1.15), swell=lambda far, long: 1 - 0.28 * np.sin(pi * far / long), step=0.2),
                       position=(0, 0.25, 0), material=plain("Tin", 0.1))])
    shots = shot.taken([tile(*things, wide=9.4, deep=7.6, made=MASKED) for things in held])

    def drawn(joints, wets=None, web=(), each_pad=pad):
        """A section through joints, each a place, an angle and a volume, with the angle in red."""
        def draw(pen: Graphics):
            scale = pen.width / 9.6
            pen.translate(pen.width / 2, pen.height - 1.2 * scale)
            pen.scale(scale)
            pen.stroke_width(0.07)
            for x, turn, held in joints:
                side = fillet(pin, turn, held)
                outline = Path.polygon([*(side * (1, -1) + (x, 0)), *(side[::-1] * (-1, -1) + (x, 0))])
                pen.fill(kit.PALETTE.rule)
                pen.stroke(kit.PALETTE.figure)
                pen.path(outline)
                pen.no_stroke()
                pen.fill(kit.PALETTE.figure)
                pen.rect(x - each_pad, 0, 2 * each_pad, 0.25)
                pen.rect(x - pin, -5.4, 2 * pin, 5.4)
            pen.rect(-4.8, 0.25, 9.6, 0.07)
            if web:
                pen.fill(WARM)
                pen.path(Path.polygon(web))
            if wets:
                pen.stroke(WARM)
                pen.stroke_width(0.1)
                x = side[0, 0]
                pen.line(x, 0, x - 1.5 * cos(radians(wets)), -1.5 * sin(radians(wets)))
                pen.line(x, 0, x - 1.5, 0)
        return canvas(draw, height=92)

    for wets, pixels in zip(WETS, shots):
        side = fillet(pin, wets, volume)
        said = "Here it stops wetting: it stands on the pad as a drop does, and no longer draws itself out." if wets == 90 else \
            f"{side[-1, 1]:.1f} up the pin, {side[:, 0].max():.1f} out." + ("" if wets < 90 else " It balled up.")
        yield box(text(f"{wets}°", classes="angle", **({"color": WARM} if wets == 90 else {})), drawn([(0, wets, volume)], wets), shown(pixels),
                  text(said, classes="caption"), gap=6)
    bridge = [(x, -1.15 + 0.32 * sin(pi * (x + 1.3) / 2.6)) for x in np.linspace(-1.3, 1.3, 20)] + [(1.3, 0), (-1.3, 0)]
    for name, said, section, pixels in (
            ("Cold", "It moved as it set, or the pad was never hot: grey, grained and bulging.", drawn([(0, 66, 9)]), shots[-2]),
            ("Bridged", "Two pins that must not touch, and too much solder.",
             drawn([(-1.9, 30, 3), (1.9, 30, 3)], web=bridge, each_pad=1.7), shots[-1])):
        yield box(text(name, classes="angle"), section, shown(pixels), text(said, classes="caption"), gap=6)


# The hard cases.

def rounded(width: float):
    return lambda far, long: np.sqrt(np.clip(1 - (1 - np.minimum(far, long - far) / (width / 2)).clip(0) ** 2, 0, 1))


def pointed(reach: float):
    return lambda far, long: np.clip(np.minimum(far, long - far) / reach, 0, 1)


def level(y: float, left=-11.0, right=11.0) -> Path:
    return Path.line(left, y, right, y)


def corner(at: int, **rounding) -> Path:
    x, y = 8.5 - 6.4 * at, -6 + 5.2 * at
    if "bevel" in rounding:
        return Path.polygon([(-12, y), (x - 2.7, y), (x, y + 2.7), (x, 9)], closed=False)
    return route.through([(-12, y), (x, y), (x, 9)], **rounding)


FINE = {"age": 0, "seed": 2}
HARD = [
    ("Ends", "swell=rounded(4) | pointed(9)", "The brush runs off a sawn end. A point is where copper tears.",
     [Route(level(-5.6), 4, "etched", "Silver", FINE),
      Route(level(0), 4, "etched", "Silver", FINE | {"swell": rounded(4), "step": 0.08, "tapered": False}),
      Route(level(5.6), 4, "etched", "Silver", FINE | {"swell": pointed(9), "step": 0.3, "tapered": False})]),
    ("Corners", "corner_radius=0 | 2.6 | a bevel", "On a mitre two ways of the brush meet in one line.",
     [Route(corner(0), 3.6, "etched", "Silver", FINE), Route(corner(1, corner_radius=2.6), 3.6, "etched", "Silver", FINE),
      Route(corner(2, bevel=True), 3.6, "etched", "Silver", FINE)]),
    ("Bends", "corner_radius=3.4 | 1.7 | 0.4", "Tighter than half its width, the inside folds over itself.",
     [Route(route.through([(x, 9), (x, -5), (x + 4.8, -5)], corner_radius=radius), 3.2, "etched", "Silver", FINE)
      for x, radius in ((-9.4, 3.4), (-1.5, 1.7), (6.4, 0.4))]),
    ("Widths", "width=0.2 to 4.4", "0.2 is what a cheap board can hold.",
     [Route(level(y), width, "etched", "Silver", FINE) for y, width in ((-7.6, 0.2), (-6, 0.5), (-4, 1), (-1.4, 2), (1.9, 3), (6.4, 4.4))]),
    ("A width that swells", "swell=lambda far, long: ...", "The mark of a graver: in fine, deeper, and out.",
     [Route(shapes.curve([(-12, 4 + at), (-4, -5 + at), (4, 5 + at), (12, -4 + at)]), 3, "chased", "Silver",
            FINE | {"swell": lambda far, long: 0.08 + 0.92 * np.sin(pi * far / long) ** 1.2, "step": 0.3}) for at in (-2.2, 2.6)]),
    ("Two that cross", "one height | rise=over", "Etched, they are level and one sheet. Drawn, one rides over the other.",
     [Route(level(-5), 2.6, "etched", "Silver", FINE),
      *(Route(Path.line(-7.5, one, -7.5, other), 2.6, "etched", "Silver", FINE) for one, other in ((-9, -6.1), (-3.9, 0))),
      Route(level(4.4), 2.4, "round", "Silver", FINE | DRAWN),
      Route(Path.line(5, -1, 5, 9), 2.4, "round", "Silver",
            FINE | DRAWN | {"step": 0.3, "rise": lambda far: 2.42 * np.exp(-((far - 5.4) / 3.4) ** 4)})]),
]


def hard():
    shot = Shot(len(HARD), 220, 158, 26.5, up=54)
    shots = shot.taken([tile(*(wrought(each, cut="swell" not in each.told and "rise" not in each.told) for each in lines), wide=25.4)
                        for *_, lines in HARD], turn=radians(38))
    return (kit.figure(shown(pixels), label=label, code=code, caption=said) for (label, code, said, _), pixels in zip(HARD, shots))


def boards():
    every = lambda **words: {name: each._replace(**words) for name, each in BOARD.items()}
    shot = Shot(1, 334, 200, 88, up=44)
    for label, code, said, changed, light_ in (
            ("Another section", 'each._replace(section="half round")', "Every line is bowed, as a wire is that was laid down.",
             {"lines": every(section="half round")}, {}),
            ("Another plating", 'each._replace(plating="Gold")', "Gold all over, and the lacquer off the bus.",
             {"lines": every(plating="Gold")}, {}),
            ("Another ground", 'ground=material("#e4e0d6")', "White alumina, on which the strongest currents run. Each line has its shadow.",
             {"ground": material("#e4e0d6", roughness=0.55)}, {}),
            ("Another light", "panels=MORNING", "A low sun from the right. The lines that shone are dark.", {}, {"panels": MORNING})):
        pixels, = shot.taken([[group(board(**changed), position=(0, -LOW, 0))]], **light_)
        yield kit.figure(shown(pixels), label=label, code=code, caption=said)


# The bench.

STOCK = [Route(Path.line(0, 0, 0, 25), *each) for each in [
    (5, "etched", "Copper", {"reach": 0.8, "seed": 3}), (4.6, "half round", "Silver", {"age": 0.5, "seed": 4} | DRAWN),
    (4, "round", "Gold", {"age": 0, "seed": 5} | DRAWN), (4.4, "twisted", "Silver"), (4, "beaded", "Gold"),
    (0.9, "on edge", "Steel", {"age": 0})]]


def bench(*riding):
    """The three things, and the lengths of wire before them. What is given rides on the board."""
    return [group(board(riding=riding), position=(-33, 1.4, -20), rotation=(0, 0.12, 0)),
            group(brooch(), position=(45, 0.95, 19)), group(leaning(), position=(46, 0, -20)),
            group(*(group(wrought(each, cut=True), position=(11 * at, 0, 0), rotation=(0, -0.42, 0)) for at, each in enumerate(STOCK)),
                  position=(-55, 0, 16)),
            shade(-33, -20, 86, 58, 0.12), shade(45, 19, 45, 45, corner=40), felt()]


EYE = {"position": (2, 190, 224), "target": (2, 2, -18), "fov": "18.4deg"}

GLOW = "#a8dcff"


def pulse(each: Route, head, tail=0.10, count=46):
    """A small light that runs along a line, thinner behind, and shows each shoulder as it goes by."""
    line = each.path.subpaths()[0]
    long, up = line.length(), height_of(SECTIONS[each.section](each.width)) + 0.1

    def places():
        far = np.linspace(max(0, head() - tail), head(), count) * long
        return [(x, up, y) for x, y, _ in map(line.point_at_length, far.tolist())]
    lights = instances(model(solids.superellipsoid((0.3, 0.16, 0.3), 2, width_segments=12, height_segments=8),
                             material=material("black", emissive=GLOW, emissive_strength=0.004)),
                       computed(places), scale=np.linspace(0.15, 1, count), cast_shadow=False)
    near = point_light(computed(lambda: tuple(np.add(places()[-1], (0, 2.2, 0)))), color=GLOW, intensity=lumens(2.2, 5), range=22)
    return group(lights, near)


# What is named on the bench: of which of the things, a place on it, its name, what it is and where the words stand.
NAMED = [
    (0, (-16, 1.9, -22), "Bus", "0.75 wide, under lacquer", (150, 130)),
    (0, (8.6, 2.1, -15), "Meander", f"0.95 wide, copper, {BOARD['Meander'].path.length():.0f} long", (330, 110)),
    (0, (22.3, 5.8, -21.6), "Six joints", "each wetted at 25°", (520, 90)),
    (0, (24, 2, 17), "Power run", "6 wide, brushed, heated, tinned", (770, 452)),
    (2, (-18, 22, -26), "Laid on", "gold hammered on a cut tooth", (610, 24)),
    (2, (-22, 10, -13), "Let in", "silver, flush with the iron", (640, 190)),
    (1, (-15.5, 1.8, 6.8), "Niello", "a plait in black sulphide", (668, 640)),
    (1, (-9, 3, 8), "Filigree", "0.62 wide, two wires twisted", (668, 706)),
]


@sketch(size=(1440, 5190), capture_at=2.6, pixel_ratio=2)
def metal_linework():
    time = use_time()
    swung = computed(lambda: SWING * sin(tau * time() / LOOP))
    head = computed(lambda: 0.1 + 0.9 * (time() / LOOP * 2 % 1))
    things = bench(pulse(BOARD["Meander"], head))
    space = lit(*things, camera(**EYE, near=60, far=900), turn=computed(lambda: radians(swung())), position="absolute", inset=0)
    ends = signal([])

    @use_frame
    def follow(frame: Frame):
        if not ends():                          # where a thing is seen is known once a frame has been drawn
            ends.set([space.to_local(*space.project(things[thing].to_global(place))[:2]) for thing, place, *_ in NAMED])

    def leaders(pen: Graphics):
        pen.stroke("#f3f1ea")
        pen.stroke_width(0.8)
        for (*_, (x, y)), end in zip(NAMED, ends()):
            pen.line(x, y + 34 if end[1] > y else y - 4, *end)
            pen.circle(*end, 1.6)

    names = [box(text(name, classes="named"), text(said, classes="told"), position="absolute", left=x, top=y)
             for *_, name, said, (x, y) in NAMED]
    rings = [*by_the_way()]
    key = computed(lambda: KEY - swung())
    held = Shot(len(HOLDS), 144, 124, 10.4, up=32).taken([[held_body(each)] for each in HOLDS])
    return kit.stage(
        box(space, canvas(leaders, position="absolute", inset=0), *names, classes="room", height=HIGH),
        kit.section("How a line is held", kit.comparison(
            *(kit.figure(canvas(section_drawing(each.parts, each.measure), height=74), shown(pixels), label=each.name, code=each.code,
                         caption=each.said) for each, pixels in zip(HOLDS, held)), columns=len(HOLDS)),
            note="Cut through, and the same section swept for 11 mm and lit. Nearly all are 2.4 wide and of silver."),
        kit.section("Every line in every plating", box(
            text(""), *(box(text(name, classes="label"), text(
                f"{each.color}, {each.rough:g} rough" if name != "Under mask" else "lacquer over copper", classes="code"))
                        for name, each in PLATINGS.items()),
            *crossing(), classes="crossing", grid_template_columns=f"84px repeat({len(PLATINGS)}, minmax(0, 1fr))"),
            note="Each cell is one word changed. Under it is the crown of the line laid out straight, as it was read from the picture."),
        kit.section("Every section in every finish", box(
            text(""), *(box(text(name, classes="label"), text(
                ", ".join(f"{word}={value:g}" for word, value in words.items()) or "as it comes", classes="code"))
                        for name, words in FINISHES.items()),
            *shaped(), classes="crossing", grid_template_columns=f"84px repeat({len(FINISHES)}, minmax(0, 1fr))"),
            note="Silver, 5 wide, round a quarter turn. Beside each is how bright it is from one side of the line to the other, half way round."),
        kit.section("One drawing, and every word that reads it", kit.comparison(*drawings_of_the_run(), columns=3),
                    note=f"The power run from the bench laid out straight, {RUN.length():.0f} by {girth_of(etched(6)):.1f} mm. Above are the causes, "
                         "and below what they come to."),
        kit.section("What happened to it", kit.comparison(*life()), note="One line, told one thing after another."),
        kit.columns(
            kit.section("The light, now", kit.numeral(
                computed(lambda: f"{abs(key()):.0f}"), "°", caption=computed(lambda:
                    f"to the {'left' if key() < 0 else 'right'} of straight behind the bench. A flat line brushed along is lit where it lies across "
                    "that. A round one is never wholly dark, whichever way it runs.")),
                kit.table([summed_up(*each) for each in rings], heads=("Read from a ring", "Lit where it lies", "Half as bright", "Most to least"))),
            kit.section("A ring runs every way at once", kit.well(kit.chart(
                {name: plotted(read, stroke=PLATINGS[RINGS[name].plating].color, stroke_width=2.6 if "round" in name else 1.6)
                 for name, _, read in rings},
                x=(-90, 90), x_ticks={-90: "along the light", -45: "45°", 0: "across the light", 45: "45°", 90: "along it"},
                y_tick_format=".0%", at=computed(lambda: -key())), dark=True, place="stretch", padding=16, height=390),
                note="Seen from straight above: how bright each is over its width, as a part of white, by the way it runs there. The mark is a line "
                     "that lies level on the bench, now."),
            spans=(5, 7)),
        kit.section("A joint, by the angle at which it wets", kit.comparison(*solders(), columns=len(WETS) + 2),
                    note="7 cubic millimetres of solder every time. It meets pad and pin at one angle, and how far it climbs follows from that."),
        kit.section("The hard cases", kit.comparison(*hard()), note="Silver every time, brushed along."),
        kit.section("The board is told another word", kit.comparison(*boards()), note="Made again by the same call."),
        title="Any line, any plating",
        subtitle="A line is a path, a section and a metal. The section says where the light goes, the metal what colour it is, and one drawing "
                 "laid along the line what has happened to it.",
        footer="Not shown: a wire mirrored in the plate it lies on, or the dark between two grains that touch. A surface here mirrors the "
               "lamps and the room, and never what stands beside it, so the dark at a foot is painted.",
        stylesheet=[
            kit.STYLESHEET,
            rule(".room", position="relative", flex_shrink=0, overflow="hidden"),
            rule(".crossing", display="grid", gap=(12, 8)),
            rule(".code", font_size=9.5), rule(".caption", font_size=11),
            rule(".tiny", font_size=9.5, color=kit.PALETTE.ash),
            rule(".angle", font_size=20, font_weight=700),
            rule(".named", font_size=13, font_weight=700, color="#f3f1ea"), rule(".told", font_size=11, color="#dcd9d0"),
        ])
