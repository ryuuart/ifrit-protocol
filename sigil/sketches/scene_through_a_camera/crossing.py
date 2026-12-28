"""Where the camera stands against how long its lens is, with the tree as high in every picture."""

from math import atan

import numpy as np

from sigil import kit, scales
from sigil.elements import Element, box, canvas, column, row, text
from sigil.plot import dots, label, rules
from sigil.world import Object, camera, material

from scene_through_a_camera.held import FIELD, from_the_front, share_of_the_arch
from scene_through_a_camera.lens import FILM_HIGH, FILM_WIDE, Seen, fov
from scene_through_a_camera.masonry import block
from scene_through_a_camera.page import ASH, INK, RED, bracket, framed, red
from scene_through_a_camera.square import ARCH, NORTH, TREE, TREE_HIGH
from scene_through_a_camera.stills import alone, photographed, pixels

DISTANCES, LENSES = (3.5, 7.0, 14.0, 28.0, 56.0), (14, 28, 56, 112, 224)
WINDOW, HIGH = 226, 190
PRINTED = 72                                    # how high the tree is printed in every cell
UNIT = PRINTED / TREE_HIGH                      # units to a metre at the tree
BAY_BESIDE = TREE[0] + 1.8                      # the middle of the arch that is measured


def printed(distance: float, millimetres: float) -> tuple[float, float]:
    """How large the whole negative comes out, printed so that the tree is as high as in every other."""
    return FILM_WIDE * distance / millimetres * UNIT, FILM_HIGH * distance / millimetres * UNIT


def kept(distance: float, millimetres: float) -> tuple[object, float, float]:
    """The photograph, or as much of its middle as the window shows, and how large that is."""
    wide, high = printed(distance, millimetres)
    across, down = min(wide, WINDOW), min(high, HIGH)
    view = from_the_front(distance, millimetres)
    # The middle of a picture is what a longer lens sees from the same place.
    view.fov = 2 * atan(down / UNIT / 2 / distance)
    return view, across, down


def cell(distance: float, millimetres: float, on_the_diagonal: bool) -> Element:
    view, across, down = kept(distance, millimetres)
    picture, seen = photographed(view, round(across), round(down), density=2 if across > 60 else 4), Seen(view, across, down)
    left, top = (WINDOW - across) / 2, (HIGH - down) / 2

    def over(pen):
        pen.translate(left, top)
        red(pen, 1.5)
        (_, head), (_, foot) = seen([(TREE[0], TREE_HIGH, TREE[1]), (TREE[0], 0, TREE[1])])
        if down > PRINTED:
            bracket(pen, across / 2 - 30, head, foot)
        (x, high), (_, low) = seen([(BAY_BESIDE, ARCH, NORTH), (BAY_BESIDE, 0, NORTH)])
        if x < across - 6 and high > 0:
            bracket(pen, x, high, low)

    return box(box(framed(picture, across, down), position="absolute", left=left, top=top),
               canvas(over, position="absolute", left=0, top=0, width=WINDOW, height=HIGH),
               width=WINDOW, height=HIGH, position="relative", overflow="hidden", flex_shrink=0,
               background=kit.PALETTE.cell, outline=(3, "solid", RED) if on_the_diagonal else None, outline_offset=0)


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
            column(text(f"{distance:g} m", font_weight=700, font_size=15), text(f"near={max(0.1, distance - 15.5):g}" if distance > 15.5 else "", classes="code", color=ASH), width=96, gap=4, flex_shrink=0),
            *(cell(distance, lens, column_at == place) for column_at, lens in enumerate(LENSES)),
            column(text(f"{measured(distance):.2f}", font_weight=700, font_size=26, letter_spacing=-0.6), gap=2), gap=8))
    long, tall = 5 * WINDOW + 4 * 8, 208
    x, z = TREE
    flat = camera((x + 3.6, tall / UNIT / 2 - 0.5, 14), (x + 3.6, tall / UNIT / 2 - 0.5, z), orthographic=tall / UNIT)
    whole, seen = photographed(flat, long, tall, alone(), background="#c9d2cf"), Seen(flat, long, tall)

    def over(pen):
        red(pen, 1.5)
        for at_x, high, at_z in ((x - 1.2, TREE_HIGH, z), (BAY_BESIDE, ARCH, NORTH)):
            (across, head_), (_, foot) = seen([(at_x, high, at_z), (at_x, 0, at_z)])
            bracket(pen, across, head_, foot)

    lines.append(box(row(column(text("no distance", font_weight=700, font_size=15), text(f"orthographic={tall / UNIT:.2f}", classes="code", color=RED, font_size=9.5), text("The eye so far off that front and back are one scale.", classes="caption"), width=96, gap=4, flex_shrink=0),
                         framed(whole, long, tall, drawn=over), text(f"{ARCH / TREE_HIGH:.2f}", font_weight=700, font_size=26, letter_spacing=-0.6), gap=8), padding_top=12, border_top=(1, "solid", INK)))
    return [head, *lines]


def in_figures() -> Element:
    rows = [(f"{lens} mm", f"{np.degrees(fov(lens)):.1f}°", f"{np.degrees(2 * atan(FILM_WIDE / 2 / lens)):.1f}°", f"{lens / 4:g} m", f"{share_of_the_arch(lens / 4):.2f}", f"{FIELD * (lens / 4 + 16) / (lens / 4):.1f} m") for lens in LENSES]
    curve = {"arch ÷ tree": [(distance, share_of_the_arch(distance)) for distance in np.geomspace(1.75, 448, 60)]}
    return kit.columns(
        kit.figure(kit.table([*rows, ("a drawing", "none", "none", "never", f"{ARCH / TREE_HIGH:.2f}", "6.0 m")], heads=("lens", "fov=", "across", "stands at", "arch ÷ tree", "frame at the arches"), marked=2),
                   label="One height of frame, six metres at the tree", caption="A film 24 mm high and 36 wide. The tree is then 48% of the picture, as it is along the red diagonal."),
        kit.figure(kit.chart(curve, rules(y=ARCH / TREE_HIGH, stroke=RED, stroke_dasharray=(3, 3)), dots([(distance, share_of_the_arch(distance)) for distance in DISTANCES], radius=4, fill=RED),
                             label("a drawing, 1.47", 2, ARCH / TREE_HIGH, text_align="left", offset=(0, 9), color=RED), x=scales.log((1.75, 448)), x_ticks={distance: f"{distance:g}" for distance in (3.5, 7, 14, 28, 56, 112, 224, 448)},
                             y=(0, 1.6), y_ticks=(0, 0.5, 1, 1.5), height=190, names_at={"arch ÷ tree": 20}),
                   label="It nears a drawing, and is never one", caption="How far off the camera stands, in metres, each step twice the last. The five dots are the five rows."),
        spans=(7, 5))
