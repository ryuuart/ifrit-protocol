"""Two cubes that hear the pointer: the first example of React Three Fiber, written here.

`cube()` makes a cube and says what is to be done when the pointer comes over it, leaves
it and clicks it. It is called twice, and each cube has a look and a size of its own. The
one under the pointer is pink, a click grows it, and another shrinks it back. What the
cube hears, what holds it hears after it: the group, the scene and the page.

While no pointer is over the page a point goes from one cube to the other and stands for
it, clicking each as it turns back.

EDIT THESE FIRST
  cube() — the component. It is printed on the page as it stands here.
  wander() — the way the point goes when no pointer is over the page.
"""

import inspect
import re
from math import cos, pi, sin

from sigil import Frame, Gradient, Graphics, sketch, use_frame
from sigil.elements import box, canvas, grid, row, rule, span, text
from sigil.events import PointerEvent
from sigil.signals import computed, signal
from sigil.world import (Body, camera, cuboid, environment, group, lumens, material, plane, rect_light, scene, spot_light)


def cube(x: float) -> Body:
    hovered, active = signal(False), signal(False)
    body = cuboid(1, 1, 1, position=(x, 0, 0),
                  scale=computed(lambda: 1.5 if active() else 1),
                  material=material(computed(lambda: "hotpink" if hovered() else "orange")),
                  on_click=lambda: active.set(not active()),
                  on_pointer_enter=lambda: hovered.set(True),
                  on_pointer_leave=lambda: hovered.set(False))

    @use_frame
    def turn(frame: Frame):
        body.rotation.x += frame.delta

    return body


INK, RED, PAPER, FIELD, GREY, HAIR = "#141410", "#e4002b", "#f4f2ed", "#dcd8cd", "#66625a", "#c9c4b8"
WIDE, HIGH = 899, 500


def wander(seconds: float) -> tuple[float, float]:
    """Where in the picture the point is when nobody points: over the right cube at 3 seconds, the left at 9, and so on."""
    return WIDE * (0.5 + 0.215 * sin(pi * seconds / 6)), HIGH * (0.5 + 0.05 * cos(pi * seconds / 3))


