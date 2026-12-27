"""A finish taken apart: chrome and gel a step at a time, the gel large with its lengths marked, and what a step may be told."""

from math import hypot

from sigil import Path, fills, kit, shapes
from sigil.elements import Shadow, box, paint, text
from sigil.plot import dimension, dots, label, path, plot

from finish_on_outline.edges import fitted, lettered, pill
from finish_on_outline.emblem import FACE
from finish_on_outline.finishes import BODY, ENAMEL, INK, PALE, PAPER, RED, SHARES, SKIN, STONE, chrome, dressed, enamel, gel, tint
from finish_on_outline.room import WINDOW, tilted_to

STEPS_OF_CHROME = [
    ("Contact and cast", "paint.shadow(Shadow(…), Shadow(…))", "Dark and tight where it touches, wide and soft where it does not."),
    ("Face", "mirrored(crown=…, fold=…)", "A sheet that leans back and forth. The horizon runs along it as a wave."),
    ("Recess", "paint.shadow(Shadow(…, inset=True))", "The face lies under its rim, whose upper wall keeps the light off."),
    ("Rim", 'mirrored(section="chisel", rim=True)', "One slope from every side. Where two meet there is a mitre, and the room jumps."),
    ("Keyline", 'paint.stroke(…, align="outside")', "A unit of black outside, or its pale end is lost on what is pale."),
    ("Letters", "dressed(enamel, NUMBER)", "Another outline over it, and it has a finish of its own."),
]
STEPS_OF_GEL = [
    ("Halo", "paint.shadow(Shadow(…))", "Its own colour, let through onto what is under it."),
    ("Body", "domed(*body)", "Six stops of one blue, by how the skin leans: from the top of the round to its foot."),
    ("Foot", 'paint.layer(…, blend_mode="screen")', "The light that went in at the top comes out here."),
    ("Vignette", "by_distance(…)", "At the edge one looks through the most resin."),
    ("Outline", 'paint.stroke(…, align="inside")', "One unit, whatever the height."),
    ("Recess", "by_distance(…, y=…)", "The same distance, moved down: a shade within."),
    ("Window", 'glinted(crown=…)', "The room in its skin, over whatever is printed."),
]
CUT = (22, 6)


def tag(width: float, height: float) -> Path:
    """A box with its corners cut, one pair more than the other, by as much however large it is."""
    return shapes.inset(width, height, corner_radius=CUT, corner_shape="bevel")


NUMBER = fitted(lettered("V8", size=100, **{**FACE, "letter_spacing": 1}), 120, 50)


def chromed(first: int, last: int):
    """A cut plate in the steps of the chrome from one to another, the letters being the last."""
    size = 152, 82
    return box(dressed(enamel, NUMBER) if last > 5 else None, width=size[0], height=size[1], align_items="center", justify_content="center",
               flex_shrink=0, border_shape=tag, paint=chrome(size[1])[first:min(last, 5)])


def gelled(first: int, last: int, height: float = 60, width: float = 112):
    return box(width=width, height=height, flex_shrink=0, border_shape=pill, paint=gel(height)[first:last])


def apart(steps, made, ground: str):
    """Each step alone on grey, and under it over those before it."""
    return kit.comparison(
        kit.figure(box(kit.well(made(place, place + 1), background=kit.PALETTE.sky, height=126),
                       kit.well(made(0, place + 1), background=ground, height=126)),
                   kit.listing(code, font_size=10.5, line_height=1.3, white_space="pre-wrap", min_height=28),
                   text(said, classes="caption"), index=place + 1, label=name)
        for place, (name, code, said) in enumerate(steps))


# The gel, large.

LARGE, ACROSS = 330, 560
SIZES = 36, 80


def window_lies() -> tuple[float, float]:
    """How far down a gel the window begins and ends, shares of its height: nobody set them, they follow from the round and the room."""
    high = WINDOW.height / 2 / WINDOW.distance
    ends = []
    for over in (high, -high):
        x, y, z = WINDOW.direction
        level = hypot(x, z)
        seen = (x / level * (level - over * y), y + over * level, z / level * (level - over * y))
        size = hypot(*seen)
        _, down = tilted_to(tuple(part / size for part in seen))
        ends.append(0.5 - 0.5 * abs(down) / hypot(SKIN["lean"], down))
    return ends[0], ends[1]


