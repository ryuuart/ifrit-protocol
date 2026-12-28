"""One long shot from behind the south wall, with the near plane moved in until it is through the range at the back, and what goes with what it takes."""

from dataclasses import replace

import numpy as np

from sigil import kit
from sigil.elements import Element, box, canvas, column
from sigil.world import camera

from scene_through_a_camera.drawings import SUN_WAY
from scene_through_a_camera.lens import Seen, axes, fov
from scene_through_a_camera.page import RED, Plan, framed, red, tab
from scene_through_a_camera.square import COLOURS, FLOOR, NORTH, SOUTH, TREE, WILD
from scene_through_a_camera.stills import coloured, open_to_the_south, photographed

WIDE, HIGH, LENS, STANDS = 326, 240, 84, 56.0
EYE, AIM = (TREE[0], 9.0, STANDS), (TREE[0], 2.6, 0.0)      # in line with the tree and one pier of the south wall, and high enough to see the ground


def depth(point) -> float:
    """How far before the camera a place is, along the way it looks: what near= is counted in."""
    return float(np.subtract(point, EYE) @ axes(EYE, AIM)[0])


# How far north of the wall the shadow of its cornice falls.
SHADE = (WILD + 0.18) * SUN_WAY[2] / SUN_WAY[1]


def near_cuts() -> Element:
    lay = Plan(WIDE / 85.5, -27.3, -24.8, lying=True)
    past_the_wall, at_the_tree, in_the_range = depth((TREE[0], WILD, SOUTH - 0.6)), depth((TREE[0], 1.4, TREE[1])), depth((TREE[0], FLOOR, NORTH - 2.6))

    def shadow(view):
        """The wall's shadow measured along the ground, from where the picture begins to where it ends."""
        (_, low), (x, high) = Seen(view, WIDE, HIGH)([(-3.4, 0, SOUTH - 0.9), (-3.4, 0, SOUTH - SHADE)])

        def over(pen):
            red(pen, 2)
            pen.lines([(x, high, x, low), (x, high, x + 7, high), (x, low, x + 7, low)])

        return over, tab("its shadow", x + 12, (high + low) / 2 - 10, color=RED)

    figures = []
    for near, caption in (
            (0.1, "Everything is in the way. A pier of the south wall stands before the tree and hides all of it."),
            (past_the_wall, "The wall is gone, as a film studio wheels one away, and it still throws its shadow. The ground before it is gone as well: the flat brown below is the underside of the sky."),
            (at_the_tree, "Half of the tree, and only the ground beyond it. The shadow of the wall is cut too, with what it lay on."),
            (in_the_range, "Through the middle of the range, which opens like a doll's house: its doors, its back wall and what is left of its roof. All that stood before it is gone, ground and all.")):
        view = camera(EYE, AIM, fov=fov(LENS), near=near)

        def ground(pen, near=near):
            lay.walls(pen)
            lay.camera(pen, EYE, AIM, fov(LENS), 82, aspect=WIDE / HIGH)
            pen.stroke(RED)
            pen.stroke_width(2.5)
            pen.line(*lay.at(-19.5, STANDS - near), *lay.at(24.5, STANDS - near))

        marked, named = shadow(view) if near == past_the_wall else (None, None)
        figures.append(kit.figure(column(framed(photographed(view, WIDE, HIGH), WIDE, HIGH, named, drawn=marked), box(canvas(ground, width=WIDE, height=lay.unit * 44.5), width=WIDE, height=lay.unit * 44.5, overflow="hidden"), gap=10), code=f"near={near:.3g}", caption=caption))

    # What the third of them does to one tree, close to: a longer lens in the same place, turned to it.
    close = camera(EYE, (TREE[0], 1.35, TREE[1]), fov="3.6deg", near=at_the_tree)
    lined = tuple(replace(thing, material=replace(thing.material, double_sided=True)) if thing.material in (COLOURS["pots"], COLOURS["core"]) else thing for thing in coloured())
    without = camera(EYE, AIM, fov=fov(LENS))
    marked, named = shadow(without)
    more = [
        kit.figure(framed(photographed(close, WIDE, HIGH), WIDE, HIGH), label="The third, close to", code=f"near={at_the_tree:.3g}", caption="Nothing here has an inside. The near half of the pot is cut off, and the far half turns its back, so little is left of it but the earth. The crown is a shell of leaves."),
        kit.figure(framed(photographed(close, WIDE, HIGH, lined), WIDE, HIGH), label="The same, with backs drawn", code="material(..., double_sided=True)", caption="The far half of the pot from within, and of the dark body among the leaves. It is a skin still, with no thickness at the cut."),
        kit.figure(framed(photographed(without, WIDE, HIGH, open_to_the_south()), WIDE, HIGH, named, drawn=marked), label="The wall left out instead", code="visible=False", caption="The ground stays, and the shadow goes. near= takes the ground and keeps the shadow. No word takes the wall alone out of one camera's picture."),
        kit.figure(kit.table([("the wall", "no", "no"), ("its shadow", "yes", "no"), ("the ground before it", "no", "yes"), ("for this camera only", "yes", "no")], heads=("still there", "near=", "visible=")), label="Two ways to take a wall away", caption="A stage with two cameras can use only the first, since the second takes the wall from both.")]
    return column(kit.comparison(*figures), kit.comparison(*more), gap=18)
