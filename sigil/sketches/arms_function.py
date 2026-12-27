"""A drafting lamp of two balanced arms, which is a thing held by another nine times over: that is what a scene is made of.

A clamp holds a post, the post an arm, the arm a plate, the plate an arm, and so on out to a bulb. Each is told its own turn and
nothing of what holds it, so to turn one is to move all that it holds and to touch none of it. The lamp is drawn by the sheet it
lights, as it stands. In a round of 32 seconds it reads from a clamp, is lifted out and led across while its light stays where it
was, and reads from a bracket on the wall, which holds it another way round.

Under the bench that is taken apart: who holds whom, what the second rod of an arm is for, what each joint adds, all the lamp
reaches, what holds it up, how it is handed over, and what else its last arm can hold.

EDIT THESE FIRST, a word or a number each
  LENGTH, POST, OUT, BESIDE: how long the arms are and where their pins go, in arms_function.linkage. All else is had from them.
  LIMITS, FLOOR: how far each joint turns. What the lamp reaches is what these leave of it.
  arm(this, lean, *held): the lesson, in arms_function.lamp. Take the minus from its second turn and the plate leans with the arm.
  LAMP, CLAY, RED: what the lamp is made of, a finish a row. lamp(pose, end) takes what goes at the end of it in place of the shade.
  READ: how the light goes over the sheet from each socket. ROUND, STEPS: how long each part of the round takes.
  HELD_OFF: where the head is from what it lights. CLAMP, BRACKET: where the two sockets are, in arms_function.bench, with how each is turned.
  HEAD, HIGH_ARM, FRICTION: what the springs must hold. They are this drawing's own numbers, and no maker's.
  PANELS, LUMENS, EXPOSURE: the light in the room, that of the lamp, and how the picture is taken.
  EYE, DRAWN_BACK: where it is taken from, and where from while the lamp is led across. TOWARD: which way each number stands from its joint.
"""

from math import acos, asin, cos, degrees, dist, hypot, radians, sin, tau
from typing import NamedTuple

import numpy as np

from arms_function import drawing, linkage, studies
from arms_function.bench import BRACKET, BRACKET_TURN, CLAMP, CLAMP_TURN, PANELS, board, bracket, clamp, room
from arms_function.lamp import FOOT, arm, lamp
from arms_function.linkage import BULB, FRICTION, HOOK, HORN, LENGTH, LIMITS, LOWER, SHEET, UPPER, Pose, solve, stands, within
from sigil import Frame, Graphics, Path, kit, sketch, use_frame, use_time
from sigil.elements import box, canvas, image, row, text
from sigil.plot import area, dots, label, line
from sigil.signals import computed, signal
from sigil.world import camera, group, texture

STAGE = 1360, 800
LUMENS, EXPOSURE = 900, 4.6
EYE = (0.62, 0.92, 1.75), (-0.02, 0.262, -0.05)     # where the picture is taken from, and what is in the middle of it
DRAWN_BACK = (0.68, 1.02, 1.95), (-0.02, 0.325, -0.05)     # the same while the lamp is led across, when its elbow is at its highest

ROUND, STEPS = 32, (12, 16, 28, 32)             # it reads, is led across, reads, and is led back
READ = {                                        # where the light goes on the sheet, right and down from its middle, by a share of the reading
    "clamp": lambda share: (-0.09 + 0.20 * sin(tau * share), 0.13 * sin(2 * tau * share)),
    "bracket": lambda share: (-0.09 + 0.16 * (1 - cos(tau * share)), 0.11 * sin(2 * tau * share)),
}
HELD_OFF = 0.04, 0.36, -0.10                    # the pin of the yoke, from what is lit
SOCKETS = {"clamp": (CLAMP, CLAMP_TURN), "bracket": (BRACKET, BRACKET_TURN), "hand": (None, 0.0)}
LIFT = 0.07                                     # what the pin is drawn out by before it goes anywhere

INK, ASH, RULE, WARM, PAPER, CELL = (getattr(kit.PALETTE, name) for name in ("figure", "ash", "rule", "warm", "background", "cell"))


# The round.

class Moment(NamedTuple):
    """What is lit, right and down from the middle of the sheet, where the foot of the lamp is, and what holds that."""

    spot: tuple[float, float]
    foot: tuple[float, float, float]
    holder: str


def eased(share: float) -> float:
    """From rest to rest."""
    return share - sin(tau * share) / tau


def led(share: float) -> tuple[float, float, float]:
    """The way of the foot from the clamp to the bracket: up out of the one, over, and down into the other."""
    along = eased(min(1, max(0, (share - 0.12) / 0.76)))
    x, y, z = (start + (end - start) * along for start, end in zip(CLAMP, BRACKET))
    return x, y + LIFT * min(1, eased(min(1, share / 0.2)), eased(min(1, (1 - share) / 0.2))), z


def moment(seconds: float) -> Moment:
    now, (over, across, again, _) = seconds % ROUND, STEPS
    if now < over:
        return Moment(READ["clamp"](eased(now / over)), CLAMP, "clamp")
    if now < across:
        return Moment(READ["clamp"](1), led((now - over) / (across - over)), "hand")
    if now < again:
        return Moment(READ["bracket"](eased((now - across) / (again - across))), BRACKET, "bracket")
    return Moment(READ["bracket"](1), led(1 - (now - again) / (ROUND - again)), "hand")


def seen_from(seconds: float):
    """Where the camera is and what it looks at: drawn back for as long as the lamp is led across."""
    now, (over, across, again, _) = seconds % ROUND, STEPS
    share = (now - over) / (across - over) if over <= now < across else (now - again) / (ROUND - again) if now >= again else 0
    back = eased(min(1, share / 0.35, (1 - share) / 0.35))
    return tuple(tuple(start + (end - start) * back for start, end in zip(*both)) for both in zip(EYE, DRAWN_BACK))


def over(u: float, v: float) -> tuple[float, float, float]:
    """Where the head is held to light a place of the sheet."""
    return tuple(at + off for at, off in zip(linkage.on_paper(u, v), HELD_OFF))


def wanted(u: float, v: float) -> tuple[float, float, float]:
    """Where the bulb is then: on the line from the pin of the yoke to that place."""
    return tuple(at - BULB * off / hypot(*HELD_OFF) for at, off in zip(over(u, v), HELD_OFF))


