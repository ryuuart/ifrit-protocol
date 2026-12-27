"""Things cut out of a sheet, by what sigil.paths does to an outline: each operation stands for something that a workshop does.

An outline is the edge of stuff that is to be cut. Two of them are united, taken from one another, crossed and told apart, and one
is grown and shrunk. Of that come a key and the lock that it turns in, gears that nobody drew, a stencil whose middles stay in, a
piece of cloth with its seams, a gasket. Each figure has one cause, and beside what is right stands what goes wrong: the hole that
was cut on its line, the hem that is too short, the gasket whose steps were taken in another order.

All lengths are millimetres. Ink is what is kept, red what is added or in the way, rose what is taken, and a hairline what was given.

EDIT THESE FIRST, a word or a number each
  PARTS: what is cut from the sheet, where each lies and how high it stands. A part that runs into another is refused by its name.
  KERF: how wide a line the cutter leaves. TOOL: the radius of the cutter that clears a pocket, and OVERLAP how much of its width goes over what it has cleared.
  KEYS: the depths a lock is pinned for and those its key was cut to, from the bow on, 0 to 9.
  FITS: how much room there is round a dovetail. PULLED: how far it has been drawn out.
  TEETH, PAIR, MODULE: the gears. A tooth is a module times pi from the next.
  WORD, BRIDGE: what the stencil says and what holds its middles. GAIN, TRAP: how far ink runs, and how deep and wide the wedge is that waits for it and how
    far before the corner it begins.
  ALLOWANCE: how much cloth there is past each side of the bodice. MARKS: where it is notched.
  JOB: the gasket, a step a line. Move one, change one, add one or drop one. GAUGE: how wide it is to be.
  THINGS, JOBS: any job on any thing, and what each thing is for. A line more is a column or a row more.
  LOOP: the seconds of a round.
"""

from collections.abc import Callable
from itertools import accumulate
from math import pi, sin, tau

import numpy as np

from path_booleans import cloth, edges, gears, lock, uses
from path_booleans.drawn import (
    ASH, GREY, INK, PAPER, RED, ROSE, STEEL, changed, counted, drawing, filled, lined, measured, pair, shelf, view,
)
from path_booleans.parts import BLOCK, BOLTS, BORES, CASTING, FIRST_BIT, SECOND_BIT, TAIL, WATER, bridged, hollows, in_one, socket, stencil, traps
from path_booleans.stage import Part, nested, stage
from path_booleans.workshop import (
    apply, closing, grown, holes, kept_above, lettered, opening, origins, pieces, placed, thinner, together,
)
from sigil import Path, kit, paths, shapes, sketch, use_time
from sigil.elements import box, column, row, rule, text
from sigil.plot import dimension, dots, label, path
from sigil.signals import computed

LOOP = 16
KERF, TOOL, OVERLAP = 0.5, 4, 0.45

# The lock. Each is the depths it is pinned for, then those of the key that is put in it.
KEYS = {
    "Its own key": ((2, 5, 1, 6, 3), (2, 5, 1, 6, 3)),
    "A key for another lock": ((2, 5, 1, 6, 3), (4, 1, 6, 2, 5)),
    "Its own key, and refused": ((0, 9, 1, 9, 0), (0, 9, 1, 9, 0)),
}

FITS, PULLED = (-0.2, 0, 0.1, 0.4, 0.8), 6
MODULE, PAIR, TEETH = 2.5, (12, 20), (6, 12, 20)

FACE = {"font_family": kit.SANS, "font_weight": 700}
WORD, BRIDGE, SPRAY = lettered("BRAG", 28, **FACE), 1.8, 0.6
LETTER, GAIN, TRAP = lettered("N", 9, **FACE), 0.16, (1.4, 0.62, 0.4)

ALLOWANCE = {"Neck": 6, "Shoulder": 15, "Armhole": 6, "Side": 15, "Hem": 40, "Fold": 0}
MARKS = {"Armhole": 0.52, "Side": 0.5, "Shoulder": 0.5}

GAUGE = 6
RINGS = paths.union(*(grown(bore, 7) for bore in BORES))
JOB = [
    lambda outline: paths.union(outline, *(grown(hole, 6.4) for hole in BOLTS + WATER)),
    lambda outline: closing(outline, 10),
    lambda outline: paths.subtract(outline, *BORES, *BOLTS, *WATER),
    lambda outline: grown(outline, KERF / 2),
]
DONE = ["A boss round every hole", "Hollows filled", "Holes taken away", "The path of the cutter"]


def shaft(radius: float, less: float = 0) -> Path:
    """The end of a shaft with a key in it, and less than that by some amount all round."""
    return paths.union(Path.circle(0, 0, radius - less), Path.rect(-1 + less, -radius - 1.2 + less, 2 - 2 * less, 3))


def bored(teeth: int, radius: float, turn: float, places: int = 48) -> Path:
    """A gear with a hole for its shaft, and a slot in that for a key."""
    return paths.subtract(placed(gears.gear(teeth, MODULE, places), turn=turn), shaft(radius))


KEY = lock.key(KEYS["Its own key"][1])
GASKET = apply(JOB[:3], RINGS)
PLATE = stencil(bridged(WORD, BRIDGE), 6)
PINION, WHEEL = bored(PAIR[0], 4, pi / 2), bored(PAIR[1], 5, pi / PAIR[1] - pi / 2)
NEAR = (sum(PAIR) + 2) * MODULE / 2 + 2                         # how far apart two gears lie in the sheet, with room to cut between them

SHEET = Path.rounded_rect(-125, -72, 250, 144, 3)
PARTS = {                                                       # those that turn stand side by side here too, for they are down one after the other
    "key": Part(placed(KEY, 0, 4), -85, -48, 0.42, "lacquered"),
    "gasket": Part(GASKET, 64, -33, 0.34),
    "first bit": Part(FIRST_BIT, -38, -50, 0.3),
    "tail": Part(TAIL, 97, 53, 0.27),
    "second bit": Part(SECOND_BIT, -64, -10, 0.3),
    "stencil": Part(PLATE, 21, 44, 0.36),
    "block": Part(socket(0.1), 97, 33, 0.27),
    "pinion": Part(PINION, -102, 38, 0.24, meets=1, turns=1),
    "wheel": Part(WHEEL, -102 + NEAR, 38, 0.24, meets=1 - NEAR + sum(PAIR) * MODULE / 2, turns=-PAIR[0] / PAIR[1]),
}

