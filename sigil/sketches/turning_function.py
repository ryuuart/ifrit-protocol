"""Two cubes that turn, each a call of one component, on a page that reads them as they do.

`cube` runs once for each. The body it makes is there from then on, and in every
frame `turn` adds to how far that is turned. The second is as large as a value that
follows the time, and nothing in a frame assigns to that.

EDIT THESE FIRST: what a cube is made of, FIRST and SECOND, and large().
"""

from math import cos, degrees, pi, radians, sin, sqrt, tau

from sigil import Frame, Gradient, Graphics, shapes, sketch, use_frame, use_time
from sigil.elements import box, canvas, grid, row, rule, span, text
from sigil.signals import Readable, computed, signal
from sigil.solids import extrude
from sigil.world import (
    camera, cuboid, cylinder, environment, group, lumens, material, model, plane, rect_light, scene, spot_light, texture,
)

INK, RED, PAPER, FIELD, GREY, HAIR = "#141410", "#e4002b", "#f4f2ed", "#d9d5ca", "#66625a", "#c9c4b8"
EBONY = material("#3a3835", roughness=0.28)
LACQUER = material(RED, roughness=0.55, clearcoat=0.5, clearcoat_roughness=0.25)
BLOCK = extrude(shapes.xywh(-0.5, -0.5, 1, 1, corner_radius=0.07), 1, bevel_size=0.07, bevel_segments=6)

FIRST, SECOND = (-1.45, 0.9, EBONY), (1.45, 0.6, LACQUER)  # where, how far it turns in a second, and of what
MIDDLE, SWING = 1.25, 0.35


def cube(x: float, speed: float, made_of, scale: float | Readable[float] = 1.0):
    body = model(BLOCK, position=(x, 0, 0), scale=scale, material=made_of)

    @use_frame
    def turn(frame: Frame):
        body.rotation.x += 0.5 * speed * frame.delta
        body.rotation.y += speed * frame.delta

    return body


def large(seconds: float) -> float:
    return MIDDLE - SWING * cos(1.2 * seconds)


@sketch(size=(1440, 1330), pixel_ratio=2, capture_at=19.0)
def turning():
    time = use_time()
    size = computed(lambda: large(time()))
    first, second = cube(*FIRST), cube(*SECOND, scale=size)
    picture = scene(first, second, ground(first, second), soft_light(), seen_from_above(HIGH / UNIT, MIDST),
                    environment=room(), tonemap="neutral")
    return page(picture, first, second, size, time)


# The light and the ground. A lamp casts a hard shadow, so the light over the scene is
# many weak ones side by side, whose shadows together have a soft edge.

WIDE, HIGH, UNIT = 899, 540, 130      # the picture, and how much of it a unit is: the camera has no perspective
MIDST, LIFT = (0, -0.42, 0), 0.56     # what the camera looks at, and how far above the level it stands
FLOOR, FRONT = -1.6, 1.5              # how far under the cubes the ground is, and before them the scale
LAMPS, ROUND = 16, 1.15               # how many lamps, and how large the round of degrees is


def soft_light():
    """The lamps from above, a window at the front left that shines along the edges, and a strip behind."""
    def lamp(number: int):
        out, turned = 1.7 * sqrt((number + 0.5) / LAMPS), number * tau * 0.381966  # evenly over a disc
        return spot_light((-0.8 + out * cos(turned), 15.6, 0.8 + out * sin(turned)), (0, 0, 0), inner_cone_angle=0.14,
                          outer_cone_angle=0.54, intensity=lumens(2150 / LAMPS, 15.7), shadows=True)

    return group(
        *(lamp(number) for number in range(LAMPS)),
        rect_light((-4, 2.5, 3), (0, -0.6, 0), width=3, height=3, intensity=lumens(950, 5.6, width=3, height=3)),
        rect_light((3.5, 2.5, -3.5), (0, 0, 0), width=4, height=1, intensity=lumens(180, 5.5, width=4, height=1)),
    )


def room():
    """What is round the scene, pale above and dark below, which lights what the lamps leave."""
    pen = Graphics(1024, 512)
    pen.no_stroke()
    pen.fill(Gradient.linear(0, 0, 0, 512, [("#e6e6e2", 0), ("#8f8b82", 1)]))
    pen.rect(0, 0, 1024, 512)
    pen.fill("white")
    pen.rect(60, 90, 90, 200)
    pen.rect(620, 60, 260, 120)
    return environment(pen, intensity=560)


def seen_from_above(height: float, target=(0, 0, 0), beside: float = 0):
    """A camera with no perspective that shows ``height`` units, ``beside`` radians round to the right."""
    x, y, z = target
    level = 10 * cos(LIFT)
    return camera((x + level * sin(beside), y + 10 * sin(LIFT), z + level * cos(beside)), target, orthographic=height)


