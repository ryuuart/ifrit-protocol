"""The line as it is seen: over its own picture, parted where it passes the eye, and from the front car that rides it."""

from math import degrees, radians, tan

import numpy as np

from sigil import Graphics, Path, curves, kit
from sigil.signals import computed
from sigil.world import camera, group

from along_a_curve.hero import LIT_FROM, lit, still
from along_a_curve.look import PALETTE, pen, shown, words
from along_a_curve.ride import AT, CARRIED, COUNT, ENDS, PLACES, RIDE, STARTS, STEP, beside, felt_at, going
from along_a_curve.track import RED, WHITE, car, seated

PAPER = PALETTE.background
FIELD, AHEAD = 76, 9                    # degrees the front seat sees from the foot of the picture to its top, and how far ahead it looks

def lifted():
    """Where on the hill the seat of the front car pushes least, what that comes to in g, and for how many seconds it is less than nothing."""
    over = AT[(AT > STARTS["Hill"]) & (AT < ENDS["Hill"])]
    speeds = np.array([going(at) for at in over])
    pushes = np.array([felt_at(at, speed)[0] for at, speed in zip(over, speeds)])
    return float(over[pushes.argmin()]), float(pushes.min()), float((STEP / speeds[pushes < 0]).sum())


CREST, LEAST, OFF = lifted()
OVERHEAD = float(AT[(AT > STARTS["Loop"]) & (AT < ENDS["Loop"])][PLACES[(AT > STARTS["Loop"]) & (AT < ENDS["Loop"]), 1].argmax()])
STOPS = {
    "In the drop": (STARTS["Drop"] + 30, "The table stands up at the left. The track lies as level before the rider as ever."),
    "On top of the loop": (OVERHEAD, "The table is overhead, and the horizon upside down."),
    "On the crest of the hill": (CREST, f"For {OFF:.1f} s nothing holds the rider in the seat but the bar, which pulls him down with as much as {-LEAST:.1f} g."),
    "In the helix": (STARTS["Helix"] + 56, "Round and up, on its side."),
}


def seat(distance):
    """Where the front rider's eye is, what it looks at, and which way is up for it."""
    at = seated(distance)
    # Half way from where the car points to where the track goes, so that the hoop on its nose is always at the foot of the picture.
    ahead = np.add(beside(at, ahead=AHEAD), beside(RIDE.place(distance + AHEAD), up=.1)) / 2
    return beside(at, up=.66, ahead=-.04), tuple(ahead.tolist()), at.up


def horizon(graphics: Graphics, distance):
    """The horizon, as the front seat sees it, and a dial of how far it is turned over.

    What lies on the level goes to one line, however far off, and here that is found in the plane of the picture.
    """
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
    near, along = np.array([x, y]) * -z / size ** 2, np.array([y, -x]) / size
    middle = np.array([graphics.width / 2, graphics.height / 2])
    pen(graphics, PAPER, 1.5)
    graphics.line(*(middle + (near - 2000 * along) * (1, -1)), *(middle + (near + 2000 * along) * (1, -1)))
    # In the dial the car stands still, and the horizon turns about it.
    wide = 13 + graphics.height * .025
    at = wide + 14
    graphics.no_stroke()
    graphics.fill("rgb(27 27 25 / 0.78)")
    graphics.rect(8, 8, 2 * wide + 56, 2 * wide + 12)
    pen(graphics, PAPER, 1.5)
    graphics.line(at - wide * along[0], at + wide * along[1], at + wide * along[0], at - wide * along[1])
    pen(graphics, PALETTE.warm, 3)
    graphics.line(at - wide * .45, at, at + wide * .45, at)
    graphics.line(at, at, at, at - wide * .45)
    words(graphics, f"{abs(degrees(np.arctan2(x, y))):.0f}°", 2 * wide + 56, at + 5, color=PAPER, weight=700, size=13, align="right")


def riding(distance):
    """From the front car, live."""
    sight = computed(lambda: seat(distance()))
    at = computed(lambda: seated(distance()))
    mine = group(car(RED), position=computed(lambda: at().position), rotation=computed(lambda: at().rotation))
    eye = camera(computed(lambda: sight()[0]), computed(lambda: sight()[1]), up=computed(lambda: sight()[2]), fov=f"{FIELD}deg", near=.05)
    return shown(lit(*still(), mine, eye, turned=LIT_FROM), 640, lambda graphics: horizon(graphics, distance()))


