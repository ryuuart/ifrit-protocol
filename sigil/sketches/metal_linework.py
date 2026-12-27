"""Any line wears any plating, and stands in any section: a line is a body with a cut end, not a stripe of paint.

A line is a path, a width, a section and the name of a plating, and none of the
four knows another. The section is what the line shows where it is cut. Swept
along the path it is a body, which has walls, throws a shadow and hides what is
behind it, and it decides where the light goes: a flat strip is lit all at once
or not at all, a round wire along one thin line, most ways that it runs, two
wires twisted in a row of beads. A line may also be let into its ground, and is
then a channel. The plating decides the colour, and how readily it turns.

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
the hard cases, and the board made again with one word changed at a time.

UNITS are millimetres. EDIT THESE FIRST, a word or a number each
  CROSSED: a line is a path, a width, a section and a plating. Change a word. An entry more is a row more of the crossing.
  SWING and LOOP: how far the light turns, and in how many seconds.
  In the folder beside this file:
  PLATINGS, in platings: a colour, what it turns to first and at last, how readily, and how rough it is brushed. An entry more is a column more.
  FINISHES, in platings: what was done to a line. ``age``, ``joints``, ``heated`` and ``tin`` of worked() are what happened to it after.
  SECTIONS, in lines: pairs of how far across and how far up, for a width. The names in SUNK go below the ground, and those in STRANDS are of several bodies.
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

from metal_linework.board import BOARD, COPPER, DEEP, HISTORY, LONG, RUN, STANDS, board, joined
from metal_linework.brooch import brooch
from metal_linework.guard import leaning
from metal_linework.holds import HOLDS, held_body, section_drawing
from metal_linework.light import EXPOSURE, FLAT, MORNING, PANELS, felt, lit, shade
from metal_linework.lines import SUNK, bowed, edged, shoulder, stretch, swept
from metal_linework.pictures import LOW, Shot, light, read_at, shown
from metal_linework.platings import DRAWN, FINISHES, PLATINGS, Route, bends_of, causes, girth_of, plain, section_of, worked, wrought
from metal_linework.solder import fillet, grainy, joint

SWING, LOOP = 34, 14.0
HIGH = 800                                      # of the large picture
WARM = kit.PALETTE.warm


# Every line in every plating, and every section in every finish.

def height_of(section) -> float:
    return max(up for _, up in section)


def lit_above(plating: str) -> float:
    """The light above which a metal is called lit. It goes by the metal's colour, since copper at its brightest is darker than silver in half light."""
    return LIT * light(np.array([*bytes.fromhex(PLATINGS[plating].color[1:])]))


def unrolled(each: Route, shot: Shot, pixels: np.ndarray):
    """The crown of each line of a route laid out straight, one under another, as it was read, and over how much of its way it is lit.

    Where the line passes under itself nothing is read, for there it is another part of it that is seen.
    """
    top = height_of(section_of(each))
    strips, seen = [], []
    for line in each.path.subpaths():
        far = np.linspace(0.3, line.length() - 0.3, 700)
        up = top + (each.told["rise"](far) if "rise" in each.told else 0)
        places = np.array([line.point_at_length(at) for at in far])
        colors = read_at(pixels, shot.spot(np.stack([places[:, 0], np.broadcast_to(up, len(far)), places[:, 1]], 1)))
        strips.append(np.column_stack([colors, np.full(len(colors), 255)]).astype(np.uint8))
        under = np.array([crossing.under.distance for crossing in paths.crossings(line, width=each.width)] or [np.inf])
        seen.append((light(colors) > lit_above(each.plating))[np.abs(far[:, None] - under).min(1) > 0.9 * each.width])
    share = np.concatenate(seen).mean()
    long = min(map(len, strips))
    straight = np.repeat([strip[:long] for strip in strips], 3, 0)
    return image(io.image(np.ascontiguousarray(straight)), width="100%", height=9), text(f"lit for {share:.0%} of its way", classes="caption")


def riding(line: Path, width: float):
    """How high a wire is lifted along its way, so that it goes over itself wherever its turn to do so comes."""
    over = [crossing.over.distance for crossing in paths.crossings(line, width=width)]
    long = line.length()

    def rise(far):
        apart = np.abs(np.asarray(far)[:, None] - over)
        return 1.02 * width * np.exp(-(np.minimum(apart, long - apart) / (1.9 * width)) ** 2).max(1)
    return rise


