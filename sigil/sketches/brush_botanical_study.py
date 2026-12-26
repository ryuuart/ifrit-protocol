"""Any outline wears any stack of covers in any pigment: a sprig painted from a list, and the crossing it is made of.

An outline is a path and knows no brush. A cover is a call that is handed a
region, a colour and the way the region grows, and knows no leaf. A pigment is
a colour. The sprig is a list of rows, each naming one of each and a place.
It is painted by the clock: the branch grows, and where it reaches a row the
covers of that row go on one after another, in the order of their stack.
Beneath it one stack is taken apart, every outline is crossed with every
cover, and one outline goes through every pigment.

EDIT THESE FIRST. Each is one word, and all that shows it follows.
  SPRIG: a row is an outline, a stack, a pigment, a foot, a length, and the way it grows, with its width,
    its bend and its stalk. Change "leaf" to "letter" and the letter is washed, hatched, veined and pencilled.
    A row more or fewer is a leaf more or fewer, and a berry is a row like the others.
  OUTLINES: any closed path with its foot at the origin that stands one unit high. It may have holes.
  COVERS: a call for each way of covering: its brush, how far a wash runs and which way, how cloudy it is
    and how dark it dries, how a hatch is spaced, how a mass is rubbed.
  STACKS: covers by name, from the first laid to the last. The order is the order of painting.
  PIGMENTS: the colours, for wet covers and dry ones alike, and EDGE, what one is where it dries or is pencilled.
  TAKEN, DYED: what the stack is taken apart on, and what goes through every pigment.
  BRANCH, PRESSURE, WOOD, BARK: the places the branch goes through, the hand along it, its colour and its brush.
  SCALE: how large every brush is at once. PAPER, TOOTH: the ground, and how rough it is. SEED: the chance in it all.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from itertools import cycle, groupby
from math import atan2, ceil, cos, degrees, hypot, pi, radians, sin, tau

import numpy as np

from sigil import Graphics, Image, Path, brush, fills, kit, paths, render_cpu, shapes, sketch, use_time
from sigil.brush import Drive
from sigil.color import css, rgba, with_alpha
from sigil.elements import box, canvas, rule, text
from sigil.motion import noise, smoothstep
from sigil.signals import computed
from sigil.text import layout

PAPER, TOOTH = "#f7f1de", 0.018
SCALE = 1.15
SEED = 11

# Pigments. EDGE is what one is where it dries dark or is drawn with a pencil.

PIGMENTS = {"viridian": "#1a4f38", "olive": "#788721", "petrol": "#0d666b", "carmine": "#bd1f1a", "ochre": "#ba6b1a",
            "sap": "#33784f"}
EDGE = lambda color: tuple(channel * share for channel, share in zip(rgba(color), (0.47, 0.48, 0.43, 1)))

# Outlines: each has its foot at the origin and stands one unit high.


def blade(half_width: Callable[[np.ndarray], np.ndarray]) -> Path:
    """An outline as far either side of an upright line as a function of the height says."""
    height = np.linspace(0, 1, 90)
    side = half_width(height)
    return Path.polygon(np.concatenate([np.stack([side, -height], 1), np.stack([-side, -height], 1)[::-1]]))


def letter(character: str) -> Path:
    drawn = layout(character, font_family="Helvetica", font_size=100, font_weight=700).outline()
    x, y, width, height = drawn.bounds()
    return drawn.transformed((1 / height, 0, 0, 1 / height, -(x + width / 2) / height, -y / height - 1))


OUTLINES = {
    "leaf": blade(lambda height: 0.27 * np.sin(pi * height) ** 0.72),
    "willow": blade(lambda height: 0.13 * np.sin(pi * height ** 0.8) ** 0.9 * (1 + 0.16 * (13 * height % 1))),
    "oak": blade(lambda height: 0.33 * np.sin(pi * height ** 1.2) ** 0.6 * (0.76 - 0.24 * np.cos(4.5 * tau * height))),
    "berry": Path.circle(0, -0.5, 0.5),
    "letter": letter("a"),
}


def resampled(ring: Path) -> np.ndarray:
    """Places evenly along a closed line: every x, every y, and every way it is heading there."""
    return np.array([ring.point_at_length(at) for at in np.linspace(0, ring.length(), 240, endpoint=False)]).T


# Covers: each is handed a region, a colour and the way the region grows, and is told nothing else.


def flat(pen: Graphics, region: Path, color, strength: float) -> None:
    pen.no_stroke()
    pen.fill(with_alpha(color, strength))
    pen.path(region)


def clouds(side: int = 256) -> Image:
    """White that comes and goes, by which a wash is thinned where the water stood and grainy where it sank in."""
    at = np.arange(side)
    levels = 0.75 * noise((at, at[:, None]), 0, 1, frequency=0.025, num_octaves=3, seed=SEED)
    levels = np.clip(3.2 * levels - 0.8, 0, 1) * 0.75 + np.random.default_rng(SEED).uniform(0, 0.25, (side, side))
    pixels = np.full((side, side, 4), 255, np.uint8)
    pixels[..., 3] = (255 * levels).round()
    return Image.from_rgba8(side, side, pixels)


CLOUD = clouds()


def wash(pen: Graphics, region: Path, color, angle: float, bleed: float, push: float, cloud: float,
         rim: float) -> None:
    """Thin copies of a region, each run out farther than the last and pushed along ``angle``."""
    # workaround: sigil.paths.displace fails on an outline with a side so short that one place of it is left, so each place is
    # moved by hand here, out along the way that the outline faces.
    rings = [resampled(ring) for ring in region.subpaths()]

    def spread(copy: int) -> Path:
        reach, moved = bleed * copy / 14, []
        for x, y, heading in rings:
            # The same stretches of the outline are wet in every copy, so there it runs and elsewhere it holds.
            wet = noise((x, y), -0.4, 1, frequency=0.03, seed=SEED)
            wet += 0.35 * noise((x, y, copy), frequency=0.12, num_octaves=3, seed=SEED)
            moved.append(np.stack([x + reach * (wet * np.sin(heading) + push * cos(angle)),
                                   y + reach * (push * sin(angle) - wet * np.cos(heading))], 1))
        return Path.polygons(moved)

    with pen.layer(blend_mode="multiply"):
        for copy in range(15):
            flat(pen, spread(copy), color, 0.05)
        with pen.layer(blend_mode="destination-out", opacity=cloud):
            pen.fill(CLOUD.pattern("reflect"))
            pen.rect(0, 0, pen.width, pen.height)
        pen.no_fill()
        for copy, width in ((4, 1), (7, 1.8), (9, 3)):
            pen.stroke(with_alpha(color, rim / 3))
            pen.stroke_width(width)
            pen.path(spread(copy))


def veins(pen: Graphics, region: Path, color, angle: float, apart: float, size: float) -> None:
    """A rib up the middle of any region, and lines from it to either side, found by measuring across the region."""
    way, aside = np.array([cos(angle), sin(angle)]), np.array([-sin(angle), cos(angle)])
    across = np.array([[line.point_at_length(at)[:2] for at in (0, line.length())]
                       for line in brush.hatch(region, 4, angle=angle + pi / 2).subpaths()])
    heights = (across @ way).mean(1).round(1)
    middles = np.array([[height, np.ptp(reach) / 2 + reach.min()] for height in np.unique(heights)
                        for reach in [across[heights == height] @ aside]])
    # A rib bends slowly, so where the region jumps to one side the rib goes there over some way.
    middles[:, 1] = np.convolve(np.pad(middles[:, 1], 4, mode="edge"), np.full(9, 1 / 9), "valid")
    middles = np.concatenate([middles[:1] - (30, 0), middles, middles[-1:] + (30, 0)])
    rib = middles @ (way, aside)
    for side in (-1, 1):
        half = paths.intersect(region, Path.polygon(np.concatenate([rib, rib[::-1] + side * 999 * aside])))
        brush.paint(pen, brush.hatch(half, apart, angle=angle + side * radians(52)), brush.pencil, color=EDGE(color),
                    size=0.7 * size, pressure=(1, 0.6) if side > 0 else (0.6, 1))
    with pen.layer(clip=region):
        brush.paint(pen, Path.polygon(rib, closed=False), brush.pencil, color=EDGE(color), size=1.3 * size, pressure=(1, 1, 0.6))


COVERS = {
    "flat": lambda pen, region, color, angle: flat(pen, region, color, strength=0.16),
    "wash": lambda pen, region, color, angle: wash(pen, region, color, angle, bleed=9, push=0.4, cloud=0.75, rim=0.6),
    "mass": lambda pen, region, color, angle: brush.paint(
        pen, brush.hatch(region, (5, 13), angle=angle + 1.3, jitter=0.5), brush.pastel, color=color, size=SCALE * 8),
    "hatch": lambda pen, region, color, angle: brush.paint(
        pen, brush.hatch(region, (2.5, 5, 14), angle=angle, jitter=0.2), brush.pencil, color=EDGE(color), size=SCALE * 1.1),
    "veins": lambda pen, region, color, angle: veins(pen, region, color, angle, apart=15, size=SCALE * 2.2),
    "outline": lambda pen, region, color, angle: brush.paint(pen, region, brush.pencil, color=EDGE(color), size=SCALE * 2.4),
}

STACKS = {
    "wet": ("flat", "wash", "hatch", "veins", "outline"),
    "dry": ("flat", "mass", "veins", "outline"),
    "fruit": ("wash", "outline"),
}

# The sprig.


@dataclass
class Row:
    """One thing on the sprig: what it is cut to, what it is covered with, in what, and where it grows."""
    outline: str
    stack: str
    pigment: str
    foot: tuple[float, float]
    length: float
    grows: float                                # which way, in radians, clockwise from the right
    width: float = 1.0                          # times as wide as the outline is
    bend: float = 0.0                           # how far its middle is bowed aside, as a share of the length
    stalk: float = 12.0


WOOD, BARK = "#45331f", replace(brush.charcoal, size=13, bristles=11, spacing=0.3, scatter=0.4, density=0.95, flow=0.45,
                                density_by=Drive("pressure", (0.02, 0.35, 1)), size_by=Drive("random", (0.3, 0.8, 2)))
BRANCH = shapes.curve([(145, 718), (292, 624), (452, 526), (624, 407), (778, 258), (906, 102)])
PRESSURE = 0.24, 1, 0.72, 0.96, 0.54, 0.1
END = 902, 111

SPRIG = [
    Row("leaf", "wet", "viridian", (286, 626), 184, -2.45, 0.97, -0.10),
    Row("leaf", "dry", "sap", (354, 584), 196, 0.34, 1.02, 0.13),
    Row("leaf", "wet", "petrol", (434, 536), 205, -2.48, 1.03, 0.09),
    Row("leaf", "wet", "olive", (503, 487), 192, 0.12, 0.98, -0.11),
    Row("leaf", "dry", "ochre", (584, 431), 211, -2.57, 1.07, -0.08),
    Row("leaf", "wet", "viridian", (650, 373), 185, -0.06, 0.94, 0.12),
    Row("leaf", "wet", "sap", (720, 310), 180, -2.62, 1.03, 0.10),
    Row("leaf", "dry", "petrol", (779, 248), 157, -0.46, 1.01, -0.08),
    Row("leaf", "wet", "olive", (829, 190), 139, -2.68, 1.04, 0.06),
    Row("leaf", "wet", "ochre", (865, 147), 115, -0.63, 1.06, -0.06),
    *[Row("berry", "fruit", "carmine", END, across, atan2(y, x), stalk=max(hypot(x, y) - across / 2, 0))
      for x, y, across in ((1, 0, 24), (34, 17, 29), (16, 40, 34), (55, 49, 24), (-14, 55, 29), (32, 79, 34), (69, 8, 24))],
]


# The rows that differ in their place alone are told as one.
GROUPS = [list(group) for _, group in groupby(enumerate(SPRIG), lambda each: (each[1].outline, each[1].stack, each[1].pigment))]
NAMES = [f"{group[0][0] + 1}–{group[-1][0] + 1}" if len(group) > 1 else f"{group[0][0] + 1}" for group in GROUPS]


def placed(outline: Path, foot=(0, 0), length: float = 1, grows: float = -pi / 2, width: float = 1, bend: float = 0,
           stalk: float = 0) -> Path:
    """An outline set on its foot, grown to a length one way and bowed, with the unsteady edge of a thing drawn by hand."""
    rings = []
    for ring in outline.subpaths():
        across, up, _ = resampled(ring)
        along, across = stalk - length * up, length * (width * across + bend * np.sin(pi * np.clip(-up, 0, 1)))
        across, along = (place + 0.8 * noise((across, along), frequency=0.07, seed=seed)
                         for seed, place in enumerate((across, along)))
        rings.append(np.stack([foot[0] + along * cos(grows) - across * sin(grows),
                               foot[1] + along * sin(grows) + across * cos(grows)], 1))
    made = Path.polygons(rings)
    return made if made.area() > 0 else made.reversed()


# What is laid, once, as a picture that is then shown and measured.

ROOM = 24                                       # units round a region, for what runs on past it


def laid(draw: Callable[[Graphics], object], width: float, height: float) -> Image:
    pen = Graphics(width, height)
    draw(pen)
    return render_cpu(pen.finish(), width, height, pixel_ratio=2, reference=False)


@dataclass
class Painted:
    """A region under a stack of covers, and where the picture of it goes."""
    region: Path
    stack: Sequence[str]
    pigment: str
    grows: float = -pi / 2

    def __post_init__(self):
        x, y, width, height = self.region.bounds()
        self.x, self.y, self.width, self.height = x - ROOM, y - ROOM, ceil(width) + 2 * ROOM, ceil(height) + 2 * ROOM
        self.near = self.region.transformed((1, 0, 0, 1, -self.x, -self.y))
        self.image = laid(self.paint, self.width, self.height)

    def paint(self, pen: Graphics) -> None:
        for cover in self.stack:
            COVERS[cover](pen, self.near, PIGMENTS[self.pigment], self.grows)

    def show(self, pen: Graphics) -> None:
        with pen.layer(blend_mode="multiply"):
            pen.image(self.image, self.x, self.y, self.width, self.height)

    def hidden(self) -> tuple[float, float]:
        """How much of the region the covers hide, and how much of them lies past it, as shares of the region."""
        whole = laid(lambda pen: flat(pen, self.near, "black", 1), self.width, self.height)
        marks, within = (np.frombuffer(image.rgba8(), np.uint8)[3::4] / 255 for image in (self.image, whole))
        return (marks * within).sum() / within.sum(), (marks * (1 - within)).sum() / within.sum()


# How each is shown.

TAKEN = "leaf", "petrol"                        # the outline and the pigment that a stack is taken apart on
DYED = "leaf", "wet"                            # the outline and the stack that go through every pigment

INK, ASH, HAIR = kit.PALETTE.figure, kit.PALETTE.ash, kit.PALETTE.rule
GROW, APART, LOOP = 5.0, 0.42, 16.0             # seconds the branch grows, from one cover to the next, and the whole round


def specimen(outline: str, stack: Sequence[str], pigment: str, height: float = 150, foot: float = 14):
    """An outline standing on a paper of its own under some covers, and how much of it they hide."""
    region = placed(OUTLINES[outline], length=height - 2 * foot)
    painted = Painted(region, stack, pigment)

    def draw(pen: Graphics):
        pen.image(fills.grain(PAPER, amount=TOOTH, size=1.4), 0, 0, pen.width, pen.height)
        pen.translate(pen.width / 2, height - foot)
        painted.show(pen)

    share, past = painted.hidden()
    return kit.well(draw, height=height, padding=0), f"{share:.0%} hidden, {past:.0%} past"


def sprig(time):
    """The rows painted along the branch by the clock, and the table of them."""
    regions = [placed(OUTLINES[row.outline], row.foot, row.length, row.grows, row.width, row.bend, row.stalk) for row in SPRIG]
    steps = [[Painted(region, STACKS[row.stack][:count], row.pigment, row.grows) for count in range(1, len(STACKS[row.stack]) + 1)]
             for row, region in zip(SPRIG, regions)]
    # A row waits for the branch to come as far as its foot.
    starts = [GROW * BRANCH.nearest(*row.foot)[2] / BRANCH.length() + 0.12 * place for place, row in enumerate(SPRIG)]
    grown = computed(lambda: float(smoothstep(0, GROW, time() % LOOP)))
    counts = computed(lambda: tuple(min(max(ceil((time() % LOOP - start) / APART), 0), len(step))
                                    for start, step in zip(starts, steps)))

    def beside(name: str, place: int) -> np.ndarray:
        """Where a number stands: past the tip, or else at the side that is farthest from everything painted."""
        row = SPRIG[place]
        way, aside = np.array([cos(row.grows), sin(row.grows)]), np.array([-sin(row.grows), cos(row.grows)])
        whole = row.stalk + row.length
        spots = [row.foot + along * way + across * aside
                 for along, across in ((whole + 10 + 3 * len(name), 0), (0.55 * whole, 0.38 * whole), (0.55 * whole, -0.38 * whole))]
        gaps = [min(-region.nearest(*spot)[3] if region.contains(*spot) else region.nearest(*spot)[3] for region in regions)
                for spot in spots]
        return spots[0] if gaps[0] > 8 else spots[int(np.argmax(gaps))]

    tags = [beside(name, group[-1][0]) for name, group in zip(NAMES, GROUPS)]
    everything = Path()
    for path in (BRANCH, *regions, *(Path.circle(*tag, 14) for tag in tags)):
        everything.extend(path)
    left, top, wide, high = everything.bounds()

    def draw(pen: Graphics):
        pen.image(fills.grain(PAPER, amount=TOOTH, size=1.4), 0, 0, pen.width, pen.height)
        scale = min((pen.width - 48) / wide, (pen.height - 48) / high)
        pen.translate(pen.width / 2, pen.height / 2)
        pen.scale(scale)
        pen.translate(-left - wide / 2, -top - high / 2)
        brush.paint(pen, BRANCH, BARK, color=WOOD, size=SCALE * BARK.size, pressure=PRESSURE, end=grown())
        for place, (row, step, count) in enumerate(zip(SPRIG, steps, counts())):
            if count:
                out = np.array([cos(row.grows), sin(row.grows)])
                brush.paint(pen, Path.line(*row.foot, *(row.foot + (row.stalk + 5) * out)), brush.pencil, color=WOOD, size=SCALE * 3)
                step[count - 1].show(pen)
        pen.no_stroke()
        pen.fill(INK)
        pen.text_style(kit.SANS, 11 / scale)
        pen.text_align("center", "middle")
        for name, group, at in zip(NAMES, GROUPS, tags):
            if counts()[group[-1][0]]:
                pen.text(name, *at)

    def painting() -> int | None:
        """The last of the groups in which a row is under the brush."""
        busy = [number for number, group in enumerate(GROUPS) if any(0 < counts()[place] < len(steps[place]) for place, _ in group)]
        return busy[-1] if busy else None

    rows = []
    for name, group in zip(NAMES, GROUPS):
        row = group[0][1]
        lengths = sorted({each.length for _, each in group})
        rows.append((name, row.outline, row.stack,
                     box(box(width=10, height=10, background=PIGMENTS[row.pigment]), row.pigment, flex_direction="row", gap=6,
                         align_items="center"),
                     "–".join(f"{length:.0f}" for length in lengths[::max(len(lengths) - 1, 1)]),
                     f"{-degrees(row.grows):.0f}°" if len(group) == 1 else "all ways"))
    return kit.well(draw, height=TALL, padding=0), kit.table(
        rows, heads=("", "outline", "stack", "pigment", "long", "grows"), left=(1, 2, 3), marked=computed(painting),
        grid_template_columns="44px 1fr 1fr 1.4fr 60px 60px")


def crossing():
    """Every outline under every cover alone, and then under every stack."""
    pigments = dict(zip(OUTLINES, cycle(PIGMENTS)))
    heads = kit.comparison("", [box(text(name.capitalize(), classes="label"),
                                    text(f"{len(path.subpaths()) - 1 or 'no'} hole{'s' * (len(path.subpaths()) != 2)}, {pigments[name]}",
                                         classes="caption"))
                                for name, path in OUTLINES.items()], columns=len(OUTLINES) + 1)
    lines = [heads]
    for name, stack, call in [*((name, (name,), kit.source(call)) for name, call in COVERS.items()),
                              *((name, stack, " + ".join(stack)) for name, stack in STACKS.items())]:
        cells = []
        for outline in OUTLINES:
            well, said = specimen(outline, stack, pigments[outline])
            cells.append(box(well, text(said, classes="caption"), gap=5))
        lines.append(kit.comparison(box(text(name.capitalize(), classes="label"), text(call, classes="code"), gap=6), cells,
                                    columns=len(OUTLINES) + 1))
    return box(lines, gap=16)


TALL = 58 + 27 * len(GROUPS) + 203 * ceil(len(PIGMENTS) / 3)
HEIGHT = TALL + 595 + 187 * (len(COVERS) + len(STACKS))


@sketch(size=(1440, HEIGHT), pixel_ratio=2, capture_at=12.0, tags=("Drawing/Brushes",))
def brush_botanical_study():
    picture, rows = sprig(use_time())
    everything = tuple(COVERS)

    def taken(stack: Sequence[str], label: str):
        well, said = specimen(TAKEN[0], stack, TAKEN[1])
        return kit.figure(well, label=label, caption=said)

    def dyed(name: str):
        well, _ = specimen(DYED[0], STACKS[DYED[1]], name, height=132)
        return kit.figure(well, label=name.capitalize(), caption=f"{PIGMENTS[name]}, dries {css(EDGE(PIGMENTS[name]))[:7]}")

    return kit.stage(
        kit.columns(
            kit.section("A sprig, a row for each leaf", picture, index=1,
                        note="The branch grows, and each row is painted when it is reached."),
            box(kit.section("The rows", rows, index=2),
                kit.section("Any pigment", kit.comparison([dyed(name) for name in PIGMENTS], columns=3), index=3,
                            code=" ".join(DYED)), gap=24),
            spans=(8, 4)),
        kit.section("A stack, a cover at a time", kit.comparison(
            [taken(everything[:count + 1], f"+ {name}" if count else name.capitalize()) for count, name in enumerate(everything)],
            taken(everything[::-1], "Last to first")), index=4,
            note="Each is laid over what is there. A dry mass dulls the lines that it goes over, and a wash leaves them."),
        kit.section("Any outline, any cover", crossing(), index=5,
                    note="A cover is handed a region, a colour and the way it grows, and knows nothing more of what it covers."),
        title="Field study, wet + dry", stylesheet=[kit.STYLESHEET, rule(".code", font_size=10.5)],
        subtitle="Any outline wears any stack of covers in any pigment. Change a word in a row and the others stand.",
        footer="Hidden is how much of the paper inside the outline is covered, and past is what lies outside it, "
               "as a share of the same area.")