def ground(*bodies):
    """What the cubes hang over, ruled in units, with a round of degrees and a hand under each."""
    pen = Graphics(1600, 1600)  # 100 to a unit
    pen.no_stroke()
    pen.fill(FIELD)
    pen.rect(0, 0, 1600, 1600)
    pen.translate(800, 800)
    pen.stroke("#b3ae9f")
    pen.stroke_width(1)
    for at in range(-800, 801, 100):
        pen.line(at, -800, at, 800)
        pen.line(-800, at, 800, at)
    pen.no_stroke()
    pen.fill(Gradient.radial(0, 0, 420, [(FIELD + "00", 0.3), (FIELD, 1)]))
    pen.rect(-800, -800, 1600, 1600)
    pen.stroke(INK)
    for body in bodies:
        for tick in range(72):
            across, down = cos(tau * tick / 72), sin(tau * tick / 72)
            inner = ROUND * (86 if tick % 18 == 0 else 93 if tick % 2 == 0 else 96)
            pen.stroke_width(2.2 if tick % 18 == 0 else 0.9)
            pen.line(100 * body.position.x + inner * across, inner * down,
                     100 * body.position.x + 100 * ROUND * across, 100 * ROUND * down)
    return group(plane(16, 16, position=(0, FLOOR, 0), rotation=(-pi / 2, 0, 0),
                       material=material(color_texture=texture(pen, density=2), roughness=1, specular=0)),
                 *(pointer(body, color) for body, color in zip(bodies, (INK, RED))))


def pointer(body, color: str):
    """A hand on the ground under a cube, which shows its turn about y in the round there."""
    hand = group(cuboid(0.84 * ROUND, 0.02, 0.055, position=(0.42 * ROUND, 0, 0), material=material(color, unlit=True)),
                 position=(body.position.x, FLOOR + 0.02, 0))

    @use_frame
    def follow(frame: Frame):
        hand.rotation.y = body.rotation.y

    return hand


# The page around it: nothing below is needed for the scene.

STYLESHEET = [
    rule(":root", background=PAPER, color=INK, padding=(28, 40), gap=20, font_family="Helvetica Neue", font_size=13,
         line_height=1.35, font_variant_numeric="tabular-nums"),
    rule(".columns", grid_template_columns="repeat(12, 1fr)", column_gap=24),
    rule(".apart", justify_content="space-between", align_items="baseline"),
    rule(".band", border_top=(3, "solid", INK), padding_top=9),
    rule(".line", border_top=(1, "solid", HAIR), padding=(9, 0), align_items="center"),
    rule(".title", font_size=72, font_weight=700, line_height=1, letter_spacing=-3, margin_left=-1),
    rule(".huge", font_size=224, font_weight=700, line_height=0.76, letter_spacing=-4, color=RED),
    rule(".figure", font_size=34, font_weight=500, line_height=1, letter_spacing=-0.8),
    rule(".heading", font_weight=700),
    rule(".note", color=GREY, font_size=12),
    rule(".call", font_family="Menlo", font_size=11, color=GREY),
    rule(".code", font_family="Menlo", font_size=15, line_height=1.5, white_space="pre"),
    rule(".samples", grid_template_columns="repeat(3, 1fr)", column_gap=12),
    rule(".two", grid_column="span 2"), rule(".three", grid_column="span 3"), rule(".four", grid_column="span 4"),
    rule(".eight", grid_column="span 8"),
]


