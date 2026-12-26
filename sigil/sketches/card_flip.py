"""Any element, in any stand in depth, seen from one distance.

An element is laid out flat and knows nothing of depth. A sheet is a plane that wears it and is as
large as it is. A stand is given an element, takes as many sheets of it as it wants and turns, pushes
and hinges them: two back to back, six round a middle, one on a hinge, four one before another. What
all of them are seen from is one distance. None of the three is told anything of the other two, so
the second part of the page is every element in every stand.

Under that each word is by itself, with the edges it made measured; the distance is drawn from above,
with what is seen from three of them; a point of the page is followed onto the element behind it; and
the six faces of a cube are told by how far off they are, in whatever order they were given.

A sheet is seen from its front alone, which is all that a card that flips needs: two of them lie
back to back, and one is seen at a time. The back of the card and the back of the cube are red.

EDIT THESE FIRST: each is one word, or one line, and everything else follows.
  VIEW        how far off the eye is, in units of the page. Less is a stronger perspective: 400.
  FLIP        seconds for a whole turn of the card.
  TILT        how far the hinged one leans away, in degrees.
  PAIRS       what stands in which, at the head of the page: any name of ELEMENTS with any of STANDS.
  ELEMENTS    what is put in depth, a function that answers a tree. A line more is a column more.
  STANDS      what it is put in, a function that answers a group. A line more is a row more.
  BACKS       whether a sheet is seen from behind as well: True.
  AXIS        what the card turns about: (1, 0, 0) is the level axis.
  HINGE       which edge is held, from the middle: (0, -1) the lower, (-1, 0) the left, (0, 0) none.
  TUMBLE      seconds for the turns of the cube, about the level axis and about the upright one.
  SWAY        seconds for the hinged one to go to and fro, and how far, in degrees.
  OPEN        how far out the faces of the cube are: 1 is closed, 1.6 is taken apart.
  FACES       a face a line: its name, its colour, how it is turned and which way it is pushed.
              Their order is that in which they are given, and changes nothing.
  DENSITY     pixels of a sheet for each one of the page.
  A size of an element is said once, where it is laid out. Every stand reads it there.
"""

from collections.abc import Callable
from inspect import getdoc
from math import atan, cos, dist, hypot, pi, radians, sin, tau
from operator import eq
from typing import NamedTuple

from sigil import Frame, Graphics, Path, kit, paths, sketch, use_frame, use_time
from sigil.elements import Tree, box, canvas, column, row, rule, text
from sigil.signals import computed, signal
from sigil.text import layout
from sigil.world import camera, group, material, plane, scene, texture

INK, PAPER, RED, GREY, DARK, PALE = "#141410", "#fbfaf7", "#e4002b", "#8f897b", "#5f5b52", "#c9c4b8"

VIEW = 900
FLIP = 6
TILT = 38
AXIS = (0, 1, 0)
HINGE = (0, -1)
TUMBLE = (11, 7)
SWAY = (5, 14)
OPEN = 1
BACKS = False
DENSITY = 1


# The elements. Each is told a name and the colour of its ground, and lays them out.

def ink_on(ground: str) -> str:
    return INK if ground in (PAPER, PALE) else PAPER


def laid(width: float, height: float, key: str, ground: str, *content, **declared) -> Tree:
    """A tree of a stated size, its ground filled, with type that shows on it."""
    tree = Tree(width, height)
    tree.render(box(*content, width=width, height=height, background=ground, font_family=kit.SANS,
                    color=ink_on(ground), key=key, **declared))
    return tree


def card(name: str, ground: str) -> Tree:
    width, height, padding = 220, 320, 20

    def fact(said: str, value: object):
        return row(text(said), text(str(value)), justify_content="space-between", padding=(7, 0), key=said,
                   border_top="1px solid", font_size=14)
    return laid(width, height, "the card", ground,
                text(name, font_size=52, font_weight=700, letter_spacing=-2, line_height=1, key="the name"),
                column(fact("Width", width), fact("Height", height), fact("Padding", padding)),
                border_radius=16, padding=padding, justify_content="space-between")


