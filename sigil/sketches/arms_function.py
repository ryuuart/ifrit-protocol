"""Three arms, each held by the one before it: things of a scene nest, and an arm is a component that holds others.

`arm` answers a group: a joint, a bar, and at the bar's far end another group
with whatever the arm was given to hold. It is told its own turn and nothing of
what holds it. Nothing puts the sphere where it is but the groups it stands in,
and nothing works that out again: the page asks the sphere, and goes once through
the whole round before the first picture to draw its way on the floor.

EDIT THESE FIRST
  ARMS, ROUND — how long each arm is and how many turns it makes in a round, below 0 the other way; the round's seconds.
  the scene, in arms() — take an arm out of what holds it, or give one arm two things to hold.
  BLACK, WHITE, GLOSS — what joints, bars and the sphere are made of.
"""

from cmath import rect
from inspect import getsource
from math import cos, floor, hypot, pi, sin, tau

from sigil import Frame, Gradient, Graphics, Path, shapes, sketch, use_frame, use_time
from sigil.elements import Element, box, canvas, row, rule, span, text
from sigil.signals import computed, signal
from sigil.solids import extrude
from sigil.world import (camera, cylinder, environment, group, instances, lathe, lumens, material, model, plane, rect_light,
                         scene, sphere, spot_light)

ARMS, ROUND = [(1.9, 1), (1.15, 4), (0.95, -8)], 32
POST, RISE, BALL = 0.46, 0.4, 0.35  # how high the first arm stands, and each over its holder; how large the sphere is
BLACK = material("#1b1b18", roughness=0.34)
WHITE = material("#f0eee8", roughness=0.45, clearcoat=0.6, clearcoat_roughness=0.15)
GLOSS = material("#141412", roughness=0.15, clearcoat=1, clearcoat_roughness=0.04)


def arm(length, turn, *held):
    """A bar that holds things at its far end."""
    return group(
        joint(), bar(length),
        group(*held, position=(length, RISE, 0)),
        rotation=(0, turn, 0),
    )


def turns(seconds: float) -> list[float]:
    """The own turn of each arm."""
    return [tau * rounds * seconds / ROUND for _, rounds in ARMS]


@sketch(size=(1440, 1212), capture_at=14.8)
def arms():
    time = use_time()
    at = signal(0.0)  # the second of the round that the arms are turned to
    one, two, three = (computed(lambda index=index: turns(at())[index]) for index in range(3))

    ball = sphere(BALL, material=GLOSS)
    third = arm(ARMS[2][0], three, ball)
    second = arm(ARMS[1][0], two, third)
    first = arm(ARMS[0][0], one, second)
    stands = signal([(0.0, 0.0, 0.0)] * 4)  # where the near end of each arm is in the scene, and the sphere
    ways = signal([stands.peek()])          # the same at each tenth of a second of the round, once that is gone through

    @use_frame
    def measure(frame: Frame):
        def places(seconds: float) -> list[tuple[float, float, float]]:
            at.set(seconds)
            return [each.to_global() for each in (first, second, third, ball)]

        if len(ways.peek()) == 1:
            ways.set([places(step / 10) for step in range(10 * ROUND)])
        stands.set(places(frame.time))

    seen = camera((0, 15.16, 13.4), (0, 0.3, 0.02), fov=0.413)
    space = scene(
        group(first, position=(0, POST, 0)), foot(), ground(ways), trail(time, ways),
        # A key with a soft shadow, a window for the edges to mirror, and a room for the rest.
        spot_light((-5, 15, -2.5), radius=2.6, intensity=lumens(2450, 16), inner_cone_angle=0.2, outer_cone_angle=0.85,
                   shadows=True),
        rect_light((-3.6, 8, -8.4), width=4, height=4, intensity=lumens(420, 12.4, width=4, height=4)),
        seen,
        environment=environment(room(), intensity=420), tonemap="neutral",
    )
    return page(space, stands, ways, time)


# What the scene is made of: turned joints, bevelled bars, a floor that is drawn on, and a room round it.