def page(picture, first, second, size: Readable[float], time: Readable[float]):
    frames = signal(0)

    @use_frame
    def count(frame: Frame):
        frames.set(frames.peek() + 1)

    return box(
        grid(
            text("Turning", classes="title eight"),
            text("One component, called twice, makes two bodies. In every frame a function turns each by "
                 "hand. The second also follows a value, which is how large it is.", font_size=14, classes="four", margin_top=9),
            classes="columns",
        ),
        grid(
            box(titled("The scene", "scene(cube(*FIRST), cube(*SECOND, scale=size), …)"),
                box(picture, scale_of_units(size),
                    text("The hand on the ground under a cube is its turn about y. The bar before it is its edge, "
                         "on a scale of units.", font_size=12, position="absolute", left=16, top=14, width=236),
                    text(computed(lambda: f"{time():.2f} s"), classes="figure", position="absolute", right=16, top=16),
                    position="relative", width=WIDE, height=HIGH),
                gap=10, classes="eight band"),
            box(titled("The size of 02", "scale=size"),
                text(computed(lambda: f"{size():.2f}"), classes="huge", margin_bottom=6,
                     margin_left=computed(lambda: -5 if size() < 1 else -16)),
                text("times the edge of 01, the black line at 1.00. Grey is what comes."),
                curve(time), gap=16, classes="four band"),
            classes="columns",
        ),
        box(
            grid(text("Cube"), text("The call that made it", classes="three"),
                 *(row(text(f"Turned about {axis}"), text(f"body.rotation.{axis}", classes="call", font_weight=400),
                       gap=10, align_items="baseline", classes="three") for axis in "yx"),
                 text("Size", classes="two"), classes="columns band heading", padding_bottom=8),
            reading("01", first, INK, f"cube({FIRST[0]}, {FIRST[1]}, EBONY)", FIRST[1]),
            reading("02", second, RED, f"cube({SECOND[0]}, {SECOND[1]}, LACQUER, scale=size)", SECOND[1], size),
        ),
        grid(
            step("Runs once for each call", "2 calls",
                 "body = |model|(BLOCK, position=(x, 0, 0),", "             scale=scale, material=made_of)",
                 "The body it makes is there from then on."),
            step("Runs in every frame, for each body", computed(lambda: f"frame {frames():,}"),
                 "body.rotation.x |+=| 0.5 * speed * frame.delta", "body.rotation.y |+=| speed * frame.delta",
                 "What a body holds is assigned, and shown in that picture."),
            step("Worked out as the time moves", "at each new time",
                 "size = |computed|(lambda: large(time()))", f"cube({SECOND[0]}, {SECOND[1]}, LACQUER, scale=size)",
                 "Nothing assigns it. The red cube follows, and so does each red figure."),
            classes="columns",
        ),
        grid(
            samples("Turned about x", "body.rotation.x, in radians", [
                sample(f"{by}", EBONY, 2.8, rotation=(by, 0, 0), about=(0, 0, pi / 2)) for by in (0, 0.4, 0.8)]),
            samples("Turned about y", "body.rotation.y, in radians", [
                sample(f"{by}", EBONY, 2.8, rotation=(0, by, 0), about=(0, 0, 0)) for by in (0, 0.4, 0.8)]),
            samples("At its least, as large as 01, at its most", "body.scale", [
                sample(f"{by:.2f}", LACQUER, 3.4, rotation=(0, 0, 0), scale=by)
                for by in (MIDDLE - SWING, 1, MIDDLE + SWING)]),
            classes="columns",
        ),
        stylesheet=STYLESHEET,
    )


def on_page(x: float, y: float, z: float) -> tuple[float, float]:
    """Where a point of the scene is seen in the picture."""
    return (WIDE / 2 + UNIT * (x - MIDST[0]),
            HIGH / 2 - UNIT * ((y - MIDST[1]) * cos(LIFT) - (z - MIDST[2]) * sin(LIFT)))


def scale_of_units(size: Readable[float]):
    """The scale before the cubes, with the edge of each laid on it."""
    def draw(pen: Graphics):
        _, level = on_page(0, FLOOR, FRONT)
        for tenth in range(-34, 35):
            x, _ = on_page(tenth / 10, FLOOR, FRONT)
            pen.stroke_width(1.5 if tenth % 10 == 0 else 0.7)
            pen.line(x, level, x, level + (10 if tenth % 10 == 0 else 5))
        pen.stroke_width(1.5)
        pen.line(0, level, WIDE, level)
        pen.no_stroke()
        pen.text_style(font_size=11, font_weight=500)
        pen.text_align("center")
        for unit in range(-3, 4):
            pen.text(f"{unit}".replace("-", "−"), on_page(unit, FLOOR, FRONT)[0], level + 23)
        for number, stands, color, edge in ("01", FIRST[0], INK, 1), ("02", SECOND[0], RED, size()):
            x, _ = on_page(stands, FLOOR, FRONT)
            pen.fill(color)
            pen.rect(x - UNIT * edge / 2, level - 7, UNIT * edge, 7)
            pen.fill(INK)
            pen.rect(x - 11, level - 24, 22, 17)
            pen.fill("white")
            pen.text(number, x, level - 11)
            pen.fill(INK)
            pen.text("0°", on_page(stands + ROUND + 0.14, FLOOR, 0)[0], on_page(0, FLOOR, 0)[1] + 4)

    return canvas(draw, position="absolute", left=0, top=0, width=WIDE, height=HIGH)


def dial(color: str, scale: float | Readable[float]):
    """A ring ruled every ten degrees round a square, and the square, which is for a frame to turn."""
    def ring(pen: Graphics):
        pen.translate(36, 36)
        for tick in range(36):
            pen.stroke_width(1.8 if tick % 9 == 0 else 0.7)
            pen.line(0, -35, 0, -29)
            pen.rotate(tau / 36)

    square = box(box(width=12, height=2, background=PAPER), position="absolute", left=24, top=24, width=24, height=24,
                 align_items="flex-end", justify_content="center", background=color, scale=scale)
    return box(canvas(ring, width=72, height=72), square, position="relative"), square


