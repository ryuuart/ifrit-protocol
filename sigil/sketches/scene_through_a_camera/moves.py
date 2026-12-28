"""The four moves frame by frame, each with its path in plan, and a cut from one side of a line of birds to the other."""

from math import degrees, pi

import numpy as np

from sigil import kit
from sigil.elements import Element, box, canvas, column, row, text
from sigil.signals import Readable, computed
from sigil.world import camera, instances, model, scene

from scene_through_a_camera.lens import Seen, fov
from scene_through_a_camera.page import INK, PAPER, RED, Plan, framed, red, words
from scene_through_a_camera.reel import LASTS, SHOTS, At
from scene_through_a_camera.square import AIR, BALL, BALL_AT, BAY, BIRD, DOOR, EAST, FEATHERS, NORTH, TREE, WEST, alive, lights, standing
from scene_through_a_camera.stills import photographed

CELL, HIGH = 172, 115
MOMENTS = np.linspace(0, LASTS, 6)
SAID = {
    "Round": ("The look is pinned to the tree, so the tree stays. The ball before it, ticked below, goes to one side and the pier behind it, ticked above, to the other: that tells which is nearer.", lambda at: f"{degrees(np.arctan2(at.eye[0] - TREE[0], at.eye[2] - TREE[1])):.0f}°"),
    "Along": ("The look is pinned to nothing and never turns. All goes one way: the pier it passes in a frame or two, and the lit door over the square hardly at all.", lambda at: f"z {at.eye[2]:.1f}".replace("-", "\N{MINUS SIGN}")),
    "Up": ("The horizon stays at the height of the lens. As it climbs, the ground opens from a line to a plan.", lambda at: f"y {at.eye[1]:.1f}"),
    "Carried": ("The camera is told only its place on the bird. Where it goes and how it leans is the bird's.", lambda at: f"y {at.eye[1]:.1f}"),
}


# A near thing and a far one that are followed through the frames, the far ticked from above.
FOLLOWED = {"Round": [((-6.0, BALL, BALL_AT), False), ((WEST, 2.0, 16.2 - 5 * BAY), True)], "Along": [((WEST, 1.0, 16.2 - 5 * BAY), False), ((EAST, 1.4, NORTH + DOOR), True)]}


def frames() -> list[Element]:
    rows = []
    for number, (name, code, shot) in enumerate(SHOTS[1:5], 1):
        caption, figure = SAID[name]
        places = [shot(moment) for moment in MOMENTS]
        path = [shot(moment).eye for moment in np.linspace(0, LASTS, 60)]
        lay = Plan(2.75, -22.9, -28.5)

        def ground(pen, lay=lay, path=path, places=places):
            lay.walls(pen)
            lay.path(pen, path, 1.5)
            lay.camera(pen, places[0].eye, places[0].toward, fov(places[0].millimetres), 9)
            pen.no_stroke()
            pen.fill(RED)
            for at in places[1:]:
                pen.circle(*lay.at(at.eye[0], at.eye[2]), 2)

        cells = []
        for moment, at in zip(MOMENTS, places):
            view = camera(tuple(at.eye), tuple(at.toward), up=tuple(at.up), fov=fov(at.millimetres))
            seen = Seen(view, CELL, HIGH)
            ticks = [(seen([point])[0][0], above) for point, above in FOLLOWED.get(name, ()) if seen.depth([point])[0] > 0]

            def over(pen, ticks=ticks):
                pen.no_stroke()
                pen.fill(RED)
                for x, above in ticks:
                    if 0 < x < CELL:
                        pen.triangle(x, *((9, x - 5, 0, x + 5, 0) if above else (HIGH - 9, x - 5, HIGH, x + 5, HIGH)))

            cells.append(column(framed(photographed(view, CELL, HIGH, at=number * LASTS + moment), CELL, HIGH, drawn=over), text(figure(at), font_size=11, font_weight=700), gap=4))
        rows.append(row(column(text(name, font_weight=700, font_size=15), text(code, classes="code", color=RED, font_size=9.5), text(caption, classes="caption"), width=122, gap=4, flex_shrink=0),
                        canvas(ground, width=136, height=HIGH + 12), *cells, justify_content="space-between"))
    return rows


# The cut.