THINGS: dict[str, tuple[Path, Callable[[Path], uses.Answer]]] = {
    "Key": (KEY, lambda key: uses.unlocks(key, KEYS["Its own key"][0])),
    "Gasket": (GASKET, uses.seals),
    "Pinion": (bored(PAIR[0], 4, 0, 16), lambda pinion: uses.runs(pinion, shaft(4, 0.05), *PAIR, MODULE)),
    "Stencil": (PLATE, lambda plate: uses.sprays(plate, bridged(WORD, BRIDGE))),
    "Bit": (FIRST_BIT, uses.enters),
    "Letter": (lettered("R", 46, **FACE), uses.reads),
}
JOBS: dict[str, Callable[[Path], Path]] = {
    "As it was cut": lambda outline: outline,
    "Grown all round": lambda outline: grown(outline, 1.3),
    "Shrunk, to go in": lambda outline: grown(outline, -0.3),
    "Spikes and necks off": lambda outline: opening(outline, 1.6),
    "Slots and hollows filled": lambda outline: closing(outline, 1.6),
}


# Two outlines, and a tool.


def crossing():
    """The four words on two bits, one of which is given and the other laid over it."""
    first, second = FIRST_BIT, SECOND_BIT
    both = in_one(paths.intersect(first, second), "skeleton key")
    through = [paths.subtract(both, keyhole).area() for keyhole in (first, second)]
    calls = {
        "Union": (lambda: paths.union(FIRST_BIT, SECOND_BIT), f"The keyhole that lets both keys through. {counted(holes(paths.union(first, second)), 'island')} would be left loose in it."),
        "Subtract": (lambda: paths.subtract(FIRST_BIT, SECOND_BIT), "What is to be filed off the first before it goes into the other's keyhole."),
        "Intersect": (lambda: paths.intersect(FIRST_BIT, SECOND_BIT), f"The skeleton key, which goes through both, in {counted(len(pieces(both)), 'piece')}. Of it {through[0]:z.1f} mm² is "
                      f"stopped by the first keyhole and {through[1]:z.1f} by the second."),
        "Exclude": (lambda: paths.exclude(FIRST_BIT, SECOND_BIT), "The comparator. It shows wherever two keys differ, and nothing for a true copy."),
    }
    return shelf([(name, kit.source(call), first, call(), remark) for name, (call, remark) in calls.items()], 164, beside=[second],
                 named=[label("first", 15.4, 9, text_align="right", color=ASH, font_size=11), label("second", 13.4, -9, text_align="right", color=ASH, font_size=11)])


def tool():
    """What comes of a tool that has a width, and of one that is round."""
    plate = paths.subtract(Path.rounded_rect(0, 0, 40, 26, 3), Path.circle(9, 9, 3))
    room, path_of = grown(plate, KERF), grown(plate, KERF / 2)
    around = paths.subtract(Path.rect(-20, -20, 80, 66), room)
    small = grown(plate, -KERF / 2)
    width = lambda outline: outline.bounds()[2]
    bore = lambda outline: 2 * abs(min(outline.subpaths(), key=Path.area).area() / pi) ** 0.5

    block, pocket = Path.rect(-6, -6, 52, 36), Path.rect(0, 0, 40, 24)
    reached = opening(pocket, TOOL)
    left = paths.subtract(pocket, reached)
    at = TOOL / 2 ** 0.5
    bones = paths.union(pocket, *(Path.circle(x + (at if x == 0 else -at), y + (at if y == 0 else -at), TOOL) for x in (0, 40) for y in (0, 24)))
    boned = opening(bones, 0.999 * TOOL)
    corner = [Path.circle(x, y, TOOL) for x, y in ((TOOL, TOOL), (40 - TOOL, TOOL))]
    missed = kept_above(paths.subtract(pocket, boned), 0.01)
    return kit.comparison(
        kit.figure(drawing(*filled(around, STEEL), *filled(paths.subtract(room, plate), ROSE), *filled(plate), *lined(path_of, RED, 1.5),
                           dimension(None, (7, -KERF), (7, 0), color=INK), label(f"{KERF}", 7.6, -1.25, font_size=12), of=(-5.4, -2.4, 21.2, 13), height=200),
                   label="It leaves a kerf", code="grown(plate, KERF / 2)",
                   caption="The cutter goes along the red line, half a kerf outside the part. One offset serves the edge and the hole, since "
                           "the edge of an area moves out, and a hole's out is in."),
        kit.figure(drawing(*changed(plate, small), measured(width(small), (KERF / 2, 26 - KERF / 2), (40 - KERF / 2, 26 - KERF / 2), anchor="bottom", offset=7),
                           label(f"{bore(small):.1f}", 13.4, 9, text_align="left", color=PAPER, font_size=11), of=(-3, -3, 46, 34), height=200),
                   label="Forgotten, everything is wrong", code="grown(plate, -KERF / 2)",
                   caption=f"Cut on its own line the plate is {width(small):g} wide for {width(plate):g}, and its hole {bore(small):.1f} for "
                           f"{bore(plate):.1f}. Neither fits."),
        kit.figure(drawing(*filled(paths.subtract(block, reached)), *filled(left, RED), *(line for each in corner for line in lined(each)),
                           dimension(None, (TOOL, TOOL), (2 * TOOL, TOOL), color=INK), label(f"{TOOL}", 2 * TOOL + 1.4, TOOL, font_size=12), of=[block], height=200),
                   label="A round tool misses the corners", code="opening(pocket, TOOL)",
                   caption=f"What it reaches is the pocket shrunk by its radius and grown by it. {left.area() / 4:.2f} mm² stays in each corner, "
                           f"and (1 − π/4) r² is {(1 - pi / 4) * TOOL ** 2:.2f}."),
        kit.figure(drawing(*filled(paths.subtract(block, boned)), *lined(pocket, RED, 1.25), of=[block], height=200),
                   label="So the corners are cut past", code="paths.union(pocket, *discs)",
                   caption=f"A disc of the tool's own size at each corner, and a square part goes in: {missed.area():z.2f} mm² is missed. "
                           "Joiners call it a dog-bone."))


def orders():
    """The same two steps, and which comes first, on a casting that has something to take off and something to fill."""
    radius = 2
    count = lambda outline: f"{counted(len(pieces(outline)), 'piece')}, {counted(holes(outline), 'hole')}"
    seen = view(CASTING, margin=0.05)
    off, filled_up = opening(CASTING, radius), closing(CASTING, radius)
    bracket, *runner = pieces(off)

    def shown(name: str, answer: Path, code: str, remark: str):
        return kit.figure(drawing(*changed(CASTING, answer), of=seen, height=206), label=name, code=f"{code}  {count(answer)}", caption=remark)
    return kit.comparison(
        shown("A bracket out of its mould", CASTING, "CASTING", "Two fins where the mould closed, the neck and the runner it was fed by, a crack and a bubble: none is wider than the tool, but for the runner."),
        shown("Shrunk, then grown", off, f"opening(…, {radius})", "What is thinner than the tool is off, both fins and the neck, so the runner falls away. Every outer corner is rounded as well. The crack and the "
              "bubble are as they were."),
        shown("Grown, then shrunk", filled_up, f"closing(…, {radius})", "What is narrower than the tool is filled, the crack and the bubble. Every hollow corner is filled a little as well, the foot of each fin too. "
              "The fins and the neck stay."),
        shown("The one, then the other", closing(bracket, radius), f"closing(bracket, {radius})", f"Of the {counted(1 + len(runner), 'piece')} the bracket is kept, and then filled. It is what was meant to be cast."))