TILE = 29, 19
LIT = 0.5                                       # as a part of the metal's own colour: what is brighter is called lit, in every table
KNOT = shapes.trochoid(3, 1, 4, radius=8.4)
BENT = route.through([(-14.5, -5), (6.5, -5), (6.5, 8.5)], corner_radius=10)
CROSSED = {
    "Bus": Route(joined(*(route.through([(-14.5, -6.6 + 2.9 * at), (-4.4 - 1.2 * at, -6.6 + 2.9 * at), (0.1 - 1.2 * at, -2.1 + 2.9 * at),
                                         (14.5, -2.1 + 2.9 * at)], corner_radius=2) for at in range(4))), 1.5, "etched", "Copper"),
    "Meander": Route(route.through([(-14.5, -5.5), *((-10 + 4 * run, 5.5 * (1 if (run + end) % 2 else -1)) for run in range(6) for end in (0, 1)),
                                    (14.5, -5.5)], corner_radius=1.95), 1.6, "etched", "Copper"),
    "Coil": Route(shapes.spiral(3, inner_radius=0.2, radius=8.6), 1.6, "half round", "Silver"),
    "Run": Route(route.through([(-14.5, 4), (-3, 4), (6, -4), (14.5, -4)], corner_radius=6), 6, "etched", "Copper"),
    "Knot": Route(KNOT, 1.5, "round", "Gold", {"rise": riding(KNOT, 1.5), "step": 0.15}),
}
TILED = material("#363b36", roughness=0.75)
MASKED = material("#0d4630", roughness=0.5, clearcoat=1, clearcoat_roughness=0.08)


def tile(*things, wide=TILE[0], deep=TILE[1], made=TILED, cuts: Path | None = None):
    """Things on a slab, which is open to the eye wherever a line was cut out of it."""
    if cuts is None:
        return [cuboid(wide, LOW, deep, radius=0.1, position=(0, -LOW / 2, 0), material=made), *things]
    left = paths.subtract(Path.rect(-wide / 2, -deep / 2, wide, deep), cuts)
    return [model(solids.extrude(left, LOW), rotation=FLAT, position=(0, -LOW / 2, 0), material=made), *things]


def crossing():
    shot = Shot(len(PLATINGS), 206, 122, 30.6, up=50)
    for name, each in CROSSED.items():
        said = f"{each.width:g} wide, {each.section},\n{each.path.length():.0f} long"
        yield box(text(name, classes="label"), text(said, classes="caption"))
        wears = [each._replace(plating=plating) for plating in PLATINGS]
        for worn, pixels in zip(wears, shot.taken([tile(wrought(worn, cut=True)) for worn in wears])):
            yield box(shown(pixels), *unrolled(worn, shot, pixels), gap=4)


SHAPED = {"Flat strip": "etched", "Half round": "half round", "Round wire": "round", "Cut channel": "cut", "Knife edge": "knife edge"}
DIM = 0.9                                       # the exposure of this table, at which silver keeps its tone where it is brightest


def across_it(section, shot: Shot, pixels: np.ndarray, width: float) -> np.ndarray:
    """How bright a line is from one side to the other half way round its bend, a mean over three millimetres of its way."""
    middle = paths.corners(BENT, threshold_angle="10deg")[0].distance
    side = np.linspace(-0.49, 0.49, 60) * width
    outline = edged(section, step=0.04).at
    up = np.array([outline[np.abs(outline[:, 0] - across) < 0.05, 1].max() for across in side])
    read = []
    for far in np.linspace(middle - 1.5, middle + 1.5, 15):
        x, y, way = BENT.point_at_length(far)
        read.append(light(read_at(pixels, shot.spot(np.stack([x - np.sin(way) * side, up, y + np.cos(way) * side], 1)))))
    return np.mean(read, 0)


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
        stood = {"wide": 25, "deep": 17} if section not in SUNK else {
            "wide": 29, "deep": 17, "made": plain("Silver", 0.42), "cuts": stretch(BENT, 5)}
        for pixels in shot.taken([tile(wrought(each, cut=True, age=0, **finish), **stood) for finish in FINISHES.values()],
                                 exposure=DIM * EXPOSURE):
            amounts = across_it(section_of(each), shot, pixels, 5)
            yield box(shown(pixels), box(profile(amounts), text(f"{(amounts > lit_above("Silver")).mean():.0%} lit", classes="tiny"), gap=3, width=58),
                      display="grid", grid_template_columns="minmax(0, 1fr) 58px", gap=6, align_items="end")


