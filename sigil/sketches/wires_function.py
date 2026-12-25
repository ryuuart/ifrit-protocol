"""Wires between boxes that move, turn and grow: each follows `use_bounds(box)`, and nothing is written in a frame.

A box says of itself how it goes with the time. Where that puts it is asked for once,
in the body, and answers a live value: the wire is drawn from it, and so are the
numbers under it, in the very picture that moved the box.

EDIT THESE FIRST
  WIRES — what each wire is told, as it is written.
  GOES — how the two boxes of a panel go, a column of panels each.
"""

from math import sin

from sigil import Graphics, arrange, kit, route, sketch, use_bounds, use_time
from sigil.elements import Element, box, canvas, grid, row, rule, text
from sigil.signals import computed

PALETTE = kit.PALETTE

WIRES = [
    dict(corner_radius=10),
    dict(kind="curve"),
    dict(kind="straight"),
    dict(kind="arc"),

    dict(target_side="top", corner_radius=10),
    dict(source_side="bottom", target_side="bottom", corner_radius=10),
    dict(source_side="left", target_side="right", corner_radius=10),
    dict(kind="curve", source_side="top", target_side="right"),
]

# What the source states and what the target does, by how far a slow swing has come, from -1 to 1: both are moved, are
# turned, change in the layout, and one is scaled.
GOES = [
    (dict(translate_y=lambda swing: 14 * swing), dict(translate_x=lambda swing: 26 * swing)),
    (dict(rotate=lambda swing: 0.6 * swing), dict(rotate=lambda swing: 0.5 - 0.6 * swing)),
    (dict(width=lambda swing: 62 + 34 * swing), dict(height=lambda swing: 34 - 20 * swing)),
    (dict(translate_x=lambda swing: 10 + 24 * swing), dict(scale=lambda swing: 1.1 + 0.4 * swing)),
]

STYLESHEET = [
    rule(":root", background=PALETTE.background, color=PALETTE.foreground, font_family=kit.SANS, padding=20, gap=12),
    rule(".title", font_size=18, font_weight=600),
    rule(".panels", grid_template_columns="repeat(4, 1fr)", gap=10),
    rule(".panel", gap=12, padding=(8, 12, 14), min_width=0, background=PALETTE.cell, border_radius=8),
    rule(".end", position="absolute", width=62, height=28, background=PALETTE.rule, border_radius=4),
    rule(".code", font_family=kit.MONO, font_size=10.5, color=PALETTE.ash, height=26),
    rule(".numbers", font_family=kit.MONO, font_size=10.5, justify_content="space-between",
         border_top=(1, "solid", PALETTE.rule), padding_top=9),
]


@sketch(size=(1200, 610), capture_at=2.6)
def wires():
    time = use_time()
    joined = []  # where the two boxes of each wire are, and what it is told

    def line(at, to, options: dict):
        return route.wire(at(), to(), gap=4, **options)

    def end(turn: float, goes: dict, **place) -> Element:
        return box(classes="end", **place, **{
            name: computed(lambda value=value: value(sin(0.9 * time() + turn))) for name, value in goes.items()})

    def panel(index: int, options: dict) -> Element:
        source_goes, target_goes = GOES[index % len(GOES)]
        source = end(index, source_goes, left=30, top=26)
        target = end(index, target_goes, right=30, bottom=36)
        at, to = use_bounds(source), use_bounds(target)
        joined.append((at, to, options))
        return box(
            box(source, target, position="relative", height=168),
            text(f"wire(at(), to(){''.join(f', {name}={value!r}' for name, value in options.items())})", classes="code"),
            row(text(computed(lambda: f"{at().width:.0f} × {at().height:.0f}")),
                text(computed(lambda: f"{line(at, to, options).length():.0f} long"), color=PALETTE.warm),
                text(computed(lambda: f"{to().width:.0f} × {to().height:.0f}")), classes="numbers"),
            classes="panel")

    def drawn(pen: Graphics):
        pen.stroke_width(2)
        for wire in joined:
            path = line(*wire)
            pen.no_fill()
            pen.stroke(PALETTE.warm)
            pen.path(path)
            pen.no_stroke()
            pen.fill(PALETTE.warm)
            with pen.state():
                pen.apply(arrange.on_path(path, "100%").transform)
                pen.triangle(-9, -5, 0, 0, -9, 5)

    return box(
        text("Wires that follow the boxes they join", classes="title"),
        grid([panel(index, options) for index, options in enumerate(WIRES)], classes="panels"),
        # It covers the page, so a place on the page is a place on it.
        canvas(drawn, position="absolute", inset=0), stylesheet=STYLESHEET)