def lighting(u: float, v: float, foot) -> Pose:
    """The pose of a lamp that stands there and lights that."""
    return solve(over(u, v), [-off for off in HELD_OFF], foot)


def posed(seconds: float, aside=(0.0, 0.0)) -> tuple[Pose, tuple[float, float]]:
    """The pose at a second and what it lights, as far aside from its way as a pointer has it, or as far as the joints let it."""
    (u, v), foot, _ = moment(seconds)
    for share in (1, 0.85, 0.7, 0.5, 0.3, 0.15):
        at = u + share * aside[0], v + share * aside[1]
        pose = lighting(*at, foot)
        if within(pose):
            return pose, at
    return lighting(u, v, foot), (u, v)


def given_to(name, holder, lamp):
    """The lamp, for as long as that is what holds it."""
    return computed(lambda: lamp if holder() == name else None)


# What is drawn beside the bench.

def pen_on(pen: Graphics, size: float = 11, color=INK, weight: int = 400, align: str = "left"):
    pen.no_stroke()
    pen.fill(color)
    pen.text_align(align, "alphabetic")
    pen.text_style(font_family=kit.SANS, font_size=size, font_weight=weight, font_variant_numeric="tabular-nums")


def drawn_line(pen: Graphics, color=INK, width: float = 1.0, dash=()):
    pen.no_fill()
    pen.stroke(color)
    pen.stroke_width(width)
    pen.stroke_dasharray(list(dash))


TOWARD = {1: 215, 2: 165, 3: 176, 4: 55, 5: 262, 6: 32, 7: 341}     # which way each number would rather stand from its joint, in degrees


def numbered(pins, bars, discs) -> list:
    """Each joint with where its number stands: off the bars, off the shade, off every other, or nowhere where there is no room.

    ``bars`` are the pins that the arms go by and ``discs`` the shade as some discs of it, all as they are seen.
    """
    ways, placed = np.arange(0, 360, 15), []
    turned = np.radians(ways)
    along = np.linspace(0, 1, 9)[:, None]

    def off(points, start, end):
        """How far some points are from the line between two."""
        start, way = np.array(start), np.subtract(end, start)
        share = np.clip((points - start) @ way / max(way @ way, 1e-9), 0, 1)
        return np.hypot(*(points - start - share[:, None] * way).T)

    def outside(points, room):
        """Whether they are off the shade by so much."""
        return np.all([np.hypot(*(points - (x, y)).T) > radius + room for x, y, radius in discs], axis=0)

    for number, pin in pins:
        on_shade = not outside(np.array([pin]), 0)[0]
        best = None
        for long in (44, 58, 74, 92, 112):
            to = np.array(pin) + long * np.column_stack([np.cos(turned), -np.sin(turned)])
            fits = outside(to, 15) & (to[:, 0] > 18) & (to[:, 0] < STAGE[0] - 18) & (to[:, 1] > 18) & (to[:, 1] < STAGE[1] - 18) & ~((to[:, 0] < 500) & (to[:, 1] < 126))
            fits &= np.all([off(to, *bar) > 24 for bar in zip(bars, bars[1:])], axis=0)
            for _, start, end in placed:
                fits &= (off(to, start, end) > 16) & (np.hypot(*(to - end).T) > 27)
            for at in np.flatnonzero(fits):
                line = np.array(pin) + along * (to[at] - pin)
                if any(off(line[2:], start, end).min() < 5 for _, start, end in placed):
                    continue
                cost = long + 0.35 * abs((ways[at] - TOWARD[number] + 180) % 360 - 180) + (0 if on_shade or outside(line, 2).all() else 40)
                if best is None or cost < best[0]:
                    best = cost, tuple(to[at])
        if best:
            placed.append((number, pin, best[1]))
    return placed


def leaders(pen: Graphics, placed, lit):
    """The number of each joint on a line from it, as on the sheet under it, and a mark where the light is measured."""
    for _, pin, to in placed:
        drawn_line(pen, "#f4f2edd0", 1)
        pen.line(*pin, *to)
    for number, _, (x, y) in placed:
        pen.no_stroke()
        pen.fill(PAPER)
        pen.circle(x, y, 10.5)
        pen_on(pen, 12, INK, 700, "center")
        pen.text(f"{number}", x, y + 4.3)
    if lit:
        drawn_line(pen, WARM, 1.6)
        pen.circle(*lit, 7)
        for across, down in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            pen.line(lit[0] + 7 * across, lit[1] + 7 * down, lit[0] + 14 * across, lit[1] + 14 * down)


def struck(pen: Graphics, words: str, x: float, y: float, size: float):
    """What a number would be and is not."""
    pen_on(pen, size, ASH, 700)
    pen.text(words, x, y)
    drawn_line(pen, WARM, 2)
    pen.line(x - 4, y - 0.34 * size, x + 0.5 * size * len(words), y - 0.34 * size)


def two_axes(pen: Graphics, turn: float, roll: float):
    """A turn about y of a turn about x, as a fan at the end of each axis, and in red the one turn that they come to about an axis of its own."""
    x, y, radius = 104, 122, 76
    # The two as quaternions, one after the other: its first part says how far it turns and the rest about what.
    half = cos(turn / 2) * cos(roll / 2), cos(turn / 2) * sin(roll / 2), sin(turn / 2) * cos(roll / 2), -sin(turn / 2) * sin(roll / 2)
    whole = 2 * acos(half[0])
    own = np.array(half[1:]) / hypot(*half[1:])
    right, up = np.array([0.80, 0, -0.60]), np.array([-0.318, 0.848, -0.424])          # of the picture, in the scene
    seen = lambda at: (x + radius * float(right @ at), y - radius * float(up @ at))
    drawn_line(pen, RULE, 1)
    pen.circle(x, y, radius)
    around = np.linspace(0, tau, 61)
    pen.stroke_dasharray([4, 3])
    pen.path(Path.polygon([seen((cos(at), 0, sin(at))) for at in around]))
    for axis, turned, color, name in (((0, 1, 0), turn, INK, "y"), ((1, 0, 0), roll, ASH, "x"), (own, whole, WARM, "")):
        axis = np.array(axis, float)
        start = np.cross(axis, (0, 0, 1))
        start /= np.linalg.norm(start)
        aside, tip = np.cross(axis, start), 0.98 * axis
        ring = lambda turns: [seen(tip + 0.42 * (cos(at) * start + sin(at) * aside)) for at in turns]
        fan = ring(np.linspace(0, turned, 24))
        drawn_line(pen, RULE, 1)
        pen.path(Path.polygon(ring(around)))
        drawn_line(pen, color, 1.6)
        pen.line(x, y, *seen(1.32 * axis))
        pen.no_stroke()
        pen.fill(color + "40")
        pen.path(Path.polygon([seen(tip), *fan]))
        drawn_line(pen, color, 3)
        pen.path(Path.polygon(fan, False))
        pen_on(pen, 12, color, 700, "center")
        to_x, to_y = seen(1.46 * axis)
        pen.text(name, to_x, to_y + 4)
    for place, (name, turned, color) in enumerate((("Post, about y", turn, INK), ("Spigot, about x", roll, ASH), ("Were they about one", turn + roll, ASH), ("One turn", whole, WARM))):
        pen_on(pen, 12, color)
        pen.text(name, 246, 24 + 50 * place)
        if place == 2:
            struck(pen, drawing.signed(turned), 246, 48 + 50 * place, 25)
        else:
            pen_on(pen, 25, color, 700)
            pen.text(drawing.signed(turned), 246, 48 + 50 * place)


