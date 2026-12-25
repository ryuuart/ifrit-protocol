"""What is under a point of the page: a scene is asked which bodies are there, and the nearest is ringed on its own surface.

The point goes over the picture by itself, and is the pointer's while that is
over it. In every frame `scene.raycast(x, y)` answers each body on the line
of sight, those hidden behind another too, with how far off it is, where it
is met and which way it faces there. The ring lies on the surface, because it
is drawn square to that and comes back to the page by `scene.project()`.

EDIT THESE FIRST
  bodies() — what stands in the scene. Whatever is put there is found.
  wander() — the way the point goes when no pointer is over the picture.
  RING — how large the ring is, in units of the scene.
"""

from math import cos, hypot, pi, sin, tau
from operator import eq

from sigil import Frame, Gradient, Graphics, sketch, use_frame
from sigil.elements import box, canvas, grid, row, rule, span, text
from sigil.signals import computed, signal
from sigil.world import (camera, cuboid, cylinder, environment, instances, lumens, material, plane, rect_light, scene, sphere,
                         spot_light, torus)

INK, RED, PAPER, FIELD, GREY, HAIR = "#141410", "#e4002b", "#f4f2ed", "#dcd8cd", "#66625a", "#c9c4b8"
WHITE, BLACK = "#efede6", "#24231f"
WIDE, HIGH, RING = 899, 600, 0.26
ACROSS, DEEP = 9, 4                                                 # how many pegs stand side by side, and behind each other
SPOTS = [(0.8 * (index % ACROSS - 4), -0.9 - 0.8 * (index // ACROSS)) for index in range(ACROSS * DEEP)]
TALL = [0.45 + 0.35 * (1 + sin(1.7 * x + 0.6 * z)) for x, z in SPOTS]


def bodies(nearest):
    """What stands on the floor. A peg is one of many of one body, and is told from the others by its number."""
    def finish(color: str):
        return material(color, roughness=0.4, clearcoat=0.4, clearcoat_roughness=0.2)

    def shade(index: int) -> str:
        met = nearest()
        return RED if met and (met.body.key, met.instance) == ("pegs", index) else WHITE

    pegs = instances(cylinder(0.24, 1, material=finish("white")), [(x, tall / 2, z) for (x, z), tall in zip(SPOTS, TALL)],
                     scale=[(1, tall, 1) for tall in TALL],
                     color=computed(lambda: [shade(index) for index in range(len(SPOTS))]), key="pegs")
    return [
        sphere(0.8, position=(-2.1, 0.8, 0.9), material=finish(BLACK), key="ball"),
        torus(0.62, 0.2, position=(0.05, 0.82, 1.0), rotation=(pi / 2, 0, -0.45), material=finish(WHITE), key="hoop"),
        cuboid(1.2, 1.2, 1.2, radius=0.08, position=(2.1, 0.6, 0.9), rotation=(0, 0.6, 0), material=finish(BLACK), key="block"),
        pegs,
        plane(40, 40, rotation=(-pi / 2, 0, 0), material=material(FIELD, roughness=1, specular=0), key="floor"),
    ]


def wander(seconds: float) -> tuple[float, float]:
    """Where in the picture the point is when nobody points: to and fro over all of it."""
    return WIDE * (0.5 + 0.4 * sin(0.62 * seconds)), HIGH * (0.56 + 0.24 * sin(1.45 * seconds + 0.5))


@sketch(size=(1440, 892), capture_at=16.5)
def under():
    met = signal([], equals=eq)                                     # all that is under the point, the nearest first
    nearest = computed(lambda: met()[0] if met() else None)
    point = signal((0.0, 0.0))                                      # where the point is in the picture, and what is drawn there
    ring, stem = signal([], equals=eq), signal([], equals=eq)       # a list that is equal is no change, and is not drawn again
    past = signal([])                                               # the time and the distance, for eight seconds

    stand = bodies(nearest)
    colors = {body: body.material.color for body in stand}
    space = scene(
        *stand, camera((0, 5.2, 8.6), (0, 0.42, -0.35), fov=0.5),
        spot_light((-5, 9, 5), (0, 0, -0.5), radius=1.1, intensity=lumens(2300, 11), inner_cone_angle=0.3, outer_cone_angle=0.9,
                   shadows=True),
        rect_light((4, 6, -5), (0, 0.5, 0), width=5, height=2, intensity=lumens(500, 8, width=5, height=2)),
        environment=room(), tonemap="neutral",
    )
    marks = canvas(lambda pen: mark(pen, point(), ring(), stem()), position="absolute", inset=0)

    @use_frame
    def look(frame: Frame):
        x, y = marks.to_local(frame.pointer.x, frame.pointer.y)
        if not (frame.pointer.inside and 0 <= x < WIDE and 0 <= y < HIGH):
            x, y = wander(frame.time)
        point.set((x, y))
        met.set(space.raycast(*marks.to_global(x, y)))

        def seen(place) -> tuple[float, float]:
            at = space.project(place)
            return marks.to_local(at.x, at.y)

        first = nearest()
        ring.set([seen(place) for place in round_of(first)] if first else [])
        stem.set([seen(first.point), seen(along(first.point, first.normal, 0.55))] if first else [])
        for body in stand:
            if body.key not in ("pegs", "floor"):
                body.material.color = RED if first and first.body is body else colors[body]
        past.set([*(old for old in past.peek() if old[0] > frame.time - 8), (frame.time, first.distance if first else None)])

    return page(space, marks, met, past)


def along(point, way, length: float) -> tuple[float, float, float]:
    return tuple(part + length * step for part, step in zip(point, way))


def round_of(met) -> list[tuple[float, float, float]]:
    """A ring about where a body is met, square to the way its surface faces, and a hair over it."""
    x, y, z = met.normal
    level = hypot(x, z)
    side = (z / level, 0.0, -x / level) if level > 1e-6 else (1.0, 0.0, 0.0)
    up = (y * side[2], z * side[0] - x * side[2], -y * side[0])
    middle = along(met.point, met.normal, 0.01)
    return [along(along(middle, side, RING * cos(tau * step / 72)), up, RING * sin(tau * step / 72)) for step in range(72)]


def room():
    """What is round the scene: a pale room with a window, which the bodies mirror."""
    pen = Graphics(1024, 512)
    pen.no_stroke()
    pen.fill(Gradient.linear(0, 0, 0, 512, [("#efeee9", 0), ("#98948a", 1)]))
    pen.rect(0, 0, 1024, 512)
    pen.fill("white")
    pen.rect(140, 70, 150, 160)
    pen.rect(620, 60, 240, 90)
    return environment(pen, intensity=520)


def mark(pen: Graphics, point, ring: list, stem: list):
    """The point as two hairlines across the picture, the ring where it meets a body, and the way that faces."""
    (x, y), gap = point, 9
    pen.stroke(INK + "8c")
    pen.stroke_width(0.8)
    for start, end in (((0, y), (x - gap, y)), ((x + gap, y), (WIDE, y)), ((x, 0), (x, y - gap)), ((x, y + gap), (x, HIGH))):
        pen.line(*start, *end)
    if ring:
        pen.no_fill()
        for color, width in ((INK, 5), ("white", 2.6)):
            pen.stroke(color)
            pen.stroke_width(width)
            pen.polygon(ring)
            pen.line(*stem[0], *stem[1])
        pen.no_stroke()
        pen.fill(INK)
        pen.circle(*stem[1], 5.5)
        pen.fill("white")
        pen.circle(*stem[1], 4)


# The page round it: nothing below is needed to find what is under a point.

STYLESHEET = [
    rule(":root", background=PAPER, color=INK, padding=(28, 40), gap=20, font_family="Helvetica Neue", font_size=13,
         line_height=1.35, font_variant_numeric="tabular-nums"),
    rule(".columns", grid_template_columns="repeat(12, 1fr)", column_gap=24),
    rule(".apart", justify_content="space-between", align_items="baseline"),
    rule(".band", border_top=(3, "solid", INK), padding_top=9),
    rule(".title", font_size=72, font_weight=700, line_height=1, letter_spacing=-3, margin_left=-1),
    rule(".huge", font_size=132, font_weight=700, line_height=0.8, letter_spacing=-5, color=RED),
    rule(".heading", font_weight=700),
    rule(".note", color=GREY, font_size=12),
    rule(".call", font_family="Menlo", font_size=11, color=GREY),
    rule(".code", font_family="Menlo", font_size=13, line_height=1.55, white_space="pre"),
    rule(".entry", height=29, line_height="28px", border_top=(1, "solid", HAIR)),
    rule(".first", color=RED, font_weight=700),
    rule(".number", width=46, text_align="right"),
    rule(".four", grid_column="span 4"), rule(".eight", grid_column="span 8"),
]
COLUMNS = ("distance", "x", "y", "z")


def signed(number: float) -> str:
    return f"{round(number, 2) + 0.0:+.2f}".replace("-", "−")


def page(space, marks, met, past):
    def figure() -> str:
        return f"{met()[0].distance:.2f}" if met() else "–"

    def said(place: int, column: str) -> str:
        if place >= len(met()):
            return ""
        each = met()[place]
        if column == "body":
            return each.body.key if each.instance is None else f"{each.body.key}, instance {each.instance}"
        return f"{each.distance:.2f}" if column == "distance" else signed(each.normal["xyz".index(column)])

    def entry(place: int):
        return row(text(computed(lambda: f"{place + 1}" if place < len(met()) else ""), width=22),
                   text(computed(lambda: said(place, "body")), flex_grow=1),
                   [text(computed(lambda column=column: said(place, column)), classes="number",
                         width=62 if column == "distance" else 46) for column in COLUMNS],
                   classes="entry first" if place == 0 else "entry")

    return box(
        grid(text("Under a point", classes="title eight"),
             text("The scene is asked what is at a point of the page. It answers every body on that line of sight, the "
                  "nearest first, and how the surface lies where it is met.", font_size=14, classes="four", margin_top=9),
             classes="columns"),
        grid(
            box(row(text("The scene", classes="heading"), text("scene.raycast(x, y)", classes="call"), classes="apart"),
                box(space, marks,
                    text("The two hairlines cross at the point. The ring lies on what is met first, and its stem stands "
                         "square to the surface.", font_size=12, position="absolute", right=16, bottom=14, width=236),
                    position="relative", width=WIDE, height=HIGH),
                gap=10, classes="eight band"),
            box(row(text("How far off the nearest is", classes="heading"), text("met[0].distance", classes="call"), classes="apart"),
                text(computed(figure), classes="huge", margin=(8, 0, 6)),
                text("units of the scene, from the camera. Below, the last eight seconds.", classes="note"),
                canvas(lambda pen: trace(pen, past()), height=122),
                row(text("All that is met", classes="heading"), text("for each in met", classes="call"),
                    classes="apart band", margin_top=6),
                box(row(text("", width=22), text("body", flex_grow=1),
                        [text(name, classes="number", width=62 if name == "distance" else 46) for name in COLUMNS],
                        classes="note", height=20),
                    [entry(place) for place in range(6)]),
                text("x, y and z are the way the surface faces: each.normal. The floor is met last, behind all that stands on it.",
                     classes="note"),
                gap=10, classes="four band"),
            classes="columns",
        ),
        grid(
            step("Ask the scene, in every frame", "met = scene.|raycast|(x, y)", "x and y are points of the page, as the pointer's are."),
            step("Go out from where it is met", "met[0].|point|, met[0].|normal|", "A ring round the one, square to the other, lies on the body."),
            step("Bring that back to the page", "x, y, in_front = scene.|project|(place)", "Each point of the ring, through the same camera."),
            classes="columns",
        ),
        stylesheet=STYLESHEET,
    )


def step(heading: str, code: str, note: str):
    """One line of what the sketch does, with the words that do it in red."""
    parts = [span(part, color=RED, font_weight=700) if index % 2 else part for index, part in enumerate(code.split("|"))]
    return box(text(heading, classes="heading"), text(*parts, classes="code"), text(note, classes="note"), gap=4, classes="four band")


def trace(pen: Graphics, past: list):
    """How far off the nearest was, near at the top: it steps where the point goes over an edge."""
    near, far, wide, high = 7, 15, pen.width - 30, pen.height - 16
    down = lambda distance: high * (min(max(distance, near), far) - near) / (far - near)
    pen.text_style(font_size=11)
    for distance in range(near, far + 1, 2):
        pen.stroke(HAIR if distance < far else INK)
        pen.line(0, down(distance), wide, down(distance))
        pen.no_stroke()
        pen.fill(GREY)
        pen.text(f"{distance}", wide + 12, down(distance) + 4 + (4 if distance == near else 0))
    if not past:
        return
    now = past[-1][0]
    across = lambda time: wide * (1 - (now - time) / 8)
    pen.no_fill()
    pen.stroke(RED)
    pen.stroke_width(2)
    for (start, before), (end, after) in zip(past, past[1:]):
        if before is not None and after is not None:
            pen.line(across(start), down(before), across(end), down(after))
    pen.no_stroke()
    pen.fill(RED)
    if past[-1][1] is not None:
        pen.circle(across(now), down(past[-1][1]), 5)
    pen.fill(GREY)
    for seconds in (8, 6, 4, 2):
        pen.text(f"−{seconds} s", wide * (1 - seconds / 8), high + 14)