def fit():
    """A dovetail in rooms of five sizes, what it does when it is drawn out, and the corner of its room by each join."""
    def overlap(fit: float, pulled: float) -> float:
        return paths.intersect(socket(fit), placed(TAIL, 0, pulled)).area()

    def seen(fit: float):
        block, clash = socket(fit), paths.intersect(socket(fit), TAIL)
        return kit.figure(
            drawing(*filled(block, STEEL), *filled(TAIL), *filled(clash, RED), of=(-18.6, -18.4, 11.3, 6.6), height=150),
            label=f"{fit:+g}".replace("-", "−") if fit else "0",
            caption="Too tight to go in." if clash.area() > 0.01 else "Touches all round, and is not to be moved by hand." if fit == 0
            else f"{socket(fit).nearest(-11.5, -8)[3]:.2f} mm all round.")
    away = np.linspace(0, 12, 121)
    lines = {f"{fit:g} mm": [(float(pulled), overlap(fit, pulled)) for pulled in away] for fit in FITS[1:]}
    drawn = placed(TAIL, 0, PULLED)
    middle = FITS[3]
    joins = [(linejoin, socket(middle, linejoin)) for linejoin in ("miter", "round", "bevel")]
    return [
        kit.comparison(*(seen(each) for each in FITS)),
        kit.columns(
            kit.figure(drawing(*filled(socket(middle), STEEL), *filled(drawn), *filled(paths.intersect(socket(middle), drawn), RED),
                               measured(PULLED, (21, 0), (21, PULLED), anchor="right", offset=8), of=[BLOCK, drawn], height=212),
                       label=f"Drawn out by {PULLED} with {middle:g} of room", code="paths.intersect(block, tail)",
                       caption=f"Its sides lean, so it binds: {overlap(middle, PULLED):.1f} mm² of it would have to be where the block is. That is "
                               "what a dovetail is for. It goes in from the side."),
            kit.figure(kit.chart(lines, x=(0, 12), marked=f"{middle:g} mm", height=236, x_tick_format=lambda value: f"{value:g} mm"),
                       label="Overlap against how far it is drawn, in mm²",
                       caption="With room round it a tail comes a little way before it binds, by as much more as it is loose."),
            kit.figure(row(*(column(drawing(*filled(outline, STEEL), *filled(TAIL), of=(-15.4, -17.2, 2.13, 3.2), height=214, min_width=0),
                                    text(f"{linejoin}  {outline.nearest(-14, -16)[3]:.2f}", classes="code"), gap=8, flex="1 1 0", min_width=0) for linejoin, outline in joins), gap=8),
                       label="One corner of the room, by each join",
                       caption=f"The least room at the point of the tail. A miter goes on to a point, round keeps {middle:g}, and a bevel comes too near."),
            spans=(3, 5, 4)),
    ]


# What a set of outlines makes.


def locks():
    """The lock with its key going in, and two locks that do not open."""
    time = use_time()
    made = {name: lock.locked(*depths) for name, depths in KEYS.items()}

    def out() -> float:
        """How far the key is out: it goes in, stays while the plug is turned and turned back, and comes out."""
        at = time() % LOOP
        gone = min(1, max(0, 1 - at / 2.4, (at - LOOP + 3.4) / 3))
        return 32 * gone * gone * (3 - 2 * gone)

    def angle() -> float:
        """How far the plug has been turned: a quarter and back."""
        at = min(1, max(0, (time() % LOOP - 2.8) / 8.6))
        return 0.5 * pi * sin(pi * at) ** 2

    def cut_open(each: lock.Lock, large: bool, moving: bool):
        far = out() if moving else 0
        lower, upper, springs, across = lock.parted(each, far)
        shut = bool(across.segments())
        layers = [*still, *filled(placed(each.cut, -far)), path(lower, fill=GREY, stroke=INK, stroke_width=1), path(upper, fill=PAPER, stroke=INK, stroke_width=1),
                  *lined(springs, INK, 1), *filled(across, RED), *lined(Path.line(-4, lock.SHEAR, 31, lock.SHEAR), RED if shut else INK, 1.5 if large else 1.25)]
        if not large:
            return layers
        return layers + [label("shear line", 32.4, lock.SHEAR, text_align="left", color=RED if shut else INK, font_size=12, font_weight=700),
                         *(label(_signed(joint, 1), x, lock.TOP - 3.6, color=RED if abs(joint) > lock.TOLERANCE else INK, font_size=12)
                           for x, joint in zip(lock.PLACES, each.joints(far)))]

    still = [path(lock.SHELL, fill=STEEL), path(lock.hatched(lock.SHELL, "45deg"), stroke=ASH, stroke_width=0.75),
             path(lock.FRONT, fill="#d9d4c8"), path(lock.hatched(lock.FRONT, "-45deg"), stroke=ASH, stroke_width=0.75),
             *lined(together([lock.SHELL, lock.FRONT]), INK, 1)]
    names = [*made]
    own = made[names[0]]

    def from_the_front():
        turn = angle()
        blade, low, high = lock.across_at(own, 2, out(), turn)
        plug = lock.turned(lock.WHEEL, turn)
        return [path(lock.HOUSING, fill=STEEL), path(lock.hatched(lock.HOUSING, "45deg"), stroke=ASH, stroke_width=0.75), *lined(lock.HOUSING, INK, 1),
                path(plug, fill="#d9d4c8"), path(lock.turned(lock.hatched(lock.WHEEL, "-45deg"), turn), stroke=ASH, stroke_width=0.75), *lined(plug, INK, 1),
                *filled(blade), path(low, fill=GREY, stroke=INK, stroke_width=1), path(high, fill=PAPER, stroke=INK, stroke_width=1),
                *lined(lock.spring(0, high.bounds()[1]), INK, 1)]

    def account(name: str):
        each, listed = made[name], lambda values: "   ".join(values)
        return (name, listed(map(str, each.depths)), listed(map(str, KEYS[name][1])), listed(_signed(joint, 2) for joint in each.joints()),
                f"{lock.in_the_way(each):z.1f}", "turns" if each.turns() else "is stopped")

    def small(name: str, remark: str):
        each = made[name]
        return kit.figure(drawing(*cut_open(each, False, False), of=(-31, -29.4, 63, 40.6), height=214), label=name,
                          caption=remark)
    return kit.columns(
        box(kit.figure(
                row(drawing(computed(from_the_front), of=(-10, -30, 20, 38), height=396, width=226, flex_shrink=0),
                    drawing(computed(lambda: cut_open(own, True, True)), of=(-32, -31.6, 71, 40.6), height=396, flex="1 1 0"), gap=8),
                text("paths.intersect(key, pin)", classes="code"),
                text("A pin comes down over each cut to the lowest place where it takes nothing of the key. It is in two parts, and the lower is as "
                     "long as the lock says. When every joint lies on the shear line nothing crosses it, and the plug turns. At the left the same lock "
                     "is cut across at its third pin and turns. The long section is of the lock before that, with its plug upright. A lower part is domed to the plug's "
                     f"radius, so that when it is turned by a quarter the five meet {own.swept():z.2f} mm² of the shell. Over each pin stands how far its joint is off, in millimetres.",
                     classes="caption"),
                label=names[0]),
            kit.table([account(name) for name in names], heads=("in the lock", "pinned for", "cut to", "joints off by, mm", "in the way, mm²", "the plug"),
                      marked=2, grid_template_columns="1fr auto auto auto auto auto", column_gap=26), gap=24),
        box(small(names[1], "The pins stand on cuts that are not theirs. Some lower parts reach up out of the plug, and some upper parts down into it."),
            small(names[2], "Every depth is right. But a deep cut opens as it goes up and has eaten the high ground of its neighbours, so three pins sink. "
                            "It is why there is a largest step from one cut to the next."),
            gap=20),
        spans=(8, 4))