def adding(pen: Graphics, first: float, second: float, whole: float, names, about: str):
    """Two turns laid end to end, and in red what they come to."""
    x, y, radius = 116, 98, 84
    drawn_line(pen, RULE, 1)
    pen.circle(x, y, radius)
    for at in np.arange(0, tau, tau / 36):
        pen.line(x + (radius - 5) * cos(at), y + (radius - 5) * sin(at), x + radius * cos(at), y + radius * sin(at))
    pen.line(x, y, x + radius + 12, y)
    for start, turned, color, out in ((0, first, INK, 74), (first, second, ASH, 60), (0, whole, WARM, 42)):
        drawn_line(pen, color, 7 if color != WARM else 10)
        if abs(turned) > 0.004:
            pen.arc(x, y, out, out, min(-start, -start - turned), max(-start, -start - turned))
        end = start + turned
        drawn_line(pen, color, 1.2)
        pen.line(x, y, x + (out + 14) * cos(end), y - (out + 14) * sin(end))
    for place, (name, turned, color) in enumerate(((names[0], first, INK), (names[1], second, ASH), ("One turn", whole, WARM))):
        pen_on(pen, 12, color)
        pen.text(name, 246, 28 + 50 * place)
        pen_on(pen, 25, color, 700)
        pen.text(drawing.signed(turned), 246, 52 + 50 * place)
    pen_on(pen, 11, ASH)
    pen.text(about, 246, 178)


def section_of(pen: Graphics, pose: Pose):
    """All that the pin of the yoke reaches, cut through the post, down to where it is kept over the socket: which limit stops it at each edge, and where it is now."""
    pen.translate(112, 452)
    by = drawing.Draughtsman(pen, 0.44)
    with pen.state():
        pen.scale(440)
        pen.no_stroke()
        pen.fill(kit.PALETTE.rose)
        pen.path(linkage.section())
    outline = linkage.section().transformed(lambda x, y: (440 * x, 440 * y))
    drawing.hatched(pen, outline, WARM, 7, 0.7)
    drawn_line(pen, ASH, 0.8, (5, 4))
    for _, way in linkage.edges():
        pen.path(Path.polygon([(440 * x, -440 * y) for x, y in way], False))
    drawn_line(pen, ASH, 0.7, (12, 4, 2, 4))
    pen.line(0, -440, 0, 20)
    drawn_line(pen, INK, 1.4)
    pen.path(outline)
    pen.line(-100, 0, 440, 0)
    says = {"lower arm back": (26, 4, "left"), "upper arm up": (-22, -14, "right"),
            "elbow straight": (20, -18, "left"), "lower arm forward": (16, 6, "left")}
    limits = {"upper arm down": f"{LIMITS['upper'][0]}°", "elbow folded": f"{LIMITS['elbow'][0]}°", "lower arm back": f"{LIMITS['lower'][1]}°",
              "upper arm up": f"{LIMITS['upper'][1]}°", "elbow straight": f"{LIMITS['elbow'][1]}°", "lower arm forward": f"{LIMITS['lower'][0]}°"}
    for name, way in linkage.edges():
        x, y = way[54 if name == "upper arm down" else 30]         # the middle, or what is left of it over the socket
        at_x, at_y = 440 * x, -440 * y
        # Two of them stand to the left of the post, where the lamp does not come.
        across, down, align = says[name] if name in says else (-18 - at_x, {"elbow folded": -162, "upper arm down": -104}[name] - at_y, "right")
        drawn_line(pen, INK, 0.7)
        pen.line(at_x, at_y, at_x + across, at_y + down)
        if name == "lower arm back":            # that stands on the hatching
            pen.no_stroke()
            pen.fill(PAPER)
            pen.rect(at_x + across, at_y + down - 9, 92, 29)
        for turned, words, weight in ((0, name[0].upper() + name[1:], 700), (13, limits[name].replace("-", "−"), 400)):
            pen_on(pen, 11, INK, weight, align)
            pen.text(words, at_x + across + (4 if align == "left" else -4), at_y + down + 3 + turned)
    drawn_line(pen, ASH, 0.6)
    pen.line(310, -44, 404, -44)
    by.measured((890, 0), (890, 100), 0, "")
    pen_on(pen, 11, INK, 700)
    pen.text("100", 400, -18)
    pen_on(pen, 11, ASH)
    pen.text("mouth of the socket", 322, 16)
    drawing.elevation(drawing.Draughtsman(pen, 0.44, paper=PAPER, weight=0.8), pose._replace(spigot=0.0), springs=False)
    x, y = by.at(*drawing.joints(pose)["yoke"])
    pen.no_stroke()
    pen.fill(WARM)
    pen.circle(x, y, 5.5)