def joint():
    """A head with its edges turned over, and the pin it stands on, which goes down into the bar under it."""
    return lathe([(0, 0.16), (0.265, 0.16), (0.297, 0.151), (0.318, 0.131), (0.325, 0.1), (0.325, -0.09), (0.313, -0.118),
                  (0.28, -0.13), (0.14, -0.13), (0.14, -POST), (0, -POST)], material=BLACK)


def bar(length: float):
    outline = shapes.xywh(-0.21, -0.21, length + 0.42, 0.42, corner_radius=0.21)
    return model(extrude(outline, 0.17, bevel_size=0.05), rotation=(-pi / 2, 0, 0), material=WHITE)


def foot():
    return lathe([(0, 0.08), (0.4, 0.08), (0.43, 0.07), (0.44, 0.05), (0.44, 0)], material=BLACK)


def way(places: list, end: int, unit: float) -> Path:
    """The way of the near end of an arm, or of the sphere, through a round, seen from above."""
    return shapes.polygon([(unit * x, unit * z) for x, _, z in (each[end] for each in places)])


def ticks(pen: Graphics, count: int, radius: float, short: float, long: float):
    """Marks inward from a circle, every sixth of them the long one."""
    for tick in range(count):
        out = rect(1, tau * tick / count)
        near = radius - (short if tick % 6 else long)
        pen.line(near * out.real, near * out.imag, radius * out.real, radius * out.imag)


def ground(ways):
    """The floor, with the way of the sphere on it as soon as that is known."""
    return plane(4000 / 130, 4000 / 130, rotation=(-pi / 2, 0, 0),
                 material=material(color_texture=computed(lambda: ruled(ways())), roughness=1, specular=0))


def ruled(places: list) -> Graphics:
    """What is drawn on the floor, 130 to a unit: a ring for each unit, the degrees round the post, the way of the sphere."""
    pen = Graphics(4000, 4000)
    pen.clear(RED)
    pen.translate(2000, 2000)
    pen.no_fill()
    pen.stroke("#ffffff80")
    pen.stroke_width(1.7)
    for ring in range(1, 5):
        pen.circle(0, 0, 130 * ring)
    pen.line(-520, 0, 520, 0)
    pen.line(0, -520, 0, 520)
    pen.path(way(places, 3, 130))
    pen.stroke("white")
    pen.stroke_width(2)
    ticks(pen, 72, 520, 11, 22)
    return pen


def trail(time, ways):
    """Where the sphere was at each fifth of a second, for eight seconds, down on the floor."""
    def behind() -> list[tuple[float, float, float]]:
        spots = [ways()[2 * (floor(5 * time()) - step) % len(ways())][3] for step in range(40)]
        return [(x, 0.004, z) for x, _, z in spots]

    return instances(cylinder(1, 0.008, material=material(roughness=1, specular=0)), computed(behind),
                     scale=[(0.062 - 0.001 * step, 1, 0.062 - 0.001 * step) for step in range(40)])


def room() -> Graphics:
    """What surrounds the scene and is mirrored in it: a pale ceiling with a window, over the red of the floor."""
    pen = Graphics(1024, 512)
    pen.no_stroke()
    pen.fill(Gradient.linear(0, 0, 0, 512, [("#f4f2ed", 0), ("#8d8a84", 0.5), ("#5a1018", 0.56), ("#7a0c1c", 1)]))
    pen.rect(0, 0, 1024, 512)
    pen.fill("white")
    pen.rect(90, 60, 170, 110)
    return pen


# The page round the scene: nothing below is needed to have an arm hold an arm.

