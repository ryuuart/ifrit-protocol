"""Three arms, each held by the one before it: things of a scene nest, and an arm is a component that holds others.

`arm` answers a group: a bar, and at the bar's far end another group with
whatever the arm was given to hold. It is told its own turn and nothing of what
holds it. Where the sphere is follows from the groups it stands in, and nothing
in the sketch puts it there.

The turns follow the time, so the page can work out by itself where the sphere
is at any second of a round, and draws its way on the floor straight under it.
All else on the page reads the same turns. The frames say who holds whom, the
dials have their zero where the holder points, and the last column is what the
three turns come to. Black is an arm's own, red is the scene's.

EDIT THESE FIRST
  ARMS — how long each arm is, and how many turns it makes in a round, below 0 the other way.
  ROUND — how many seconds a round takes.
  the scene, in arms() — take an arm out of what holds it, or give one arm two things to hold.
"""

from cmath import rect
from inspect import getsource
from math import cos, floor, pi, sin, tau

from sigil import Graphics, Path, curves, shapes, sketch, use_time
from sigil.elements import Element, box, canvas, row, rule, span, text
from sigil.signals import computed
from sigil.world import camera, cuboid, cylinder, directional_light, group, instances, material, plane, scene, sphere

ARMS = [(1.9, 1), (1.15, 4), (0.95, -8)]
ROUND = 32
POST, RISE, BALL = 0.3, 0.2, 0.28
INK, PAPER, RED, GREY, HAIR, FIELD = "#141410", "#f4f2ed", "#e4002b", "#66625a", "#c9c4b8", "#e6e2d7"
WIDE, HIGH, SIDE, GUTTER = 899, 640, 437, 24
JOINT, BAR = material(INK, roughness=1, specular=0), material("#eceae4", roughness=0.8)

STYLESHEET = [
    rule(":root", background=PAPER, color=INK, padding=(32, 40), font_family="Helvetica Neue", font_size=12, line_height=1.4,
         font_variant_numeric="tabular-nums"),
    rule(".columns", gap=GUTTER),
    rule(".apart", justify_content="space-between", align_items="baseline"),
    rule(".section", border_top=(3, "solid", INK), padding_top=8),
    rule(".title", font_size=72, font_weight=700, letter_spacing=-3, line_height=1),
    rule(".heading", font_size=13, font_weight=700),
    rule(".note", color=GREY),
    rule(".code", font_family="Menlo", font_size=11),
    rule(".frame", border=(1, "solid", INK), padding=(0, 8, 8)),
    rule(".name", height=27, line_height="27px"),
    rule(".turns", height=28, line_height="27px", border_top=(1, "solid", HAIR)),
    rule(".turn", width=84, text_align="right"),
    rule(".large", font_size=76, font_weight=700, letter_spacing=-3, line_height=1),
    rule(".middling", font_size=34, font_weight=500, letter_spacing=-1, line_height=1),
    rule(".small", font_size=10, color=GREY),
    rule(".over", position="absolute", color="white"),
    rule(".entry", padding=(3, 0), border_top=(1, "solid", HAIR)),
    rule(".red", color=RED),
]


def arm(length, turn, *held):
    """A bar, and what it is given to hold at its far end."""
    return group(
        cylinder(0.24, 0.26, material=JOINT),
        cuboid(length, 0.18, 0.28, material=BAR,
               position=(length / 2, 0, 0)),
        group(*held, position=(length, RISE, 0)),
        rotation=(0, turn, 0),
    )


def turns(seconds: float) -> list[float]:
    """The own turn of each arm."""
    return [tau * rounds * seconds / ROUND for _, rounds in ARMS]


def joints(seconds: float) -> list[tuple[float, float, float]]:
    """The near end of each arm and then the sphere, in the space of the scene, worked out from the turns alone."""
    along, places = 0j, [(0.0, POST, 0.0)]
    for index, (length, _) in enumerate(ARMS):
        along += rect(length, sum(turns(seconds)[:index + 1]))
        places.append((along.real, POST + RISE * (index + 1), -along.imag))
    return places


def degrees(turn: float) -> str:
    return f"{round(turn * 180 / pi) % 360}°"


