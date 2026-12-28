"""The move that holds the tree while the square swells behind it, and the two moves it is made of."""

from math import cos, pi

import numpy as np

from sigil import io, kit
from sigil.elements import Element, box, canvas, column, row, text
from sigil.plot import label, line
from sigil.signals import Readable, computed
from sigil.world import camera, scene

from scene_through_a_camera.lens import FILM_HIGH, Seen, fov
from scene_through_a_camera.page import INK, RED, Plan, bracket, framed, red, tab
from scene_through_a_camera.square import AIR, ARCH, NORTH, SOUTH_WALL, TREE, TREE_HIGH, alive, lights, standing
from scene_through_a_camera.stills import open_to_the_south, photographed, pixels

LEVEL = TREE_HIGH / 2                           # how high the camera is carried: the middle of the tree, so that it stays in the middle
FIELD = 6.0                                     # metres from the bottom of the frame to its top at the tree, whatever the lens
NEAREST, FARTHEST, THERE_AND_BACK = 3.5, 56.0, 16.0


def from_the_front(distance: float, millimetres: float, **said):
    """A camera square to the arches, so far before the tree."""
    x, z = TREE
    return camera((x, LEVEL, z + distance), (x, LEVEL, z), fov=fov(millimetres), **said)


def share_of_the_arch(distance: float) -> float:
    """How high an arch is seen, as a share of how high the tree is."""
    behind = TREE[1] - NORTH
    return ARCH / (distance + behind) / (TREE_HIGH / distance)


def change_by(seconds: float, by_metres: bool, whole: float = THERE_AND_BACK / 2) -> float:
    """How much of the change from farthest to nearest has come after so many seconds, going by equal metres or by equal ratios."""
    gone = seconds / whole
    distance = FARTHEST + (NEAREST - FARTHEST) * gone if by_metres else FARTHEST * (NEAREST / FARTHEST) ** gone
    return (share_of_the_arch(FARTHEST) - share_of_the_arch(distance)) / (share_of_the_arch(FARTHEST) - share_of_the_arch(NEAREST))


def lens_that_holds(distance: float) -> float:
    return FILM_HIGH * distance / FIELD


def distance_at(time: float) -> float:
    """There and back by equal ratios: as long from 3.5 m to 7 as from 28 to 56."""
    return NEAREST * (FARTHEST / NEAREST) ** (0.5 - 0.5 * cos(2 * pi * (time / THERE_AND_BACK + 0.06)))


# Three ways to come closer, five moments of each.

CELL, HIGH, MOMENTS = 236, 157, [2 ** (moment / 2) for moment in range(5)]
WAYS = [
    ("Zoom", "camera.fov", "The lens grows longer. Nothing moves against anything: it is the first picture, enlarged. The red tick is under one pier, in all three rows.", [(14.0, 28 * times) for times in MOMENTS]),
    ("Dolly", "camera.position", "The camera walks in. The tree grows faster than the arches, and hides more of them.", [(14.0 / times, 28.0) for times in MOMENTS]),
    ("Both", "both, against each other", "It walks in as the lens grows shorter. The tree keeps its height, and what is behind falls away.", [(14.0 / times, 56 / times) for times in MOMENTS]),
]
PIER = [(TREE[0] + 3.6, 0.35, NORTH), (TREE[0] + 3.6, 2.7, NORTH)]
TOP_AND_FOOT = [(TREE[0], TREE_HIGH, TREE[1]), (TREE[0], 0, TREE[1])]


def three_ways() -> Element:
    rows = []
    for name, code, caption, moments in WAYS:
        cells = []
        for place, (distance, lens) in enumerate(moments):
            view = from_the_front(distance, lens)
            picture, seen = photographed(view, CELL, HIGH, open_to_the_south()), Seen(view, CELL, HIGH)
            (tick, _), _ = seen(PIER)
            (_, top), (_, foot) = seen(TOP_AND_FOOT)

            def over(pen, tick=tick, top=top, foot=foot):
                red(pen, 1.5)
                bracket(pen, CELL / 2 - 0.42 * (foot - top), max(top, 1), min(foot, HIGH - 1))
                pen.no_stroke()
                pen.fill(RED)
                if tick < CELL - 3:
                    pen.triangle(tick, HIGH - 9, tick - 5, HIGH, tick + 5, HIGH)

            cells.append(column(framed(picture, CELL, HIGH, drawn=over),
                                row(text(f"{lens:.0f} mm", font_weight=700 if name != "Dolly" else 400, color=RED if name != "Dolly" and place else INK),
                                    text(f"{distance:.1f} m", font_weight=700 if name != "Zoom" else 400, color=RED if name != "Zoom" and place else INK), gap=12, font_size=11), gap=4))
        rows.append(row(column(text(name, font_weight=700, font_size=15), text(code, classes="code", color=RED), text(caption, classes="caption"), width=132, gap=5, flex_shrink=0), *cells, gap=8))
    return column(*rows, gap=14)


ENLARGED = (322, 214)


