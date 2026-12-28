"""Where the camera stands against how long its lens is, with the tree as high in every picture."""

from functools import cache
from math import atan

import numpy as np

from sigil import Path, kit, scales
from sigil.elements import Element, box, column, row, text
from sigil.plot import dots, label, rules
from sigil.world import Object, camera, material

from scene_through_a_camera.held import FIELD, from_the_front, share_of_the_arch
from scene_through_a_camera.lens import FILM_HIGH, FILM_WIDE, Seen, fov
from scene_through_a_camera.masonry import block
from scene_through_a_camera.page import INK, PAPER, RED, bracket, framed, red
from scene_through_a_camera.square import ARCH, NORTH, TREE, TREE_HIGH
from scene_through_a_camera.stills import alone, open_to_the_south, photographed, pixels

DISTANCES, LENSES = (3.5, 7.0, 14.0, 28.0, 56.0), (14, 28, 56, 112, 224)
WINDOW, HIGH = 226, 190
PRINTED = 56                                    # how high the tree is printed in every cell
UNIT = PRINTED / TREE_HIGH                      # units to a metre at the tree
BAY_BESIDE = TREE[0] + 1.8                      # the middle of the arch that is measured
KEY = 78                                        # how wide a whole negative is shown that the window cuts


def printed(distance: float, millimetres: float) -> tuple[float, float]:
    """How large the whole negative comes out, printed so that the tree is as high as in every other."""
    return FILM_WIDE * distance / millimetres * UNIT, FILM_HIGH * distance / millimetres * UNIT


@cache
def through_the_window(distance: float) -> tuple[object, object]:
    """All that the window has room for from one place, as a camera and its photograph. The middle of a picture is what a longer lens sees from there."""
    view = from_the_front(distance, 50)
    view.fov = 2 * atan(HIGH / UNIT / 2 / distance)
    return view, photographed(view, WINDOW, HIGH, open_to_the_south())


def cell(distance: float, millimetres: float, on_the_diagonal: bool) -> Element:
    """The photograph with what the lens leaves out washed over, and where the window is the smaller, the whole negative small in a corner."""
    view, picture = through_the_window(distance)
    seen, (wide, high) = Seen(view, WINDOW, HIGH), printed(distance, millimetres)
    # Its edges lie on whole pixels, of which there are two to a unit.
    left, top = (round(max(0.0, room - size)) / 2 for room, size in ((WINDOW, wide), (HIGH, high)))
    across, down = WINDOW - 2 * left, HIGH - 2 * top
    cut = wide > WINDOW + 1 or high > HIGH + 1

    def over(pen):
        pen.no_stroke()
        pen.fill(PAPER + "d2")
        # One shape with a hole in it, the hole drawn the other way about, so that there is no join to show.
        pen.path(Path.from_svg(f"M0 0H{WINDOW}V{HIGH}H0Z M{left} {top}V{top + down}H{left + across}V{top}Z"))
        if not cut:
            pen.no_fill()
            pen.stroke(INK)
            pen.stroke_width(1)
            pen.rect(left, top, across, down)
        red(pen, 1.5)
        (_, head), (_, foot) = seen([(TREE[0], TREE_HIGH, TREE[1]), (TREE[0], 0, TREE[1])])
        bracket(pen, WINDOW / 2 - 25, head, foot)
        (x, arch), (_, low) = seen([(BAY_BESIDE, ARCH, NORTH), (BAY_BESIDE, 0, NORTH)])
        bracket(pen, x, arch, low)

    key = None
    if cut:
        lens = from_the_front(distance, millimetres)

        def outlined(pen):
            red(pen, 1.25)
            share, tall = KEY / wide, KEY * FILM_HIGH / FILM_WIDE
            pen.rect((KEY - across * share) / 2, (tall - down * share) / 2, across * share, down * share)

        key = box(framed(photographed(lens, KEY, KEY * FILM_HIGH / FILM_WIDE, open_to_the_south(), density=4), KEY, KEY * FILM_HIGH / FILM_WIDE, drawn=outlined),
                  position="absolute", right=6, top=6, outline=(2, "solid", PAPER))
    return box(framed(picture, WINDOW, HIGH, drawn=over), key, width=WINDOW, height=HIGH, position="relative", flex_shrink=0, outline=(3, "solid", RED) if on_the_diagonal else None)