def signed(number: float, digits: int = 2) -> str:
    return f"{round(number, digits) + 0.0:+.{digits}f}".replace("-", "−")


def ticks(pen: Graphics, count: int, radius: float, short: float, long: float):
    """Marks inward from a circle, every sixth of them the long one."""
    for tick in range(count):
        out = rect(1, tau * tick / count)
        near = radius - (short if tick % 6 else long)
        pen.line(near * out.real, near * out.imag, radius * out.real, radius * out.imag)


def way(end: int, unit: float) -> Path:
    """The way of the near end of an arm, or of the sphere, through a round, seen from above."""
    places = [joints(step / 10)[end] for step in range(10 * ROUND)]
    return shapes.polygon([(unit * x, unit * z) for x, _, z in places])


def ground() -> Graphics:
    """What lies under the arms, 100 to a unit: a ring for each unit, the degrees round the post, the way of the sphere."""
    pen = Graphics(3000, 3000)
    pen.clear(RED)
    pen.translate(1500, 1500)
    pen.no_fill()
    pen.stroke("#ffffff66")
    pen.stroke_width(1.25)
    for ring in range(1, 5):
        pen.circle(0, 0, 100 * ring)
    pen.line(-400, 0, 400, 0)
    pen.line(0, -400, 0, 400)
    pen.path(way(3, 100))
    pen.stroke("white")
    ticks(pen, 72, 400, 8, 16)
    return pen