def lit_from(foot) -> tuple[Path, float]:
    """All of the sheet that a lamp lights from there, right and down from its middle in metres, and what share of the sheet that is.

    Each line across has one stretch of it, whose two ends are looked for between places where the joints reach and where they do not.
    """
    wide, high = SHEET
    lefts, rights = [], []
    short = lambda u, v: linkage.spare(lighting(u, v, foot))

    def end(inside: float, outside: float, v: float) -> float:
        for _ in range(12):
            middle = (inside + outside) / 2
            inside, outside = (middle, outside) if short(middle, v) >= 0 else (inside, middle)
        return inside
    for v in np.linspace(-high / 2, high / 2, 241):
        places = np.linspace(-wide / 2, wide / 2, 33)
        inside = np.flatnonzero([short(u, v) >= 0 for u in places])
        if len(inside):
            first, last = inside[0], inside[-1]
            lefts.append((places[0] if first == 0 else end(places[first], places[first - 1], v), v))
            rights.append((places[-1] if last == 32 else end(places[last], places[last + 1], v), v))
    return Path.polygon([*lefts, *rights[::-1]]), sum(right - left for (left, _), (right, _) in zip(lefts, rights)) / 241 / wide


def plan_of(pen: Graphics, reached: dict[str, tuple[Path, float]], spot, holder: str, name: str):
    """The sheet from above: what of it the lamp lights from one socket, that socket, and the way that the light takes."""
    scale, (wide, high) = 268, SHEET
    pen.translate(170, 106 if name == "clamp" else 152)
    pen.no_stroke()
    pen.fill("#fbfaf6")
    pen.rect(-scale * wide / 2, -scale * high / 2, scale * wide, scale * high)
    outline = reached[name][0].transformed(lambda x, y: (scale * x, scale * y))
    pen.fill(kit.PALETTE.rose)
    pen.path(outline)
    drawn_line(pen, WARM, 1)
    pen.path(outline)
    drawn_line(pen, INK, 1.2)
    pen.rect(-scale * wide / 2, -scale * high / 2, scale * wide, scale * high)
    drawn_line(pen, WARM, 1.2, (4, 3))
    pen.path(Path.polygon([(scale * u, scale * v) for u, v in (READ[name](share) for share in np.linspace(0, 1, 90))], False))
    foot, _ = SOCKETS[name]
    x, y = scale * (foot[0] - linkage.MIDDLE[0]), scale * (foot[2] - linkage.MIDDLE[1])
    drawn_line(pen, INK, 1.2)
    pen.fill(PAPER)
    pen.circle(x, y, 6)
    pen.circle(x, y, 2)
    if holder == name:
        drawn_line(pen, INK, 2.2)
        pen.line(x, y, scale * (spot[0] + HELD_OFF[0]), scale * (spot[1] + HELD_OFF[2]))
        pen.no_stroke()
        pen.fill(WARM)
        pen.circle(scale * spot[0], scale * spot[1], 5)


def pulling(pen: Graphics, pose: Pose):
    """The upper arm as a lever: the weight at its end and the spring to the horn over its pin, both to one scale, and how far off the pin each goes by."""
    lean, scale, newton = pose.upper, 0.6, 2.2
    pen.translate(92, 100)
    by = drawing.Draughtsman(pen, scale, paper=PAPER)
    end = LENGTH * cos(lean), LENGTH * sin(lean)
    hook = HOOK * cos(lean), HOOK * sin(lean)
    at = lambda x, y: (1000 * scale * x, -1000 * scale * y)
    long, arm_of = float(linkage.stretched(lean)), float(linkage.lever(lean))
    away = -hook[0] / long, (HORN - hook[1]) / long
    drawn_line(pen, RULE, 1, (5, 4))
    pen.line(*at(end[0], 0.02), *at(*end))
    by.part(drawing.shapes.xywh(-7, -7, 1000 * LENGTH + 14, 14, corner_radius=6), (0, 0), lean, 1.4)
    drawn_line(pen, INK, 1.4)
    pen.line(*at(0, 0), *at(0, HORN))

    def arrow(x, y, way, force, color):
        """A pull from a place, as long as it is strong."""
        ahead, long = (way[0], -way[1]), newton * force
        neck = max(long - 9, 0)
        drawn_line(pen, color, 2.6)
        pen.line(x, y, x + neck * ahead[0], y + neck * ahead[1])
        pen.no_stroke()
        pen.fill(color)
        pen.polygon([(x + long * ahead[0], y + long * ahead[1]), *((x + neck * ahead[0] - side * 5 * ahead[1], y + neck * ahead[1] + side * 5 * ahead[0]) for side in (-1, 1))])
    weight, pull = UPPER.level / LENGTH, UPPER.stiffness * long
    x, y = at(*end)
    arrow(x, y, (0, -1), weight, INK)
    arrow(*at(*hook), away, pull, WARM)
    for place in ((0, 0), (0, HORN), hook, end):
        by.pin((1000 * place[0], 1000 * place[1]), 5)
    # The two levers: from the pin, square to each pull.
    foot = (away[1] * arm_of, -away[0] * arm_of)
    drawn_line(pen, WARM, 1)
    pen.line(*at(0, 0), *at(*foot))
    drawn_line(pen, INK, 1)
    pen.line(0, 0, *at(end[0], 0))
    pen_on(pen, 12, INK, 700, "right")
    pen.text(f"{1000 * end[0]:.0f} mm", at(end[0], 0)[0] - 8, -6)
    pen_on(pen, 12, INK, 700, "left")
    pen.text(f"{weight:.1f} N", x + 13, y + 9)
    pen_on(pen, 12, WARM, 700, "left")
    x, y = at(hook[0] / 2, (HORN + hook[1]) / 2)
    pen.text(f"{pull:.0f} N, {1000 * arm_of:.0f} mm off the pin", x + 16, min(y - 12, -22))
    pen_on(pen, 11, ASH, 400, "right")
    pen.text("horn", -12, -1000 * scale * HORN + 4)
    pen.text("pin", -12, 4)


