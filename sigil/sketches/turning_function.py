"""Two cubes that turn, each a call of one component, on a page that reads them as they do.

`cube` runs once for each. What it calls answers the body itself, which is
there from then on, and in every frame `turn` adds to how far it is turned.
The second is as large as a value that follows the time, and nothing in a
frame assigns to that. The rest of the page is told in the same two ways: a
dial is assigned what a body holds, and the red figures follow the size.

EDIT THESE FIRST
  FIRST, SECOND: what cube() is called with, which is where a cube stands and how far it turns in a second.
  MIDDLE, SWING: the size that the second cube follows, and with it the large figure and its trace.
  RED: the colour of the second cube, and of all that follows its size.
"""

from collections import deque
from math import cos, degrees, pi, tau

from sigil import Frame, Graphics, sketch, use_frame, use_time
from sigil.elements import box, canvas, grid, row, rule, text
from sigil.signals import Readable, computed, signal
from sigil.world import camera, cuboid, directional_light, material, plane, scene

INK, RED, PAPER, GROUND, GREY = "#1a1a18", "#e4002b", "#f5f5f2", "#d9d9d2", "#66665f"
FIRST, SECOND = (-1.3, 0.9, INK), (1.3, 0.6, RED)
MIDDLE, SWING = 1.25, 0.35
SECONDS = 10  # how much of the time the trace shows

STYLESHEET = [
    rule(":root", background=PAPER, color=INK, padding=(32, 48), gap=18, font_family="Helvetica Neue", font_size=13,
         line_height=1.35, font_variant_numeric="tabular-nums"),
    rule(".columns", grid_template_columns="repeat(12, 1fr)", column_gap=24),
    rule(".head", border_top=(4, "solid", INK), padding=(12, 0, 10)),
    rule(".band", border_top=(4, "solid", INK), padding_top=10),
    rule(".line", border_top=(1, "solid", INK), padding=(11, 0), align_items="center"),
    rule(".title", font_size=60, font_weight=700, line_height=0.9, letter_spacing=-2),
    rule(".huge", font_size=224, font_weight=700, line_height=0.76, letter_spacing=-3, color=RED, margin_left=-5),
    rule(".index", font_size=60, font_weight=700, line_height=1, letter_spacing=-2.5),
    rule(".figure", font_size=34, font_weight=500, line_height=1, letter_spacing=-0.8),
    rule(".heading", font_weight=700),
    rule(".note", color=GREY, font_size=12),
    rule(".code", font_family="Menlo", font_size=12),
    rule(".two", grid_column="span 2"), rule(".three", grid_column="span 3"),
    rule(".four", grid_column="span 4"), rule(".eight", grid_column="span 8"),
]


def cube(x: float, speed: float, color: str, scale: float | Readable[float] = 1.0):
    body = cuboid(1, 1, 1, position=(x, 0, 0), scale=scale, material=material(color, roughness=0.4))

    @use_frame
    def turn(frame: Frame):
        body.rotation.x += 0.5 * speed * frame.delta
        body.rotation.y += speed * frame.delta

    return body


def ground():
    """What the cubes hang over, ruled in half units, with the place and the number of each."""
    pen = Graphics(2000, 1600)  # 100 to a unit, and the middle of it under the middle of the scene
    pen.no_stroke()
    pen.fill(GROUND)
    pen.rect(0, 0, 2000, 1600)
    pen.translate(1000, 800)
    for at in range(-1000, 1001, 50):
        pen.stroke("#aeaea6")
        pen.stroke_width(1.6 if at % 100 == 0 else 0.6)
        pen.line(at, -800, at, 800)
        pen.line(-1000, at, 1000, at)
    pen.no_stroke()
    pen.fill(INK)
    pen.text_align("center")
    for number, (stands, *_) in ("01", FIRST), ("02", SECOND):
        x = 100 * stands
        pen.text_style("Helvetica Neue", 64, font_weight=700, letter_spacing=-3)
        pen.text(number, x, 178)
        pen.rect(x - 1.5, 70, 3, 44)
        pen.text_style("Helvetica Neue", 22, font_weight=400, letter_spacing=0)
        pen.text(f"x {stands}", x + 42, 112)
    return plane(20, 16, position=(0, -1.4, 0), rotation=(-pi / 2, 0, 0),
                 material=material(color_texture=pen, roughness=1))


def dial(color: str, scale: float | Readable[float]):
    """A ring ruled every ten degrees round a square, and the square, which is for a frame to turn."""
    def ring(pen: Graphics):
        pen.translate(44, 44)
        for tick in range(36):
            pen.stroke_width(2 if tick % 9 == 0 else 0.7)
            pen.line(0, -43, 0, -36)
            pen.rotate(tau / 36)

    square = box(box(width=2, height=15, background=PAPER), position="absolute", left=29, top=29, width=30, height=30,
                 align_items="center", background=color, scale=scale)
    return box(canvas(ring, width=88, height=88), square, position="relative"), square