INK, PAPER, RED, GREY, HAIR, FIELD = "#141410", "#f4f2ed", "#e4002b", "#66625a", "#c9c4b8", "#e6e2d7"
WIDE, HIGH, SIDE, GUTTER = 899, 690, 437, 24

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
    rule(".part", border_top=(1, "solid", INK), margin_top=16, padding_top=8),
    rule(".frame", border=(1, "solid", INK), padding=(0, 8, 8)),
    rule(".name", height=27, line_height="27px"),
    rule(".turns", height=28, line_height="27px", border_top=(1, "solid", HAIR)),
    rule(".turn", width=84, text_align="right"),
    rule(".places", border_top=(1, "solid", "#ffffff80"), height=20, line_height="19px", font_size=11),
    rule(".place", width=44, text_align="right"),
    rule(".large", font_size=76, font_weight=700, letter_spacing=-3, line_height=1),
    rule(".middling", font_size=34, font_weight=500, letter_spacing=-1, line_height=1),
    rule(".small", font_size=11, color=GREY),
    rule(".over", position="absolute", color="white"),
    rule(".entry", padding=(3, 0), border_top=(1, "solid", HAIR)),
    rule(".red", color=RED),
]


def shown(seconds: float) -> list[int]:
    """The own turn of each arm in whole degrees, which is what the page writes and adds up."""
    return [round(turn * 180 / pi) % 360 for turn in turns(seconds)]


def signed(number: float, digits: int = 2) -> str:
    return f"{round(number, digits) + 0.0:+.{digits}f}".replace("-", "−")


