"""The line as it is seen: over its own picture, parted where it passes the eye, and from the front car that rides it."""

from math import radians, tan

import numpy as np

from sigil import Graphics, curves, kit
from sigil.signals import computed
from sigil.world import camera, group

from along_a_curve.hero import lit, still
from along_a_curve.look import PALETTE, pen, shown, words
from along_a_curve.ride import AT, CARRIED, ENDS, PLACES, RIDE, STARTS, beside
from along_a_curve.track import RED, WHITE, car, seated

FIELD, AHEAD = 68, 6                    # degrees the front seat sees from the foot of the picture to its top, and how far ahead it looks
STOPS = {
    "Over the top": (STARTS["Drop"] + 5, "The lift is behind, and nothing holds the rider in the seat but the bar."),
    "In the drop": (STARTS["Drop"] + 34, "The table tips. The track is as level as ever."),
    "On top of the loop": (float(AT[(AT > STARTS["Loop"]) & (AT < ENDS["Loop"])][PLACES[(AT > STARTS["Loop"]) & (AT < ENDS["Loop"]), 1].argmax()]), "The table is overhead."),
    "In the helix": (STARTS["Helix"] + 58, "Round and up, on its side."),
}


def seat(distance):
    """Where the front rider's eye is, what it looks at, and which way is up for it."""
    at, further = RIDE.place(distance), RIDE.place(distance + AHEAD)
    return beside(at, up=.42, ahead=.62), beside(further, up=-.25), at.up


def horizon(graphics: Graphics, distance):
    """The horizon, as the front seat sees it: where what lies on the level goes, however far off, in the plane of the picture."""
    eye, target, up = (np.array(part) for part in seat(distance))
    ahead = (target - eye) / np.linalg.norm(target - eye)
    right = np.cross(ahead, up)
    right /= np.linalg.norm(right)
    over = np.cross(right, ahead)
    scale = graphics.height / 2 / tan(radians(FIELD) / 2)
    # A place of the picture x across and y up from its middle is on the horizon where its sight has no height.
    x, y, z = right[1], over[1], ahead[1] * scale
    size = np.hypot(x, y)
    if size < .02:
        return
    near, along = np.array([x, y]) * -z / size ** 2, np.array([-y, x]) / size * 2000
    middle = np.array([graphics.width / 2, graphics.height / 2])
    one, other = middle + (near - along) * (1, -1), middle + (near + along) * (1, -1)
    pen(graphics, PALETTE.warm, 2)
    graphics.line(*one, *other)


def riding(distance):
    """From the front car, live."""
    sight = computed(lambda: seat(distance()))
    at = computed(lambda: seated(distance()))
    mine = group(car(RED), position=computed(lambda: at().position), rotation=computed(lambda: at().rotation))
    eye = camera(computed(lambda: sight()[0]), computed(lambda: sight()[1]), up=computed(lambda: sight()[2]), fov=f"{FIELD}deg", near=.05)
    return shown(lit(*still(), mine, eye), 640, lambda graphics: horizon(graphics, distance()))


def stops():
    """The same seat at four places."""
    def stop(distance):
        eye, target, up = seat(distance)
        at = seated(distance)
        return shown(lit(*still(), car(RED, position=at.position, rotation=at.rotation), camera(eye, target, up=up, fov=f"{FIELD}deg", near=.05)), 200,
                     lambda graphics: horizon(graphics, distance))
    return kit.comparison(kit.figure(stop(distance), label=name, caption=said) for name, (distance, said) in STOPS.items())


WATCHER = {"position": (-20.5, 6.4, 13.8), "target": (0, 8.2, 10.4)}
HIGH = 330


def overlaid():
    """The line in red over its picture, from beside the track: it comes from behind, goes by and is seen again."""
    eye = camera(**WATCHER, fov="66deg")

    def line(graphics: Graphics):
        pen(graphics, PALETTE.warm, 2.5)
        graphics.path(curves.project(CARRIED, eye, graphics.width, graphics.height))
    return shown(lit(*still(made=WHITE), eye), HIGH, line)


def watched(graphics: Graphics):
    """The same from above: what of the line lies before the eye, in red, and what lies behind it."""
    eye, target = (np.array(WATCHER[name]) for name in ("position", "target"))
    ahead = (target - eye) / np.linalg.norm(target - eye)
    scale = graphics.width / 106
    at = lambda place: ((place[0] + 38.5) * scale, graphics.height / 2 + (place[2] - .5) * scale)
    before = (PLACES - eye) @ ahead > .1
    edges = np.flatnonzero(before != np.roll(before, 1))
    for start, end in zip(edges, np.roll(edges, -1)):
        run = np.arange(start, end if end > start else end + len(PLACES)) % len(PLACES)
        pen(graphics, PALETTE.warm if before[start] else PALETTE.sky, 2.5 if before[start] else 1.2)
        graphics.begin_shape()
        for index in run:
            graphics.vertex(*at(PLACES[index]))
        graphics.end_shape()
    across = np.array([-ahead[2], 0, ahead[0]])
    pen(graphics, PALETTE.foreground)
    graphics.line(*at(eye - 40 * across), *at(eye + 40 * across))
    graphics.fill(PALETTE.foreground)
    graphics.no_stroke()
    graphics.circle(*at(eye), 4)
    x, y = at(eye)
    words(graphics, "the eye", x + 9, y + 18, weight=600)
    x, y = at(eye - 13 * across if across[2] > 0 else eye + 13 * across)
    words(graphics, "behind it", x - 12, y + 4, color=PALETTE.ash, align="right")
    words(graphics, "before it", x + 12, y + 4, color=PALETTE.warm, weight=600)


def parts() -> int:
    """In how many pieces the line is seen."""
    eye = np.array(WATCHER["position"])
    before = (PLACES - eye) @ (np.array(WATCHER["target"]) - eye) > 0
    return int((before & ~np.roll(before, 1)).sum())
