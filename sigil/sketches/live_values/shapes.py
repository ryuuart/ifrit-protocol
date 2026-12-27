"""One number followed in every way: each function that shapes it, beside each thing that follows it."""

from collections.abc import Callable
from math import radians

from sigil import Frame, Graphics, kit, use_frame
from sigil.elements import Element, box, canvas, grid, rule, text
from sigil.events import PointerEvent
from sigil.motion import clamp, cubic_bezier, noise, ping_pong, remap, sine, steps
from sigil.signals import Readable, computed, signal
from sigil.world import camera, cuboid, cylinder, group, material, sphere

from live_values.works import QUIET, told

INK, RED, ASH, HAIR, SKY, CELL = (getattr(kit.PALETTE, name) for name in ("foreground", "warm", "ash", "rule", "sky", "cell"))
HIGH = 88

arrive = cubic_bezier(0.6, 0, 0.7, 1.35)
notched = steps(12)

#: What is made of a stroke from 0 to 1. Each is one call, and any of them goes to any follower.
SHAPES: dict[str, tuple[Callable[[float], float], str]] = {
    "Slack, then all of it": (lambda s: remap(s, 0.25, 1, 0, 1), "a range: under it goes below nothing"),
    "No farther than the stop": (lambda s: clamp(remap(s, 0.25, 0.8, 0, 1)), "a clamp: held at both ends"),
    "Three contacts": (lambda s: 0 if s < 0.3 else 0.5 if s < 0.7 else 1, "two thresholds: nothing between"),
    "Twelve notches": (lambda s: notched(s), "steps, as a quadrant has them"),
    "Out, and home again": (lambda s: ping_pong(s, 1), "a fold: half the stroke is the way back"),
    "The glass past the lamp": (lambda s: sine(s, 0, 1, phase=-0.25), "a swell: whole in the middle alone"),
    "Past its stop, and back": (lambda s: arrive(s), "an overshoot: more than 1 on the way"),
    "A wire in the wind": (lambda s: s + noise(s, -0.09, 0.09, frequency=11), "a tremble, laid over it"),
}

STYLESHEET = [
    rule(".cross", border_bottom=(1, "solid", HAIR)),
    rule(".by", font_family=kit.MONO, font_size=10, color=ASH, padding_bottom=8),
    rule(".way", font_size=12, font_weight=700),
    rule(".glass", width=30, height=30, border_radius=15, border=(2, "solid", INK), background="#cfc9bb", transition="background 260ms"),
    rule(".glass.lit", background=RED),
    rule(".told_of", font_size=26, font_weight=700, letter_spacing=-0.8, line_height="28px"),
]


def curve(shape: Callable[[float], float], number: Readable[float]) -> Element:
    """What a shape does over the whole stroke, and where on it the number is now."""
    side, left, top = 52.0, 8.0, 17.0

    def at(share: float) -> tuple[float, float]:
        return left + side * share, top + side * (1 - shape(share))

    whole = [at(place / 104) for place in range(105)]

    def draw(pen: Graphics):
        pen.stroke(HAIR)
        pen.stroke_width(1)
        for value in (0, 1):
            pen.line(left, top + side * value, left + side, top + side * value)
        now = number()
        pen.stroke(SKY)
        pen.line(left + side * now, top - 10, left + side * now, top + side + 10)
        pen.no_fill()
        pen.stroke(INK)
        pen.stroke_width(1.6)
        pen.polygon(whole, closed=False)
        pen.no_stroke()
        pen.fill(RED)
        pen.circle(*at(now), 4)

    return canvas(draw, width=72, height=HIGH)


# What follows. Each is given a live value and says nothing of where that is from.

def turned(value: Readable[float]) -> Element:
    arm = box(position="absolute", left=14, top=42, width=58, height=11, background=INK, transform_origin="100% 50%", rotate=computed(lambda: radians(45 * value())))
    return box(box(position="absolute", left=70, top=22, width=4, height=54, background=SKY), arm, position="relative", width=96, height=HIGH, overflow="hidden")


def pointed(value: Readable[float]) -> Element:
    return box(kit.dial(computed(lambda: radians(-225 + 270 * value())), hand=RED, width=54, height=54), height=HIGH, justify_content="center")


def lengthened(value: Readable[float]) -> Element:
    return box(box(position="absolute", left=20, top=30, width=1, height=28, background=INK), box(position="absolute", left=130, top=30, width=1, height=28, background=INK),
               box(position="absolute", left=20, top=38, width=110, height=12, background=INK, transform_origin="0% 50%", scale_x=value),
               position="relative", width=160, height=HIGH, overflow="hidden")


def told_of(value: Readable[float]) -> Element:
    return box(text(computed(lambda: f"{45 * value():.0f}\N{DEGREE SIGN}".replace("-", "\N{MINUS SIGN}")), classes="told_of"),
               text(computed(lambda: told(45 * value())), font_family=kit.MONO, font_size=10.5, color=ASH), gap=4)


def classed(value: Readable[float]) -> Element:
    return box(classes=["glass", {"lit": computed(lambda: value() > 0.5)}])


def drawn(value: Readable[float]) -> Element:
    """A wire over two wheels, which hangs by as much as is not drawn in."""
    def draw(pen: Graphics):
        left, right, y = 16, pen.width - 16, 26
        sag = 42 * (1 - value())
        pen.no_fill()
        pen.stroke(SKY)
        pen.stroke_width(1.5)
        for x in (left, right):
            pen.circle(x, y + 5, 5)
        pen.stroke(INK)
        pen.stroke_width(2)
        pen.bezier(left, y, left + 30, y + 1.33 * sag, right - 30, y + 1.33 * sag, right, y)

    return canvas(draw, width=168, height=HIGH)