def letter(name: str, ground: str) -> Tree:
    return laid(180, 180, "the tile", ground, text(name[0], font_size=124, font_weight=700, line_height=1, key="the letter"),
                align_items="center", justify_content="center")


def paragraph(name: str, ground: str) -> Tree:
    width, height, padding = 300, 250, 22
    return laid(width, height, "the plate", ground,
                text(name, font_size=30, font_weight=700, letter_spacing=-0.8, line_height=1, key="the heading"),
                text("A plane that leans away from the eye keeps its type. The letters are set in the plane, as on any page, "
                     "and every line ends where it was set to end. What is near is larger than what is far, and nothing here "
                     f"was told of it: it is one paragraph, {width - 2 * padding} units wide, in every stand.",
                     font_size=15, line_height=1.36, key="the passage"),
                border_radius=8, padding=padding, gap=14)


def stencil(name: str, ground: str) -> Tree:
    """A plate with its letter cut out, so that what stands behind is seen through it."""
    side = 200
    cut = paths.union(layout(name[0], font_family=kit.SANS, font_weight=700, font_size=190).outline())
    x, y, width, height = cut.bounds()
    plate = paths.subtract(Path.rect(0, 0, side, side),
                           cut.transformed((1, 0, 0, 1, (side - width) / 2 - x, (side - height) / 2 - y)))

    def draw(pen: Graphics):
        pen.no_stroke()
        pen.fill(ground)
        pen.path(plate)
    tree = Tree(side, side)
    tree.render(canvas(draw, width=side, height=side, key="the plate"))
    return tree


def dial(name: str, ground: str) -> Tree:
    """A round one that goes on by itself: a hand for the seconds of the sketch."""
    side, time = 200, use_time()

    def draw(pen: Graphics):
        pen.translate(side / 2, side / 2)
        pen.stroke(ink_on(ground))
        for tick in range(60):
            angle, inner = tau * tick / 60, 76 if tick % 5 == 0 else 84
            pen.stroke_width(4 if tick % 5 == 0 else 1.5)
            pen.line(inner * cos(angle), inner * sin(angle), 90 * cos(angle), 90 * sin(angle))
        pen.stroke(RED if ground != RED else INK)
        pen.stroke_width(7)
        angle = tau * time() / 10 - pi / 2
        pen.line(0, 0, 72 * cos(angle), 72 * sin(angle))
    return laid(side, side, "the dial", ground,
                canvas(draw, position="absolute", inset=0),
                text(name, font_size=22, font_weight=700, key="the name"), border_radius=side / 2,
                align_items="center", justify_content="flex-end", padding=40)


# What puts an element in depth, and what it is seen from.

def sheet(element: Tree, density: float = DENSITY, double_sided: bool = BACKS,
          **placed):
    """A plane as large as the element it wears."""
    worn = material(color_texture=texture(element, density=density), unlit=True,
                    alpha_mode="blend", double_sided=double_sided)
    return plane(element.width, element.height, material=worn, key=element, **placed)


def seen(room: float, view: float = VIEW):
    """An eye before the middle of the page, from which `room` units fill the height of the scene."""
    return camera((0, 0, view), fov=2 * atan(room / 2 / view), near=1, far=10 * view)


# The stands. Each is given a function that answers an element, and asks it for as many as it wants.

class Face(NamedTuple):
    name: str
    ground: str
    turned: tuple[float, float]         # degrees about the level axis, and about the upright one
    pushed: tuple[float, float, float]  # to the right, up, and toward the eye