def proof() -> Element:
    """That a zoom is an enlargement: the first frame, cut to the middle quarter each way and laid beside the last."""
    first, last = pixels(photographed(from_the_front(14, 28), *ENLARGED, open_to_the_south(), density=8)), photographed(from_the_front(14, 112), *ENLARGED, open_to_the_south(), density=2)
    rows, columns = last.height, last.width
    middle = first[(len(first) - rows) // 2:][:rows, (first.shape[1] - columns) // 2:][:, :columns]
    off = np.abs(middle - pixels(last)).max(axis=2) * 255
    apart = io.image(np.repeat((255 - np.clip(off * 1.0, 0, 255)).astype(np.uint8)[..., None], 3, axis=2))
    cropped = io.image((middle * 255).round().astype(np.uint8))
    levels = np.sort(off.ravel())
    return kit.columns(
        kit.figure(framed(cropped, *ENLARGED), label="The first frame, its middle", code="28 mm, cut to a quarter"),
        kit.figure(framed(last, *ENLARGED), label="The last frame, whole", code="112 mm"),
        kit.figure(framed(apart, *ENLARGED, border=(1, "solid", kit.PALETTE.rule)), label="One less the other, in ink", code=f"nine tenths of it within {levels[len(levels) * 9 // 10]:.0f} of 255"),
        kit.figure(text(f"A lens has no view of its own. From one place every lens sees the same picture and keeps more of it or less, so a crop is a zoom. What is left between the two is the grain of the "
                        f"brick, read at another size, and edges that fall between other pixels: {(off > 12).mean():.1%} of the frame is off by more than 12 levels.", classes="caption"),
                   label="So the lens settles only how much is kept"),
        spans=(3, 3, 3, 3))


# The move itself, as it goes on.

WIDE, TALL = 780, 520


def held(time: Readable[float]) -> Element:
    distance = computed(lambda: distance_at(time()))
    x, z = TREE
    view = camera(computed(lambda: (x, LEVEL, z + distance())), (x, LEVEL, z), fov=computed(lambda: fov(lens_that_holds(distance()))))
    room = scene(*standing(without=SOUTH_WALL), *alive(time, lambda: (x, LEVEL, z + distance())), *lights(), view, **AIR)
    lay = Plan(548 / 85.5, -27.3, -24.8, lying=True)
    ratio = computed(lambda: share_of_the_arch(distance()))

    def zoom_behind() -> float:
        """Units of the page to a metre at the arches."""
        return TALL / FIELD * distance() / (distance() + z - NORTH)

    def over(pen):
        middle, half = TALL / 2, TALL * TREE_HIGH / FIELD / 2
        red(pen, 2)
        bracket(pen, 246, middle - half, middle + half, 8)
        foot = middle + LEVEL * zoom_behind()
        bracket(pen, WIDE / 2 + 1.8 * zoom_behind(), max(foot - ARCH * zoom_behind(), 2), foot, 8)

    def ground(pen):
        lay.walls(pen, south=False)
        eye = (x, LEVEL, z + distance())
        angle = fov(lens_that_holds(distance()))
        red(pen, 1)
        pen.stroke_dasharray((2, 3))
        pen.line(*lay.at(x, z + NEAREST), *lay.at(x, z + FARTHEST))
        pen.stroke_dasharray(None)
        lay.camera(pen, eye, (x, LEVEL, z), angle, distance() - z - NORTH)

    by_metres, by_ratios = ([(second, change_by(second, by)) for second in np.linspace(0, 8, 60)] for by in (True, False))
    share = computed(lambda: f"{100 * ratio():.0f}")
    return column(
        row(framed(room, WIDE, TALL, tab("the tree", 178, 134), tab("the arch", computed(lambda: WIDE / 2 + 1.8 * zoom_behind() + 12), computed(lambda: max(TALL / 2 + (LEVEL - ARCH) * zoom_behind(), 2))), drawn=over),
            column(kit.numeral(share, "%", caption="is how high an arch sixteen metres behind the tree is seen, as a share of the tree. It goes from 26 to 114 and back, and the tree does not change."),
                   box(canvas(ground, width=548, height=lay.unit * 44.5), width=548, height=lay.unit * 44.5, overflow="hidden"), justify_content="space-between", flex_grow=1, flex_basis=0), gap=32, align_items="stretch"),
        kit.columns(
            column(kit.listing("distance = 3.5 * 16 ** (0.5 - 0.5 * cos(turn))", "view.position = (x, 1.45, distance)", "view.fov = 2 * atan(6 / 2 / distance)", marked=("position", "fov")),
                   text("The lens is worked out from the distance at every instant. From sixteen metres on the camera would stand behind the south wall, so that wall is not in this scene, nor in the pictures under it, and its shadow is not either. Section 7 has it back.", classes="caption"), gap=8),
            kit.figure(kit.chart({"by equal ratios": by_ratios}, line(by_metres, stroke=INK, stroke_width=1.5), label("by equal metres", 6.15, 0.24, color=INK, text_align="left"), x=(0, 8), x_ticks=(0, 2, 4, 6, 8), y=(0, 1), y_ticks={0: "0", 0.5: "50%", 1: "100%"}, height=112, names_at=5.0),
                       label="How much of the change has come, coming in for 8 seconds", caption=f"By equal metres {1 - change_by(6, True):.0%} of it comes in the last two. By equal ratios, 56 m to 28 as long as 7 m to 3.5, the last two hold {1 - change_by(6, False):.0%}."),
            kit.table([("stands at", computed(lambda: f"{distance():.1f} m")), ("through", computed(lambda: f"{lens_that_holds(distance()):.0f} mm")), ("frame at the tree", f"{FIELD:.1f} m"),
                       ("frame at the arches", computed(lambda: f"{FIELD * (distance() + z - NORTH) / distance():.1f} m"))]),
            spans=(5, 4, 3)),
        gap=16)