@sketch(size=(1440, 1016), capture_at=4)
def press():
    point = signal((0.0, 0.0))                                      # where the pointer is in the picture
    moved, clicked = signal([]), signal([])                         # what heard the last move and the last click, in order

    left, right = cube(-1.3), cube(1.3)
    pair = group(left, right)
    space = scene(
        pair, plane(40, 40, position=(0, -1.35, 0), rotation=(-pi / 2, 0, 0), pointer_events="none",
                    material=material(FIELD, roughness=1, specular=0)),
        camera((0, 3.4, 5.9), (0, -0.25, 0), fov=0.54),
        spot_light((-4, 7, 5), (0, 0, 0), radius=1.2, intensity=lumens(2100, 9), inner_cone_angle=0.3, outer_cone_angle=0.9,
                   shadows=True),
        rect_light((4, 5, -3), (0, 0, 0), width=5, height=2, intensity=lumens(420, 7, width=5, height=2)),
        environment=room(), tonemap="neutral",
    )
    marks = canvas(lambda pen: mark(pen, *point()), position="absolute", inset=0, pointer_events="none")
    whole = page(space, marks, moved, clicked)
    names = {left: "cube(-1.3)", right: "cube(1.3)", pair: "group", space: "scene", whole: "page"}

    def listen(thing, word: str, heard):
        """Has a thing write down that it heard, before whatever it did already."""
        before = getattr(thing, word)

        def hear(event: PointerEvent):
            # The first to hear begins the list again.
            already = [] if event.current_target is event.target else heard()
            heard.set([*already, (names[thing], event)])
            if before is not None:
                before()

        setattr(thing, word, hear)

    for thing in names:
        listen(thing, "on_pointer_move", moved)
        listen(thing, "on_click", clicked)

    over = None                                                     # the cube the point is over, while it stands for the pointer
    turns = 0

    def met_at(x: float, y: float):
        """Where a cube is met at a point of the page. The floor behind them is answered too, though the pointer passes over it."""
        return next((met for met in space.raycast(x, y) if met.body in (left, right)), None)

    @use_frame
    def follow(frame: Frame):
        nonlocal over, turns
        turn, turns = turns, int((frame.time + 3) // 6)
        if frame.pointer.inside:
            x, y = frame.pointer.x, frame.pointer.y
            point.set(marks.to_local(x, y))
            met = met_at(x, y)
            # The point is gone from its cube, which hears of the pointer now where that is over it.
            if over is not None and (met is None or met.body is not over):
                over.on_pointer_leave()
            over = None
            return
        point.set(wander(frame.time))
        x, y = marks.to_global(*point())
        met = met_at(x, y)
        body = met.body if met else None
        if body is not over:
            if over is not None:
                over.on_pointer_leave()
            if body is not None:
                body.on_pointer_enter()
            over = body
        way = [met.body, pair, space, whole] if met else [space, whole]
        for word in ("pointer_move", "click") if turns > turn else ("pointer_move",):
            for thing in way:
                getattr(thing, f"on_{word}")(PointerEvent(type=word, x=x, y=y, target=way[0], current_target=thing,
                                                          distance=met.distance if met else None))

    return whole


def room():
    """What is round the scene: a pale room with a window, which the cubes mirror."""
    pen = Graphics(1024, 512)
    pen.no_stroke()
    pen.fill(Gradient.linear(0, 0, 0, 512, [("#efeee9", 0), ("#98948a", 1)]))
    pen.rect(0, 0, 1024, 512)
    pen.fill("white")
    pen.rect(140, 70, 150, 160)
    pen.rect(620, 60, 240, 90)
    return environment(pen, intensity=520)


def mark(pen: Graphics, x: float, y: float):
    """The point as two hairlines across the picture."""
    gap = 9
    pen.stroke(INK + "8c")
    pen.stroke_width(0.8)
    for start, end in (((0, y), (x - gap, y)), ((x + gap, y), (WIDE, y)), ((x, 0), (x, y - gap)), ((x, y + gap), (x, HIGH))):
        pen.line(*start, *end)


# The page round it: nothing below is needed for things that hear the pointer.

STYLESHEET = [
    rule(":root", background=PAPER, color=INK, padding=(28, 40), gap=20, font_family="Helvetica Neue", font_size=13,
         line_height=1.35, font_variant_numeric="tabular-nums"),
    rule(".columns", grid_template_columns="repeat(12, 1fr)", column_gap=24),
    rule(".apart", justify_content="space-between", align_items="baseline"),
    rule(".band", border_top=(3, "solid", INK), padding_top=9),
    rule(".title", font_size=72, font_weight=700, line_height=1, letter_spacing=-3, margin_left=-1),
    rule(".huge", font_size=84, font_weight=700, line_height=0.8, letter_spacing=-4, color=RED),
    rule(".heading", font_weight=700),
    rule(".note", color=GREY, font_size=12),
    rule(".call", font_family="Menlo", font_size=11, color=GREY),
    rule(".code", font_family="Menlo", font_size=13, line_height=1.5, white_space="pre"),
    rule(".entry", height=29, line_height="28px", border_top=(1, "solid", HAIR)),
    rule(".first", color=RED, font_weight=700),
    rule(".four", grid_column="span 4"), rule(".eight", grid_column="span 8"),
]


def page(space, marks, moved, clicked):
    def target() -> str:
        return moved()[0][0] if moved() else "–"

    return box(
        grid(text("Two cubes", classes="title eight"),
             text("Each cube is told what to do when the pointer comes over it, leaves it and clicks it. What it hears, "
                  "what holds it hears after it, out to the page.", font_size=14, classes="four", margin_top=9),
             classes="columns"),
        grid(
            box(row(text("The scene", classes="heading"), text("group(cube(-1.3), cube(1.3))", classes="call"), classes="apart"),
                box(space, marks,
                    text("The hairlines cross at the pointer. The cube under it is pink. A click grows it, and another "
                         "shrinks it back.", font_size=12, position="absolute", right=16, bottom=14, width=236,
                         pointer_events="none"),
                    position="relative", width=WIDE, height=HIGH),
                gap=10, classes="eight band"),
            box(row(text("Under the pointer", classes="heading"), text("event.target", classes="call"), classes="apart"),
                text(computed(target), classes="huge", margin=(12, 0, 8)),
                text("The nearest thing there hears first. Each that holds it is told the same, and which one it is by "
                     "event.current_target.", classes="note"),
                heard_by("Heard the last move", "on_pointer_move", moved),
                heard_by("Heard the last click", "on_click", clicked),
                gap=10, classes="four band"),
            classes="columns",
        ),
        grid(
            box(row(text("The component, as it is written", classes="heading"), text("cube(x)", classes="call"), classes="apart"),
                text(*written(cube), classes="code"), gap=10, classes="eight band"),
            box(step("Called twice, two cubes", "Its body runs once for each, so each has a hovered and an active of its own."),
                step("A handler writes a signal", "It takes the event, or nothing where it asks for nothing."),
                step("What follows the signal is drawn again", "The colour and the scale of that one cube, and nothing else."),
                step("A function of the frame turns it", "It is called in every one. A handler is called when something happens."),
                gap=11, classes="four"),
            classes="columns",
        ),
        stylesheet=STYLESHEET,
    )


def heard_by(words: str, code: str, heard):
    """The things that heard the last of one kind of event, in the order they did."""
    def entry(place: int):
        def said(part: int) -> str:
            if place >= len(heard()):
                return ""
            name, event = heard()[place]
            return (f"{place + 1}", name, f"{event.x:.0f}, {event.y:.0f}" if place == 0 else "")[part]

        return row(text(computed(lambda: said(0)), width=22), text(computed(lambda: said(1)), flex_grow=1),
                   text(computed(lambda: said(2))), classes="entry first" if place == 0 else "entry")

    return box(row(text(words, classes="heading"), text(code, classes="call"), classes="apart"),
               box([entry(place) for place in range(4)]), gap=8, classes="band", margin_top=4)


def written(component) -> list:
    """The source of a function, with the words that hear in red."""
    parts = re.split(r"(on_\w+)", inspect.getsource(component).rstrip())
    return [span(part, color=RED, font_weight=700) if part.startswith("on_") else part for part in parts]


def step(heading: str, note: str):
    return box(text(heading, classes="heading"), text(note, classes="note"), gap=2, classes="band")