def measured(distance: float) -> float:
    """The share as it is counted in the pixels: a picture of the whole arch and of the whole tree, each cut out in one flat colour."""
    view, heights = from_the_front(distance, 24 * distance / 6.6), []
    for high, z in ((ARCH, NORTH), (TREE_HIGH, TREE[1])):
        board = Object(block(TREE[0], 0, z - 0.05, 1, high, 0.1).mesh(), material("white", unlit=True))
        shown = pixels(photographed(view, 90, 1200, [board], density=1, moved=False, lit=[], environment=None, background="black", ambient_intensity=0, tonemap="none", samples=1))
        heights.append((shown[:, 45, 0] > 0.5).sum())
    return heights[0] / heights[1]


def crossing() -> list[Element]:
    head = row(box(width=96, flex_shrink=0), *(text(f"{lens} mm", font_weight=700, font_size=13, width=WINDOW, color=INK) for lens in LENSES), text("arch ÷ tree", classes="note", flex_grow=1), gap=8, align_items="flex-end")
    lines = []
    for place, distance in enumerate(DISTANCES):
        lines.append(row(
            text(f"{distance:g} m", font_weight=700, font_size=15, width=96, flex_shrink=0),
            *(cell(distance, lens, column_at == place) for column_at, lens in enumerate(LENSES)),
            column(text(f"{measured(distance):.2f}", font_weight=700, font_size=26, letter_spacing=-0.6), gap=2), gap=8))
    long, tall = 5 * WINDOW + 4 * 8, FIELD * UNIT
    x, z = TREE
    flat = camera((x + 3.6, tall / UNIT / 2 - 0.5, 14), (x + 3.6, tall / UNIT / 2 - 0.5, z), orthographic=tall / UNIT)
    whole, seen = photographed(flat, long, tall, alone(), background="#c9d2cf"), Seen(flat, long, tall)

    def over(pen):
        red(pen, 1.5)
        for at_x, high, at_z in ((x - 1.2, TREE_HIGH, z), (BAY_BESIDE, ARCH, NORTH)):
            (across, head_), (_, foot) = seen([(at_x, high, at_z), (at_x, 0, at_z)])
            bracket(pen, across, head_, foot)

    lines.append(box(row(column(text("no distance", font_weight=700, font_size=15), text(f"orthographic={FIELD:g}", classes="code", color=RED, font_size=9.5), text("The eye so far off that front and back are one scale.", classes="caption"), width=96, gap=4, flex_shrink=0),
                         framed(whole, long, tall, drawn=over), text(f"{ARCH / TREE_HIGH:.2f}", font_weight=700, font_size=26, letter_spacing=-0.6), gap=8), padding_top=12, border_top=(1, "solid", INK)))
    return [head, *lines]


def in_figures() -> Element:
    rows = [(f"{lens} mm", f"{np.degrees(fov(lens)):.1f}°", f"{np.degrees(2 * atan(FILM_WIDE / 2 / lens)):.1f}°", f"{lens / 4:g} m", f"{share_of_the_arch(lens / 4):.2f}", f"{FIELD * (lens / 4 + 16) / (lens / 4):.1f} m") for lens in LENSES]
    curve = {"arch ÷ tree": [(distance, share_of_the_arch(distance)) for distance in np.geomspace(1.75, 448, 60)]}
    return kit.columns(
        kit.figure(kit.table([*rows, ("a drawing", "none", "none", "no place", f"{ARCH / TREE_HIGH:.2f}",  f"{FIELD:.1f} m")], heads=("lens", "fov=", "across", "stands at", "arch ÷ tree", "frame at the arches"), marked=2),
                   label="One height of frame, six metres at the tree", caption=f"A film 24 mm high and 36 wide. The tree is then {TREE_HIGH / FIELD:.0%} of the picture, as it is along the red diagonal and in the drawing."),
        kit.figure(kit.chart(curve, rules(y=ARCH / TREE_HIGH, stroke=RED, stroke_dasharray=(3, 3)), dots([(distance, share_of_the_arch(distance)) for distance in DISTANCES], radius=4, fill=RED),
                             label("a drawing, 1.47", 2, ARCH / TREE_HIGH, text_align="left", offset=(0, 9), color=RED), x=scales.log((1.75, 448)), x_ticks={distance: f"{distance:g}" for distance in (3.5, 7, 14, 28, 56, 112, 224, 448)},
                             y=(0, 1.6), y_ticks=(0, 0.5, 1, 1.5), height=190, names_at={"arch ÷ tree": 20}),
                   label="It nears a drawing, and is never one", caption="How far off the camera stands, in metres, each step twice the last. The five dots are the five rows."),
        spans=(7, 5))