FACES = [
    Face("F", INK, (0, 0), (0, 0, 1)),
    Face("R", GREY, (0, 90), (1, 0, 0)),
    Face("T", PAPER, (-90, 0), (0, 1, 0)),
    Face("L", DARK, (0, -90), (-1, 0, 0)),
    Face("B", PALE, (90, 0), (0, -1, 0)),
    Face("K", RED, (0, 180), (0, 0, -1)),
]


def flip(element: Callable):
    """Two back to back, turning about an axis."""
    time = use_time()
    return group(sheet(element("Front", INK)),
                 sheet(element("Back", RED), rotation=[pi * part for part in AXIS]),
                 rotation=computed(lambda: [tau * time() / FLIP * part for part in AXIS]))


def sides(element: Callable, faces=FACES, apart: float = OPEN, **worn) -> list:
    """The six sheets of a cube. It closes where the element is as wide as it is high."""
    placed = []
    for face in faces:
        made = element(face.name, face.ground)
        across, up = apart * made.width / 2, apart * made.height / 2
        placed.append(sheet(made, rotation=[radians(turn) for turn in (*face.turned, 0)],
                            position=[reach * way for reach, way in zip((across, up, across), face.pushed)], **worn))
    return placed


def cube(element: Callable, **said):
    """Six about a middle, each turned, then pushed out."""
    return tumble(*sides(element, **said))


def tumble(*sheets):
    """Whatever it is given, turning about two axes as one."""
    time = use_time()
    return group(group(*sheets, rotation=(0, computed(lambda: tau * time() / TUMBLE[1]), 0)),
                 rotation=(computed(lambda: -tau * time() / TUMBLE[0]), 0, 0))


def hinge(element: Callable):
    """One that is held by an edge, leaning away and swaying."""
    time, made = use_time(), element("Plate", PAPER)
    x, y = HINGE[0] * made.width / 2, HINGE[1] * made.height / 2
    swayed = computed(lambda: radians(SWAY[1]) * sin(tau * time() / SWAY[0]))
    return group(group(sheet(made, position=(-x, -y, 0)), rotation=(0, swayed, 0)),
                 rotation=(-radians(TILT), 0, 0), position=(x, y, 0))


def rank(element: Callable):
    """Four that each stand a step nearer the eye."""
    time = use_time()
    made = [element(str(place + 1), ground) for place, ground in enumerate((PALE, GREY, DARK, INK))]
    return group(*(sheet(one, position=(0, 0, 0.45 * one.width * (place - 1.5))) for place, one in enumerate(made)),
                 rotation=(0.3, computed(lambda: 0.7 + 0.25 * sin(tau * time() / 8)), 0))


ELEMENTS = {"A card": card, "A letter": letter, "A paragraph": paragraph, "A stencil": stencil, "A dial": dial}
STANDS = {"Flip": flip, "Cube": cube, "Hinge": hinge, "Rank": rank}
DIALS = {"Flip": ("FLIP", "AXIS"), "Cube": ("TUMBLE", "OPEN"), "Hinge": ("TILT", "HINGE", "SWAY")}       # what each goes by
PAIRS = [("A card", "Flip"), ("A letter", "Cube"), ("A paragraph", "Hinge")]


# How they are shown.

def well(*things, height: float, room: float | None = None, view: float = VIEW, over: Callable | None = None):
    """A field with a scene in it, and a drawing over that. With no `room` said a unit of the scene is one of the page."""
    space = scene(*things, seen(room or height, view))
    drawn = [] if over is None else [canvas(over, position="absolute", inset=0)]
    return kit.well(box(space, *drawn, position="relative"), height=height, padding=0, place="stretch"), space


UPRIGHT, LEVEL = ((0, 3), (1, 2)), ((0, 1), (3, 2))         # two edges of a sheet, by its corners from the upper left on


