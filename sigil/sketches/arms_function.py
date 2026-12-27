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
  PANELS, LUMENS, EXPOSURE, EYE: the light in the room, that of the lamp, and how the picture is taken.
"""

from math import acos, asin, cos, degrees, dist, hypot, sin, tau
from typing import NamedTuple

import numpy as np

from arms_function import drawing, linkage, studies
from arms_function.bench import BRACKET, BRACKET_TURN, CLAMP, CLAMP_TURN, PANELS, board, bracket, clamp, room
from arms_function.lamp import arm, lamp
from arms_function.linkage import BULB, FRICTION, HOOK, HORN, LENGTH, LIMITS, SHEET, UPPER, Pose, solve, stands, within
from sigil import Frame, Graphics, Path, kit, sketch, use_frame, use_time
from sigil.elements import box, canvas, image, row, text
from sigil.plot import area, label, line
from sigil.signals import computed, signal
from sigil.world import camera, group, texture

STAGE = 1360, 800
LUMENS, EXPOSURE = 900, 4.6
EYE = {"position": (0.60, 0.88, 1.66), "target": (-0.02, 0.268, -0.06), "fov": "31deg"}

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


def over(u: float, v: float) -> tuple[float, float, float]:
    """Where the head is held to light a place of the sheet."""
    return tuple(at + off for at, off in zip(linkage.on_paper(u, v), HELD_OFF))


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


def leaders(pen: Graphics, pins, lit):
    """The number of each joint on a line from it, as on the sheet under it, and a mark where the light is measured."""
    offs = {1: (-46, 30), 2: (-52, -14), 3: (-54, 4), 4: (28, -40), 5: (-8, 58), 6: (54, -34), 7: (64, 22)}
    for number, (x, y) in pins:
        across, down = offs[number]
        drawn_line(pen, "#f4f2edd0", 1)
        pen.line(x, y, x + across, y + down)
        pen.no_stroke()
        pen.fill(PAPER)
        pen.circle(x + across, y + down, 10.5)
        pen_on(pen, 12, INK, 700, "center")
        pen.text(f"{number}", x + across, y + down + 4.3)
    if lit:
        drawn_line(pen, WARM, 1.6)
        pen.circle(*lit, 7)
        for across, down in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            pen.line(lit[0] + 7 * across, lit[1] + 7 * down, lit[0] + 14 * across, lit[1] + 14 * down)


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
    """All that the pin of the yoke reaches, cut through the post: which limit stops it at each edge, and where it is now."""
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
    drawing.elevation(drawing.Draughtsman(pen, 0.44, paper=PAPER, weight=0.8), pose._replace(spigot=0.0), springs=False)
    x, y = by.at(*drawing.joints(pose)["yoke"])
    pen.no_stroke()
    pen.fill(WARM)
    pen.circle(x, y, 5.5)
    says = {"upper arm down": (-14, -8, "right"), "elbow folded": (-14, 6, "right"), "lower arm back": (26, 4, "left"), "upper arm up": (-22, -14, "right"),
            "elbow straight": (20, -18, "left"), "lower arm forward": (16, 6, "left")}
    limits = {"upper arm down": f"{LIMITS['upper'][0]}°", "elbow folded": f"{LIMITS['elbow'][0]}°", "lower arm back": f"{LIMITS['lower'][1]}°",
              "upper arm up": f"{LIMITS['upper'][1]}°", "elbow straight": f"{LIMITS['elbow'][1]}°", "lower arm forward": f"{LIMITS['lower'][0]}°"}
    for name, way in linkage.edges():
        (at_x, at_y), (across, down, align) = way[len(way) // 2], says[name]
        at_x, at_y = 440 * at_x, -440 * at_y
        drawn_line(pen, INK, 0.7)
        pen.line(at_x, at_y, at_x + across, at_y + down)
        if name == "lower arm back":            # that stands on the hatching
            pen.no_stroke()
            pen.fill(PAPER)
            pen.rect(at_x + across, at_y + down - 9, 92, 29)
        for turned, words, weight in ((0, name[0].upper() + name[1:], 700), (13, limits[name].replace("-", "−"), 400)):
            pen_on(pen, 11, INK, weight, align)
            pen.text(words, at_x + across + (4 if align == "left" else -4), at_y + down + 3 + turned)
    pen_on(pen, 11, ASH)
    pen.text("The bench", 356, 16)


def plan_of(pen: Graphics, reached: dict[str, np.ndarray], spot, holder: str, name: str):
    """The sheet from above: what of it the lamp lights from one socket, that socket, and the way that the light takes."""
    scale, (wide, high) = 268, SHEET
    pen.translate(170, 106 if name == "clamp" else 152)
    mask = reached[name]
    rows, across = mask.shape
    size = scale * wide / across, scale * high / rows
    pen.no_stroke()
    pen.fill("#fbfaf6")
    pen.rect(-scale * wide / 2, -scale * high / 2, scale * wide, scale * high)
    pen.fill(kit.PALETTE.rose)
    for down in range(rows):
        edges = np.flatnonzero(np.diff(np.concatenate([[0], mask[down].astype(int), [0]])))
        for start, end in zip(edges[::2], edges[1::2]):
            pen.rect(-scale * wide / 2 + start * size[0], -scale * high / 2 + down * size[1], (end - start) * size[0], size[1] + 0.3)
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
    """The upper arm as a lever: the weight at its end, the spring to the horn over its pin, and what each comes to about that."""
    lean, scale = pose.upper, 0.64
    pen.translate(76, 96)
    by = drawing.Draughtsman(pen, scale, paper=PAPER)
    end = LENGTH * cos(lean), LENGTH * sin(lean)
    hook = HOOK * cos(lean), HOOK * sin(lean)
    at = lambda x, y: (1000 * scale * x, -1000 * scale * y)
    drawn_line(pen, RULE, 1, (5, 4))
    pen.line(0, 0, 420, 0)
    by.part(drawing.shapes.xywh(-7, -7, 1000 * LENGTH + 14, 14, corner_radius=6), (0, 0), lean, 1.4)
    drawn_line(pen, WARM, 2.4)
    pen.line(*at(0, HORN), *at(*hook))
    drawn_line(pen, INK, 1.4)
    pen.line(*at(0, 0), *at(0, HORN))
    for place in ((0, 0), (0, HORN), hook, end):
        by.pin((1000 * place[0], 1000 * place[1]), 5)
    weight = UPPER.level / LENGTH
    x, y = at(*end)
    def arrow(x, y, to_x, to_y, color):
        drawn_line(pen, color, 2.4)
        pen.line(x, y, to_x, to_y)
        long = hypot(to_x - x, to_y - y)
        ahead, aside = ((to_x - x) / long, (to_y - y) / long), ((y - to_y) / long, (to_x - x) / long)
        pen.no_stroke()
        pen.fill(color)
        pen.polygon([(to_x + 11 * ahead[0], to_y + 11 * ahead[1]), *((to_x + side * 5 * aside[0], to_y + side * 5 * aside[1]) for side in (-1, 1))])
    arrow(x, y + 8, x, y + 8 + 8 * weight, INK)
    long = float(linkage.stretched(lean))
    pull = UPPER.stiffness * long
    away = (0 - hook[0]) / long, (HORN - hook[1]) / long
    x_, y_ = at(*hook)
    arrow(x_, y_, x_ + 1.15 * pull * away[0], y_ - 1.15 * pull * away[1], WARM)
    pen_on(pen, 12, INK, 700, "right")
    pen.text(f"{weight:.1f} N", x - 10, y + 8 + 8 * weight)
    pen_on(pen, 12, WARM, 700, "left")
    pen.text(f"{pull:.0f} N in the springs", 14, -58)
    pen_on(pen, 11, ASH, 400, "right")
    pen.text("horn", -12, -1000 * scale * HORN + 4)
    pen.text("pin", -12, 4)


@sketch(size=(1440, 6220), capture_at=2.6, pixel_ratio=2)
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
        room(texture(drawing.blueprint(), density=2)), camera(**EYE),
        panels=PANELS, reach=0.6, target=(0, 0.2, 0), ground="#6a665f", exposure=EXPOSURE,
        environment=kit.studio_surroundings(PANELS, ground="#6a665f", specular=1.1, diffuse=0.7), width=STAGE[0], height=STAGE[1])

    # What the scene is asked, which says where a point of each part is and not how the part is turned.
    pins, lit = signal([]), signal(None)
    stood = signal(None)                        # for each part, how far it is off upright in the scene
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
        pins.set([(number, seen(part.to_global(place))) for number, part, place in places])
        lit.set(seen(linkage.on_paper(*spot())))
        bulb, wanted = made.shade.to_global((0, -BULB, 0)), studies.bulb_of(pose())
        socket = min(dist(made.whole.to_global(), at) for at in (CLAMP, BRACKET))
        miss.set((1000 * dist(bulb, [part + foot for part, foot in zip(wanted, now().foot)]), 1000 * socket))

    return page(box(space, over_it, *said_over(time, spot, holder, pose, now), position="relative", flex="none", width=STAGE[0], height=STAGE[1], overflow="hidden"),
                time, pose, own_post, spot, holder, stood, miss)


def said_over(time, spot, holder, pose, now):
    """What is live, over the picture: the second, where the light is, how strong, and what holds the lamp."""
    words = {"clamp": "The clamp holds the lamp", "bracket": "The bracket holds the lamp", "hand": "It is led across. The light stays"}

    def millimetres(length):
        return f"{round(1000 * length) or 0} mm".replace("-", "−")

    def strength():
        bulb = [part + foot for part, foot in zip(studies.bulb_of(pose()), now().foot)]
        return f"{linkage.lux(LUMENS, bulb, linkage.on_paper(*spot())):,.0f} lux"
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

    def upright(key):
        return f"{degrees(stood()[key]):.1f}°" if stood() else "–"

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
            text(computed(lambda key=key: f"{upright(key)} off upright" if key else "stands upright" if key is None and at == 0 else "")
                 if at < 8 else "goes where all of these go", font_size=11, color=color if plate else INK, font_variant_numeric="tabular-nums"),
            width=136, gap=5, flex="none")
        inner = row(column, inner, align_items="stretch", gap=5, border=f"1px solid {INK if not plate else WARM}", padding="6px 4px 6px 5px", background=PAPER)
    return inner


def page(stage, time, pose, own_post, spot, holder, stood, miss):
    start = lighting(*READ["clamp"](1), CLAMP)
    finish = lighting(*READ["clamp"](1), BRACKET)
    parts = studies.parts()
    rods = studies.taken(446, 340, [lambda: studies.leaning(True), lambda: studies.leaning(False)])
    heads = studies.taken(446, 320, [lambda: studies.head(True), lambda: studies.head(False)])
    joints = studies.added()
    reached = studies.taken(560, 460, [studies.reached])[0]
    fallen = studies.taken(440, 300, [lambda said=said: studies.dropped(said) for said in studies.DROPS])
    walk = studies.taken(900, 440, [lambda: studies.walked([(lighting(*READ["clamp"](1), led(share)), led(share)) for share in (0, 0.2, 0.36, 0.5, 0.64, 0.8, 1)])])[0]
    handed = studies.handed(start, finish)
    ends, taken = studies.ends(drawing.sheet(start, None, start.post - CLAMP_TURN))
    crossed = studies.crossing()
    area_, volume = linkage.swept()
    masks = {name: np.array([[within(lighting(u, v, SOCKETS[name][0])) for u in np.linspace(-0.4175, 0.4175, 120)] for v in np.linspace(-0.2935, 0.2935, 84)])
             for name in ("clamp", "bracket")}
    apart = degrees(acos(min(1, sum(a * b for a, b in zip(*(np.array((x, -1, z)) / hypot(x, 1, z) for x, z in map(studies.lands, (True, False))))))))
    wide = 420 * dist(studies.lands(True), studies.lands(False))
    one = computed(lambda: 2 * acos(min(1, abs(cos(pose().spigot / 2) * cos(pose().shade / 2)))))
    leans = np.radians(np.linspace(-75, 60, 80))
    marked = computed(lambda: degrees(pose().upper))
    springs = {free: UPPER.pull(leans, free / 1000) - UPPER.weight(leans) for free in (0, 20, 40)}
    caption = lambda words: text(words, classes="caption")

    told_of = [
        ("In the clamp", "clamp(lamp)", "The ring is where the light is to stay."),
        ("Given as it is", "bracket(lamp)", "It keeps its own turns, and not its place."),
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
                           caption="The same leans. What a plate holds takes them all, so the next arm leans by both and the shade by both again."), columns=2),
                note="Bar, rod and two plates are a parallelogram."),
            kit.section("Turns add about one pin", canvas(lambda pen: adding(pen, pose().lower, -pose().lower, 0.0, ("Lower arm", "Elbow plate"), "both about one z"), height=196),
                        kit.section("And not about two", canvas(lambda pen: adding(pen, pose().spigot, pose().shade, one(), ("Spigot", "Shade"), "about x, then about z"), height=196), minor=True)),
            spans=(8, 4)),
        kit.section("What each holder adds", kit.comparison(
            *(kit.figure(picture(drawn, "100%", 300), label=name, code=code, caption=says) for drawn, (name, code, says) in zip(joints, (
                ("The post", "rotation=(0, turn, 0)", "All of it goes round. Nothing in it is told so."),
                ("The lower arm", "rotation=(0, 0, lean)", "The upper arm keeps its lean, and goes along an arc of 420 mm."),
                ("The upper arm", "rotation=(0, 0, lean)", "The same arc from another middle. The lower arm does not know."),
                ("The spigot", "rotation=(roll, 0, 0)", "Only what it holds: a shade, a bulb and a light. Red is how that goes.")))), columns=4),
            note="One joint is turned and the rest are held. Red is the way of the bulb."),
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
                        caption(f"{area_:.2f} m². Every edge is a joint at its limit, but the lowest, which is the bench. Dashed is what the joints would let it reach under that.")),
            kit.section("What of the sheet", *(
                kit.figure(canvas(lambda pen, name=name: plan_of(pen, masks, spot(), holder(), name), height=192 if name == "clamp" else 238),
                           label=f"From the {name}", caption=f"{100 * masks[name].mean():.0f}% of it." + (" The bar ends at the head, and the dot is what that lights." if name == "clamp" else "")) for name in ("clamp", "bracket"))),
            spans=(4, 5, 3)),
        kit.section("What holds it up", kit.columns(
            box(canvas(lambda pen: pulling(pen, pose()), height=330),
                caption(f"The spring goes from the arm to a horn {1000 * HORN:.0f} mm over its pin. The weight has most of a lever when the arm is level. What the spring gains in length as the arm comes down it loses in lever, so the two are one at every lean.")),
            kit.figure(kit.chart([(degrees(lean), float(UPPER.pull(lean))) for lean in leans],
                                 line([(degrees(lean), float(UPPER.weight(lean))) for lean in leans], stroke=kit.PALETTE.sky + "70", stroke_width=9),
                                 label("weight, the wide line", 2, 2.5, color=ASH), label("springs, the red", 2, 2.28, color=WARM),
                                 x=(-75, 60), y=(0, 3.5), at=marked, marked=True, height=276,
                                 x_ticks={-75: "−75°", -30: "−30°", 0: "level", 30: "30°", 60: "60°"}, y_ticks={0: "0", 1: "1", 2: "2", 3: "3 Nm"}),
                       label="About the pin, both", caption=f"One curve, twice. {UPPER.stiffness / 2:.0f} N/m in each of two springs, that pull by all of their length."),
            kit.figure(kit.chart(
                *(line([(degrees(lean), float(left)) for lean, left in zip(leans, over_)], stroke=color) for over_, color in zip(springs.values(), (WARM, INK, ASH))),
                area([(-75, -FRICTION), (60, -FRICTION)], base=FRICTION, fill=CELL + "a0"),
                *(label(f"{free} mm", 58, float(springs[free][-1]), text_align="right", offset=(0, dy), color=color) for free, color, dy in ((0, WARM, -10), (20, INK, 16), (40, ASH, 30))),
                label("friction holds this much", 0, 0, text_align="left", offset=(0, 12), color=ASH),
                x=(-75, 60), y=(-1.2, 0.4), at=marked, height=276, x_ticks={-75: "−75°", -30: "−30°", 0: "level", 30: "30°", 60: "60°"}, y_ticks={-1: "−1", -0.5: "−0.5", 0: "0 Nm"}),
                label="What is left over, by how long a spring is slack", caption="A coil has a length at which it pulls nothing. Wound with none to spare, it balances everywhere."),
            spans=(4, 4, 4)),
            kit.comparison(*(kit.figure(picture(drawn, "100%", 300), label=name, code=code, caption=says) for drawn, (name, code, says) in zip(fallen, (
                ("As it was made", "let_go(UPPER, 8°)", "A hand leaves it and it stays."),
                ("100 g on its cap", "more=0.1", "It is more than friction holds, so it sinks to where the weight has less of a lever."),
                ("Springs 20 mm slack", "free=0.02", "It sinks as well, with nothing on it.")))), columns=3),
            note="Each lamp was let go of at 8° over the level. The weights and the friction are this drawing's own, and no maker's."),
        kit.section("Given from one holder to another", kit.columns(
            kit.figure(picture(walk, "100%", 440), caption="It is lifted 70 mm out of the clamp and let down into the bracket. For every place of the foot there is one set of turns that keeps the head where it is."),
            box(kit.numeral(computed(lambda: f"{miss()[0]:.1f}"), "mm", label="The light from its place, now", caption="Asked of the bulb in every frame, wherever its foot is."),
                kit.numeral(computed(lambda: f"{miss()[1]:.0f}"), "mm", label="The foot from the nearer socket", minor=True),
                kit.table([(name, drawing.signed(a), drawing.signed(b)) for name, a, b in zip(
                    ("Post", "Lower arm", "Upper arm", "Spigot", "Shade"), (start.post - CLAMP_TURN, *start[1:]), (finish.post - BRACKET_TURN, *finish[1:]))],
                    heads=("One light, one place", "clamp", "bracket")), gap=18), spans=(8, 4)),
            kit.comparison(*(kit.figure(picture(drawn, "100%", 194), label=name, code=code, caption=f"{away:,.0f} mm off. {says}" if away > 0.5 else says)
                             for (drawn, (away, _)), (name, code, says) in zip(handed, told_of)), columns=5),
            note="A holder is a space of its own, so to change holders is to change what every number means. Pale is where it was."),
        kit.section("Anything at the end", kit.comparison(
            *(kit.figure(picture(drawn, "100%", 262), code=f"arm(HIGH, lean, {name})", caption=says) for drawn, name, says in zip(ends, studies.ENDS, (
                "It lights.", "It takes. The camera of the scene stands in it.", "It marks.", "It enlarges, by a body of glass."))),
            box(kit.figure(picture(taken[0], "100%", 118, object_fit="cover"), caption="What the camera takes from there."),
                kit.figure(picture(taken[1], "100%", 118, object_fit="cover"), caption="What is seen through the glass."), gap=10), columns=5),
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
                            "Which way a thing is turned. It says where a point of it is, so the last lines of the frames above are had from four points of each part. Nor does a group say what it holds.",
                            "How wide a light is under a holder with a scale. The light keeps its size while what it stands in is made larger.",
                            "That what is mirrored is turned inside out. It is drawn from within, darker, as in the last row but one.")), minor=True)),
            spans=(8, 4)),
        title="Arms that hold arms", subtitle="One thing held by another, nine deep. Metres and degrees.",
        footer="sigil.world.group", stylesheet=[kit.STYLESHEET])


def crossing(crossed):
    names = {"camera": "camera, that sees it"}
    wrong = {("scale=1.5", "rect_light"), ("scale=(1.8, 1, 1)", "rect_light"), ("scale=(-1, 1, 1)", "cuboid"), ("scale=(-1, 1, 1)", "cuboid, turned")}
    return box(
        row(text("", width=150), *(text(names.get(kind, kind), font_size=11, font_family=kit.MONO, width=140) for kind in studies.HELD), gap=8),
        *(row(text(said, font_size=10.5, font_family=kit.MONO, width=150), *(
            picture(crossed[said, kind], 140, 92, outline=f"2px solid {WARM}" if (said, kind) in wrong else None) for kind in studies.HELD), gap=8, align_items="center")
          for said in studies.SAID),
        text("The first row is the thing by itself. Framed in red is what does not follow: a light as wide as before in a holder that is larger, and a body that is mirrored "
             "and drawn from its inside. The last column is one scene, seen by a camera that is held.", classes="caption"), gap=8)