@sketch(size=(1440, 1160), capture_at=24.8)
def arms():
    time = use_time()
    one, two, three = (computed(lambda index=index: turns(time())[index]) for index in range(3))
    seen = camera((0, 11, 6.5), (0, 0, 0.4), fov=0.66)

    def behind() -> list[tuple[float, float, float]]:
        """Where the sphere was at each fifth of a second, for eight seconds, down on the floor."""
        ways = [joints((floor(5 * time()) - step) / 5)[-1] for step in range(40)]
        return [(x, 0.01, z) for x, _, z in ways]

    space = scene(
        group(
            arm(ARMS[0][0], one,
                arm(ARMS[1][0], two,
                    arm(ARMS[2][0], three,
                        sphere(BALL, material=material(INK, roughness=0.8))))),
            position=(0, POST, 0),
        ),
        instances(cylinder(1, 0.02, material=material(unlit=True)), computed(behind),
                  scale=[0.055 - 0.001 * step for step in range(40)]),
        plane(30, 30, rotation=(-pi / 2, 0, 0), material=material(color_texture=ground(), roughness=1, specular=0)),
        directional_light((0.8, -1, 0.35), intensity=3200, shadows=True),
        seen,
        ambient_intensity=230, tonemap="none",
    )

    def numbers(pen: Graphics):
        """The number of each arm on its near end, a letter on the sphere, and the degrees round the floor."""
        def on_page(x: float, y: float, z: float) -> tuple[float, float]:
            left, top, _, _ = curves.project(curves.curve([(x, y, z), (x, y + 0.01, z)]), seen, WIDE, HIGH).bounds()
            return left, top

        *near_ends, ball = joints(time())
        left, top = on_page(*ball)
        pen.no_stroke()
        pen.text_align("center", "middle")
        pen.fill("white")
        pen.text_style("Helvetica Neue", 11, font_weight=500)
        for angle in range(0, 360, 30):
            x, y = on_page(4.3 * cos(angle * pi / 180), 0, -4.3 * sin(angle * pi / 180))
            if abs(complex(x - left, y - top)) > 36:
                pen.text(f"{angle}°", x, y)
        pen.text_style("Helvetica Neue", 11, font_weight=700)
        for index, (x, y, z) in enumerate(near_ends):
            x, y = on_page(x, y + 0.13, z)
            pen.fill(INK)
            pen.rect(x - 10, y - 8, 20, 16)
            pen.fill("white")
            pen.text(f"0{index + 1}", x, y)
        pen.text_style("Helvetica Neue", 15, font_weight=700)
        pen.text("S", left, top)

    def adds(end: int) -> Element:
        """What the arms up to one of them come to: the way of its far end, seen from above, and the arms now."""
        unit = 135 / 8.8
        round_way = way(end, unit)

        def plan(pen: Graphics):
            pen.translate(pen.width / 2, pen.height / 2)
            pen.no_fill()
            pen.stroke(HAIR)
            pen.circle(0, 0, 4 * unit)
            pen.stroke(RED)
            pen.path(round_way)
            pen.stroke(INK)
            pen.stroke_width(3)
            places = [(unit * x, unit * z) for x, _, z in joints(time())[:end + 1]]
            for near, far in zip(places, places[1:]):
                pen.line(*near, *far)
            pen.no_stroke()
            pen.fill(INK)
            pen.circle(*places[-1], 5)

        return box(text(" holds ".join(f"0{number + 1}" for number in range(end)), classes="small", color=INK),
                   canvas(plan, height=135, background=FIELD), flex_grow=1, flex_basis=0, gap=5)

    def cell(start: int, stop: int, heading: str, sign: str, *entries, width: float, beside=None, color: str = INK) -> Element:
        """What the own turns of some arms come to together: on a dial, as a number, and through a round."""
        def turn() -> float:
            return sum(turns(time())[start:stop])

        def dial(pen: Graphics):
            pen.translate(50, 50)
            pen.rotate(-sum(turns(time())[:start]))
            pen.no_stroke()
            pen.fill(f"{color}2e")
            pen.path(shapes.sector(start=-(turn() % tau), end=0, radius=38))
            pen.no_fill()
            pen.stroke(color)
            pen.circle(0, 0, 49)
            ticks(pen, 24, 49, 5, 9)
            pen.stroke_dasharray([2, 3])
            pen.line(0, 0, 49, 0)
            pen.stroke_dasharray([])
            pen.rotate(-turn())
            pen.stroke_width(5)
            pen.line(0, 0, 38, 0)

        def through(pen: Graphics):
            laps, left, high = sum(rounds for _, rounds in ARMS[start:stop]), 32, 56
            wide = pen.width - left
            pen.text_style("Helvetica Neue", 10)
            pen.fill(GREY)
            pen.text("360°", 0, 8)
            pen.text("0°", 0, high)
            for part in range(5):
                across = left + wide * part / 4
                pen.stroke(HAIR)
                pen.line(across, 0, across, high)
                pen.no_stroke()
                pen.text_align("left" if part == 0 else "right" if part == 4 else "center")
                pen.text(f"{ROUND * part / 4:g} s", across, high + 14)
            pen.stroke(color)
            for lap in range(abs(laps)):
                foot, top = (high, 0) if laps > 0 else (0, high)
                pen.line(left + wide * lap / abs(laps), foot, left + wide * (lap + 1) / abs(laps), top)
            pen.no_stroke()
            pen.fill(color)
            pen.circle(left + wide * (time() / ROUND % 1), high * (1 - turn() / tau % 1), 4)

        return box(
            text(heading, classes="heading"),
            row(canvas(dial, width=100, height=100), text(computed(lambda: degrees(turn())), classes="large"), beside,
                text(sign, position="absolute", right=-14, font_size=40, line_height=1),
                gap=16, align_items="center", position="relative"),
            canvas(through, height=74),
            box([row(text(name, classes="note"), text(value, color=INK), classes="apart entry") for name, value in entries]),
            width=width, gap=10, color=color,
        )

    def own(index: int, sign: str) -> Element:
        length, rounds = ARMS[index]
        return cell(index, index + 1, f"0{index + 1}  Own turn", sign, ("length", f"{length:.2f}"),
                    ("turns in a round", signed(rounds, 0)), width=(WIDE - 2 * GUTTER) / 3)

    def held_arm(index: int, *held) -> Element:
        return box(text(f"0{index + 1}  arm({ARMS[index][0]}, turn, …)", classes="code name"), held, classes="frame")

    def turned(own_turn, resulting) -> Element:
        return row(text(own_turn, classes="turn"), text(resulting, classes="turn red"), classes="turns")

    def place(axis: int) -> Element:
        return box(text(f"{'xyz'[axis]} of the sphere", classes="small"),
                   text(computed(lambda: signed(joints(time())[-1][axis])), classes="middling"), gap=2)

    lesson = "group(*held, position=(length, RISE, 0)),"
    before, _, after = getsource(arm).strip().partition(lesson)
    nested = f"arm({ARMS[0][0]}, one, arm({ARMS[1][0]}, two, arm({ARMS[2][0]}, three, sphere({BALL}))))"
    return box(
        row(
            text("Arms that hold arms", classes="title", width=WIDE),
            text("A group is a space that things stand in, and is not seen itself. A component that takes things, and "
                 "answers a group that holds them, is a container: arm() is one.", width=SIDE, font_size=14),
            classes="columns", align_items="flex-end", margin_bottom=18,
        ),
        row(
            box(
                row(text("The scene", classes="heading"), text(nested, classes="code note"), classes="apart", margin_bottom=8),
                box(
                    space, canvas(numbers, position="absolute", inset=0),
                    text("The way of the sphere, straight under it on the floor. The dots are the last "
                         "eight seconds, and the line is the whole round. The rings are a unit apart.",
                         classes="over", left=16, top=14, width=200, text_wrap="balance"),
                    box(text(computed(lambda: f"{time() % ROUND:.1f} s"), classes="middling", font_weight=700),
                        text(f"of a round of {ROUND}"), classes="over", top=14, right=16, align_items="flex-end", gap=2),
                    width=WIDE, height=HIGH, position="relative",
                ),
                classes="section",
            ),
            box(
                row(text("Who holds whom", classes="heading"),
                    row(text("own turn", classes="turn"), text("in the scene", classes="turn red")), classes="apart"),
                text("Each arm is told its own turn. What holds it carries it round as well.", classes="note"),
                row(
                    box(text("scene(…)", classes="code name", height=25, line_height="25px"),
                        held_arm(0, held_arm(1, held_arm(2, box(text(f"S   sphere({BALL})", classes="code name"),
                                                                background=INK, color="white", padding_left=8)))),
                        classes="frame", border=(3, "solid", RED), flex_grow=1),
                    box(turned("", "0°"),
                        [turned(computed(lambda index=index: degrees(turns(time())[index])),
                                computed(lambda index=index: degrees(sum(turns(time())[:index + 1])))) for index in range(3)],
                        turned("0°", computed(lambda: degrees(sum(turns(time()))))),
                        text("in the scene = own turn + its holder's in the scene, whole turns left out", classes="small",
                             line_height=1.2, margin_top=-1, padding_top=5, border_top=(1, "solid", HAIR)), width=168),
                    margin=(8, 0, 20), gap=16,
                ),
                row(text("What each holder adds", classes="heading"), text("arm(…, arm(…))", classes="code note"), classes="apart"),
                text("The way of the far end through a round, seen from above.", classes="note"),
                row(adds(1), adds(2), adds(3), gap=16, margin=(4, 0, 20)),
                row(text("The container", classes="heading"), text("*held", classes="code note"), classes="apart"),
                text("All there is of an arm. In red, where what it is given stands.", classes="note"),
                text(before, span(lesson, color=RED, font_weight=700), after, classes="code", line_height=1.7, margin_top=4),
                width=SIDE, classes="section",
            ),
            classes="columns",
        ),
        row(text(span("Each arm's own turn, and what they add up to", font_size=13, font_weight=700, color=INK),
                 "   A dial has its zero, the dotted line, where the holder points.", classes="note", white_space="pre"),
            text("rotation=(0, turn, 0)", classes="code note"), classes="apart section", margin=(GUTTER, 0, 12)),
        row(
            own(0, "+"), own(1, "+"), own(2, "="),
            cell(0, 3, "01 + 02 + 03  Turn in the scene", "",
                 ("whole turns left out", computed(lambda: signed(sum(turns(time())) // tau, 0))),
                 ("turns in a round", signed(sum(rounds for _, rounds in ARMS), 0)), color=RED, width=SIDE,
                 beside=box(place(0), place(2), gap=4, position="absolute", right=0)),
            classes="columns",
        ),
        stylesheet=STYLESHEET,
    )