@sketch(size=(1440, 6440), capture_at=2.6, pixel_ratio=2)
def arms():
    time = use_time()
    aside = signal((0.0, 0.0))                  # how far a pointer has the light from its way
    now = computed(lambda: moment(time()))
    holder = computed(lambda: now().holder)
    both = computed(lambda: posed(time(), aside()))
    pose, spot = computed(lambda: both()[0]), computed(lambda: both()[1])
    own_post = computed(lambda: pose().post - SOCKETS[holder()][1])

    # One lamp. What holds it is a matter of which of three groups it stands in, and it is told a turn of its own in that.
    made = lamp(pose, yaw=own_post, lit=LUMENS)
    given = lambda name: given_to(name, holder, made.whole)
    other = computed(lambda: CLAMP if holder() == "bracket" else BRACKET)
    sheet = computed(lambda: texture(drawing.sheet(pose(), lighting(*spot(), other()), own_post()), density=2.4))
    paper, table = board(sheet)
    space = kit.studio(
        table, clamp(given("clamp")), bracket(given("bracket")), group(given("hand"), position=computed(lambda: now().foot)),
        room(texture(drawing.blueprint(), density=2)), camera(computed(lambda: seen_from(time())[0]), computed(lambda: seen_from(time())[1]), fov="31deg"),
        panels=PANELS, reach=0.6, target=(0, 0.2, 0), ground="#6a665f", exposure=EXPOSURE,
        environment=kit.studio_surroundings(PANELS, ground="#6a665f", specular=1.1, diffuse=0.7), width=STAGE[0], height=STAGE[1])

    # What the scene is asked, which says where a point of each part is and not how the part is turned.
    pins, lit = signal([]), signal(None)
    stood = signal(None)                        # for each part, how far it is off upright in the scene, and an arm off the level
    bulb = signal(None)
    miss = signal((0.0, 0.0))
    over_it = canvas(lambda pen: leaders(pen, pins(), lit()), position="absolute", inset=0)
    before = [None]

    @use_frame
    def ask(frame: Frame):
        met = space.raycast(frame.pointer.x, frame.pointer.y) if frame.pointer.inside else []
        there = next((hit for hit in met if hit.body is paper), None)
        way, old = (0.0, 0.0), aside.peek()
        if there is not None:
            u, v = linkage.met(there.point, (0, -1, 0))
            way = u - now().spot[0], v - now().spot[1]
        share = 1 - 0.02 ** min(frame.delta, 0.1)
        moved = tuple(start + (end - start) * share for start, end in zip(old, way))
        if max(map(abs, moved)) > 1e-5 or old != (0.0, 0.0):
            aside.set(moved if max(map(abs, moved)) > 1e-5 else (0.0, 0.0))
        changed, before[0] = before[0] not in (None, holder()), holder()
        if changed:                             # what has just been given to another holder has not been laid out there yet
            return
        # An arm is asked where its two pins are. The rest are asked how they stand, which is where four of their points are.
        leaning = lambda start, end: asin((end.to_global()[1] - start.to_global()[1]) / LENGTH)
        off = lambda part: acos(max(-1, min(1, stands(part).up[1])))
        stood.set({"post": off(made.whole), "lower": abs(leaning(made.lower, made.elbow)), "elbow": off(made.elbow), "upper": abs(leaning(made.upper, made.wrist)),
                   "wrist": off(made.wrist), "spigot": off(made.spigot), "shade": off(made.shade)})

        def seen(point):
            at = space.project(point)
            return over_it.to_local(at.x, at.y)

        places = [(1, made.whole, (0, 0, 0)), (2, made.lower, (0, 0, 0)), (3, made.elbow, linkage.BESIDE[0] + (0,)), (4, made.elbow, (0, 0, 0)),
                  (5, made.wrist, (0, 0, 0)), (6, made.spigot, (-0.03, 0, 0)), (7, made.shade, (0, 0, 0))]
        bars = [seen(part.to_global()) for part in (made.whole, made.lower, made.elbow, made.wrist, made.spigot)]
        discs = []
        for y, radius in ((0.082, 0.021), (0.03, 0.034), (-0.03, 0.050), (-0.064, 0.063), (-0.1, 0.088)):
            middle = seen(made.shade.to_global((0, y, 0)))
            discs.append((*middle, max(dist(middle, seen(made.shade.to_global(at))) for at in ((radius, y, 0), (-radius, y, 0), (0, y, radius), (0, y, -radius)))))
        pins.set(numbered([(number, seen(part.to_global(place))) for number, part, place in places], bars, discs))
        lit.set(seen(linkage.on_paper(*spot())))
        # Where the bulb is to be is reckoned from what is to be lit and from nothing of the pose, so that this tries the turns as well.
        at, socket = made.shade.to_global((0, -BULB, 0)), min(dist(made.whole.to_global(), at) for at in (CLAMP, BRACKET))
        bulb.set(at)
        miss.set((1000 * dist(at, wanted(*spot())), 1000 * socket))

    return page(box(space, over_it, *said_over(time, spot, holder, bulb), position="relative", flex="none", width=STAGE[0], height=STAGE[1], overflow="hidden"),
                time, pose, own_post, spot, holder, stood, miss)


def said_over(time, spot, holder, bulb):
    """What is live, over the picture: the second, where the light is, how strong, and what holds the lamp."""
    words = {"clamp": "The clamp holds the lamp", "bracket": "The bracket holds the lamp", "hand": "It is led across. The light stays"}

    def millimetres(length):
        return f"{round(1000 * length) or 0} mm".replace("-", "−")

    def strength():
        return f"{linkage.lux(LUMENS, bulb(), linkage.on_paper(*spot())):,.0f} lux" if bulb() else "–"

    cells = [("Second", computed(lambda: f"{time() % ROUND:.1f}")), ("Right of the middle", computed(lambda: millimetres(spot()[0]))),
             ("Down from it", computed(lambda: millimetres(spot()[1]))), ("On the paper", computed(strength))]
    yield box(text(computed(lambda: words[holder()]), font_size=22, font_weight=700, color=PAPER, letter_spacing="-0.01em"),
              row(*(box(text(name, font_size=11, color="#c9c4b8"), text(said, font_size=17, font_weight=700, color=PAPER, font_variant_numeric="tabular-nums"), width=112)
                    for name, said in cells), gap=4), position="absolute", left=22, top=18, gap=10)
    yield text("The sheet is drawn anew in every frame, by the turns of the lamp that lights it.", position="absolute", left=22, bottom=16, width=250, font_size=12, color="#e2ded2")


def picture(drawn, width, height, **said):
    return image(drawn, width=width, height=height, **said)