def _signed(value: float, places: int) -> str:
    """A number with its sign, and a nought with none."""
    value = round(value, places)
    return f"{value:+.{places}f}".replace("-", "−") if value else "0"


def teeth():
    """How a gear comes of a rack, what that costs one with few teeth, and two that turn together."""
    time = use_time()
    first, second = PAIR
    pitch = first * MODULE / 2
    rack = gears.positions(first, MODULE, 24)
    single = gears.gear(first, MODULE, 24)
    finer = gears.gear(first, MODULE, 96)
    near, far = bored(first, 4, 0), bored(second, 5, 0)
    apart = (first + second) * MODULE / 2
    phases = np.linspace(0, tau / first, 25)
    clash = max(paths.intersect(*gears.meshed(first, second, MODULE, turn)).area() for turn in phases)
    wrong = paths.intersect(*(gears.meshed(first, second, MODULE, 0)[0], placed(gears.gear(second, MODULE), apart, turn=-pi / 2))).area()
    error, less = (max(cut.nearest(*at)[3] for at in gears.involute(first, MODULE)[4:-1]) for cut in (single, finer))

    def turning():
        turn = tau * time() / LOOP / 2
        one, two = placed(near, turn=pi / 2 + turn), placed(far, apart, turn=pi / second - pi / 2 - turn * first / second)
        step = tau / first
        lean = gears.PRESSURE
        return [*filled(one), *filled(two), path(Path.circle(0, 0, pitch), stroke=ROSE, stroke_width=1, stroke_dasharray=(4, 3)),
                path(Path.circle(apart, 0, second * MODULE / 2), stroke=ROSE, stroke_width=1, stroke_dasharray=(4, 3)),
                *(line for way in (-1, 1) for line in lined(Path.line(pitch - 7 * sin(lean), -7 * way * np.cos(lean), pitch + 7 * sin(lean), 7 * way * np.cos(lean)), RED)),
                dots(gears.touching(first, second, MODULE, (turn + step / 2) % step - step / 2), radius=5, fill=RED),
                label(f"{first}", 0, -pitch * 0.55, color=PAPER, font_size=22, font_weight=700), label(f"{second}", apart, -second * MODULE * 0.33, color=PAPER, font_size=22, font_weight=700),
                measured(apart, (0, second * MODULE / 2 + 3), (apart, second * MODULE / 2 + 3), anchor="bottom")]

    def tooth(count: int):
        """The tooth to the right of the gap at the top, stood upright, over what it would be if nothing were dug out of it."""
        upright = lambda outline: placed(outline, turn=-pi / count)
        dug, whole, cut = gears.undercut(count, MODULE, 96)
        sides = gears.involute(count, MODULE)
        wheel = upright(gears.gear(count, MODULE, 96))
        radius = count * MODULE / 2
        spots = [upright(Path.line(x, y, x, y - 1)).point_at_length(0)[:2] for x, y in sides[::3]]
        base = gears.base_radius(count, MODULE)
        return kit.figure(
            drawing(*filled(wheel), *filled(upright(dug), RED), *lined(Path.circle(0, 0, radius), ROSE), *lined(Path.circle(0, 0, base), ASH, 1, stroke_dasharray=(4, 3)),
                    dots(spots, radius=2.5, fill=PAPER, stroke=RED, stroke_width=1.25), of=(-7.5, -radius - 3, 15, 7.2), height=212),
            label=f"{count} teeth", code=f"gear({count}, MODULE)",
            caption=(f"Under the dashed circle there is no flank, and the rack's tip goes in there and digs. It has taken {dug.area():.2f} mm², in red, and the neck is "
                     f"{cut:.2f} mm thick for {whole:.2f}." if whole - cut > 0.02 else
                     f"A sliver is dug out, {dug.area():.2f} mm², and the neck, {cut:.2f} mm, is no thinner for it." if dug.area() > 0.01 else
                     f"The rack takes nothing that the flank needs. The neck is {cut:.2f} mm thick."))
    return [
        kit.columns(
            kit.figure(drawing(*filled(single), *(line for each in rack for line in lined(each, RED, 0.6)), of=(-9.45, -pitch - 6.6, 18.9, 12.4), height=332),
                       label="A gap, and every place of the rack", code="paths.subtract(blank, *rack)",
                       caption=f"The rack has straight sides. It is rolled along the blank and all {len(rack)} places it comes to are taken away; each leaves its corner at the root. The curve they "
                               f"leave is an involute, though nobody wrote it down: {error:.3f} mm off the formula at the worst, and {less:.4f} with {4 * len(rack)} places."),
            kit.figure(drawing(computed(turning), of=(-pitch - MODULE - 2, -second * MODULE / 2 - MODULE - 1.5, 2 * apart + 2 * MODULE + 4, second * MODULE + 2 * MODULE + 6), height=332),
                       label=f"{first} and {second} teeth, turning", code="paths.intersect(pinion, wheel)",
                       caption=f"Both were cut by one rack, so they fit: over a whole tooth the most they overlap is {'less than 0.001' if clash < 0.001 else f'{clash:.3f}'} mm², and set half a tooth out "
                               f"it would be {wrong:.0f}. They touch at the red points, which run along two straight lines."),
            spans=(5, 7)),
        kit.comparison(*(tooth(count) for count in TEETH)),
    ]