LINE, FLIES, BIRDS, LONG = -3.0, 7.0, 26, 34.0   # where the line lies, metres a second along it, how many birds are on it, and from end to end
CUT_EVERY, MOMENT = 2.0, 1.6                    # seconds to a camera, and the second that the three stills are of
CAMERAS = [("A", "from the south", At((-1.0, 1.6, 3.0), (0.2, 3.2, LINE), 24)), ("B", "closer, from the same side", At((5.6, 2.4, 1.6), (1.6, 3.4, LINE), 28)), ("C", "from over the line", At((-1.5, 1.6, -10.0), (-0.2, 3.2, LINE), 24))]
WIDE, TALL, MAP = 266, 177, 244


def flock(time: float) -> dict:
    """Swifts that cross the square from west to east one behind another, as places and sizes. They come from nothing at one end and go to nothing at the other."""
    number = np.arange(BIRDS)
    along = (number * LONG / BIRDS + 0.6 * np.sin(5.1 * number) + time * FLIES) % LONG
    places = np.column_stack([along - LONG / 2, 3.6 + 0.6 * np.sin(2.4 * number) + 0.12 * np.sin(3 * time + number), LINE + np.sin(4.1 * number)])
    return dict(position=places, scale=np.clip(np.minimum(along, LONG - along), 0, 1))


EASTWARD = (0, -pi / 2, 0)


def the_cut(time: Readable[float]) -> Element:
    figures = []
    for name, caption, at in CAMERAS:
        view = camera(at.eye, at.toward, fov=fov(at.millimetres))
        birds = instances(model(BIRD, material=FEATHERS), **flock(MOMENT), rotation=EASTWARD)
        seen = Seen(view, WIDE, TALL)
        one, two = seen([(-1.6, 2.4, LINE), (2.2, 2.4, LINE)])

        def over(pen, one=one, two=two):
            red(pen, 2)
            y, way = (one[1] + two[1]) / 2, np.sign(two[0] - one[0])
            pen.line(one[0], y, two[0], y)
            pen.lines([(two[0], y, two[0] - 8 * way, y - 5), (two[0], y, two[0] - 8 * way, y + 5)])

        figures.append(kit.figure(framed(photographed(view, WIDE, TALL, also=[birds]), WIDE, TALL, words(name, 10, 8, color=PAPER, font_weight=700, font_size=26), drawn=over), code=f"camera={name.lower()}", caption=f"{name}, {caption}. The birds fly {'to the right' if two[0] > one[0] else 'to the left, and have not turned'}.", width=WIDE, flex_shrink=0))

    # The three as they are cut together, two seconds of each.
    place = computed(lambda: int(time() / CUT_EVERY) % 3)
    cameras = [camera(at.eye, at.toward, fov=fov(at.millimetres)) for _, _, at in CAMERAS]
    live = scene(*standing(), *alive(time, lambda: CAMERAS[place()][2].eye), instances(model(BIRD, material=FEATHERS), computed(lambda: flock(time())["position"]), scale=computed(lambda: flock(time())["scale"]), rotation=EASTWARD), *lights(), *cameras,
                 camera=computed(lambda: cameras[place()]), width=WIDE, height=TALL, **AIR)
    lay = Plan(MAP / 45, -19.6, -17.0)

    def ground(pen):
        lay.walls(pen)
        pen.stroke(INK)
        pen.stroke_width(1)
        pen.stroke_dasharray((4, 3))
        pen.line(*lay.at(-17, LINE), *lay.at(17, LINE))
        pen.stroke_dasharray(None)
        for number, (_, _, at) in enumerate(CAMERAS):
            lay.camera(pen, at.eye, at.toward, fov(at.millimetres), 8, filled=number == place(), size=9)
        pen.no_stroke()
        pen.fill(INK)
        for x, _, z in flock(time())["position"]:
            pen.circle(*lay.at(x, z), 1.5)

    marks = [words(name, lay.at(at.eye[0], at.eye[2])[0] + 9, lay.at(at.eye[0], at.eye[2])[1] - {"A": -7, "B": 0, "C": 12}[name], font_weight=700, color=RED) for name, _, at in CAMERAS]
    now = computed(lambda: CAMERAS[place()][0])
    return row(kit.figure(box(canvas(ground, width=MAP, height=lay.unit * 34.5), *marks, width=MAP, height=TALL + 4, position="relative", overflow="hidden"), code="the line they fly along", caption="A and B stand on one side of it and C on the other.", width=MAP, flex_shrink=0), *figures,
               kit.figure(framed(live, WIDE, TALL, words(now, 10, 8, color=PAPER, font_weight=700, font_size=26)), code="camera=computed(shot)", caption="Cut together, two seconds of each. From B to C the birds seem to turn back.", width=WIDE, flex_shrink=0), justify_content="space-between", align_items="flex-start")