FOLLOWERS: list[tuple[str, str, Callable[[Readable[float]], Element]]] = [
    ("a turn", "rotate=", turned), ("a needle", "kit.dial(", pointed), ("a length", "scale_x=", lengthened), ("words", "text(", told_of), ("a class", "classes=", classed), ("a drawing", "canvas(", drawn),
]


def bodies(values: list[Readable[float]]) -> Element:
    """The last column is one scene: a steel arm to each row, seen with no perspective so that each is level with its row."""
    steel, ink = material("#d6d5d0", metallic=1, roughness=0.22), material("#2a2926", roughness=0.5)
    red = material("#d0102c", roughness=0.35, clearcoat=0.6, clearcoat_roughness=0.08)
    arms = []
    for index, value in enumerate(values):
        arms.append(group(
            group(cuboid(0.62, 0.15, 0.05, radius=0.02, position=(-0.3, 0, 0), material=red), cuboid(0.09, 0.152, 0.054, radius=0.01, position=(-0.46, 0, 0), material=material("#f4f1e8", roughness=0.5)),
                  cylinder(0.085, 0.12, rotation=(1.5708, 0, 0), material=steel), sphere(0.045, position=(0, 0, 0.06), material=steel),
                  rotation=computed(lambda value=value: (0, 0, -radians(45 * value())))),
            cuboid(0.09, 0.8, 0.09, radius=0.02, position=(0, -0.1, -0.12), material=ink), position=(0.42, len(values) / 2 - 0.5 - index, 0)))
    return kit.studio(*arms, camera((0, 0, 20), (0, 0, 0), orthographic=len(values)), reach=4.5, turn="8deg", width="100%", height="100%", background=CELL)


def crossing(held: float) -> Element:
    """The whole crossing under one ruler. The number swings by itself, and is ``held`` near the time of the still; a hand on the ruler has it instead."""
    number, by_hand = signal(held), [-QUIET, False]

    @use_frame
    def swing(frame: Frame):
        if not by_hand[1] and frame.time - by_hand[0] > QUIET / 4:
            number.set(sine(frame.time, 0, 1, period=11, phase=0.0386 - 6.1 / 11))
        by_hand[0] = frame.time if by_hand[1] else by_hand[0]

    def take(event: PointerEvent):
        event.set_pointer_capture()
        by_hand[1] = True
        slide(event)

    def slide(event: PointerEvent):
        if by_hand[1]:
            x, _ = ruler.to_local(event.x, event.y)
            number.set(clamp((x - 8) / (ruler.place.width - 16)))

    def scale(pen: Graphics):
        wide, y = pen.width - 16, 30
        pen.translate(8, 0)
        pen.stroke(INK)
        pen.stroke_width(1)
        for tenth in range(51):
            pen.line(wide * tenth / 50, y, wide * tenth / 50, y - (12 if tenth % 5 == 0 else 6))
        pen.no_stroke()
        pen.fill(RED)
        pen.rect(0, y, wide * number(), 4)
        x = wide * number()
        pen.polygon([(x - 6, y + 13), (x, y + 2), (x + 6, y + 13)])
        pen.fill(ASH)
        pen.text_style(kit.MONO, 10)
        for tenth in range(11):
            pen.text_align("left" if tenth == 0 else "right" if tenth == 10 else "center")
            pen.text(f"{tenth / 10:.1f}", wide * tenth / 10, 12)
        pen.text_style(kit.MONO, 11, font_weight=700)
        pen.fill(RED)
        pen.text_align("center")
        pen.text(f"{number():.2f}", x, y + 26)

    ruler = canvas(scale, height=60, on_pointer_down=take, on_pointer_move=slide, on_pointer_up=lambda: by_hand.__setitem__(1, False))
    values = {name: computed(lambda shape=shape: shape(number())) for name, (shape, _) in SHAPES.items()}
    cells = [box(classes="cross"), box(text("how it is shaped", classes="way"), text("shape(number())", classes="by"), classes="cross", gap=2, justify_content="flex-end"),
             *(box(text(name, classes="way"), text(code, classes="by"), classes="cross", gap=2) for name, code, _ in FOLLOWERS),
             box(text("a body", classes="way"), text("rotation=", classes="by"), classes="cross", gap=2)]
    for name, (shape, says) in SHAPES.items():
        value = values[name]
        cells += [box(curve(shape, number), classes="cross"),
                  box(text(name, font_size=13, font_weight=700), text(kit.source(shape), font_family=kit.MONO, font_size=9, line_height="12px"), text(says, font_size=11, color=ASH),
                      classes="cross", gap=3, justify_content="center"),
                  *(box(follower(value), classes="cross", justify_content="center") for _, _, follower in FOLLOWERS)]
    return box(
        ruler,
        grid(*cells, box(bodies(list(values.values())), grid_column="9 / 10", grid_row=f"2 / {2 + len(SHAPES)}", height=(HIGH + 1) * len(SHAPES)),
             grid_template_columns="72px 1fr 100px 66px 150px 76px 56px 168px 130px", column_gap=16, grid_template_rows="auto"),
        gap=8,
    )