def nested(pictures, own_post, pose, stood):
    """Who holds whom, as frames: each part is a frame with the next one in it."""
    about = ("the board", "y, upright", "z, level", "z, the other way", "z, level", "z, the other way", "x, its own length", "z, in the yoke", "nothing")
    names = ("Clamp", *drawing.NAMES, "Bulb")
    keys = (None, "post", "lower", "elbow", "upper", "wrist", "spigot", "shade", None)
    turned = computed(lambda: (CLAMP_TURN, *drawing.turns(pose(), own_post()), None))

    def answered(key):
        """What the scene says of a part. An arm is measured as it is told, from the level, and the rest from upright."""
        return f"{degrees(stood()[key]):.1f}° off {'level' if key in ('lower', 'upper') else 'upright'}" if stood() else "–"

    inner = None
    for at in reversed(range(9)):
        plate, key = names[at].endswith("plate"), keys[at]
        color = WARM if plate else INK
        column = box(
            row(text(f"{at}", font_size=12, font_weight=700, color=ASH), text(names[at], font_size=13, font_weight=700), gap=6),
            picture(pictures[at], 136, 109),
            text(f"on {about[at]}" if at == 0 else f"about {about[at]}" if at < 8 else "turns about nothing", font_size=11, color=ASH),
            text(computed(lambda at=at: "" if turned()[at] is None else drawing.signed(turned()[at])), font_size=23, font_weight=700, color=color, font_variant_numeric="tabular-nums",
                 letter_spacing="-0.02em", height=28),
            text(computed(lambda key=key: answered(key) if key else "stands upright" if key is None and at == 0 else "")
                 if at < 8 else "goes where all of these go", font_size=11, color=color if plate else INK, font_variant_numeric="tabular-nums"),
            width=136, gap=5, flex="none")
        inner = row(column, inner, align_items="stretch", gap=5, border=f"1px solid {INK if not plate else WARM}", padding="6px 4px 6px 5px", background=PAPER)
    return inner


def walking():
    """The whole way across in a few of its stages, and the way of the foot as it is led."""
    stages = [(lighting(*READ["clamp"](1), led(share)), led(share)) for share in (0, 0.2, 0.36, 0.5, 0.64, 0.8, 1)]
    return studies.walked(stages, [led(share) for share in np.linspace(0, 1, 60)])


def held_up(pose) -> list[tuple[str, ...]]:
    """What each arm carries and what pulls it up, at the lean that it has now."""
    rows = []
    for name, load, lean in (("Upper", UPPER, pose().upper), ("Lower", LOWER, pose().lower)):
        long, off = float(linkage.stretched(lean)), float(linkage.lever(lean))
        weight, across = load.level / LENGTH, LENGTH * cos(lean)
        rows.append((name, drawing.signed(lean), f"{weight / linkage.GRAVITY:.2f} kg", f"{weight:.1f} N × {1000 * across:.0f} mm", f"{weight * across:.2f} Nm",
                     f"{load.stiffness / 2:.0f} N/m", f"{1000 * long:.0f} mm", f"{load.stiffness * long:.1f} N × {1000 * off:.1f} mm", f"{float(load.pull(lean)):.2f} Nm"))
    return [tuple(cell.replace("-", "−") for cell in row_) for row_ in rows]