def letters():
    """A stencil, whose middles must be held, and a letter that is to be printed small."""
    loose, held = stencil(WORD, 6), stencil(bridged(WORD, BRIDGE), 6)
    plate, *middles = pieces(loose)
    fallen = together(_tipped(middle, 34 + 3 * (at % 2), (-0.5, 0.35, 0.9, -0.25)[at % 4]) for at, middle in enumerate(middles))
    bars = paths.subtract(WORD, bridged(WORD, BRIDGE))
    painted = grown(bridged(WORD, BRIDGE), SPRAY)
    ink = lambda outline, gain=GAIN: closing(grown(outline, gain), 0.75 * gain)
    wedges, corners = traps(LETTER, *TRAP), hollows(LETTER, TRAP[1])
    trapped = lambda gain: paths.subtract(grown(LETTER, -gain), *wedges)
    near = paths.union(*(Path.circle(x, y, 1.2) for x, y, *_ in corners))
    seen = view(grown(LETTER, 2 * GAIN), margin=0.03)

    def printed(name: str, answer: Path, code: str, remark: str):
        return kit.figure(drawing(*changed(LETTER, answer), of=seen, height=206), label=name, code=code, caption=remark)

    def off(answer: Path) -> tuple[float, float, float]:
        """In the hollow corners: how much is too much and how much too little, and how far from the corner the edge is."""
        far = max(answer.nearest(x, y)[3] for x, y, *_ in corners)
        return paths.intersect(paths.subtract(answer, LETTER), near).area(), paths.intersect(paths.subtract(LETTER, answer), near).area(), far
    plain, waiting, larger = ink(grown(LETTER, -GAIN)), ink(trapped(GAIN)), ink(trapped(GAIN / 3), GAIN / 3)
    (much, _, far), (less, little, nearer) = off(plain), off(waiting)
    cut, across = bridged(WORD, BRIDGE), min(bars.subpaths(), key=lambda each: abs(each.bounds()[0] + 13))
    x, y, _, _ = across.bounds()
    sprayed, down = placed(painted, 0, 33), placed(cut, 0, 33)
    return [
        kit.comparison(
            kit.figure(drawing(*filled(plate), *filled(fallen, RED), of=(-46, -19, 92, 67), height=232), label="Taken out as they are",
                       code="paths.subtract(plate, letters)",
                       caption=f"{len(pieces(loose))} pieces: the plate, and {len(middles)} middles that nothing holds."),
            kit.figure(drawing(*filled(held), *filled(bars, RED), *filled(sprayed), *lined(down, PAPER, 0.75), of=(-46, -19, 92, 67), height=232),
                       label="With bridges, and what is sprayed through it", code="paths.subtract(letters, *bars)",
                       caption=f"A bar across each middle is taken from the letter, which is to say it is left in the plate, and the plate is {len(pieces(held))} piece."),
            kit.figure(drawing(*filled(painted), *lined(cut, PAPER, 1.5), measured(BRIDGE, (x, y - 1.6), (x + BRIDGE, y - 1.6), offset=2),
                               of=(x - 10.4, y - 4, 21.9, 12.4), height=232),
                       label="Under the edge of a bridge", code="grown(cut, SPRAY)",
                       caption=f"Paint creeps {SPRAY} under the plate, whose edge is the pale line, so what was {BRIDGE} wide comes out {BRIDGE - 2 * SPRAY:.1f}. "
                               f"A bridge under {2 * SPRAY:g} would be painted over.")),
        kit.comparison(
            printed("Printed as it was drawn", ink(LETTER), "ink(N)", f"The letter is {LETTER.bounds()[3]:.1f} mm high. Ink runs {GAIN} mm out, and pulls round in the corners."),
            printed("Cut thinner", grown(LETTER, -GAIN), "grown(N, -GAIN)", "So the type is cut thinner by as much."),
            printed("And printed", plain, "ink(grown(N, -GAIN))", f"The stems are right. The hollow corners still fill, with {much:.2f} mm², to {far:.2f} mm short of the point."),
            printed("With ink traps", trapped(GAIN), "paths.subtract(thin, *traps)", f"A wedge waits in each of the {len(corners)} hollow corners. One much narrower than {TRAP[1]} the ink would close."),
            printed("And printed", waiting, "ink(trapped)", f"The ink runs into the wedge and ends {nearer:.2f} from the point, {less:.2f} mm² too much and {little:.2f} too little."),
            printed("At three times the size", larger, "ink(trapped, GAIN / 3)", "Ink runs no farther than it did, so the wedges stay open, and are seen.")),
    ]


def _tipped(middle: Path, down: float, turn: float) -> Path:
    """A piece that has fallen, turned a little about its own middle."""
    left, top, width, height = middle.bounds()
    x, y = left + width / 2, top + height / 2
    return placed(placed(middle, -x, -y), x, y / 2 + down, turn)