BEGINS, ENDS = window_lies()
LENGTHS = {**SHARES, "window, down": BEGINS, "window, height": ENDS - BEGINS}
LETTERS = dict(zip(LENGTHS, "abcdefgh"))


def large():
    """The gel nearly as wide as its column, its lengths marked beside it by the letters of the table."""
    left, top, look = 112, 44, kit.DARK
    pale, reach = (1, 1, 1, 0.35), 18
    words = {name: f"{LETTERS[name]}   {share:.3g}" for name, share in LENGTHS.items()}
    ends = LARGE / 2

    def level(start, end, y, color=pale):
        return path(Path.line(start, y, end, y), stroke=color, stroke_width=1)

    marks = []
    # Where each run of lengths starts, whether it goes down or up, and the side of the gel it is marked at.
    for y, way, side, names in ((0, 1, "left", ["window, down", "window, height"]), (LARGE, 1, "left", ["halo, down", "halo, blur"]),
                                (0, 1, "right", ["recess, down", "recess, in"]), (LARGE, -1, "right", ["vignette, in"])):
        at, flat, out = (0, ends, -reach) if side == "left" else (ACROSS, ACROSS - ends, ACROSS + reach)
        marks.append(level(flat, out, y))
        for name in names:
            long = LENGTHS[name] * LARGE
            marks += [dimension(words[name], (at, y), (at, y + way * long), anchor=side, offset=reach + 6),
                      level(flat, out, y + way * long)]
            y += way * long
    x, middle = ACROSS - ends, LARGE / 2
    marks += [level(x, x + LENGTHS["round, in"] * LARGE, middle, "white"), dots([(x, middle)], radius=2.5, fill="white"),
              label(words["round, in"], x, middle, text_align="right", offset=(-9, 0), color="white")]
    x = ACROSS + 112
    marks.append(path(Path.line(x, 0, x, LARGE), stroke=look.cool, stroke_width=1))
    for at, amount, other in BODY:
        marks += [level(x, x + 7, at * LARGE, look.cool),
                  dots([(x + 17, at * LARGE)], radius=5, symbol=Path.rect(-1, -1, 2, 2), fill=tint(other, amount)),
                  label(f"{at:g}", x, at * LARGE, text_align="left", offset=(28, 0))]
    return kit.well(box(gelled(0, 7, LARGE, ACROSS), position="absolute", left=left, top=top),
                    plot(marks, origin=(left, top), unit=1, position="absolute", inset=0, font_size=11),
                    dark=True, height=510, position="relative")


def shares(now):
    """Every length of the gel as a share of its height, and what it comes to at the two heights it goes between."""
    def column(height):
        def said(words):
            return text(words, classes=["at_height", {"live": height == now}])
        return said

    small, big = map(column, SIZES)
    return kit.table([(kit.tag(LETTERS[name], name), f"{share:.3g}", small(f"{share * SIZES[0]:.1f}"), big(f"{share * SIZES[1]:.1f}"))
                      for name, share in LENGTHS.items()], heads=("", "share", small(f"at {SIZES[0]}"), big(f"at {SIZES[1]}")))


def stops():
    return kit.table([(kit.legend([(tint(other, amount), f"{at:g}")]), "pale blue" if other is PALE else other if amount else "nothing", f"{amount:.0%}")
                      for at, amount, other in BODY], heads=("How far down", "mixed in", "of it"))


# What a step may be told.


def hatch(graphics, placed):
    """Lines cut with a graver over the whole box, and kept to whatever the outline is."""
    width, height = map(int, placed.place[2:4])
    with graphics.layer(clip=placed.outline):
        for x in range(-height, width, 7):
            graphics.stroke("#ffffffa0")
            graphics.line(x, 0, x + height, height)
            graphics.stroke("#00000078")
            graphics.line(x + 1.2, 0, x + 1.2 + height, height)


