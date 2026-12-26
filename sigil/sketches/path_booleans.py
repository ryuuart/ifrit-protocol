"""Every operation that takes an outline and answers an outline, over its call, and a list of them run as a recipe.

Each picture is what one operation did to the outline it was given: ink where
it kept what was there, red where it added, rose where it took away. Under it
stand those three as shares of what it was given, on a bar whose mark is all of
that. First two outlines are joined, cut, crossed and told apart. Then one
outline is roughened, waved, drawn in, blown out and wound. Then an amount is
run from end to end, and each outline it gives is drawn and measured.

Any answer may be handed to the next operation, so a recipe is a list. Each
picture of one is what a step made of the picture before it. The same list runs
from last to first beneath, and on four other outlines at the foot.

``sigil.paths`` has the four of the first row and the offset. The distortions are
written here in a few lines each, on ``warp``, which moves every place of an outline.

EDIT THESE FIRST
  RECIPE: a step a line. Move one, change one, add one or drop one.
  OUTLINE: what the recipe is given. Any path: A, RING, LETTERS.
  A, B: the two outlines that are joined and cut, and where they stand.
  BENT: the outline that the row of distortions bends.
  DISTORTIONS: a call each, whose words are its caption. A reach, a wavelength, a wave, a seed, how far it blows out.
  RUNS: an outline, an operation and the amounts it is run through. ``linejoin`` is how an offset goes round a corner.
"""

from collections.abc import Callable
from functools import reduce
from itertools import accumulate
from math import ceil, log2, radians
from typing import NamedTuple

import numpy as np

from sigil import Graphics, Path, kit, motion, paths, shapes, sketch
from sigil.elements import box, rule, text
from sigil.text import layout

INK, ASH, RED, ROSE, GREY = (kit.PALETTE.figure, kit.PALETTE.ash, kit.PALETTE.warm, kit.PALETTE.rose, kit.PALETTE.sky)

RING = paths.subtract(shapes.circle(radius=88), shapes.circle(radius=46))
LETTERS = paths.union(layout("Rg", font_family=kit.SANS, font_weight=700, font_size=190).outline())

A = shapes.star(5, inner_radius=0.436, radius=78, x=-18)
B = shapes.circle(radius=52, x=34, y=18)
BENT = shapes.star(6, inner_radius=0.543, radius=70)
SQUIRCLE = shapes.superellipse(log2(3), radius=70)
OUTLINE = shapes.circle(radius=80)


# The operations that are not in the library. Each goes contour by contour, so a hole and a second piece are bent too.


def warp(outline: Path, move: Callable, every: float = 1000, step: float = 1.2) -> Path:
    """Every place of an outline moved: ``move(places, turns, count)`` answers where those of one contour go.

    A place is a complex number. A contour is shared into a whole ``count`` of parts, each ``every`` units long or
    nearly, and ``turns`` is how many of them lie before each place, so that what goes by it closes.
    """
    bent = Path()
    for contour in paths.union(outline).subpaths():         # united, so that a solid runs clockwise and a hole does not
        length = contour.length()
        count = max(1, round(length / every))
        even = np.linspace(0, length, count * 4 * ceil(length / count / step / 4), endpoint=False)
        along = np.union1d(even, [corner.distance % length for corner in paths.corners(contour)])
        moved = move(np.array([complex(*contour.point_at_length(place)[:2]) for place in along]), along / length * count, count)
        line = Path.polygon(np.stack([moved.real, moved.imag], 1))
        bent.extend(untangled(line) if contour.area() > 0 else untangled(line.reversed()).reversed())
    return paths.union(bent)


def untangled(contour: Path) -> Path:
    """A contour without the loops that run backward, which it makes where it is moved past itself in a corner."""
    left, top, width, height = contour.bounds()
    field = Path.rect(left - 1, top - 1, width + 2, height + 2)
    field.extend(contour)                                   # a backward loop is wound once back and once forth: a hole
    return paths.intersect(contour, field)