def reading(number: str, body, x: float, speed: float, color: str, scale: float | Readable[float] = 1.0):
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

    return grid(
        text(number, classes="index", color=color),
        box(text(f'cube({x}, {speed}, "{color}"{", scale=size" if follows else ""})', classes="code"),
            text("As large as the size it follows" if follows else "As large as it was made", classes="note"),
            gap=6, classes="three"),
        row(above, box(about_y, text(f"{speed:.2f} radians a second", classes="note"), gap=8),
            gap=20, align_items="center", classes="three"),
        row(beside, box(about_x, text(f"{speed / 2:.2f} radians a second", classes="note"), gap=8),
            gap=20, align_items="center", classes="three"),
        box(text(computed(lambda: f"{size():.2f}"), classes="figure", color=color),
            box(width=computed(lambda: 120 * size()), height=8, background=color), gap=10, classes="two"),
        classes="columns line",
    )


def trace(time: Readable[float], size: Readable[float]):
    """What the size has been, second by second, over a line for the cube that keeps its own."""
    past = deque()

    @use_frame
    def remember(frame: Frame):
        past.append((frame.time, size()))
        while past[0][0] < frame.time - SECONDS:
            past.popleft()

    def draw(pen: Graphics):
        top, foot = MIDDLE + SWING + 0.1, min(1, MIDDLE - SWING) - 0.1
        now, wide, tall = time(), pen.width - 44, pen.height - 24
        across, up = lambda at: wide * (1 + (at - now) / SECONDS), lambda value: tall * (top - value) / (top - foot)
        pen.text_style(font_size=12)
        pen.stroke_width(0.6)
        for value in (MIDDLE - SWING, MIDDLE, MIDDLE + SWING):
            pen.line(0, up(value), wide, up(value))
            pen.text(f"{value:.2f}", wide + 14, up(value) + 4)
        pen.stroke_width(1.5)
        pen.line(0, tall, wide, tall)
        for tick in range(max(0, int(now) - SECONDS + 1), int(now) + 1):
            pen.line(across(tick), tall, across(tick), tall + (8 if tick % 5 == 0 else 4))
            if tick % 5 == 0:
                pen.text(f"{tick} s", across(tick) + 4, tall + 18)
        pen.line(across(past[0][0]), up(1), wide, up(1))
        pen.text("1.00", wide + 14, up(1) + 4)
        pen.stroke_width(3.5)
        pen.stroke(RED)
        pen.no_fill()
        pen.polygon([(across(at), up(value)) for at, value in past], closed=False)
        pen.no_stroke()
        pen.fill(RED)
        pen.circle(wide, up(size()), 7)

    return canvas(draw, flex_grow=1)


def step(figure, unit: str, heading: str, code: str, note: str):
    """One of the three things the sketch is about: how often it runs, its line, and what comes of it."""
    return box(row(text(figure, classes="figure"), text(unit, classes="note"), gap=8, align_items="baseline"),
               text(heading, classes="heading", margin_top=8), text(code, classes="code"), text(note, classes="note"),
               gap=4, classes="four")


@sketch(size=(1440, 1060), capture_at=8.6)
def turning():
    time = use_time()
    size = computed(lambda: MIDDLE - SWING * cos(1.2 * time()))
    first, second = cube(*FIRST), cube(*SECOND, scale=size)
    seen = camera((0, 4.6, 5.6), (0, -0.45, 0.1), fov=0.56)
    sun = directional_light((-0.6, -1.4, -1.1), intensity=3400, shadows=True)

    frames = signal(0)

    @use_frame
    def count(frame: Frame):
        frames.set(frames.peek() + 1)

    return box(
        grid(
            text("Turning", classes="title four"),
            text("One component is called twice and answers two bodies. Both are turned by hand in every frame, "
                 "and one of them follows a value besides.", classes="four"),
            box(text("The camera", classes="heading"), text("At {:g}, {:g}, {:g}".format(*seen.position)),
                classes="two"),
            box(text("The light", classes="heading"), text(f"{sun.intensity:,.0f} lux, with shadows"), classes="two"),
            classes="columns head",
        ),
        grid(
            box(row(text("The scene", classes="heading"),
                    text("The ground is ruled in half units. 01 is one unit wide.", classes="note"),
                    justify_content="space-between"),
                scene(first, second, ground(), sun, seen, ambient_intensity=420, tonemap="neutral", flex_grow=1),
                gap=10, classes="eight"),
            box(text("The size of 02, times the size of 01", classes="heading"),
                text(computed(lambda: f"{size():.2f}"), classes="huge"),
                text(f"The last {SECONDS} seconds. The black line is 01, which stays as it was made."),
                trace(time, size), gap=16, classes="four"),
            classes="columns", height=470,
        ),
        box(
            grid(text("Cube"), text("The call that made it", classes="three"),
                 text("Turned about y, from above", classes="three"),
                 text("Turned about x, from the right", classes="three"), text("Size", classes="two"),
                 classes="columns band heading", padding_bottom=8),
            reading("01", first, *FIRST),
            reading("02", second, *SECOND, scale=size),
        ),
        grid(
            step("2", "calls", "Runs once for each call", "body = cuboid(1, 1, 1, position=(x, 0, 0), …)",
                 "The body it answers is there from then on."),
            step(computed(lambda: f"{frames():,}"), "frames so far", "Runs in every frame, for each body",
                 "body.rotation.y += speed * frame.delta", "What a body holds is assigned, and shown in that picture."),
            step(computed(lambda: f"{time():.2f}"), "seconds", "Worked out as the time moves",
                 "size = computed(lambda: MIDDLE - SWING * cos(1.2 * time()))",
                 "Nothing assigns it. The red cube follows, and so does each red figure."),
            classes="columns band",
        ),
        stylesheet=STYLESHEET,
    )
