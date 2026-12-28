"""One long shot from behind the south wall, with the near plane moved in until it is past the tower."""

from sigil import kit
from sigil.elements import Element, canvas, column
from sigil.world import camera

from scene_through_a_camera.lens import fov
from scene_through_a_camera.page import RED, Plan, framed
from scene_through_a_camera.square import SOUTH, TOWER, TREE
from scene_through_a_camera.stills import photographed

WIDE, HIGH, LENS, STANDS, AIM = 326, 240, 84, 56.0, -1.5


def near_cuts() -> Element:
    lay = Plan(WIDE / 85.5, -27.3, -24.8, lying=True)
    figures = []
    for near, caption in (
            (0.1, "Everything is in the way. A pier of the south wall stands before the tree."),
            (STANDS - SOUTH + 0.6, "The wall is gone, as a film studio wheels a wall away. It still throws its shadow: near= is about what is seen."),
            (STANDS - TREE[1], "Half of the tree, and the ground before it. What is cut has no inside: the crown is a shell of leaves, and the pot is a skin."),
            (STANDS - TOWER[1], "Through the middle of the tower. What is behind the cut turns its back to the camera, so a tower comes down to a few slits and edges.")):
        eye, toward = (AIM, 1.6, STANDS), (AIM, 1.6, 0)
        view = camera(eye, (AIM, 1.6 + 3.2, 0), fov=fov(LENS), near=near)

        def ground(pen, near=near):
            lay.walls(pen)
            lay.camera(pen, eye, toward, fov(LENS), 82, aspect=WIDE / HIGH)
            pen.stroke(RED)
            pen.stroke_width(2.5)
            pen.line(*lay.at(-19.5, STANDS - near), *lay.at(24.5, STANDS - near))

        figures.append(kit.figure(column(framed(photographed(view, WIDE, HIGH), WIDE, HIGH), canvas(ground, width=WIDE, height=lay.unit * 44.5), gap=10), code=f"near={near:.3g}", caption=caption))
    return kit.comparison(*figures)