def bodice():
    """The cloth that is cut for a piece, and its corners."""
    straight, folded = cloth.allowed(ALLOWANCE, mirrored=False), cloth.allowed(ALLOWANCE)
    cut = cloth.notched(folded.outline, folded.lines, MARKS)
    hem = cloth.SIDES["Hem"].points()[0][1]
    under = Path.rect(-50, hem, 400, 200)
    seams = together(cloth.SIDES.values())

    def turned_up(allowed: cloth.Allowed):
        """What of the garment's inside the hem does not reach to when it is folded up."""
        flap = cloth.turned_up(paths.intersect(allowed.outline, under))
        needed = paths.intersect(allowed.outline, Path.rect(-50, hem - ALLOWANCE["Hem"], 400, ALLOWANCE["Hem"]))
        return flap, kept_above(paths.subtract(needed, flap), 0.5)

    def corner(allowed: cloth.Allowed, up: bool):
        flap, short = turned_up(allowed)
        above = paths.subtract(allowed.outline, under)
        layers = [*filled(above, STEEL), *filled(flap), *filled(short, RED)] if up else [*filled(allowed.outline, RED), *filled(cloth.PIECE, STEEL)]
        return layers + lined(seams, INK, 1.25, stroke_dasharray=(5, 4))
    lengths = {name: line.length() for name, line in cloth.SIDES.items()}
    near = (164, 352, 74, 116)
    short = opening(turned_up(straight)[1], 0.2)            # without the hair along the fold, where the two only touch
    x, y, _ = cloth.SIDES["Armhole"].point_at_length(0)
    collar = Path.polygon([(-70, -14), (70, -14), (104, 34), (52, 16), (-52, 16), (-104, 34)])
    pointed, blunt = (paths.offset(collar, 9, miterlimit=limit) for limit in (10, 2))
    long = pointed.nearest(*max(pointed.points()))[0] - 104
    return kit.columns(
        kit.figure(
            drawing(*filled(cut, RED), *filled(cloth.PIECE), *lined(seams, PAPER, 1.25, stroke_dasharray=(6, 4)),
                    *lined(together([Path.line(92, 130, 92, 360), Path.polygon([(88, 142), (92, 130), (96, 142)], False), Path.polygon([(88, 348), (92, 360), (96, 348)], False)]), PAPER, 1.25),
                    label("grain", 97, 245, text_align="left", color=PAPER, font_size=12), label("on the fold", 6, 245, text_align="left", color=PAPER, font_size=12),
                    *(_amount(name, amount) for name, amount in ALLOWANCE.items() if amount), of=[cut], height=545),
            label="Half the front of a bodice", code="paths.displace(side, ALLOWANCE[name])",
            caption="Ink is what is seen when it is worn, and red the cloth past the stitching. A curved seam gets 6, or it would pucker, a side that may be "
                    "let out gets 15 and the hem 40."),
        box(
            kit.comparison(
                kit.figure(drawing(*filled(folded.outline, RED), *filled(cloth.PIECE), *lined(cloth.prolonged(folded.lines["Shoulder"], 30), INK),
                                   *lined(cloth.prolonged(folded.lines["Armhole"], 30), INK), of=(x - 36, y - 36, 55, 85), height=240),
                           label="Two amounts meet", code="paths.crossings(side, next)",
                           caption=f"Where {ALLOWANCE['Shoulder']} meets {ALLOWANCE['Armhole']} each goes straight on until they cross. An offset has one amount for all."),
                pair(*(drawing(*corner(straight, up), of=near, height=240, flex="1 1 0", min_width=0) for up in (False, True)),
                     label="A hem cut straight on, then turned up", code="cloth.allowed(ALLOWANCE, mirrored=False)",
                     caption=f"The bodice narrows as it goes down, and so does its hem, in red. Turned up, in ink, it is too short by {short.bounds()[2]:.0f} mm at its edge."),
                pair(*(drawing(*corner(folded, up), of=near, height=240, flex="1 1 0", min_width=0) for up in (False, True)),
                     label="The same hem, mirrored", code="cloth.allowed(ALLOWANCE)",
                     caption=f"Its ends are the sides over it, folded down. Turned up they lie on one another, and {turned_up(folded)[1].area():z.0f} mm² is wanting."),
                grid_template_columns="1fr 2fr 2fr"),
            kit.columns(
                box(kit.table([(name, f"{length:.0f}", f"{ALLOWANCE[name]}", f"{folded.lines[name].length():.0f}", _signed(folded.lines[name].length() - length, 0))
                           for name, length in lengths.items()], heads=("side", "sewn, mm", "allowed", "cut, mm", "longer by")),
                    text(f"The piece is {cloth.PIECE.area() / 100:,.0f} cm² and what is cut for it {cut.area() / 100:,.0f}: {1 - cloth.PIECE.area() / cut.area():.0%} of the cloth is never seen.",
                 classes="caption"), gap=12),
                kit.figure(drawing(*filled(paths.subtract(pointed, collar), ROSE), *filled(blunt, RED), *filled(collar), of=[pointed], height=170),
                           label="A point is blunted", code="paths.offset(collar, 9, miterlimit=2)",
                           caption=f"Where a side meets the next in a point, the cloth past it would run {long:.0f} mm out, in rose, and be a lump inside the collar."),
                spans=(7, 5)), gap=22),
        spans=(4, 8))


def _amount(name: str, amount: float):
    """The amount of a side, beside the middle of it, on the cloth that it buys."""
    line = cloth.SIDES[name]
    x, y, angle = paths.displace(line, amount).point_at_length(0.44 * line.length())
    return label(f"{amount}", x + 14 * sin(angle), y - 14 * np.cos(angle), color=RED, font_size=13, font_weight=700)


def dressed():
    """Six edges, each done to a thing for a reason."""
    swatch, sheet = Path.rect(-48, -38, 96, 76), Path.rect(-56, -34, 112, 68)
    ring, slots = edges.disc()
    twist = edges.spun(0.55, 48, 66)
    printed, worn = edges.printed(edges.MARK, edges.FILM), edges.MARK
    after, before = edges.slotted(slots, twist), edges.slotted(slots, twist, bent_first=False)
    narrow = [f"{widest(pieces(cut)[0]):.1f}" for cut in (after, before)]
    shrunk = edges.FILM.transformed(edges.drawn_in, step=0.6)
    sleeve = edges.SLEEVE.transformed(edges.rolled(150), step=2)
    calls = [
        ("Pinked", lambda: edges.pinked(swatch, 4, 5), swatch, "Each thread that is cut on the slant is short, so little of the cloth can fray."),
        ("Scalloped", lambda: edges.scalloped(edges.COLLAR, 112, 9, 13), edges.COLLAR, "On the outer side alone. It is thirteen discs united, each less a hole."),
        ("Torn", lambda: edges.torn(sheet, 88, 9, 4), sheet, "Down one side, by chance, in steps that halve as they go finer."),
    ]
    shown = [kit.figure(drawing(*changed(given, call()), of=[given, call()], height=190), label=name, code=kit.source(call), caption=remark)
             for name, call, given, remark in calls]
    return kit.comparison(
        *shown,
        kit.figure(drawing(*filled(sleeve), *lined(Path.rect(-80, -30, 160, 60)), of=[sleeve, edges.SLEEVE], height=190), label="Rolled out",
                   code="SLEEVE.transformed(rolled(150))",
                   caption=f"A cup is a cone, so a straight band that goes round it lies flat as an arc. {edges.SLEEVE.area():,.0f} mm² before and {sleeve.area():,.0f} after."),
        pair(drawing(*filled(printed), *lined(edges.FILM), of=[edges.FILM, printed], height=190, flex="1 1 0", min_width=0),
             drawing(*filled(shrunk, STEEL), *filled(printed.transformed(edges.drawn_in, step=0.6)), *lined(worn, RED), of=[edges.FILM, printed], height=190, flex="1 1 0", min_width=0),
             label="Let out", code="MARK.transformed(let_out)",
             caption="Film shrinks onto a bottle and squeezes what is printed on it. So it is printed too wide, and comes out round."),
        pair(*(drawing(*filled(paths.subtract(ring, cut)), *filled(marked, RED), of=(1, -75, 36, 67), height=190, flex="1 1 0", min_width=0) for cut, marked in ((after, Path()), (before, before))),
             label="Twisted", code=f"widened(line.transformed(spun), {edges.SLOT})",
             caption=f"A brake pad crosses a slanted slot a little at a time. Bent as a line and then cut, a slot is {narrow[0]} wide. Bent with its width, in red, it is {narrow[1]} "
                     "and comes to points: no cutter makes that."))