# One line and what happened to it.

STEEPER = "fn shade(uv: vec2<f32>) -> vec4<f32> { let faced = sample(input0, uv).rgb; return vec4(0.5 + 8.0 * (faced.xy - 0.5), faced.z, 1.0); }"


def drawings_of_the_run():
    """The causes, each as it is drawn, and what the words of the material read out of them."""
    section = section_of(BOARD["Run"])
    long, girth = RUN.length(), girth_of(section)
    cause = {word: HISTORY[word] for word in ("reach", "spread", "joints")} | {"bends": bends_of(RUN), "wall": shoulder(section)}
    made = worked("Copper", long, girth, **{"age": HISTORY["age"], "heated": 1, "tin": 1} | cause)
    one = "fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4(vec3(sample(input0, uv).%s), 1.0); }"
    happened = causes(long, girth, **cause)
    show = lambda drawing: image(drawing, width="100%", height=round(328 * girth / long))
    return (kit.figure(show(drawing), label=label, code=code, caption=said) for label, code, drawing, said in (
        ("Scratch", "red", shader(one % "r", happened),
         "Chance, drawn out along the line. It follows every bend, since the drawing is as long as the line."),
        ("Hollow", "green", shader(one % "g", happened), "White at both feet and inside a bend, where no thumb rubs. The shoulder is always black."),
        ("Heat", "blue", shader(one % "b", happened), "White at the joint, and less by a third every 3.6 mm."),
        ("Color", "color_texture", made.color_texture.source, "Duller where it is hollow, pale under oxide, and tin where the solder ran."),
        ("Roughness", "roughness_texture", made.roughness_texture.source,
         "More in every scratch and every hollow. Tin ran over both and is even."),
        ("Which way it faces", "normal_texture", shader(STEEPER, made.normal_texture.source),
         "The slopes of the scratches, filled where there is tin. They are shown eight times as steep."),
        ("How much film", "iridescence_texture", made.iridescence_texture.source, "Oxide, wherever it was hot, and none on the tin."),
        ("How thick it is", "iridescence_thickness_texture", made.iridescence_thickness_texture.source,
         "From 22 to 152 nanometres, and by that alone go orange, purple, blue, silver and gold.")))


ROLLED = {"age": 0, "brush": 0, "drawn_out": 0, "rough": 0.4}
LIFE = [("As it was etched", "brush=0", "Dull and even.", ROLLED),
        ("Brushed", "brush=1", "It shines where it lies across the light.", {"age": 0}),
        ("Soldered", "heated=1, tin=1", "Orange, purple, blue, silver, gold: the nearer, the hotter.", {"age": 0, "heated": 1, "tin": 1}),
        ("Left for a year", "age=0.8, reach=30", "Tarnished all over.", {"heated": 1, "tin": 1, "age": 0.8, "reach": 30}),
        ("Rubbed", "reach=1.1", "Bright on the crown and the shoulders, dark between them.", {"heated": 1, "tin": 1, "age": 0.8, "reach": 1.1}),
        ("Cleaned the wrong way", "across=1", "Scratched across: lit where it was dark.",
         {"heated": 1, "tin": 1, "age": 0.8, "reach": 1.1, "across": 1})]