def page(stage, time, pose, own_post, spot, holder, stood, miss):
    start = lighting(*READ["clamp"](1), CLAMP)
    finish = lighting(*READ["clamp"](1), BRACKET)
    parts = studies.parts()
    rods = studies.taken(446, 340, [lambda: studies.leaning(True), lambda: studies.leaning(False)])
    heads = studies.taken(446, 320, [lambda: studies.head(True), lambda: studies.head(False)])
    joints = studies.added()
    reached = studies.taken(560, 460, [studies.reached])[0]
    fallen = studies.taken(440, 300, [lambda said=said: studies.dropped(said) for said in studies.DROPS])
    walk = studies.taken(900, 440, [walking])[0]
    handed = studies.handed(start, finish)
    ends, taken = studies.ends(lambda: drawing.sheet(start, None, start.post - CLAMP_TURN))
    crossed = studies.crossing()
    area_, volume = linkage.swept()
    lit = {name: lit_from(SOCKETS[name][0]) for name in ("clamp", "bracket")}
    apart = degrees(acos(min(1, sum(a * b for a, b in zip(*(np.array((x, -1, z)) / hypot(x, 1, z) for x, z in map(studies.lands, (True, False))))))))
    wide = 420 * dist(studies.lands(True), studies.lands(False))
    leans = np.radians(np.linspace(*LIMITS["upper"], 80))
    steep = np.radians(np.linspace(*LIMITS["lower"], 60))
    along = lambda leans, moment: [(degrees(lean), float(moment(lean))) for lean in leans]
    marked = computed(lambda: degrees(pose().upper))
    springs = {free: UPPER.pull(leans, free / 1000) - UPPER.weight(leans) for free in (0, 20, 40)}
    caption = lambda words: text(words, classes="caption")

    told_of = [
        ("In the clamp", "clamp(lamp)", "The ring is where the light is to stay."),
        ("Given as it is", "bracket(lamp)", "It keeps its own turns, and not its place. Pale is where it was."),
        ("And its place", "position=bracket.to_local(foot)", "The foot is where it was, and turned as the bracket is."),
        ("And its turn", "rotation=(0, scene − bracket, 0)", "The light has not moved. Nor has the foot, which hangs in the air."),
        ("Led", "solve(head, aim, bracket)", "The foot is in the socket, and all five turns are others."),
    ]
    return kit.stage(
        stage,
        kit.section("Who holds whom", nested(parts, own_post, pose, stood),
                    note="A frame stands in the frame of what holds it. The large number is what a part is told, the last line what the scene answers of it.",
                    code="group(*held, position=…, rotation=…)"),
        kit.columns(
            kit.section("What the second rod does", kit.comparison(
                kit.figure(picture(rods[0], "100%", 340), label="With it", code="rotation=(0, 0, −lean)",
                           caption="A plate is turned back by what its arm leans. The arms go to and fro and the shade hangs as it hung."),
                kit.figure(picture(rods[1], "100%", 340), label="Without", code="rotation=(0, 0, 0)",
                           caption="The same leans and no rod. What a plate holds takes them all, so the upper arm leans by both and so does the shade."), columns=2),
                note="Bar, rod and two plates are a parallelogram."),
            kit.section("Turns add about one pin", canvas(lambda pen: adding(pen, pose().lower, -pose().lower, 0.0, ("Lower arm", "Elbow plate"), "both about one z"), height=196),
                        kit.section("And not about two", canvas(lambda pen: two_axes(pen, radians(35), radians(40)), height=216), minor=True)),
            spans=(8, 4)),
        kit.section("What each holder adds", kit.comparison(
            *(kit.figure(picture(drawn, "100%", 300), label=name, code=code, caption=says) for drawn, (name, code, says) in zip(joints, (
                ("The post", "rotation=(0, turn, 0)", "All of it goes round. Nothing in it is told so."),
                ("The lower arm", "rotation=(0, 0, lean)", "The upper arm keeps its lean, and goes along an arc of radius 420 mm."),
                ("The upper arm", "rotation=(0, 0, lean)", "The same arc from another middle. The lower arm does not know."),
                ("The spigot", "rotation=(roll, 0, 0)", "Only what it holds: a shade, a bulb and a light. The bulb hardly moves, so red is where the light goes.")))), columns=4),
            note="One joint is turned and the rest are held. Red is the way of the bulb, and for the post that way on the ground."),
        kit.columns(
            kit.section("Three holders", kit.figure(picture(heads[0], "100%", 320), code="group(group(group(shade)))",
                                                    caption="Tilted 30° in the yoke, that rolled 40° in the wrist, and that turned 35° by the post. Each turn is about an axis that goes with what holds it.")),
            kit.section("Or one that is told all three", kit.figure(picture(heads[1], "100%", 320), code="rotation=(roll, turn, tilt)",
                                                    caption="The same three numbers about three axes that stay. They are not the same turn.")),
            kit.section("So it lights another place", kit.numeral(f"{wide:.0f}", "mm", caption=f"between the middles of the two pools, from a bulb 420 mm up. The two ways are {apart:.1f}° apart. "
                        "A joint is a holder because its axis is something: a pin, which goes where the arm goes."),
                        caption("The dot is where the lamp shines, the ring where the other one does."),
                        kit.listing("group(", "    group(", "        group(shade, rotation=(0, 0, tilt)),", "        rotation=(roll, 0, 0)),", "    rotation=(0, turn, 0))", "",
                                    "group(shade, rotation=(roll, turn, tilt))", marked=("group",), font_size=11)),
            spans=(4, 4, 4)),
        kit.columns(
            kit.section("All that it reaches", kit.figure(picture(reached, "100%", 440), caption=f"With the pin of its yoke, as a body with a piece taken out. It is {volume:.2f} m³ for a lamp of "
                        f"{linkage.HEAD + linkage.HIGH_ARM + linkage.LOW_ARM + linkage.ELBOW:.1f} kg. In the middle is a core that no pose gets to.")),
            kit.section("The cut, by what stops it", canvas(lambda pen: section_of(pen, pose()), height=480),
                        caption(f"{area_:.2f} m². Every edge is a joint at its limit but the lowest, which is chosen: the shade hangs {-1000 * FOOT:.0f} mm under its pin, and at 100 mm over the socket it clears the board. Dashed is what the joints alone would allow.")),
            kit.section("What of the sheet", *(
                kit.figure(canvas(lambda pen, name=name: plan_of(pen, lit, spot(), holder(), name), height=192 if name == "clamp" else 238),
                           label=f"From the {name}", caption=f"{100 * lit[name][1]:.0f}% of it" + (", with the head held 360 mm over it, as here. The bar ends at the head, and the dot is what that lights." if name == "clamp" else ", held so. A shade that is tilted lights more.")) for name in ("clamp", "bracket"))),
            spans=(4, 5, 3)),
        kit.section("What holds it up", kit.columns(
            kit.figure(canvas(lambda pen: pulling(pen, pose()), height=348), label="The upper arm, now, with both pulls to one scale",
                       caption=f"The springs pull hard on a short lever and the weight lightly on a long one. Their moment is stiffness × length × lever, and their lever is {1000 * HORN:.0f} × {1000 * HOOK:.0f} × cos lean "
                               "over that same length. So the length cancels, and what is left goes by the cosine of the lean, as the weight does."),
            kit.figure(kit.chart(along(leans, UPPER.pull),
                                 line(along(steep, LOWER.weight), stroke=kit.PALETTE.sky + "70", stroke_width=9), line(along(steep, LOWER.pull), stroke=WARM),
                                 line(along(leans, UPPER.weight), stroke=kit.PALETTE.sky + "70", stroke_width=9), line(along(leans, UPPER.pull), stroke=WARM),
                                 computed(lambda: dots([(degrees(pose().upper), float(UPPER.pull(pose().upper))), (degrees(pose().lower), float(LOWER.pull(pose().lower)))], fill=WARM, radius=5)),
                                 label("Upper arm", -50, 3.0, color=INK), label("Lower arm", 88, 3.0, color=INK), label("wide: the weight", -40, -0.8, color=ASH), label("red: the springs", -40, -1.35, color=WARM),
                                 x=(-75, 125), y=(-2.8, 4), marked=True, height=316,
                                 x_ticks={-75: "−75°", -30: "−30°", 0: "level", 35: "35°", 90: "upright", 125: "125°"}, y_ticks={-2: "−2", 0: "0", 2: "2", 4: "4 Nm"}),
                       label="About its pin, each arm", caption="Two lines each, one on the other. Past upright the lower arm would fall the other way, and there its springs pull the other way."),
            kit.figure(kit.chart(
                *(line([(degrees(lean), float(left)) for lean, left in zip(leans, over_)], stroke=color) for over_, color in zip(springs.values(), (WARM, INK, ASH))),
                area([(-75, -FRICTION), (60, -FRICTION)], base=FRICTION, fill=CELL + "a0"),
                *(label(f"{free} mm", 58, float(springs[free][-1]), text_align="right", offset=(0, dy), color=color) for free, color, dy in ((0, WARM, -10), (20, INK, 16), (40, ASH, 30))),
                label("friction holds this much", 0, 0, text_align="left", offset=(0, 12), color=ASH),
                x=(-75, 60), y=(-1.2, 0.4), at=marked, height=316, x_ticks={-75: "−75°", -30: "−30°", 0: "level", 30: "30°", 60: "60°"}, y_ticks={-1: "−1", -0.5: "−0.5", 0: "0 Nm"}),
                label="What is left over, by how long a spring is at rest", caption="A coil has a length at which it pulls nothing. Wound with none to spare, it balances everywhere."),
            spans=(4, 4, 4)),
            kit.columns(kit.table(computed(lambda: held_up(pose)), heads=("Arm", "leans", "carries", "weight × its lever", "comes to", "each of two springs", "is long", "both pull × their lever", "comes to")),
                        caption("The plates stay level, so an arm hands down a weight and no turn. Neither row asks how the other arm leans."), spans=(9, 3)),
            kit.comparison(*(kit.figure(picture(drawn, "100%", 300), label=name, code=code, caption=says) for drawn, (name, code, says) in zip(fallen, (
                ("As it was made", "let_go(UPPER, 8°)", "A hand leaves it and it stays."),
                ("100 g on its cap", "more=0.1", "It is more than friction holds, so it sinks to where the weight has less of a lever."),
                ("Springs 20 mm slack", "free=0.02", "It sinks as well, with nothing on it.")))), columns=3),
            note="Each lamp was let go of at 8° over the level. The weights and the friction are this drawing's own, and no maker's."),
        kit.section("Given from one holder to another", kit.columns(
            kit.figure(picture(walk, "100%", 440), caption="It is lifted 70 mm out of the clamp and let down into the bracket. Pale is the way between. Where it can reach at all, its limits leave one set of turns that keeps the head still."),
            box(kit.numeral(computed(lambda: f"{miss()[0]:.1f}"), "mm", label="The light from its place, now", caption="The scene is asked for the bulb in every frame. Where it should be is reckoned from the mark on the paper alone."),
                kit.numeral(computed(lambda: f"{miss()[1]:.0f}"), "mm", label="The foot from the nearer socket", minor=True),
                kit.table([(name, drawing.signed(a), drawing.signed(b)) for name, a, b in zip(
                    ("Post", "Lower arm", "Upper arm", "Spigot", "Shade"), (start.post - CLAMP_TURN, *start[1:]), (finish.post - BRACKET_TURN, *finish[1:]))],
                    heads=("One light, one place", "clamp", "bracket")), gap=18), spans=(8, 4)),
            kit.comparison(*(kit.figure(picture(drawn, "100%", 194), label=name, code=code, caption=f"{away:,.0f} mm off. {says}" if away > 0.5 else says)
                             for (drawn, (away, _)), (name, code, says) in zip(handed, told_of)), columns=5),
            note="A holder is a space of its own, so to change holders is to change what every number means."),
        kit.section("Anything at the end", kit.comparison(
            *(kit.figure(picture(drawn, "100%", 262), code=code, caption=says) for drawn, code, says in zip(ends, (*(f"arm(HIGH, lean, {name})" for name in list(studies.ENDS)[:3]), "transmission=1, thickness=0.16"), (
                "It lights.", "It takes. The camera of the scene stands in it.", "It marks: a circle of 200 mm, from a foot that stands.", "It enlarges. A lens of 26 mm would not: it is told that it is as thick as it stands off the paper."))),
            box(kit.figure(picture(taken[0], "100%", 118, object_fit="cover"), caption="What the camera takes from there."),
                kit.figure(picture(taken[1], "100%", 118, object_fit="cover"), caption="A row of the table, through the glass."), gap=10), columns=5),
            note="The arm is not told what it holds."),
        kit.columns(
            kit.section("What a holder says, by what it holds", crossing(crossed), code="group(thing, …)"),
            kit.section("The arm", kit.listing(*kit.source(arm).splitlines(), marked=("*held", "-lean", "lean"), font_size=11),
                        caption("In red are the two things it is told: how far it leans, and what it holds. It is used twice, and once within itself."),
                        kit.section("Its joints", kit.table(computed(lambda: [
                            (name, axis, f"{low}…{high}°".replace("-", "−"), drawing.signed(turned)) for name, axis, (low, high), turned in (
                                ("Post", "y", (-170, 170), own_post()), ("Lower arm", "z", LIMITS["lower"], pose().lower), ("Upper arm", "z", LIMITS["upper"], pose().upper),
                                ("Elbow, open", "z", LIMITS["elbow"], pose().elbow), ("Spigot", "x", LIMITS["spigot"], pose().spigot), ("Shade", "z", LIMITS["shade"], pose().shade))]),
                            heads=("Joint", "about", "goes", "now")), minor=True),
                        kit.section("Its holder", kit.listing(*kit.source(given_to).splitlines(), marked=("lamp", "None"), font_size=11),
                                    caption("Three holders are asked at once, and the lamp stands in the one that is meant. Nothing of it is made again."), minor=True),
                        kit.section("What the scene does not say", *map(caption, (
                            "Which way a thing is turned. It says where a point of it is, so the last lines of the frames above are had from the two pins of an arm and from four points of any other part. Nor does a group say what it holds.",
                            "How wide a light is under a holder with a scale. The light keeps its size, which the ground mirrors, while the outline round it is made larger.",
                            "That what is mirrored is turned inside out. It is drawn from within, darker, as in the last row but one.")), minor=True)),
            spans=(8, 4)),
        title="Arms that hold arms", subtitle="One thing held by another, nine deep. Metres and degrees.",
        footer="sigil.world.group", stylesheet=[kit.STYLESHEET])