def stops():
    """The same seat at four places."""
    def stop(distance):
        eye, target, up = seat(distance)
        at = seated(distance)
        return shown(lit(*still(), car(RED, position=at.position, rotation=at.rotation), camera(eye, target, up=up, fov=f"{FIELD}deg", near=.05), turned=LIT_FROM), 230,
                     lambda graphics: horizon(graphics, distance))
    return kit.comparison(kit.figure(stop(distance), label=name, caption=said) for name, (distance, said) in STOPS.items())


WATCHER = {"position": (-9, 8, 2), "target": (9.8, 6.8, 8.8)}
HIGH = 330


def pieces():
    """The places of each piece of the line that lies before the eye, in the order of the ride."""
    eye = np.array(WATCHER["position"])
    before = (PLACES - eye) @ (np.array(WATCHER["target"]) - eye) > 0
    # Counted from where it first comes before the eye, so that no piece is parted at the station.
    first = int(np.flatnonzero(before & ~np.roll(before, 1))[0])
    order = (first + np.arange(COUNT)) % COUNT
    order = order[before[order]]
    return np.split(order, np.flatnonzero(np.diff(order) % COUNT > 1) + 1)


PIECES = pieces()


def numbered(graphics: Graphics, number, x, y):
    """The number of a piece, light on red."""
    graphics.push()
    graphics.no_stroke()
    graphics.fill(PALETTE.warm)
    graphics.rect(x - 8, y - 8, 16, 16)
    words(graphics, f"{number}", x, y + 4, color=PAPER, weight=700, align="center")
    graphics.pop()


def overlaid():
    """The line in red over its picture, from inside the circuit: it goes behind the eye twice, and is seen in as many pieces."""
    eye = camera(**WATCHER, fov="60deg")

    def line(graphics: Graphics):
        pen(graphics, PALETTE.warm, 2.5)
        graphics.path(curves.project(CARRIED, eye, graphics.width, graphics.height))
        for number, piece in enumerate(PIECES, 1):
            # Its number stands on the middle of what of it is in the frame.
            drawn = curves.project(curves.curve(PLACES[piece].tolist()), eye, graphics.width, graphics.height).points(1)
            inside = [(x, y) for x, y in drawn if 0 < x < graphics.width and 0 < y < graphics.height]
            numbered(graphics, number, *inside[len(inside) // 2])
    return shown(lit(*still(made=WHITE), eye, turned=LIT_FROM), HIGH, line)


def watched(graphics: Graphics):
    """The same from above: what of the line lies before the eye, in red, and what lies behind it."""
    eye, target = (np.array(WATCHER[name]) for name in ("position", "target"))
    ahead = (target - eye) / np.linalg.norm(target - eye)
    scale = graphics.width / 122
    at = lambda place: ((place[0] + 49) * scale, graphics.height / 2 + (place[2] + 1) * scale)
    pen(graphics, PALETTE.sky, 1.2)
    graphics.path(Path.polygon([at(place) for place in PLACES]))
    for number, piece in enumerate(PIECES, 1):
        pen(graphics, PALETTE.warm, 2.5)
        graphics.begin_shape()
        for index in piece:
            graphics.vertex(*at(PLACES[index]))
        graphics.end_shape()
        numbered(graphics, number, *at(PLACES[piece[len(piece) // 2]]))
    across = np.array([-ahead[2], 0, ahead[0]])
    pen(graphics, PALETTE.foreground)
    graphics.line(*at(eye - 60 * across), *at(eye + 60 * across))
    graphics.fill(PALETTE.foreground)
    graphics.no_stroke()
    graphics.circle(*at(eye), 4)
    x, y = at(eye)
    words(graphics, "the eye", x + 9, y + 4, weight=600)
    words(graphics, "behind it", x - 12, y - 18, color=PALETTE.ash, align="right")
    words(graphics, "before it", x + 24, y - 18, color=PALETTE.warm, weight=600)