def life():
    shot = Shot(len(LIFE), 220, 170, 33, up=46)
    line = RUN.transformed((1, 0, 0, 1, -66, -44.6))
    run = Route(line, 6, "etched", "Copper", {"thick": COPPER, "joints": (line.length(),), "spread": 9, "reach": 1.1})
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
    """Each ring, and how bright the brightest place across it is, by the way it runs there: at 0 it lies across the light, which stands straight behind it."""
    shot = Shot(len(RINGS), 128, 128, 22, up=90)
    ways = np.arange(-90, 91, 5)
    for (name, each), pixels in zip(RINGS.items(), shot.taken([[wrought(each)] for each in RINGS.values()], turn=radians(KEY))):
        turn = np.linspace(0, tau, 720, endpoint=False)
        outline = edged(section_of(each), step=0.04).at
        amounts = np.max([light(read_at(pixels, shot.spot(np.stack([radius * np.cos(turn), np.full(720, up), radius * np.sin(turn)], 1))))
                          for radius in np.linspace(6.6, 9.4, 25)
                          for up in (outline[np.abs(outline[:, 0] - (radius - 8)) < 0.05, 1].max(),)], 0)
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
            f"{side[-1, 1]:.1f} up the pin, and as far out." if wets < 90 else \
            f"{side[-1, 1]:.1f} up and as far out at the foot, {side[:, 0].max() - pin:.1f} at the belly."
        yield box(text(f"{wets}°", classes="angle", **({"color": WARM} if wets == 90 else {})), drawn([(0, wets, volume)], wets), shown(pixels),
                  text(said, classes="caption"), gap=6)
    bridge = [(x, -1.15 + 0.32 * sin(pi * (x + 1.3) / 2.6)) for x in np.linspace(-1.3, 1.3, 20)] + [(1.3, 0), (-1.3, 0)]
    for name, said, section, pixels in (
            ("Cold", "9 of solder, which moved as it set, or the pad was never hot: grey, grained and bulging.", drawn([(0, 66, 9)]), shots[-2]),
            ("Bridged", "3 of solder to each of two pins that must not touch, and more between them.",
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


def bend(x: float, radius: float) -> Path:
    return route.through([(x, 9), (x, -5), (x + 4.8, -5)], corner_radius=radius)


def from_a_sheet(*lines: Route):
    """Etched lines as they are etched: one area left of one sheet of metal, brushed one way before it was cut."""
    area = paths.union(*(stretch(each.path, each.width) for each in lines))
    x, y, wide, deep = area.bounds()
    thick = max(up for _, up in section_of(lines[0]))
    here = area.transformed((1, 0, 0, 1, -x - wide / 2, -y - deep / 2))
    return group(model(solids.extrude(here, thick + 0.1, bevel_size=0.3 * thick, bevel_thickness=thick, bevel_segments=1), rotation=FLAT,
                       position=(x + wide / 2, (thick - 0.1) / 2, y + deep / 2), material=worked("Silver", wide, deep, **lines[0].told)))


def graved(at: float) -> Route:
    """A stroke of a graver, which goes in fine, deeper, and out."""
    return Route(shapes.curve([(-12, 4 + at), (-4, -5 + at), (4, 5 + at), (12, -4 + at)]), 2.6, "cut to a V" if at < 0 else "cut", "Silver",
                 FINE | {"swell": lambda far, long: 0.05 + 0.95 * np.sin(pi * far / long) ** 1.2, "step": 0.3, "brush": 0.4, "rough": 0.24})


ASIDE = 38                                      # how far the light has swung over the hard cases
FINE = {"age": 0, "seed": 2, "drawn_out": 0.6}
PLATE = plain("Silver", 0.46)
NIB = {"brush": 0, "drawn_out": 0, "rough": 0.5, "age": 0}
HARD = [
    ("In, or out", 'section="half round" | "cut"', "A warm lamp is on the left and a cool one on the right. What stands up has each on its own side, "
     "and what goes in has them changed over. By that alone the eye tells one from the other.",
     [Route(Path.line(at - 4, 7.5, at + 4, -7.5), 4, section, "Silver", NIB) for at, section in ((-4.6, "half round"), (4.6, "cut"))]),
    ("A width that swells", "swell=lambda far, long: ...", "The mark of a graver goes in fine, deeper, and out. One has a pointed tool, one a round.",
     [graved(-2.6), graved(2.6)]),
    ("Two that cross", "from_a_sheet() | rise=over", "Etched, they are one sheet at one height and brushed one way. Drawn, one wire rides over the other.",
     [[Route(level(-5), 2.6, "etched", "Silver", FINE), Route(Path.line(-6, -9, -6, -0.6), 2.6, "etched", "Silver", FINE)],
      Route(level(4.4), 2.4, "round", "Silver", FINE | DRAWN),
      Route(Path.line(5, -2.6, 5, 9.4), 2.4, "round", "Silver",
            FINE | DRAWN | {"step": 0.12, "rise": lambda far: 2.42 * np.exp(-((far - 7) / 3) ** 2)})]),
    ("Bends", "corner_radius=3.4 | 1.7 | 0.4", "Tighter than half its width, an etched line fills its inside to a sharp corner. The third is cut from a sheet, "
     "since a section swept so tightly folds through itself.",
     [Route(bend(-9.4, 3.4), 3.2, "etched", "Silver", FINE), Route(bend(-1.5, 1.7), 3.2, "etched", "Silver", FINE),
      [Route(bend(6.4, 0.4), 3.2, "etched", "Silver", FINE)]]),
    ("Corners", "corner_radius=0 | 2.6 | a bevel", "On a mitre two ways of the brush meet in one line.",
     [Route(corner(0), 3.6, "etched", "Silver", FINE), Route(corner(1, corner_radius=2.6), 3.6, "etched", "Silver", FINE),
      Route(corner(2, bevel=True), 3.6, "etched", "Silver", FINE)]),
    ("Ends", "swell=rounded(4) | pointed(9)", "The brush runs off a sawn end. A point is where copper tears.",
     [Route(level(-5.6), 4, "etched", "Silver", FINE),
      Route(level(0), 4, "etched", "Silver", FINE | {"swell": rounded(4), "step": 0.08, "tapered": False}),
      Route(level(5.6), 4, "etched", "Silver", FINE | {"swell": pointed(9), "step": 0.3, "tapered": False})]),
    ("Widths", "width=0.2 to 4.4", "0.2 is what a cheap board can hold. Below a millimetre there is hardly a top, and a line is its two shoulders.",
     [Route(level(y), width, "etched", "Silver", FINE) for y, width in ((-7.6, 0.2), (-6, 0.5), (-4, 1), (-1.4, 2), (1.9, 3), (6.4, 4.4))]),
    ("Gaps", "0.15 to 2.4 between", "What two lines leave between them is harder to hold than a line. Where it is narrow no light reaches the ground.",
     [Route(level(y), 1.6, "etched", "Silver", FINE) for y in np.cumsum([-6.6, 1.75, 1.9, 2.2, 2.8, 4])]),
]


def hard():
    shot = Shot(4, 330, 200, 26.5, up=54)
    figures = []
    for four in (HARD[:4], HARD[4:]):
        cells = []
        for *_, lines in four:
            sunk = [each for each in lines if isinstance(each, Route) and each.section in SUNK]
            stood = {"made": PLATE, "cuts": paths.union(*(stretch(each.path, each.width, each.told.get("swell"), 0.3) for each in sunk))} \
                if sunk else {}
            cells.append(tile(*(from_a_sheet(*each) if isinstance(each, list) else
                                wrought(each, cut="swell" not in each.told) for each in lines), wide=25.4, **stood))
        for (label, code, said, _), pixels in zip(four, shot.taken(cells, turn=radians(ASIDE), exposure=1.05 * EXPOSURE)):
            figures.append(kit.figure(shown(pixels), label=label, code=code, caption=said))
    return figures


def all_of_it(**words) -> dict[str, Route]:
    return {name: each._replace(**words) for name, each in BOARD.items()}


def boards():
    shot = Shot(1, 330, 200, 88, up=44)
    for label, code, said, changed, light_ in (
            ("As it is", "board()", "What stands on the bench, seen from here.", {}, {}),
            ("Another plating", 'each._replace(plating="Gold")', "Every line is gold, and the lacquer is off the bus. Neither heat nor age has left a mark on it.",
             {"lines": all_of_it(plating="Gold")}, {}),
            ("Another ground", 'ground=material("#e4e0d6")', "White alumina, as in power modules. Each line has its shadow.",
             {"ground": material("#e4e0d6", roughness=0.55)}, {}),
            ("Another light", "panels=MORNING", "A low sun from the right. Shadows run to the left, and the bus and the run go dim.", {},
             {"panels": MORNING})):
        pixels, = shot.taken([[group(board(**changed), position=(0, -LOW - STANDS, 0))]], **light_)
        yield kit.figure(shown(pixels), label=label, code=code, caption=said)


def boards_close():
    """The run and the ends of the bus, from low down, where a section is seen before it is read."""
    shot = Shot(1, 330, 200, 31, up=30)
    for section, said in (("etched", "As it is: walls, a flat top and a shoulder that shines."), ("half round", "Bowed, as wire that was laid down."),
                          ("knife edge", "Two slopes that meet in an edge."), ("twisted", "Two strands, and the brush is of no use to them.")):
        pixels, = shot.taken([[group(board(all_of_it(section=section)), position=(LONG / 2 - 63, -LOW - STANDS, DEEP / 2 - 37))]])
        yield kit.figure(shown(pixels), label=section.capitalize(), code=f'each._replace(section="{section}")', caption=said)


# The bench.

STOCK = {name: Route(Path.line(0, 0, 0, 25), *each) for name, each in {
    "Etched strip": (5, "etched", "Copper", {"age": 0.25, "reach": 0.6, "seed": 3}),
    "Half round": (4.6, "half round", "Silver", {"age": 0.35, "seed": 4} | DRAWN),
    "Round": (4, "round", "Gold", {"seed": 5} | DRAWN),
    "Twisted": (4.4, "twisted", "Silver"),
    "Beaded": (4, "beaded", "Gold"),
    "On edge": (0.9, "on edge", "Steel", {"age": 0})}.items()}


def bench(*riding):
    """The three things, and the lengths of wire before them. What is given rides on the board."""
    return [group(board(riding=riding), position=(-33, 0, -20), rotation=(0, 0.12, 0)),
            group(brooch(), position=(45, 0.95, 19)), group(leaning(), position=(46, 0, -20)),
            group(*(group(wrought(each, cut=True), position=(11 * at, 0, 0), rotation=(0, -0.42, 0)) for at, each in enumerate(STOCK.values())),
                  position=(-55, 0, 16)),
            shade(-33, -20, 86, 58, 0.12), shade(45, 19, 45, 45, corner=40), felt()]


EYE = {"position": (2, 190, 224), "target": (2, 2, -18), "fov": "18.4deg"}

GLOW = "#a8dcff"


def pulse(each: Route, head, tail=0.12, count=170):
    """A small light that runs along a line, thinner behind, and shows each shoulder as it goes by."""
    line = each.path.subpaths()[0]
    long, up = line.length(), height_of(section_of(each)) + 0.06

    def places():
        far = np.linspace(max(0, head() - tail), head(), count) * long
        return [(x, up, y) for x, y, _ in map(line.point_at_length, far.tolist())]
    lights = instances(model(solids.superellipsoid((0.2, 0.08, 0.2), 2, width_segments=12, height_segments=8),
                             material=material("black", emissive=GLOW, emissive_strength=0.0012)),
                       computed(places), scale=np.linspace(0.1, 1, count), cast_shadow=False)
    near = point_light(computed(lambda: tuple(np.add(places()[-1], (0, 2.2, 0)))), color=GLOW, intensity=lumens(0.5, 5), range=16)
    return group(lights, near)


# What is named on the bench: of which of the things, a place on it, its name, what it is and where the words stand.
NAMED = [
    (0, (-16, 3.3, -22), "Bus", "0.75 wide, under lacquer", (150, 130)),
    (0, (8.6, 3.5, -15), "Meander", f"0.95 wide, copper, {BOARD['Meander'].path.length():.0f} long", (330, 110)),
    (0, (22.3, 7.2, -21.6), "Six joints", "each wetted at 25°", (520, 90)),
    (0, (24, 3.4, 17), "Power run", "6 wide, brushed, heated, tinned", (770, 452)),
    (2, (-18, 22, -26), "Laid on", "gold hammered on a cut tooth, bare at the rim", (610, 24)),
    (2, (-22, 10, -13), "Let in", "silver, all but flush with the iron", (640, 190)),
    (1, (-15.5, 1.8, 6.8), "Niello", "a plait in black sulphide", (668, 640)),
    (1, (-9, 3, 8), "Filigree", "0.62 wide, two wires twisted", (668, 706)),
]


SHEET = [
    kit.STYLESHEET,
    rule(".room", position="relative", flex_shrink=0, overflow="hidden"),
    rule(".crossing", display="grid", gap=(12, 8)),
    rule(".code", font_size=9.5), rule(".caption", font_size=11),
    rule(".tiny", font_size=9.5, color=kit.PALETTE.ash),
    rule(".angle", font_size=20, font_weight=700),
    rule(".named", font_size=13, font_weight=700, color="#f3f1ea"), rule(".told", font_size=11, color="#dcd9d0"),
]


@sketch(size=(1440, 5880), capture_at=2.6, pixel_ratio=2)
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

    stock = [text(name, classes="told", position="absolute", left=40 + 105 * at, top=772) for at, name in enumerate(STOCK)]
    names = [box(text(name, classes="named"), text(said, classes="told"), position="absolute", left=x, top=y)
             for *_, name, said, (x, y) in NAMED]
    rings = [*by_the_way()]
    often = {name: np.mean([amount > 0.5 for _, amount in read]) for name, _, read in rings}
    key = computed(lambda: KEY - swung())
    held = Shot(len(HOLDS), 144, 124, 10.4, up=32).taken([[held_body(each)] for each in HOLDS])
    return kit.stage(
        box(space, canvas(leaders, position="absolute", inset=0), *names, *stock, classes="room", height=HIGH),
        kit.section("How a line is held", kit.comparison(
            *(kit.figure(canvas(section_drawing(each.parts, each.measure), height=74), shown(pixels), label=each.name, code=each.code,
                         caption=each.said) for each, pixels in zip(HOLDS, held)), columns=len(HOLDS)),
            note="Cut through, and the same section swept for 11 mm and lit. Nearly all are 2.4 wide and of silver."),
        kit.section("Every line in every plating", box(
            text(""), *(box(text(name, classes="label"), text(
                f"{each.color}, {each.rough:g} rough" if name != "Under mask" else "lacquer over copper", classes="code"))
                        for name, each in PLATINGS.items()),
            *crossing(), classes="crossing", grid_template_columns=f"84px repeat({len(PLATINGS)}, minmax(0, 1fr))"),
            note=f"Each cell is one word changed, and all are the same age: copper browns, silver yellows and then blackens, steel rusts, tin hardly turns, gold never. Under each is the crown laid out straight, as it was read. Lit is brighter than {LIT:.0%} of its colour."),
        kit.section("Every section in every finish", box(
            text(""), *(box(text(name, classes="label"), text(
                ", ".join(f"{word}={value:g}" for word, value in words.items()) or "as it comes", classes="code"))
                        for name, words in FINISHES.items()),
            *shaped(), classes="crossing", grid_template_columns=f"84px repeat({len(FINISHES)}, minmax(0, 1fr))"),
            note="Silver, 5 wide, round a quarter turn, and beside each how bright it is from side to side half way round. A brush drawn along a round wire spreads its line of light over all its width, so a round one and a flat one come near each other."),
        kit.section("One drawing, and every word that reads it", kit.comparison(*drawings_of_the_run(), columns=4),
                    note=f"The power run from the bench laid out straight, {RUN.length():.0f} by {girth_of(section_of(BOARD['Run'])):.1f} mm. The first three are the causes, "
                         "and the other five words of the material read them."),
        kit.section("What happened to it", kit.comparison(*life()), note="One line, told one thing after another."),
        kit.columns(
            kit.section("The light, now", kit.numeral(
                computed(lambda: f"{abs(key()):.0f}"), "°", caption=computed(lambda:
                    f"to the {'left' if key() < 0 else 'right'} of straight behind the bench. A flat line brushed along is lit where it lies across "
                    f"that. Of all the ways a line may run, one of flat silver is brighter than half of white on {often['Silver, flat']:.0%}, and a half round "
                    f"one on {often['Silver, half round']:.0%}, since some part of it faces most of the lamps.")),
                kit.table([summed_up(*each) for each in rings], heads=("Read from a ring", "Lit where it lies", "Half as bright", "Most to least"))),
            kit.section("A ring runs every way at once", kit.well(kit.chart(
                {name: plotted(read, stroke=PLATINGS[RINGS[name].plating].color, stroke_width=2.6 if "round" in name else 1.6)
                 for name, _, read in rings},
                x=(-90, 90), x_ticks={-90: "along the light", -45: "45°", 0: "across the light", 45: "45°", 90: "along it"},
                y_tick_format=".0%", at=computed(lambda: -key())), dark=True, place="stretch", padding=16, height=390),
                note="Seen from straight above: how bright each is at the brightest place across it, as a part of white, by the way it runs there. The mark is a line "
                     "that lies level on the bench, now."),
            spans=(5, 7)),
        kit.section("A joint, by the angle at which it wets", kit.comparison(*solders(), columns=len(WETS) + 2),
                    note="7 cubic millimetres of solder in the first seven. It meets pad and pin at one angle, so it climbs as far as it runs out, and how far follows from the angle."),
        kit.section("The hard cases", kit.comparison(*hard(), columns=4), note="Silver every time."),
        kit.section("The board is told another word", kit.comparison(*boards(), *boards_close(), columns=4), note="Made again by the same call. Below, one word more, from near by."),
        title="Any line, any plating",
        subtitle="A line is a path, a section and a metal. The section says where the light goes, the metal what colour it is, and one drawing "
                 "laid along the line what has happened to it.",
        footer="Not shown: a wire mirrored in the plate it lies on, or the dark between two grains that touch. A surface here mirrors the "
               "lamps and the room, and never what stands beside it, so the dark at a foot is painted.",
        stylesheet=SHEET)