def widest(outline: Path) -> float:
    """How wide the largest disc is that goes into an area."""
    low, high = 0.0, 20.0
    while high - low > 0.01:
        middle = (low + high) / 2
        low, high = (middle, high) if grown(outline, -middle / 2).area() > 1e-6 else (low, middle)
    return low


# What can be asked of an answer.


def edges_of():
    """Of three parts of the sheet, which edge was the stock's and which a cutter made."""
    flag = paths.subtract(shapes.xywh(-34, -16, 68, 32), Path.circle(-22, 0, 4.4), Path.circle(22, 0, 4.4), shapes.xywh(-10, -20, 20, 14, corner_radius=0))
    things = {
        "The key": (KEY, [lock.blank()], "Its blade was a blank, and all but five cuts of it still is."),
        "A clip": (flag, [Path.rect(-90, -16, 180, 32)], "Sawn from a longer bar of its own height, whose two long sides are kept."),
        "The stencil": (PLATE, [pieces(stencil(WORD, 6))[0].subpaths()[0]], "The plate had been cut to size before."),
    }
    figures = []
    for name, (part, stock, remark) in things.items():
        old, new = origins(part, [stock[0], part])
        share = new.length() / part.length()
        figures.append(kit.figure(
            drawing(*lined(old, INK, 2), *lined(new, RED, 2), of=[part], height=170),
            kit.meter((1 - share, share), bar=(INK, RED), track=False), text("origins(part, [stock, part])", classes="code"),
            label=name, caption=f"{new.length():,.0f} of {part.length():,.0f} mm is new, and is to be deburred. {remark}"))
    left, right = Path.rect(0, 0, 60, 34), Path.rect(50, 0, 70, 34)
    whole = paths.union(left, right)
    figures.append(kit.figure(
        drawing(*lined(left, ASH, 1, stroke_dasharray=(4, 3)), *lined(right, ASH, 1, stroke_dasharray=(4, 3)),
                *lined(whole, INK, 2), *lined(together([Path.line(0, 0, 120, 0), Path.line(0, 34, 120, 34)]), GREY, 3), of=[whole], height=170),
        kit.meter((68 / whole.length(), 240 / whole.length()), bar=(INK, GREY), track=False), text("paths.union(left, right)", classes="code"),
        label="Where it cannot be told",
        caption=f"An answer does not say where its edges came from, so each was asked at its middle which outline it lies on. Of two bars laid over one another by 10 the "
                f"{len(paths.corners(whole))} sides are one of the first's, one of the second's and, in grey, two that belong to both."))
    return kit.comparison(*figures)


def amounts():
    """An amount run to its end: a pocket that is cleared, and three islands that grow together."""
    pocket = paths.subtract(Path.rounded_rect(0, 0, 160, 96, 10), Path.circle(56, 46, 14), Path.rounded_rect(100, -8, 16, 60, 5))
    steps = [TOOL + 2 * TOOL * (1 - OVERLAP) * at for at in range(12)]
    passes = [(step, grown(pocket, -step)) for step in steps]
    passes = [(step, outline) for step, outline in passes if outline.area() > 0.5]
    feed = 1200
    rows = [(f"{step:g}", f"{len(pieces(outline))}", f"{outline.area():,.0f}", f"{outline.length():,.0f}", f"{outline.length() / feed * 60:.1f} s") for step, outline in passes]
    whole, loops = sum(outline.length() for _, outline in passes), sum(len(outline.subpaths()) for _, outline in passes)
    missed = paths.subtract(pocket, *(grown(outline, TOOL) for _, outline in passes))
    islands = paths.union(placed(shapes.blob(3, radius=17, amplitude=0.3), -30, 4), placed(shapes.blob(8, radius=12, amplitude=0.35), 12, -8),
                          placed(shapes.blob(5, radius=9, amplitude=0.3), 53, 12))
    depths = [2, 4, 6, 8, 11, 14, 18]
    around = [(depth, grown(islands, depth)) for depth in depths]
    counted = [(depth, len(pieces(grown(islands, depth)))) for depth in np.arange(0, 18.5, 0.5)]
    joins = [depth for (depth, count), (_, before) in zip(counted[1:], counted) if count < before]
    parting = {"apart": [(float(depth), count) for depth, count in counted if depth <= joins[-1]][:-1] + [(float(joins[-1]), 2)],
               "one": [(float(joins[-1]), 2), *((float(depth), count) for depth, count in counted if depth >= joins[-1])]}
    return kit.columns(
        kit.figure(drawing(*filled(paths.subtract(Path.rect(-60, -60, 280, 220), pocket), STEEL), *(line for _, outline in passes for line in lined(outline, RED if len(pieces(outline)) > 1 else INK, 1.5)),
                           *lined(pocket, INK, 1), of=(-13, -8.6, 186, 113.27), height=338),
                   label="A pocket cleared from its walls inward", code="grown(pocket, -distance)",
                   caption=f"The cutter is {2 * TOOL} wide, and each pass goes over {OVERLAP:.0%} of what the one before it cleared. A pass is red where the area has come apart: what is left to clear "
                           "is then in several places, and each is finished by itself."),
        box(kit.table(rows, heads=("in by", "pieces", "area", "length", "takes")),
            text(f"In mm and mm². {whole / 1000:.1f} m of tool path, {whole / feed:.1f} minutes at {feed:,} mm a minute. The tool goes from one loop to the next {loops - 1} times, "
                 f"and is as round as before: {missed.area():.0f} mm² stay, in red, where the bar meets the wall.", classes="caption"),
            drawing(*filled(paths.subtract(Path.rect(-60, -60, 280, 220), pocket), STEEL), *filled(missed, RED), *lined(Path.circle(100 - TOOL, TOOL, TOOL), INK), of=(82, -5.4, 52, 14.72), height=92),
            gap=12, margin_top=22),
        kit.figure(drawing(*filled(islands), *(line for depth, outline in around for line in lined(outline, RED if len(pieces(outline)) == 1 else ASH, 1.25)),
                           of=[around[-1][1]], height=212), kit.chart(parting, curve="step-after", marked="one", height=118, x=(0, 18), y=(0, 3.4), y_ticks=(1, 2, 3),
                                                                      x_tick_format=lambda value: f"{value:g} mm"), text("grown(islands, distance)", classes="code"),
                   label="Three islands, and the sea round them",
                   caption=f"Pieces against distance. Two become one at half of what lies between them, here {' and '.join(f'{at:g}' for at in joins)} mm. Red is where all are one. "
                           "Every line is grown from the coast, never from the line before."),
        spans=(5, 3, 4))