def crossing(crossed):
    names = {"camera": "camera, that sees it"}
    wide = {(said, kind): "as wide as before" for said in ("scale=1.5", "scale=(1.8, 1, 1)") for kind in ("spot_light", "rect_light")}
    wrong = {**wide, **{("scale=(-1, 1, 1)", kind): "drawn from its inside" for kind in ("cuboid", "cuboid, turned")}}
    noted = {("scale=(1.8, 1, 1)", "cuboid, turned"): "sheared", ("scale=(-1, 1, 1)", "camera"): "moved, not mirrored", ("visible=False", "camera"): "sees all the same"}

    def cell(said, kind):
        words, any_ = (said, kind) in wrong, any(at == said for at, _ in {**wrong, **noted})
        return box(picture(crossed[said, kind], 140, 92, outline=f"2px solid {WARM}" if words else None),
                   text(wrong.get((said, kind)) or noted.get((said, kind), ""), font_size=11, height=15, color=WARM if words else ASH) if any_ else None, gap=4)
    return box(
        row(text("", width=150), *(text(names.get(kind, kind), font_size=11, font_family=kit.MONO, width=140) for kind in studies.HELD), gap=8),
        *(row(text(said, font_size=10.5, font_family=kit.MONO, width=150), *(cell(said, kind) for kind in studies.HELD), gap=8, align_items="center") for said in studies.SAID),
        text("The first row is the thing by itself. Framed in red is what does not follow its holder. The pale outline stands in the group with the rect_light and was made as wide, "
             "and the ground mirrors the light itself. The last column is one scene, seen by a camera that is held.", classes="caption"), gap=5)
