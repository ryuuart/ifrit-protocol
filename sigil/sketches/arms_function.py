"""Three arms, each held by the one before it: things of a scene nest, and an arm is a component that holds others.

`arm` answers a group: a bar, and at the bar's far end another group with
whatever the arm was given to hold. It is told its own turn and nothing of what
holds it. Where the sphere is follows from the groups it stands in, and nothing
in the sketch puts it there.

The turns follow the time, so the page can work out by itself where the sphere
is at any second of a round: those are the dots. All else on the page reads the
same turns. The frames say who holds whom, the dials have their zero where the
holder points, and the last column is what the three turns come to. Black is an
arm's own, red is the scene's.

EDIT THESE FIRST
  ARMS — how long each arm is, and how many turns it makes in a round, below 0 the other way.
  ROUND — how many seconds a round takes.
  the scene, in arms() — take an arm out of what holds it, or give one arm two things to hold.
"""

from cmath import rect
from inspect import getsource
from math import cos, pi, sin, tau

from sigil import Graphics, curves, shapes, sketch, use_time
from sigil.elements import Element, box, canvas, row, rule, span, text
from sigil.signals import computed
from sigil.world import camera, cuboid, cylinder, directional_light, group, instances, material, plane, scene, sphere

ARMS = [(2.0, 1), (1.25, 4), (0.75, -8)]
ROUND = 32
INK, PAPER, RED, FAINT, HAIR = "#111111", "#f4f2ed", "#e4002b", "#6b6862", "#cbc7be"
POST, RISE, BALL = 0.3, 0.2, 0.36
WIDE, HIGH, SIDE = 904, 540, 436

STYLESHEET = [
    rule(":root", background=PAPER, color=INK, padding=(28, 40), font_family="Helvetica Neue", font_size=12, line_height=1.4),
    rule(".apart", justify_content="space-between"),
    rule(".title", font_size=76, font_weight=700, letter_spacing=-3.4, line_height=1),
    rule(".heading", font_size=13, font_weight=700),
    rule(".note", color=FAINT),
    rule(".code", font_family="Menlo", font_size=11, line_height=1.7),
    rule(".frame", padding=(7, 11, 11), border=(1, "solid", INK), background="white", color=INK, gap=8),
    rule(".own", width=64, text_align="right"),
    rule(".resulting", width=74, text_align="right", color=RED),
    rule(".large", font_size=86, font_weight=700, letter_spacing=-3, line_height=1),
    rule(".small", font_size=10, color=FAINT),
    rule(".over", position="absolute", top=12, color="white"),
    rule(".entry", padding=(3, 0), border_top=(1, "solid", HAIR)),
]