def page(space: Element, stands, ways, time) -> Element:
    """The scene with what its turns come to: who holds whom, what each adds, and the sum."""
    heads, degrees = signal([]), signal([])  # where the page has the head of each joint and the sphere, and each degree mark

    @use_frame
    def look(frame: Frame):
        def on_tags(x: float, y: float, z: float) -> complex:
            place = space.project((x, y, z))
            return complex(*tags.to_local(place.x, place.y))

        *near_ends, ball = stands()
        heads.set([on_tags(x, y + 0.16, z) for x, y, z in near_ends] + [on_tags(*ball)])
        degrees.set([on_tags(4.35 * cos(angle * pi / 180), 0, -4.35 * sin(angle * pi / 180)) for angle in range(0, 360, 30)])

    def numbers(pen: Graphics):
        """The number of each arm on its joint, a letter on the sphere, and the degrees round the floor."""
        pen.no_stroke()
        pen.text_align("center", "middle")
        pen.fill("white")
        pen.text_style("Helvetica Neue", 12, font_weight=500)
        for angle, place in zip(range(0, 360, 30), degrees()):
            if all(abs(place - head) > 44 for head in heads()):
                pen.text(f"{angle}°", place.real, place.imag)
        pen.text_style("Helvetica Neue", 14, font_weight=700)
        for index, (name, head) in enumerate(zip(("01", "02", "03", "S"), heads())):
            if all(abs(head - later) > 40 for later in heads()[index + 1:]):  # else what stands over it covers it
                pen.text(name, head.real, head.imag)

    def adds(end: int) -> Element:
        """What the arms up to one of them come to: the way of its far end, seen from above, and the arms now."""
        unit = 135 / 8.8
        round_way = computed(lambda: way(ways(), end, unit))

        def plan(pen: Graphics):
            pen.translate(pen.width / 2, pen.height / 2)
            pen.no_fill()
            pen.stroke(HAIR)
            pen.circle(0, 0, 4 * unit)
            pen.stroke(RED)
            pen.path(round_way())
            pen.stroke(INK)
            pen.stroke_width(3)
            places = [(unit * x, unit * z) for x, _, z in stands()[:end + 1]]
            for near, far in zip(places, places[1:]):
                pen.line(*near, *far)
            pen.no_stroke()
            pen.fill(INK)
            pen.circle(*places[-1], 5)

        return box(text(" holds ".join(f"0{number + 1}" for number in range(end)), classes="small", color=INK),
                   canvas(plan, height=135, background=FIELD), flex_grow=1, flex_basis=0, gap=5)

    def cell(start: int, stop: int, heading: str, sign: str, *entries, width: float, beside=None,
             color: str = INK) -> Element:
        """What the own turns of some arms come to together: on a dial, as a number, and through a round."""
        def turn() -> float:
            return sum(turns(time())[start:stop])

        def figure() -> str:
            return f"{sum(shown(time())[start:stop]) % 360}°"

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
            laps, left, high = sum(rounds for _, rounds in ARMS[start:stop]), 34, 56
            wide = pen.width - left
            pen.text_style("Helvetica Neue", 11)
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
                start_height, end_height = (high, 0) if laps > 0 else (0, high)
                pen.line(left + wide * lap / abs(laps), start_height, left + wide * (lap + 1) / abs(laps), end_height)
            pen.no_stroke()
            pen.fill(color)
            pen.circle(left + wide * (time() / ROUND % 1), high * (1 - turn() / tau % 1), 4)

        return box(
            text(heading, classes="heading"),
            row(canvas(dial, width=100, height=100), text(computed(figure), classes="large"),
                beside, text(sign, position="absolute", right=-14, font_size=40, line_height=1),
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

    def standing(index: int, name: str) -> Element:
        """Where a joint or the sphere is in the scene, as x, y and z."""
        return row(text(name, width=26, font_weight=700),
                   [text(computed(lambda axis=axis: signed(stands()[index][axis])), classes="place") for axis in range(3)],
                   classes="places")

    tags = canvas(numbers, position="absolute", inset=0)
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
                    space, tags,
                    text("The way of the sphere, straight under it on the floor. The dots are the last "
                         "eight seconds, and the line is the whole round. The rings are a unit apart.",
                         classes="over", left=16, top=14, width=200, text_wrap="balance"),
                    box(text(computed(lambda: f"{time() % ROUND:.1f} s"), classes="middling", font_weight=700),
                        text(f"of a round of {ROUND}"), classes="over", top=14, right=16, align_items="flex-end", gap=2),
                    box(text("Where each stands, in units", margin_bottom=4),
                        row([text(axis, classes="place") for axis in "xyz"], classes="places", padding_left=26),
                        [standing(index, name) for index, name in enumerate(("01", "02", "03", "S"))],
                        classes="over", left=16, bottom=14),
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
                        [turned(computed(lambda index=index: f"{shown(time())[index]}°"),
                                computed(lambda index=index: f"{sum(shown(time())[:index + 1]) % 360}°")) for index in range(3)],
                        turned("0°", computed(lambda: f"{sum(shown(time())) % 360}°")),
                        text("own turn + its holder's in the scene, less whole turns", classes="small",
                             line_height=1.2, margin_top=-1, padding_top=5, border_top=(1, "solid", HAIR)), width=168),
                    margin_top=8, gap=16,
                ),
                row(text("What each holder adds", classes="heading"), text("arm(…, arm(…))", classes="code note"),
                    classes="apart part"),
                text("The way of the far end through a round, seen from above.", classes="note"),
                row(adds(1), adds(2), adds(3), gap=16, margin_top=6),
                row(text("The container", classes="heading"), text("*held", classes="code note"), classes="apart part"),
                text("All there is of an arm. In red, where what it is given stands.", classes="note"),
                text(before, span(lesson, color=RED, font_weight=700), after, classes="code", font_size=12, line_height=1.6,
                     margin=(6, 0, 10)),
                [row(text(name, classes="code", width=72), text(said, classes="note"), text(value, margin_left="auto"),
                     classes="entry", align_items="baseline")
                 for name, said, value in (
                     ("length", "how far out what it holds stands", ", ".join(f"{length:.2f}" for length, _ in ARMS)),
                     ("RISE", "how far up", f"{RISE:.2f} for them all"))],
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
                 ("whole turns left out", computed(lambda: f"{sum(shown(time())) // 360}")),
                 ("turns in a round", signed(sum(rounds for _, rounds in ARMS), 0)), color=RED, width=SIDE,
                 beside=box(text("sphere from the post", classes="small"),
                            text(computed(lambda: f"{hypot(*stands()[-1][::2]):.2f}"), classes="middling"),
                            text(f"of {sum(length for length, _ in ARMS):.2f} at the most", classes="small"),
                            gap=4, align_items="flex-end", position="absolute", right=0)),
            classes="columns",
        ),
        stylesheet=STYLESHEET,
    )