def job():
    """A gasket step by step, the same steps in another order, and where it is too thin."""
    made = [*accumulate(JOB, lambda outline, step: step(outline), initial=RINGS)]
    steps = shelf([(name, kit.source(step), before, after, remark) for name, step, before, after, remark in zip(
        DONE, JOB, made, made[1:], ("Rings round the two bores are given.", "So that no hollow is sharper than the die can be bent, and none tears.",
                                    f"{len(BORES)} bores, {len(BOLTS)} bolts and {len(WATER)} ways for water.", "Out all round by half a kerf, and in at the holes."))], 184)
    order = [JOB[0], JOB[2], JOB[1]]
    failed = apply(order, RINGS)
    lost = [hole for hole in BOLTS + WATER + BORES if paths.intersect(hole, failed).area() > 1]
    every_hole = BORES + BOLTS + WATER
    rows = [(name, f"{holes(outline)}", f"{len(every_hole) - holes(outline)}", f"{outline.area():,.0f}", f"{outline.length():,.0f}")
            for name, outline in (("As listed", GASKET), ("Filled last", failed))]
    thin = thinner(GASKET, GAUGE)
    land = 2 * BORES[1].nearest(0, 0)[3]
    return [
        steps,
        kit.columns(kit.comparison(
            kit.figure(drawing(*filled(failed), *filled(together(lost), RED), *(line for each in lost for line in lined(each, PAPER)), of=[failed], height=276),
                       label="The same steps, with the hollows filled last", code="apply([JOB[0], JOB[2], JOB[1]], RINGS)",
                       caption=f"What fills hollows fills holes too, if they are there by then. {len(lost)} of {len(every_hole)} are gone, and the bolts, in red, go nowhere."),
            kit.figure(drawing(*filled(GASKET, STEEL), *filled(thin, RED), of=[GASKET], height=276),
                       label=f"Where the right one is less than {GAUGE} wide", code=f"paths.subtract(gasket, opening(gasket, {GAUGE} / 2))",
                       caption=f"The two steps make a gauge: what a disc of that width cannot get into is thinner than it. It is {thin.area():.0f} mm² between the bores, where {land:.0f} are left and there is "
                               "fire on both sides. A head gasket blows there first.")),
            box(kit.table(rows, heads=("mm, mm²", "holes", "lost", "area", "cut")),
                text("A job is a list of functions, each given what the one before it answered. So its order may be changed, and it may be given another outline.", classes="caption"),
                kit.listing("JOB = [", *(f"    {kit.source(step)}," for step in JOB), "]", marked=("closing",), font_size=10.5, white_space="pre-wrap"), gap=14, margin_top=22),
            spans=(9, 3)),
    ]


def every():
    """Each job on each thing, and whether the thing still does what it is for."""
    head = [text("", classes="label"), *(text(name, classes="label") for name in THINGS)]
    cells = []
    for name, step in JOBS.items():
        cells.append(column(text(name, classes="label"), text(kit.source(step).removeprefix("lambda outline: "), classes="code"), gap=6, padding_right=10))
        for thing, use in THINGS.values():
            answer = step(thing)
            good, does = use(answer)
            cells.append(column(drawing(*(changed(thing, answer) if name != "As it was cut" else filled(thing)), of=view(thing, margin=0.08), height=92),
                                column(text(f"{counted(len(pieces(answer)), 'piece')}, {counted(holes(answer), 'hole')}", classes="caption"),
                                       text(does, classes="caption", color=INK if good else RED, font_weight=400 if good else 700), gap=1), gap=6))
    return box(*head, *cells, display="grid", grid_template_columns=f"150px repeat({len(THINGS)}, minmax(0px, 1fr))", column_gap=16, row_gap=16)


NEST = nested(SHEET, PARTS, KERF)


def account():
    """The sum that a sheet comes to when it has been cut."""
    whole, skeleton, slugs = SHEET.area(), NEST.skeleton.area(), NEST.slugs.area()
    figures = [
        (f"{whole:,.0f}", "mm²", "One sheet of brass, and every part of it. The key alone is lacquered"),
        (f"{NEST.parts:,.0f}", "mm²", f"{len(PARTS)} parts, {NEST.parts / whole:.0%} of it"),
        (f"{NEST.kerf:,.0f}", "mm²", f"of kerf, {KERF} wide: dust"),
        (f"{skeleton + slugs:,.0f}", "mm²", f"left, as one skeleton and {len(pieces(NEST.slugs))} slugs"),
        (f"{NEST.length / 1000:.2f}", "m", "that the cutter goes"),
    ]
    return kit.comparison(*(kit.numeral(value, unit, caption=remark, minor=True, font_size=44) for value, unit, remark in figures))


@sketch(size=(1440, 8192), pixel_ratio=2, capture_at=4.45)
def path_booleans():
    return kit.stage(
        stage(SHEET, PARTS, NEST, LOOP, 620), account(),
        kit.section("A lock, cut open", locks(), index=1, note="A blank less five cuts, and five pins that ask of it where they may stand. Its measures are of this sheet, not of a maker."),
        kit.section("Two outlines, four words", crossing(), index=2, note="The bits of two keys, each as its keyhole sees it. One word is changed."),
        kit.section("A tool has a width, and is round", tool(), orders(), index=3, note="What the cutter does to a line. The two steps below differ only in which comes first."),
        kit.section("Does it fit?", *fit(), index=4, note="A dovetail and the room it is given, on every side, in millimetres."),
        kit.section("Teeth that nobody drew", *teeth(), index=5, note=f"A tooth is {MODULE} × π from the next. With fewer than about 17 the rack that cuts them digs into their roots."),
        kit.section("Letters that hold together", *letters(), index=6, note="A stencil is what is left. Type is cut for what the ink will make of it."),
        kit.section("A piece of cloth", bodice(), index=7, note="Each side is allowed an amount of its own."),
        kit.section("An edge that is dressed", dressed(), index=8, note="Functions of the sketch, a few lines each. The last three are rules of x and y."),
        kit.section("Whose edge is it?", edges_of(), index=9, note="Ink where the stock ended, red where a cutter went, grey where both could be meant."),
        kit.section("An amount, from end to end", amounts(), index=10, note="It changes how many pieces there are, not only how large they are."),
        kit.section("A job is a list", *job(), index=11, note="A head gasket for two cylinders, and the order of its steps."),
        kit.section("Any job on any thing", every(), index=12, note="Each thing is asked what it is for. Red words: it no longer does that."),
        title="Cut from an outline",
        subtitle="Every part here is an outline that others were united with or taken from. Ink is what is kept, red what is added or in the way, "
                 "rose what is taken. Lengths are millimetres.",
        stylesheet=[kit.STYLESHEET, rule(".code", font_size=10.5, overflow_wrap="anywhere"), rule(".whole", height=4, border_width=(0, 1, 0, 0), border_color=INK)],
        footer="Edit a depth, a fit, a word or the order of a job, and what is cut and what is said of it follow. By hand, since no word of sigil.paths does it: an amount for "
               "each side of an outline, whose edge an edge was, which holes belong to which piece, and the area that a line has when it is as wide as a tool.")