def looking(stand: Callable, sides=UPRIGHT, middle=(0, 0), view: float = VIEW, height: float = 220, css: str = "", **figure):
    """One sheet, where it was before it was moved in dashes, and two of its edges as long as they are seen.

    `middle` is where the middle of the sheet is in what the stand answers.
    """
    made, room = card("Front", INK), 500
    thing = stand(made)
    corners = signal([(0.0, 0.0)] * 4, equals=eq)

    def outline(pen: Graphics):
        scale, places = height / room, corners()
        pen.no_fill()
        pen.stroke(GREY)
        pen.stroke_dasharray((4, 4))
        pen.rect((pen.width - made.width * scale) / 2, (pen.height - made.height * scale) / 2, made.width * scale, made.height * scale)
        pen.stroke_dasharray(None)
        pen.stroke(RED)
        pen.stroke_width(3)
        pen.lines([(*places[start], *places[end]) for start, end in sides])

    field, space = well(thing, height=height, room=room, view=view, over=outline)

    @use_frame
    def measure(frame: Frame):
        places = [(middle[0] + x * made.width / 2, middle[1] + y * made.height / 2, 0) for x, y in ((-1, 1), (1, 1), (1, -1), (-1, -1))]
        corners.set([space.to_local(*space.project(thing.to_global(place))[:2]) for place in places])

    def edges() -> str:
        near, far = sorted((dist(corners()[start], corners()[end]) * room / height for start, end in sides), reverse=True)
        return f"{near:.0f} and {far:.0f}, {near / max(far, 1):.2f} to 1" + css
    return kit.figure(field, caption=computed(edges), **{"code": kit.source(stand)} | figure)