def arm(length, turn, *held):
    """A bar, and what it is given to hold at its far end."""
    dark = material(INK, roughness=0.5)
    return group(
        cylinder(0.23, 0.22, material=dark),
        cuboid(length, 0.12, 0.28, position=(length / 2, 0, 0)),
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
        way = rect(1, tau * tick / count)
        near = radius - (short if tick % 6 else long)
        pen.line(near * way.real, near * way.imag, radius * way.real, radius * way.imag)


def floor() -> Graphics:
    """What lies under the arms, 100 to a unit: a ring for each unit, and the degrees round the post."""
    pen = Graphics(3000, 3000)
    pen.clear(RED)
    pen.translate(1500, 1500)
    pen.no_fill()
    pen.stroke("#ffffff90")
    pen.stroke_width(1.5)
    for ring in range(1, 5):
        pen.circle(0, 0, 100 * ring)
    pen.line(-400, 0, 400, 0)
    pen.line(0, -400, 0, 400)
    ticks(pen, 72, 400, 8, 16)
    pen.no_stroke()
    pen.fill("white")
    pen.text_align("center", "middle")
    pen.text_style("Helvetica Neue", 18, font_weight=500)
    for angle in range(0, 360, 30):
        pen.text(f"{angle}°", 430 * cos(angle * pi / 180), -430 * sin(angle * pi / 180))
    return pen


@sketch(size=(1440, 1000), capture_at=24.8)
def arms():
    time = use_time()
    one, two, three = (computed(lambda index=index: turns(time())[index]) for index in range(3))
    seen = camera((0, 7.6, 8.2), (0, 0, 0.35), fov=0.6)
    moments = [step / 10 for step in range(10 * ROUND)]

    space = scene(
        group(
            arm(ARMS[0][0], one,
                arm(ARMS[1][0], two,
                    arm(ARMS[2][0], three,
                        sphere(BALL, material=material(INK, roughness=0.25))))),
            position=(0, POST, 0),
        ),
        instances(sphere(1, material=material(unlit=True)), [joints(moment)[-1] for moment in moments],
                  scale=computed(lambda: [0.036 if moment < time() % ROUND else 0.014 for moment in moments])),
        plane(30, 30, rotation=(-pi / 2, 0, 0), material=material(color_texture=floor(), roughness=1, specular=0)),
        directional_light((-0.6, -1.6, -0.5), intensity=2300, shadows=True),
        seen,
        ambient_intensity=360, tonemap="none",
    )

    def flags(pen: Graphics):
        """A number over each joint, on a line that stands on it, and a letter on the sphere."""
        def on_page(x: float, y: float, z: float) -> tuple[float, float]:
            left, top, _, _ = curves.project(curves.curve([(x, y, z), (x, y + 0.01, z)]), seen, WIDE, HIGH).bounds()
            return left, top

        *near_ends, ball = joints(time())
        pen.text_style("Helvetica Neue", 13, font_weight=700)
        pen.text_align("center", "middle")
        for index, (x, y, z) in enumerate(near_ends):
            left, top = on_page(x, y + 0.11, z)
            high = 32 + 18 * index
            pen.stroke(INK)
            pen.line(left, top, left, top - high)
            pen.no_stroke()
            pen.fill(INK)
            pen.rect(left - 11, top - high - 22, 22, 22)
            pen.fill("white")
            pen.text(f"{index + 1}", left, top - high - 11)
        pen.text_style("Helvetica Neue", 18, font_weight=700)
        pen.text("S", *on_page(*ball))

    def cell(start: int, stop: int, heading: str, note: str, *entries, color: str = INK, width: float = 288) -> Element:
        """What the own turns of some arms come to together: as a number, on a dial, and through a round."""
        def turn() -> float:
            return sum(turns(time())[start:stop])

        def dial(pen: Graphics):
            pen.translate(56, 56)
            pen.rotate(-sum(turns(time())[:start]))
            pen.no_stroke()
            pen.fill(f"{color}2e")
            pen.path(shapes.sector(start=-(turn() % tau), end=0, radius=43))
            pen.no_fill()
            pen.stroke(color)
            pen.circle(0, 0, 55)
            ticks(pen, 24, 55, 5, 10)
            pen.stroke_dasharray([2, 3])
            pen.line(0, 0, 55, 0)
            pen.stroke_dasharray([])
            pen.rotate(-turn())
            pen.stroke_width(5)
            pen.line(0, 0, 43, 0)

        def through(pen: Graphics):
            laps = sum(rounds for _, rounds in ARMS[start:stop])
            pen.text_style("Helvetica Neue", 10)
            for part in range(5):
                across = pen.width * part / 4
                pen.stroke(HAIR)
                pen.line(across, 0, across, 40)
                pen.no_stroke()
                pen.fill(FAINT)
                pen.text_align("left" if part == 0 else "right" if part == 4 else "center")
                pen.text(f"{ROUND * part / 4:g} s", across, 54)
            pen.stroke(color)
            for lap in range(abs(laps)):
                low, high = (40, 0) if laps > 0 else (0, 40)
                pen.line(pen.width * lap / abs(laps), low, pen.width * (lap + 1) / abs(laps), high)
            pen.no_stroke()
            pen.fill(color)
            pen.circle(pen.width * (time() / ROUND % 1), 40 * (1 - turn() / tau % 1), 4)

        return box(
            row(text(heading, classes="heading"), text(note, classes="note"), classes="apart"),
            row(text(computed(lambda: degrees(turn())), classes="large"), canvas(dial, width=112, height=112),
                classes="apart", align_items="center"),
            text("Through a round, from 0° at the foot to 360° at the top", classes="small"),
            canvas(through, height=60),
            [row(text(name, classes="note"), text(value, color=INK), classes="apart entry") for name, value in entries],
            width=width, border_top=(3, "solid", color), padding_top=8, gap=6, color=color,
        )

    def own(index: int) -> Element:
        length, rounds = ARMS[index]
        return cell(index, index + 1, f"{index + 1}  Own turn", "from where its holder points",
                    ("length", f"{length:.2f}"), ("turns in a round", signed(rounds, 0)))

    def frame(name: str, own_turn, resulting, *held, **look) -> Element:
        return box(row(text(name, classes="code", flex_grow=1), text(own_turn, classes="own"),
                       text(resulting, classes="resulting")), held, classes="frame", **look)

    def held_arm(index: int, *held) -> Element:
        return frame(f"{index + 1}  arm({ARMS[index][0]}, turn, …)", computed(lambda: degrees(turns(time())[index])),
                     computed(lambda: degrees(sum(turns(time())[:index + 1]))), *held)

    def reach() -> str:
        x, _, z = joints(time())[-1]
        return f"{signed(x)},  {signed(-z)}"

    return box(
        row(
            text("Arms that hold arms", classes="title"),
            text("A group is a space that things stand in, and is not seen itself. A component that takes things, and "
                 "answers a group that holds them, is a container: arm() is one.", width=SIDE, font_size=14),
            classes="apart", align_items="flex-end", margin_bottom=16,
        ),
        row(
            box(
                space, canvas(flags, position="absolute", inset=0),
                text("The way of the sphere through a round: a dot for every tenth of a second, large where it has been. "
                     "The rings are a unit apart.", classes="over", left=16, width=216, text_wrap="balance"),
                box(text(computed(lambda: f"{time() % ROUND:.1f} s"), font_size=44, font_weight=700, letter_spacing=-1.5, line_height=1),
                    text(f"of a round of {ROUND}"), classes="over", right=16, align_items="flex-end", gap=2),
                width=WIDE, height=HIGH, position="relative",
            ),
            box(
                text("Who holds whom", classes="heading"),
                text("Each arm is told its own turn. What holds it carries it round as well.", classes="note"),
                frame("scene(…)", "own turn", span("in the scene", color="white"),
                      held_arm(0, held_arm(1, held_arm(2, frame(f"S  sphere({BALL})", "0°",
                                                                span(computed(lambda: degrees(sum(turns(time())))), color="white"),
                                                                background=INK, color="white")))),
                      background=RED, color="white", margin=(8, 0, 22)),
                text("The container", classes="heading"),
                text("All there is of an arm. It does not know that it is held.", classes="note"),
                text(getsource(arm).strip(), classes="code", margin_top=6),
                width=SIDE,
            ),
            gap=20,
        ),
        row(
            own(0), own(1), own(2),
            cell(0, 3, "1 + 2 + 3  Turn in the scene", "whole turns left out",
                 ("sphere, right of the post and back", computed(reach)),
                 ("turns in a round", signed(sum(rounds for _, rounds in ARMS), 0)), color=RED, width=SIDE),
            gap=20, margin_top=20,
        ),
        stylesheet=STYLESHEET,
    )