def reading(number: str, body, color: str, call: str, speed: float, scale: float | Readable[float] = 1.0):
    """A line of the table: the call that made a cube, and what that cube is now."""
    follows = callable(scale)
    size = scale if follows else computed(lambda: scale)
    (above, turned_y), (beside, turned_x) = dial(color, scale), dial(color, scale)
    about_y, about_x = text("", classes="figure"), text("", classes="figure")

    @use_frame
    def read(frame: Frame):
        turned_y.rotate, turned_x.rotate = -body.rotation.y, -body.rotation.x
        about_y.content = f"{degrees(body.rotation.y) % 360:.1f}°"
        about_x.content = f"{degrees(body.rotation.x) % 360:.1f}°"

    def turned(ring, figure, by: float):
        return row(ring, box(figure, text(f"{degrees(by):.1f}° a second, ", span(f"{by:.2f}", font_family="Menlo", font_size=11),
                                          classes="note"), gap=6),
                   gap=18, align_items="center", classes="three")

    return grid(
        text(number, classes="figure", font_weight=700),
        box(text(call, classes="call", color=INK),
            text("As large as the size it follows" if follows else "As large as it was made", classes="note"),
            gap=5, classes="three"),
        turned(above, about_y, speed),
        turned(beside, about_x, speed / 2),
        box(text(computed(lambda: f"{size():.2f}"), classes="figure", color=RED if follows else INK),
            box(width=computed(lambda: 120 * size()), height=7, background=color), gap=8, classes="two"),
        classes="columns line",
    )


def curve(time: Readable[float]):
    """The size over ten seconds: what it was, what it is, and in grey what it will be."""
    def draw(pen: Graphics):
        now, start = time(), max(0, time() - 8)
        wide, tall, top, foot = pen.width - 40, pen.height - 22, MIDDLE + SWING + 0.03, min(1, MIDDLE - SWING) - 0.1
        across, up = lambda at: wide * (at - start) / 10, lambda value: tall * (top - value) / (top - foot)

        def trace(first: float, last: float):
            pen.no_fill()
            pen.polygon([(across(at), up(large(at))) for at in (first + (last - first) * step / 120 for step in range(121))],
                        closed=False)

        pen.text_style(font_size=11)
        for value in (MIDDLE - SWING, 1, MIDDLE, MIDDLE + SWING):
            pen.stroke(INK if value == 1 else HAIR)
            pen.stroke_width(1.5 if value == 1 else 1)
            pen.line(0, up(value), wide, up(value))
            pen.text(f"{value:.2f}", wide + 14, up(value) + 4)
        pen.stroke(INK)
        pen.line(0, tall, wide, tall)
        for second in range(int(start) + (start > int(start)), int(start + 10) + 1):
            pen.line(across(second), tall, across(second), tall + (8 if second % 5 == 0 else 4))
            if second % 5 == 0 and across(second) < wide - 20:
                pen.text(f"{second} s", across(second) + 4, tall + 17)
        pen.stroke(GREY)
        trace(now, start + 10)
        pen.stroke(RED)
        pen.stroke_width(3.5)
        trace(start, now)
        pen.no_stroke()
        pen.fill(RED)
        pen.circle(across(now), up(large(now)), 6)

    return canvas(draw, flex_grow=1)


def titled(heading: str, code: str):
    """The line over a part of the page: what is shown, and the author's own words for it."""
    return row(text(heading, classes="heading"), text(code, classes="call"), classes="apart")


def step(heading: str, often, first: str, second: str, note: str):
    """One of the three things the sketch is about: how often it runs, its lines, and what comes of it."""
    def marked(line: str):  # the word between two bars is the one that does it
        before, word, after = line.split("|") if "|" in line else (line, "", "")
        return text(before, span(word, color=RED, font_weight=700), after, classes="code")

    return box(row(text(heading, classes="heading"), text(often, classes="note"), classes="apart"),
               box(marked(first), marked(second), margin=(8, 0)), text(note, classes="note"), classes="four band")


def samples(heading: str, code: str, cells: list):
    return box(titled(heading, code), grid(*cells, classes="samples"), gap=10, classes="four band")


def sample(code: str, made_of, units: float, rotation, scale: float = 1, about=None):
    """A cube that stands still under what it was given, with a rod through it along what it is turned about."""
    rod = about and cylinder(0.025, 2, rotation=about, material=EBONY)
    floor = plane(16, 16, position=(0, -1.3, 0), rotation=(-pi / 2, 0, 0), material=material(FIELD, roughness=1, specular=0))
    return box(text(code, classes="call"),
               scene(model(BLOCK, rotation=rotation, scale=scale, material=made_of), rod, floor, soft_light(),
                     seen_from_above(units, (0, -0.2, 0), beside=0.5), environment=room(), tonemap="neutral", height=150),
               gap=6)