@sketch(size=(1200, 2420 + 194 * len(STANDS)), pixel_ratio=2, capture_at=2.2)
def card_flip():
    time = use_time()
    swing = computed(lambda: 0.5 - 0.5 * cos(tau * time() / 4.4))       # there and back, all the way at 2.2 seconds
    turn, lean, over, push = (computed(lambda whole=whole: whole * swing())
                              for whole in (radians(60), -radians(60), radians(150), VIEW / 4))
    plain = card("Front", INK)
    half = plain.width / 2

    pairs = [kit.figure(well(STANDS[stand](ELEMENTS[element]), height=400)[0], label=f"{element}, {stand.lower()}",
                        code=f"{STANDS[stand].__name__}({ELEMENTS[element].__name__})", caption=getdoc(STANDS[stand]))
             for element, stand in PAIRS]

    # Every element in every stand. A cell has room for its element turned any way.
    each_wide = {"flex_basis": 0, "flex_grow": 1}
    sizes = {name: element("Front", INK) for name, element in ELEMENTS.items()}
    crossed = [row(box(width=150), *(column(text(name, classes="label"),
                                            text(f"{ELEMENTS[name].__name__}, {made.width:.0f} by {made.height:.0f}", classes="code"),
                                            gap=3, **each_wide) for name, made in sizes.items()), gap=14)]
    for name, stand in STANDS.items():
        crossed.append(row(
            column(text(name, classes="label"), text(getdoc(stand), classes="caption"),
                   *(text(f"{word} = {globals()[word]}", classes="code") for word in DIALS.get(name, ())), width=150, gap=5),
            *(box(well(stand(element), height=180, room=1.5 * hypot(sizes[each].width, sizes[each].height))[0], **each_wide)
              for each, element in ELEMENTS.items()), gap=14))

    # One word at a time.
    words = [
        looking(lambda card: sheet(card, rotation=(0, turn, 0)), css="\nrotateY in CSS", label="Turned, upright axis"),
        looking(lambda card: sheet(card, rotation=(lean, 0, 0)), LEVEL, css="\nrotateX in CSS", label="Turned, level axis"),
        looking(lambda card: sheet(card, position=(0, 0, push)), css="\ntranslateZ in CSS", label="Moved toward the eye"),
        looking(lambda card: group(sheet(card, position=(half, 0, 0)), rotation=(0, lean, 0), position=(-half, 0, 0)),
                middle=(half, 0), css="\ntransform-origin in CSS", label="Held by an edge"),
        looking(lambda card: sheet(card, rotation=(0, over, 0)),
                css=f"\nbackface-visibility: {'visible' if BACKS else 'hidden'}", label="Seen from behind"),
        looking(lambda card: sheet(card, rotation=(0, over, 0), double_sided=True), css="\nbackface-visibility: visible",
                label="Its back shown"),
    ]

    # One distance and two that are less, from above and from the eye.
    views = [VIEW / 3, VIEW / 1.5, VIEW]
    looks = [looking(lambda card: sheet(card, rotation=(0, turn, 0)), view=view, label=f"From {view:.0f}", code=f"seen(room, {view:.0f})")
             for view in views]

    def plan(pen: Graphics):
        scale, page, middle = (pen.width - 190) / VIEW, pen.width - 150, pen.height / 2 - 10
        near, far = [(way * half * cos(turn()), -way * half * sin(turn())) for way in (-1, 1)]      # to the right, and toward the eye
        pen.text_style(font_family=kit.SANS, font_size=12)
        pen.text_align("center")
        pen.stroke(GREY)
        pen.line(page, 16, page, pen.height - 34)
        for view in views:
            eye = page - view * scale
            pen.stroke(PALE)
            pen.stroke_width(1)
            pen.line(eye, middle, eye, pen.height - 34)
            pen.stroke(RED if view == VIEW else DARK)
            for x, z in (near, far):
                pen.line(eye, middle, page, middle + x * view / (view - z) * scale)
            pen.no_stroke()
            pen.fill(RED if view == VIEW else DARK)
            pen.circle(eye, middle, 11)
            pen.text(f"{view:.0f} off", max(eye, 28), pen.height - 16)
        pen.fill(INK)
        pen.text("The page", page, pen.height - 16)
        pen.text_align("right")
        pen.text("near edge", page - near[1] * scale - 10, middle + near[0] * scale - 4)
        pen.text_align("center")
        pen.text("far edge", min(page - far[1] * scale, pen.width - 32), middle + far[0] * scale + 20)
        pen.stroke(INK)
        pen.stroke_width(6)
        pen.line(*(part for x, z in (near, far) for part in (page - z * scale, middle + x * scale)))

    # A point of the page, followed onto the element behind it.
    spot = signal((0.0, 0.0))
    found = signal(("", "", ""))

    def marked(pen: Graphics):
        pen.stroke(INK)
        pen.stroke_width(2)
        pen.fill(PAPER)
        pen.circle(*spot(), 12)
    field, space = well(flip(card), height=400, over=marked)

    @use_frame
    def point(frame: Frame):
        x, y = space.to_local(frame.pointer.x, frame.pointer.y)
        if not (frame.pointer.inside and 0 < x < space.place.width and 0 < y < 400):
            x, y = space.place.width / 2 + 60 * sin(1.1 * frame.time), 200 + 115 * sin(0.7 * frame.time + 0.2)
        spot.set((x, y))
        hits = space.raycast(*space.to_global(x, y))
        if not hits:
            found.set(("nothing", "", ""))
            return
        body, element = hits[0].body, hits[0].body.key
        right, up, _ = body.to_local(hits[0].point)
        right, down = right + element.width / 2, element.height / 2 - up
        under = element.hit_test(right, down)
        found.set((f"{hits[0].distance:.0f} units from the eye", f"{right:.0f}, {down:.0f}", str(under.key) if under else "none"))

    # The six faces of a cube.
    six = sides(letter)
    far = signal([(0.0, False)] * len(FACES), equals=eq)        # how far before the eye each is, and whether it is seen

    @use_frame
    def sort(frame: Frame):
        eye, found = (0, 0, VIEW), []
        for side in six:
            centre, ahead = side.to_global(), side.to_global((0, 0, 1))
            found.append((VIEW - centre[2], BACKS or dist(ahead, eye) < dist(centre, eye)))
        far.set(found)

    def drawn(at: int) -> str:
        """Which of those that are seen it is drawn as, the farthest first."""
        order = sorted((each for each in far() if each[1]), reverse=True)
        return str(1 + order.index(far()[at])) if far()[at] in order else "not"
    told = [(face.name, "{:g}, {:g}".format(*face.turned), "{:g}, {:g}, {:g}".format(*face.pushed),
             computed(lambda at=at: f"{far()[at][0]:.0f}"), computed(lambda at=at: drawn(at))) for at, face in enumerate(FACES)]
    cubes = [
        kit.figure(well(tumble(*six), height=200, room=430)[0], label="As FACES has it", code="cube(letter)"),
        kit.figure(well(cube(letter, faces=FACES[::-1]), height=200, room=430)[0], label="Given from last to first",
                   code="cube(letter, faces=FACES[::-1])"),
        kit.figure(well(cube(letter, apart=1.6), height=200, room=560)[0], label="Taken apart", code="cube(letter, apart=1.6)"),
        kit.figure(well(cube(stencil, double_sided=True), height=200, room=478)[0], label="Cut out, backs shown",
                   code="cube(stencil, double_sided=True)"),
    ]

    # How fine a sheet is.
    fine = [kit.figure(well(group(sheet(paragraph("Plate", PAPER), density=density), position=(93, -76, 0)), height=170, room=92)[0],
                       label=f"{density:g}", code=f"sheet(plate, density={density:g})") for density in (0.5, 1, 2)]

    code = {"font_size": 10.5}
    return kit.stage(
        kit.section("Three elements, three stands", kit.comparison(*pairs), index=1,
                    note=f"A unit here is a unit of the page, and the eye is {VIEW} of them off. A sheet that is red is a back."),
        kit.section("Every element in every stand", column(*crossed, gap=14), index=2,
                    note="A column is one element and a row is one stand. Neither is told of the other. "
                         "A cube closes where its element is square."),
        kit.section("One word at a time", kit.comparison(*words), index=3,
                    note="Dashes are the place it had. Two edges are measured as they are seen: "
                         f"the card is {plain.width:.0f} by {plain.height:.0f}."),
        kit.columns(
            kit.section("One distance", kit.well(plan, height=220, padding=0), kit.comparison(*looks), index=4,
                        note="From above, and below that from each eye. The nearer it is, the more the two edges differ."),
            kit.section("What a point meets", field, kit.output(
                {"Here on the page": computed(lambda: "{:.0f}, {:.0f}".format(*spot()))}
                | {name: computed(lambda at=at: found()[at]) for at, name in
                   enumerate(("A sheet is met", "There on the element", "What lies there"))}), index=5,
                        note="Point at the card, or wait."), spans=(8, 4)),
        kit.columns(
            kit.section("Six faces, in any order", kit.comparison(*cubes), index=6,
                        note="They are drawn by how far off they are, whatever order they are given in."),
            kit.section("As they stand now", kit.table(told, heads=("Face", "Turned", "Pushed", "Off", "Drawn"),
                                                       marked=computed(lambda: far().index(min(far()))))), spans=(8, 4)),
        kit.columns(
            kit.section("How fine", kit.comparison(*fine), index=7, note="A sheet is painted, then turned."),
            kit.section("As it is written", kit.listing(kit.source(sheet), marked=("width", "height"), **code),
                        kit.listing(kit.source(seen), marked="view", **code),
                        kit.listing(kit.source(hinge), marked="sheet", **code), index=8, note="A size is read, and never said twice.")),
        title="An element is a plane",
        subtitle="Any element, in any stand, seen from one distance.",
        footer="Not shown: an element turned where it stands in the layout of its page. The page has no word for that. "
               "Here a plane in a scene wears it.",
        stylesheet=[kit.STYLESHEET, rule(".content", gap=30), rule(".well", border_radius=0)])