def outward(places: np.ndarray, reach: float) -> np.ndarray:
    """The way out of an outline at each of its places, which are to be moved up to ``reach`` along it.

    It turns from that of one side of a corner to that of the other from ``reach`` before it to as far after it, so that
    places moved out of a hollow corner do not run past one another.
    """
    near = min(max(1, round(reach / np.abs(places - np.roll(places, 1)).mean())), len(places) // 4)
    ahead = np.roll(places, -near) - np.roll(places, near)
    return -1j * ahead / np.maximum(np.abs(ahead), 1e-9)


def roughen(outline: Path, reach: float, grain: float, seed: int = 0) -> Path:
    """Each place moved in or out by chance, one throw every ``grain`` units and even between two."""
    def move(places, turns, count):
        throws = motion.random(np.arange(count + 1) % count, -reach, reach, seed=seed)
        return places + outward(places, reach) * np.interp(turns, np.arange(count + 1), throws)
    return warp(outline, move, every=grain)


def zigzag(outline: Path, reach: float, wavelength: float, wave: Callable = motion.sine) -> Path:
    """Each place moved in or out by a wave."""
    return warp(outline, lambda places, turns, count: places + outward(places, reach) * wave(turns, -reach, reach), every=wavelength)


def bloat(outline: Path, amount: float) -> Path:
    """Each place moved away from the middle of its contour, the farthest aside. Below 0 it is drawn in."""
    def move(places, turns, count):
        arms = places - places.mean()
        far = np.maximum(np.abs(arms) / np.abs(arms).max(), 1e-6)
        return places.mean() + arms * far ** (2 ** (-1.6 * amount) - 1)
    return warp(outline, move)


def twirl(outline: Path, angle: float) -> Path:
    """Each place turned about the middle of its contour, by all of ``angle`` there and by none at the farthest."""
    def move(places, turns, count):
        arms = places - places.mean()
        return places.mean() + arms * np.exp(1j * angle * (1 - np.abs(arms) / np.abs(arms).max()) ** 2)
    return warp(outline, move)


def apply(recipe: list[Callable], outline: Path) -> Path:
    """What the last step of a recipe answers, where each is given what the one before it answered."""
    return reduce(lambda outline, step: step(outline), recipe, outline)


# What is on the sheet.

BOOLEANS = {
    "Union": lambda: paths.union(A, B),
    "Subtract": lambda: paths.subtract(A, B),
    "Intersect": lambda: paths.intersect(A, B),
    "Exclude": lambda: paths.exclude(A, B),
}
DISTORTIONS = {
    "Roughen": lambda: roughen(BENT, 5, 7, seed=3),
    "Zigzag, sharp": lambda: zigzag(BENT, 6, 26, motion.triangle),
    "Zigzag, smooth": lambda: zigzag(BENT, 6, 26, motion.sine),
    "Pucker": lambda: bloat(BENT, -0.6),
    "Bloat": lambda: bloat(BENT, 0.7),
    "Twirl": lambda: twirl(BENT, radians(100)),
}
RUNS = {
    "Offset": (SQUIRCLE, lambda outline, distance: paths.offset(outline, distance, linejoin="round"), range(-44, 67, 22)),
    "Pucker and bloat": (BENT, lambda outline, amount: bloat(outline, amount), (-1, -0.6, -0.3, 0, 0.3, 0.6, 1)),
}
RECIPE = [
    lambda outline: paths.offset(outline, 18, linejoin="round"),
    lambda outline: zigzag(outline, 7, 30),
    lambda outline: roughen(outline, 2.5, 6, seed=11),
]
OTHERS = {
    "One with a hole": RING,
    "Letters": LETTERS,
    "The answer of an exclude": paths.exclude(A, B),
    "One with corners": BENT,
}


# How one is shown.


class Change(NamedTuple):
    """What an operation was given and what it answered, with its name, its call and the names of the outlines it is of."""

    label: str
    code: str
    given: Path
    answer: Path
    named: dict[str, Path] = {}

    def shares(self) -> tuple[float, float, float]:
        """How much of what was given is taken and how much kept, and how much is added to it."""
        kept, whole = paths.intersect(self.given, self.answer).area(), abs(self.given.area()) or 1
        return 1 - kept / whole, kept / whole, self.answer.area() / whole - kept / whole


def framed(pen: Graphics, outlines: list[Path], scale: float):
    """The pen's middle at the middle of some outlines, and the scale they are drawn at."""
    left, top, right, bottom = extent(outlines)
    pen.translate(pen.width / 2, pen.height / 2)
    pen.scale(scale)
    pen.translate(-(left + right) / 2, -(top + bottom) / 2)


def extent(outlines: list[Path]) -> tuple[float, float, float, float]:
    boxes = np.array([outline.bounds() for outline in outlines if outline.segments()] or [(0, 0, 1, 1)])
    return *boxes[:, :2].min(0), *(boxes[:, :2] + boxes[:, 2:]).max(0)


def pictured(change: Change, scale: float):
    """What was kept in ink, what was added in red and what was taken in rose, inside the lines of what was given."""
    given, answer, named = change.given, change.answer, change.named
    laid = [(paths.subtract(given, answer), ROSE), (paths.intersect(given, answer), INK), (paths.subtract(answer, given), RED)]

    def draw(pen: Graphics):
        framed(pen, [given, answer, *named.values()], scale)
        pen.no_stroke()
        for area, color in laid:
            pen.fill(color)
            pen.path(area)
        pen.no_fill()
        pen.stroke(ASH)
        pen.stroke_width(1 / scale)
        for outline in (given, *named.values()):
            pen.path(outline)
        pen.no_stroke()
        pen.fill(INK)
        pen.text_style(kit.SANS, 12 / scale, font_weight=700)
        pen.text_align("center", "middle")
        for name, outline in named.items():
            pen.text(name, *beyond(outline, [other for other in named.values() if other is not outline], 11 / scale))
    return draw


def beyond(outline: Path, others: list[Path], gap: float) -> tuple[float, float]:
    """A place just outside an outline, off the one of its places that is farthest from some others."""
    left, top, right, bottom = extent(others)
    middle, places = complex(left + right, top + bottom) / 2, np.array(outline.points()) @ (1, 1j)
    farthest = places[np.abs(places - middle).argmax()]
    farthest += gap * (farthest - middle) / abs(farthest - middle)
    return farthest.real, farthest.imag


def cornered(outline: Path) -> int:
    """How many corners an outline has, a rounded one among them where it is no mere facet of a curve."""
    return sum(abs(corner.turn) > radians(30) for corner in paths.corners(outline))


def shelf(changes: list[Change], width: float, height: float):
    """Changes side by side at one scale, each over its call and its shares, whose bars are at one scale too."""
    sizes = [extent([change.given, change.answer, *change.named.values()]) for change in changes]
    room = 44 if any(change.named for change in changes) else 24
    scale = min(min((width - room) / (right - left), (height - room) / (bottom - top)) for left, top, right, bottom in sizes)
    parts = [change.shares() for change in changes]
    longest = max(1 + added for _, _, added in parts)

    def shown(change: Change, taken: float, kept: float, added: float):
        return kit.figure(
            kit.well(pictured(change, scale), height=height),
            box(kit.meter((taken / longest, kept / longest, added / longest), bar=(ROSE, INK, RED), track=False),
                box(classes="whole", width=f"{100 / longest}%")),
            text(f"{kept:z.0%} kept, {added:z.0%} added, {taken:z.0%} taken\n"
                 f"{cornered(change.given)} corners, then {cornered(change.answer)}", classes="caption"),
            text(change.code, classes="code"),
            label=change.label)

    return kit.comparison([shown(change, *part) for change, part in zip(changes, parts)])


def run(given: Path, operation: Callable, amounts, name: str):
    """An operation at each of some amounts: its outlines about the one it was given, and what was measured of each."""
    answers = [operation(given, amount) for amount in amounts]

    def draw(pen: Graphics):
        left, top, right, bottom = extent(answers)
        scale = min((pen.width - 24) / (right - left), (pen.height - 24) / (bottom - top))
        framed(pen, answers, scale)
        pen.no_fill()
        for amount, answer in sorted(zip(amounts, answers), key=lambda run: -abs(run[0])):     # the one given is on top
            pen.stroke(RED if amount > 0 else GREY if amount < 0 else INK)
            pen.stroke_width((1.5 if amount else 4) / scale)
            pen.path(answer)

    rows = [(f"{amount:+g}".replace("-", "−") if amount else "0, as given", f"{answer.length():z,.0f}", f"{answer.area():z,.0f}",
             f"{answer.area() / given.area():z.2f}") for amount, answer in zip(amounts, answers)]
    return kit.columns(
        kit.figure(kit.well(draw, height=236), label=name, code=kit.source(operation)),
        kit.table(rows[::ceil(len(rows) / 8)], heads=("amount", "length", "area", "times"), margin_top=22))


def stages(outline: Path, recipe: list[Callable]):
    """What each step of a recipe made of what the step before it had answered, on nine of the twelve columns."""
    made = [*accumulate(recipe, lambda outline, step: step(outline), initial=outline)]
    return shelf([Change(f"Step {place}", kit.source(step), before, after)
                  for place, (step, before, after) in enumerate(zip(recipe, made, made[1:]), 1)], 1015 / len(recipe) - 20, 216)


@sketch(size=(1440, 2430), pixel_ratio=2)
def path_booleans():
    first, second, both, shared = (outline.area() for outline in (A, B, paths.union(A, B), paths.intersect(A, B)))
    onward, back = apply(RECIPE, OUTLINE), apply(RECIPE[::-1], OUTLINE)
    finish = lambda outline: apply(RECIPE, outline)
    return kit.stage(
        kit.section(
            "Two outlines in, one out",
            shelf([Change(name, kit.source(call), A, call(), {"A": A, "B": B}) for name, call in BOOLEANS.items()], 325, 206),
            index=1, note=f"A is what is given, and B is laid over it. A and B together come to their union and what they share: "
                          f"{first:,.1f} + {second:,.1f} = {both:,.1f} + {shared:z,.1f} square units."),
        kit.section(
            "One outline in, one out",
            shelf([Change(name, kit.source(call), BENT, call()) for name, call in DISTORTIONS.items()], 210, 190), index=2,
            note="Roughen and zigzag move each place along the way out of the outline, the others about its middle. "
                 "These are functions of the sketch, each a few lines."),
        kit.section("One amount, from end to end", kit.columns(*(run(given, call, amounts, name)
                                                                 for name, (given, call, amounts) in RUNS.items())), index=3,
                    note="Red above nought and grey below it. The heavy line is the outline that was given."),
        kit.columns(
            box(kit.section("A recipe", stages(OUTLINE, RECIPE), index=4,
                            note="Each step is given what the one before it answered, so this is one outline on its way."),
                kit.section("The same steps, from last to first", stages(OUTLINE, RECIPE[::-1]), index=5), gap=24),
            kit.section("What the order changes",
                        shelf([Change("One end over the other", "apply(RECIPE[::-1], OUTLINE)", onward, back)], 325, 325),
                        kit.table([(name, cornered(end), f"{end.length():z,.0f}", f"{end.area():z,.0f}")
                                   for name, end in (("First to last", onward), ("Last to first", back))],
                                  heads=("", "corners", "length", "area")), index=6),
            spans=(9, 3)),
        kit.section("The same recipe, given other outlines",
                    shelf([Change(name, kit.source(finish), given, finish(given)) for name, given in OTHERS.items()], 325, 206),
                    index=7, note="It is a list and knows no shape."),
        title="One outline, many operations",
        stylesheet=[kit.STYLESHEET, rule(".code", font_size=10.5),
                    rule(".whole", height=4, border_width=(0, 1, 0, 0), border_color=INK)],
        subtitle="An operation takes an outline and answers an outline, so what one answers may be given to the next. "
                 "Ink is what it kept, red what it added and rose what it took away.",
        footer="Edit a call or an outline, and its words, its picture and its numbers follow. A tick under a bar is all that "
               "was given. A corner is where an outline turns by more than 30 degrees.")