def disc(width: float, height: float) -> Path:
    """A round in the middle of a box, whatever the box's own outline is."""
    return Path.circle(width / 2, height / 2, 0.36 * height)


def held(*steps, size=(164, 90), content=None, **declared):
    """The cut plate, chromed, under some more steps."""
    return box(content, width=size[0], height=size[1], flex_shrink=0, align_items="center", justify_content="center",
               border_shape=tag, paint=[*chrome(size[1])[:2], *steps, *chrome(size[1])[3:5]], **declared)


def rays(radius: float = 52, count: int = 22):
    """A sunburst taller than what holds it."""
    return box(width=2 * radius, height=2 * radius, flex_shrink=0, border_radius=radius,
               background=fills.rays("transparent", RED, count=count, x=radius, y=radius))


def told():
    return kit.comparison(
        kit.figure(kit.listing(kit.source(hatch), marked="placed.outline", font_size=10.5, line_height=1.3, min_height=0),
                   kit.well(held(hatch), background=STONE, height=116),
                   label="A step of the sketch's own", index="A",
                   caption="A function of a pen and the element. It asks for the outline, and is cut to it."),
        kit.figure(kit.comparison(
            kit.figure(kit.well(held(paint.fill(ENAMEL)), background=STONE, height=116), code="paint.fill(ENAMEL)"),
            kit.figure(kit.well(held(paint.fill(ENAMEL, disc), paint.shadow(Shadow(2, 3, 5, color="#000000a0", inset=True), shape=disc)),
                                background=STONE, height=116), code="paint.fill(ENAMEL, disc)"), columns=1, row_gap=10),
            label="One step handed another shape", index="B",
            caption="The rest keep to the plate. Its shade is handed the same shape, or it would fall along the plate."),
        kit.figure(kit.comparison(
            kit.figure(kit.well(held(content=rays(), size=(130, 62), overflow="visible"), background=STONE, height=116), code='overflow="visible"'),
            kit.figure(kit.well(held(content=rays(), size=(130, 62), overflow="hidden"), background=STONE, height=116), code='overflow="hidden"'),
            columns=1, row_gap=10),
            label="What it holds, cut to it", index="C",
            caption="A sunburst taller than the plate. Cut, it lies over the rim as well, since a shape has one edge and no inner one."),
        row_gap=18)


BOXES = [(62, 62), (124, 62), (62, 124)]


def stretched(width: float, height: float) -> Path:
    """The path of the smallest box as an element of another size stretches it."""
    outline = tag(*BOXES[0])
    left, top, wide, high = outline.bounds()
    return outline.transformed((width / wide, 0, 0, height / high, -left * width / wide, -top * height / high))


def cut(outline: Path) -> tuple[int, int]:
    """How much an outline leaves out of its first corner, across and down, read from its points."""
    points = outline.points()
    return round(min(x for x, y in points if y < 0.01)), round(min(y for x, y in points if x < 0.01))


def said_three_ways():
    """One outline said three ways, each in boxes of three sizes, with what it cuts off a corner."""
    ways = [("Its own corners", dict(border_radius=CUT[0]), None, "border_radius=22", "The box has them already."),
            ("A path", dict(border_shape=tag(*BOXES[0])), stretched, "border_shape=tag(62, 62)", "Stretched with the box, and its corners with it."),
            ("A function of the box", dict(border_shape=tag), tag, "border_shape=tag", "Asked again at each size, so its corners stay.")]

    def one(width, height, shaped, outline):
        across, down = cut(outline(width, height)) if outline else (CUT[0], CUT[0])
        return box(text(f"{across}, {down}", font_size=11.5, font_weight=700 if outline is stretched and across != down else 500,
                        color=RED if outline is stretched and across != down else INK),
                   width=width, height=height, align_items="center", justify_content="center", flex_shrink=0,
                   background=PAPER, border_width=3, border_color=INK, **shaped)

    return kit.comparison(
        kit.figure(kit.well(*(one(*size, shaped, outline) for size in BOXES), flex_direction="row", gap=14, height=142),
                   label=name, code=code, caption=said)
        for name, shaped, outline, code, said in ways)
