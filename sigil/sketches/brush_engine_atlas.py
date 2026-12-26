"""Everything a natural-media brush is made of and laid on: the tools, the fields, the region and the two pictures.

Every tool lies along one line, once and then six times over, and how much of
the paper each pass hides is read from its own pixels. A field is asked, at
every step of an outline, which way to turn, and what it makes of the outline
is painted as a wash. One region with a hole in it is covered in every way
there is. Last, a brush is made of two pictures, a shape and a grain: one arc
is painted in every row, each row changes what the brush says, and one place
of it is shown again larger.

The passes are laid one a second while the arcs are written, and then all of
it stands.

EDIT THESE FIRST. The sheet is as tall as what they come to.
  OWN: tools made of the ones in stock, a call each. An entry more is a row more, and a brush
    that is added to sigil.brush has a row by itself. LEAD is what the pencils are made of, and
    DIAMOND is a tip: any path or picture.
  INKS: the pigments that the rows go through, any number of them. PAPER: what they are laid on.
  SCALE, PASSES, STRAY, ENDS, HAND: how large every tool is, how often the second column goes over
    the line, how far a pass may stray, the pressure at the two ends of the line, and how much less
    than that a pass may press.
  FIELDS, FIELD: which way to turn at a place, and the name of the one that bends the wash.
  OUTLINE: what is bent and washed. WASH, RIM: its colour, and the brush round it, or None.
  REGION, WAYS: what is covered, with any holes, by FILL_RULE, and how, a call each.
  MASS, SWINGS, HATCH, HATCHING: the large one alone: the brush and the colour it is massed in, the
    arms that swing it, and the brush, the colour and the lines of the hatch over it.
  SHAPE, GRAIN: two pictures, a call each that draws one or reads it from a file.
  TOOTH, GRAINED: the paper and the tip that are made of them, with how large and how deep the grain is.
  ARC, PRESSURE: the line of the last rows and the hand along it. ROWS: what each brush says.
  SEED: the chance in the passes, the grain, the wash and the strokes that are swung.
"""

from collections.abc import Callable
from dataclasses import replace
from math import asin, ceil, cos, degrees, hypot, pi, sin

import numpy as np

from sigil import Gradient, Graphics, Image, Path, brush, kit, paths, render_cpu, shapes, sketch, use_time
from sigil.brush import Brush, Drive
from sigil.color import with_alpha
from sigil.elements import box, canvas, rule, text
from sigil.fills import tile
from sigil.motion import smoothstep
from sigil.signals import computed

PAPER = "#f6efde"
SOOT, PETROL, GREEN, VERMILION, OCHRE, VIOLET = INKS = "#1a1f29", "#1f526b", "#1f7a61", "#d1422e", "#8c520a", "#7a387a"
SEA, RUST = "#1a5c70", "#b84724"
INK, ASH, HAIR, RED = kit.PALETTE.figure, kit.PALETTE.ash, kit.PALETTE.rule, kit.PALETTE.warm
SEED = 5
LOOP = 14.0                                     # seconds from one laying of the sheet to the next

# 1. The tools.

SCALE, PASSES, STRAY, ENDS, HAND = 1.5, 6, 2, (0.75, 1), 0.12
LEAD = replace(brush.pencil, bristles=7, scatter=0.45, size_by=(), dab_by=Drive("random", (0.4, 1, 1.9)),
               density_by=Drive("pressure", (0.12, 1), over=(0.68, 1)))
DIAMOND = Path.rounded_rect(0, 0, 0.72, 0.72, 0.08)
SWELL = Drive("progress", (0.28, 1.18, 0.28))

STOCK = {name.replace("_", " ").capitalize(): getattr(brush, name) for name in brush.__all__
         if isinstance(getattr(brush, name), Brush)}
OWN = {
    "2B": lambda: replace(LEAD, size=12, dab=0.13, density=1),
    "HB": lambda: replace(LEAD, size=10, dab=0.13, density=0.75),
    "2H": lambda: replace(LEAD, size=9, dab=0.1, density=0.6, flow=0.6),
    "Coloured pencil": lambda: replace(LEAD, size=9, dab=0.2, scatter=0.25, flow=0.3),
    "Technical pen": lambda: replace(brush.ink, size=3, size_by=()),
    "Broad marker": lambda: replace(brush.marker, size=20, blend_mode="normal"),
    "Diamond": lambda: Brush(size=15, tip=DIAMOND, rotate="45deg", spacing="5.5px", scatter=0.08, flow=0.22,
                             size_by=SWELL),
}

# 2. The fields: a function of a place, in units from the top left of the well, that answers an angle.

FIELDS = {
    "hand": lambda x, y: 0.18 * np.sin(0.045 * x + 0.021 * y),
    "waves": lambda x, y: 0.42 * np.sin(0.018 * x),
    "seabed": lambda x, y: 0.24 * np.sin(0.011 * x + 0.006 * y) - 0.18,
    "zigzag": lambda x, y: np.where(np.sin(0.08 * x) < 0, -0.55, 0.55),
    "columns": lambda x, y: pi / 2 + 0.12 * np.sin(0.025 * y),
    "curved": lambda x, y: pi / 2 + np.arctan2(y, x),
    "spiral": lambda x, y: 0.42 * pi + np.arctan2(y, x),
}
FIELD = "waves"
SIDE = 440                                      # the well that an outline or a region stands in is as wide and as tall
OUTLINE = shapes.blob(SEED, lobes=9, amplitude=0.16, radius=140, x=SIDE / 2, y=SIDE / 2)
WASH, RIM = GREEN, replace(LEAD, size=8, dab=0.2, density=0.6)

# 3. The region.

REGION = Path.polygons([[(56, 52), (406, 32), (378, 408), (34, 384)], [(152, 142), (302, 134), (294, 290), (136, 278)]])
FILL_RULE = "evenodd"
MASS = replace(brush.crayon, size=24, dab=0.05, bristles=17, density=0.55, density_by=Drive("pressure", (0.1, 1))), VERMILION
GAPS = 11, 36                                    # units from one stroke of the mass to the next, on one side and on the other
SWINGS = (3.52, 0.5), (3.7, 1.0)               # which way each elbow lies, and how far off, as ``swung`` takes them
HATCH = replace(brush.ink, size=1.7, spacing=0.4, size_by=Drive("random", (0.4, 1))), VIOLET
HATCHING = lambda: joined(brush.hatch(REGION, (34, 11, 4, 11, 34), angle="35deg", fill_rule=FILL_RULE))

# 4. The two pictures.


def chisel(side: int = 192) -> Graphics:
    """A soft-edged chisel, dark on white, as the shape of a tip is drawn or scanned."""
    drawing = Graphics(side, side)
    drawing.clear("white")
    drawing.no_stroke()
    drawing.translate(side / 2, side / 2)
    drawing.scale(0.48 * side, 0.31 * side)
    drawing.fill(Gradient.radial(0, 0, 1, [("black", 0), ("#141414", 0.56), ("white", 1)]))
    drawing.circle(0, 0, 1)
    return drawing


def speckle(side: int = 128, coarse: float = 0.2) -> Image:
    """A tile of grey grain, light where a mark is to be kept, that meets itself at every edge."""
    field = np.random.default_rng(SEED).normal(size=(side, side))
    waves = np.hypot(*np.meshgrid(np.fft.fftfreq(side), np.fft.fftfreq(side)))
    field = np.fft.ifft2(np.fft.fft2(field) * np.exp(-((waves / coarse) ** 2))).real
    pixels = np.full((side, side, 4), 255, np.uint8)
    pixels[..., :3] = (np.clip(0.5 + 0.35 * field / field.std(), 0, 1) * 255)[..., None]
    return Image.from_rgba8(side, side, pixels)


SHAPE, GRAIN = lambda: chisel(), lambda: speckle()
ARC = shapes.curve([(20, 91), (280, 35), (590, 99), (880, 47)])
PRESSURE = (0.35, 1, 0.9, 0.3)
LARGER = 4                                      # how many times as large the place where two strokes cross is shown again


def seen(picture: Graphics | Image) -> Image:
    return picture if isinstance(picture, Image) else render_cpu(picture.finish(), picture.width, picture.height)


def light(picture: Graphics | Image) -> np.ndarray:
    """How light a picture is, pixel by pixel, from 0 to 1."""
    drawn = seen(picture)
    pixels = np.frombuffer(drawn.rgba8(), np.uint8).reshape(drawn.height, drawn.width, 4) / 255
    return pixels[..., :3] @ (0.2126, 0.7152, 0.0722)


def cover(share: np.ndarray) -> Image:
    """White that covers as much as it is told, which is what a tip and a paper are read by."""
    pixels = np.full((*share.shape, 4), 255, np.uint8)
    pixels[..., 3] = (share * 255).round()
    return Image.from_rgba8(share.shape[1], share.shape[0], pixels)


SHAPED, GRAINY = seen(SHAPE()), seen(GRAIN())


# A brush has no word for how deep its grain is, nor for grain that rides on the dab, so both are worked into its pictures.


def on_paper(scale: float, depth: float):
    """The grain standing still on the surface, so many units to a pixel of it."""
    return tile(cover(1 - depth * (1 - light(GRAINY))), size=GRAINY.width * scale)


def on_dab(scale: float, depth: float) -> Image:
    """The shape with the grain in it, of which one tile is as large as that share of the dab."""
    wide, high = SHAPED.width, SHAPED.height
    grain = Graphics(wide, high)
    grain.no_stroke()
    larger = scale * max(wide, high) / GRAINY.width
    grain.scale(larger)
    grain.fill(GRAINY.pattern())
    grain.rect(0, 0, wide / larger, high / larger)
    return cover((1 - light(SHAPED)) * (1 - depth * (1 - light(grain))))


TIP = cover(1 - light(SHAPED))
TOOTH = lambda: on_paper(scale=0.7, depth=0.85)
GRAINED = lambda: on_dab(scale=0.86, depth=0.9)
PLAIN = lambda: Brush(size=46, tip=TIP, spacing=0.09, flow=0.75, size_by=Drive("pressure"))
PICTURED = PLAIN()
ACROSS = Path.line(150, 36, 380, 112)
ROWS = [
    ("Shape alone", SOOT, [ARC], PLAIN, "An even stroke with a soft edge."),
    ("Spacing, scatter, turn", SOOT, [ARC], lambda: replace(
        PICTURED, size=40, spacing=0.16, scatter=0.22, rotate_by=Drive("random", (-0.55, 0.55))),
     "No two dabs lie alike, and the edge breaks up."),
    ("Grain on the paper", SEA, [ARC, ACROSS], lambda: replace(PICTURED, size=52, paper=TOOTH()),
     "Every stroke laid from one place meets the same grain."),
    ("Grain on each dab", RUST, [ARC], lambda: replace(
        PICTURED, size=52, tip=GRAINED(), size_by=Drive("pressure", (0.22, 0.45, 1))),
     "Dabs this close draw the grain out into threads."),
]


# What is made by hand, since sigil.brush has no word for it. Each takes any path.


def resampled(path: Path, step: float = 4) -> np.ndarray:
    """Places evenly along a path, a row each: x, y and the way it is heading."""
    return np.array([path.point_at_length(along) for along in np.linspace(0, path.length(), round(path.length() / step),
                                                                           endpoint=False)])


def bent(path: Path, field: Callable) -> Path:
    """A closed path of which every step turns by what the field answers there.

    ``sigil.paths.displace`` moves a path by the distance along it, and a field goes by the place.
    """
    places = resampled(path)[:, :2]
    steps, turned = np.roll(places, -1, 0) - places, field(*places.T)
    across, down = steps.T
    steps = np.stack([across * np.cos(turned) - down * np.sin(turned), across * np.sin(turned) + down * np.cos(turned)], 1)
    # What it fails to close by is shared out among the steps, and it stands about the middle it stood about.
    walked = np.cumsum(steps - steps.mean(0), 0)
    return Path.polygon(walked - walked.mean(0) + places.mean(0))


def wandering(chance: np.random.Generator, count: int, finest: int) -> np.ndarray:
    """A line that strays about 0 by about 1 and comes round to where it began."""
    waves = np.arange(1, finest + 1)[:, None]
    along = np.linspace(0, 2 * pi, count, endpoint=False)
    return (np.sin(waves * along + chance.uniform(0, 2 * pi, waves.shape)) / waves ** 0.7).sum(0) / 1.5


def flood(pen: Graphics, region: Path, color: str, *, bleed: float = 9, copies: int = 18) -> None:
    """A wash that runs on past its outline, thin copies one over another, where ``brush.fill`` stops at the outline."""
    chance = np.random.default_rng(SEED)
    x, y, width, height = region.bounds()
    edges = []
    for edge in region.subpaths():
        places, (across, down, heading) = resampled(edge), resampled(edge).T
        outward = np.stack([np.sin(heading), -np.cos(heading)], 1)
        inside = region.contains(*(places[0, :2] + 2 * outward[0]), FILL_RULE)
        # The same stretches of the outline are wet in every copy, so there it runs and elsewhere it holds.
        wet = np.clip(0.55 + 0.5 * wandering(chance, len(places), 7), 0.1, None)
        edges.append((np.stack([across, down], 1), outward * (-1 if inside else 1) * wet[:, None]))

    def spread(reach: float) -> Path:
        return Path.polygons([places + outward * (reach + 0.4 * bleed * wandering(chance, len(places), 40))[:, None]
                              for places, outward in edges])

    with pen.layer(blend_mode="multiply"):
        pen.no_stroke()
        pen.fill_rule(FILL_RULE)
        pen.fill(with_alpha(color, 0.09))
        for copy in range(copies):
            pen.path(spread(bleed * abs(chance.normal(0, 0.8)) - 2))
        # Clean water lifts the pigment in blooms, and what is left of it settles in the grain of the paper and at the rim.
        with pen.layer(blend_mode="destination-out", clip=region, fill_rule=FILL_RULE):
            for bloom in range(90):
                middle, size = chance.normal((x + width / 2, y + height / 2), (width / 3, height / 3)), chance.uniform(9, 60)
                pen.fill(Gradient.radial(*middle, size, [(with_alpha("white", 0.05), 0), (with_alpha("white", 0.12), 0.9),
                                                         ("transparent", 1)]))
                pen.circle(*middle, size)
        with pen.layer(blend_mode="destination-out", opacity=0.3):
            pen.fill(cover(1 - light(GRAINY)).pattern())
            pen.rect(x - 40, y - 40, width + 80, height + 80)
        pen.no_fill()
        for line in range(3):
            pen.stroke(with_alpha(color, 0.22))
            pen.stroke_width(chance.uniform(0.7, 2.2))
            pen.path(spread(bleed * 0.3))


def elbow_of(region: Path, turn: float, reach: float) -> tuple[float, float, float]:
    """Where an arm swings from, and how far that is from the middle of a region."""
    x, y, width, height = region.bounds()
    away = hypot(width, height) * (0.5 + reach)
    return x + width / 2 + away * cos(turn), y + height / 2 + away * sin(turn), away


def swung(region: Path, gaps: tuple[float, float], turn: float, reach: float = 1.0) -> Path:
    """Strokes across a region as an arm swings them from beyond it, where ``brush.hatch`` rules them straight.

    The gap from one to the next goes from the first of ``gaps`` to the second. ``turn`` is which way the elbow lies,
    and ``reach`` how far off, as a share of the region's own size.
    """
    chance = np.random.default_rng(SEED)
    size = hypot(*region.bounds()[2:])
    *elbow, away = elbow_of(region, turn, reach)
    near, facing, open_by = away - size / 2, turn + pi, asin(size / 2 / away)
    strokes, radius = [], near
    while radius < near + size:
        angles = np.linspace(facing - open_by, facing + open_by, round(2 * open_by * radius / 4))
        wobble = radius + 1.5 * np.sin(angles * 9 + chance.uniform(0, 6))
        places = np.stack([elbow[0] + wobble * np.cos(angles), elbow[1] + wobble * np.sin(angles)], 1)
        inside = np.array([region.contains(*place, FILL_RULE) for place in places])
        if chance.random() < 0.35:              # a stroke that breaks off, and is taken up again
            broken = chance.integers(len(places))
            inside[broken:broken + 4] = False
        ends = np.flatnonzero(np.diff(np.concatenate([[False], inside, [False]])))
        strokes += [places[start:end] for start, end in ends.reshape(-1, 2) if end - start > 2]
        radius += (gaps[0] + (gaps[1] - gaps[0]) * (radius - near) / size) * chance.uniform(0.7, 1.3)
    made = Path()
    for stroke in strokes:
        made.extend(Path.polygon(stroke, closed=False))
    return made


def joined(lines: Path) -> Path:
    """The straight lines of a hatch laid without lifting the pen: along one and back along the next.

    Where a hole parts a line in two, the pen goes on over the hole. The lines are those of ``brush.hatch`` with no ``jitter``.
    """
    pieces = np.array([[line.point_at_length(at)[:2] for at in (0, line.length())] for line in lines.subpaths()])
    way = pieces[0, 1] - pieces[0, 0]
    way /= hypot(*way)
    aside = (pieces.mean(1) @ (-way[1], way[0])).round(1)
    laid = []
    for number, line in enumerate(np.unique(aside)):
        ends = pieces[aside == line].reshape(-1, 2)
        ends = ends[np.argsort(ends @ way)]
        laid.append(ends[::-1] if number % 2 else ends)
    return Path.polygon(np.concatenate(laid), closed=False)


WAYS = {
    "Its outline": lambda pen: brush.paint(pen, REGION, brush.charcoal, color=SOOT, size=30),
    "Ruled": lambda pen: brush.paint(
        pen, brush.hatch(REGION, 13, angle="-35deg", fill_rule=FILL_RULE), brush.ink, color=VIOLET, size=2),
    "Ruled, crowding": lambda pen: brush.paint(
        pen, brush.hatch(REGION, (4, 26), angle="55deg", jitter=0.1, fill_rule=FILL_RULE), brush.pencil, color=PETROL, size=5),
    "Swung from an elbow": lambda pen: brush.paint(pen, swung(REGION, (12, 12), turn=2.95), brush.crayon, color=VERMILION),
    "Rubbed all over": lambda pen: brush.fill(pen, REGION, brush.pastel, color=OCHRE, size=44, fill_rule=FILL_RULE),
    "Brushed until dry": lambda pen: brush.fill(
        pen, REGION, brush.dry_brush, color=SOOT, size=70, angle="80deg", fill_rule=FILL_RULE),
    "Washed, dried at the edge": lambda pen: brush.fill(
        pen, REGION, brush.watercolor, color=PETROL, size=60, edge=0.7, fill_rule=FILL_RULE),
    "Flooded, past the edge": lambda pen: flood(pen, REGION, GREEN),
}


# What was laid, read from its own pixels.


def laid(draw: Callable[[Graphics], object], width: float = SIDE, height: float = SIDE) -> Image:
    """What a drawing leaves on nothing, two pixels to a unit: what is shown, and what is measured.

    Some of these are a hundred thousand dabs, which are laid this once and then shown as one picture.
    """
    pen = Graphics(width, height)
    draw(pen)
    return render_cpu(pen.finish(), width, height, pixel_ratio=2, reference=False)


def hidden(marks: Image, area: Path) -> tuple[float, float]:
    """How much of an area is hidden under some marks, and how much of them lies past it, as shares of the area."""
    def whole(pen: Graphics):
        pen.no_stroke()
        pen.fill_rule(FILL_RULE)
        pen.path(area)

    covered, within = (np.frombuffer(image.rgba8(), np.uint8)[3::4] / 255
                       for image in (marks, laid(whole, marks.width / 2, marks.height / 2)))
    return (covered * within).sum() / within.sum(), (covered * (1 - within)).sum() / within.sum()


# How each is shown.

ONCE, OVER = 140, 166                           # how wide the two papers of a tool are
STRAYS = np.random.default_rng(SEED).uniform(-STRAY, STRAY, (PASSES, 2))
PRESSES = 1 - np.random.default_rng(SEED).uniform(0, HAND, PASSES)


def pass_of(pen: Graphics, tool: Brush, color: str, number: int) -> None:
    """One going over of the line, a little beside the others and pressed a little otherwise."""
    start, end, presses = (*STRAYS[number], PRESSES[number]) if number else (0, 0, 1)
    line = Path.line(20, pen.height / 2 + 3 + start, pen.width - 20, pen.height / 2 - 3 + end)
    brush.paint(pen, line, tool, color=color, pressure=[presses * end for end in ENDS],
                seed=SEED + number)


def tools(called: dict[str, tuple[Brush, str]], first: int, count, tall: float):
    """A row for every tool: once, over and over, and how much of the paper is hidden after each pass."""
    rows = []
    for place, (name, (tool, call)) in enumerate(called.items(), first):
        tool, color = replace(tool, size=tool.size * SCALE), INKS[place % len(INKS)]
        # Half as wide as the tool, so that it is the middle of the stroke that is asked and not its loose edge.
        band = brush.ribbon(Path.line(30, tall / 2 + 3, OVER - 30, tall / 2 - 3), tool.size / 2)
        shares = [hidden(laid(lambda pen: [pass_of(pen, tool, color, number) for number in range(passes)],
                              OVER, tall), band)[0] for passes in range(1, PASSES + 1)]

        def once(pen: Graphics, tool=tool, color=color):
            pen.clear(PAPER)
            pass_of(pen, tool, color, 0)

        def over(pen: Graphics, tool=tool, color=color):
            pen.clear(PAPER)
            for number in range(count()):
                pass_of(pen, tool, color, number)

        def built(pen: Graphics, shares=shares):
            foot, high, wide = tall / 2 + 22, 44, pen.width / PASSES
            pen.no_stroke()
            for number, share in enumerate(shares[:count()], 1):
                pen.fill(RED if number == count() else INK)
                pen.rect((number - 1) * wide, foot - high * share, wide - 2, high * share)
            pen.fill(HAIR)
            pen.rect(0, foot, pen.width - 2, 1)
            pen.rect(0, foot - high, pen.width - 2, 1)

        rows.append((box(text(name, classes="label"), text(call, classes="code"), gap=3, justify_content="center", height=tall),
                     canvas(once, width=ONCE, height=tall, overflow="hidden"),
                     canvas(over, width=OVER, height=tall, overflow="hidden"),
                     canvas(built, width=66, height=tall),
                     *(box(f"{share:.0%}", height=tall, justify_content="center", align_items="flex-end")
                       for share in (shares[0], shares[-1]))))
    return kit.table(rows, heads=("", "one pass", f"{PASSES} passes", "hidden after", "1", f"{PASSES}"), left=(1, 2, 3),
                     grid_template_columns=f"1fr {ONCE + 12}px {OVER + 12}px 78px 40px 46px", stylesheet=ROWS_OF_TOOLS)


def framed(draw: Callable[[Graphics], object], width: float, height: float):
    """A paper with a drawing in a square of ``SIDE``, as much of its middle as there is room for."""
    def shown(pen: Graphics):
        pen.clear(PAPER)
        pen.scale(width / SIDE)
        pen.translate(0, (height * SIDE / width - SIDE) / 2)
        draw(pen)
    return kit.well(shown, width=width, height=height, padding=0)


def pasted(picture: Image) -> Callable[[Graphics], object]:
    return lambda pen: pen.image(picture, 0, 0, SIDE, SIDE)


def headings(pen: Graphics, field: Callable, apart: float = 22, weight: float = 1.6) -> None:
    """A short line at every so many units, the way the field answers there."""
    x, y = (places.ravel() for places in np.mgrid[apart / 2:SIDE:apart, apart / 2:SIDE:apart])
    turned = field(x, y)
    reach = 0.36 * apart * np.stack([np.cos(turned), np.sin(turned)], 1)
    middle = np.stack([x, y], 1)
    pen.no_fill()
    pen.stroke("#b9ae98")
    pen.stroke_width(weight)
    pen.path(Path.lines(np.stack([middle - reach, middle + reach], 1)))


def washed(pen: Graphics) -> None:
    ring = bent(OUTLINE, FIELDS[FIELD])
    headings(pen, FIELDS[FIELD], weight=1)
    flood(pen, ring, WASH)
    if RIM:
        brush.paint(pen, ring, RIM, color=PETROL, seed=SEED)


def bending(name: str, field: Callable):
    """What one field makes of the outline, which stands behind it as it was."""
    ring, turned = bent(OUTLINE, field), field(*resampled(OUTLINE)[:, :2].T)

    def draw(pen: Graphics):
        headings(pen, field)
        pen.no_fill()
        pen.stroke_width(2)
        pen.stroke(ASH)
        pen.path(OUTLINE)
        pen.stroke_width(4.5)
        pen.stroke(RED if name == FIELD else INK)
        pen.path(ring)

    low, high = (round(degrees(angle)) for angle in (turned.min(), turned.max()))
    return kit.figure(framed(draw, 210, 150), label=name.capitalize(), code=kit.source(field),
                      caption=f"Turned {low}° to {high}°, with {abs(ring.area() / OUTLINE.area()):.0%} of its area."
                      .replace("-", "−"))


def steps_turned():
    """The outline at a few of its steps: the way it went there, and the way the field has it go."""
    places = resampled(OUTLINE, OUTLINE.length() / 16)
    turned = FIELDS[FIELD](*places[:, :2].T)

    def draw(pen: Graphics):
        pen.no_fill()
        pen.stroke(ASH)
        pen.stroke_width(2)
        pen.path(OUTLINE)
        for (x, y, heading), turn in zip(places, turned):
            with pen.state():
                pen.translate(x, y)
                pen.rotate(heading)
                pen.line(0, 0, 44, 0)
                pen.rotate(turn)
                pen.stroke(RED)
                pen.stroke_width(4.5)
                pen.line(0, 0, 44, 0)

    return kit.figure(framed(draw, 210, 150), label="A step at a time", code="bent(OUTLINE, field)",
                      caption=f"Grey is the way it went, red the way {FIELD} turns it.")


def covering(name: str, way: Callable):
    marks = laid(way)
    share, past = hidden(marks, REGION)
    return kit.figure(framed(pasted(marks), 210, 200), label=name, code=kit.source(way),
                      caption=f"{share:.0%} hidden, " + (f"and {past:.0%} as much past the edge." if past >= 0.005
                                                         else "none past the edge."))


def massed(pen: Graphics) -> None:
    """The mass in swings, no two strokes pressed alike, and round every edge; and the hatch over it."""
    tool, color = MASS
    chance = np.random.default_rng(SEED)
    for swing in SWINGS:
        for number, stroke in enumerate(swung(REGION, GAPS, *swing).subpaths()):
            brush.paint(pen, stroke, tool, color=color, pressure=chance.uniform(0, 1), seed=number)
    brush.paint(pen, REGION, tool, color=color, size=0.4 * tool.size, seed=SEED)
    brush.paint(pen, HATCHING(), HATCH[0], color=HATCH[1])


def elbows(pen: Graphics) -> None:
    """The strokes of the mass as lines, with the place that each swing of them goes round."""
    x, y, width, height = REGION.bounds()
    places = [elbow_of(REGION, *swing)[:2] for swing in SWINGS]
    left, top = np.min([*places, (x, y)], 0) - 20
    right, foot = np.max([*places, (x + width, y + height)], 0) + 20
    pen.clear(PAPER)
    scale = min(pen.width / (right - left), pen.height / (foot - top))
    pen.translate(pen.width / 2, pen.height / 2)
    pen.scale(scale)
    pen.translate(-(left + right) / 2, -(top + foot) / 2)
    for place, (swing, elbow) in enumerate(zip(SWINGS, places)):
        color = (MASS[1], ASH, INK)[place % 3]
        pen.no_fill()
        pen.stroke(color)
        pen.stroke_width(0.8 / scale)
        pen.path(swung(REGION, GAPS, *swing))
        pen.line(*elbow, x + width / 2, y + height / 2)
        pen.no_stroke()
        pen.fill(color)
        pen.circle(*elbow, 3.5 / scale)


def picture_row(index: str, name: str, color: str, lines: list[Path], call: Callable, remark: str, written):
    """What a brush says, the arc by it, and one place of that arc drawn larger."""
    tool = call()
    dabs = brush.dabs(ARC, tool, pressure=PRESSURE, seed=SEED)
    apart, widths = ARC.length() / len(dabs.position), dabs.scale[:, 0]
    met = paths.crossings(ARC, ACROSS, width=1)
    x, y = met[0].point if met else ARC.point_at_length(ARC.length() / 2)[:2]
    wide, high = 210 / LARGER, 130 / LARGER     # how much of the arc the last well has room for

    def strokes() -> Graphics:
        sheet = Graphics(900, 130)
        for place, path in enumerate(lines):
            end = min(max(written() * len(lines) - place, 0), 1)
            brush.paint(sheet, path, tool, color=color, pressure=PRESSURE, seed=SEED + place, end=end)
        return sheet

    def whole(pen: Graphics):
        pen.clear(PAPER)
        pen.draw(strokes())
        pen.no_fill()
        pen.stroke(RED)
        pen.stroke_width(1)
        pen.rect(x - wide / 2, y - high / 2, wide, high)

    def closer(pen: Graphics):
        pen.clear(PAPER)
        pen.scale(LARGER)
        pen.draw(strokes(), wide / 2 - x, high / 2 - y)

    return kit.columns(
        box(kit.tag(index, text(name, classes="label")), text(kit.source(call), classes="code"),
            text(f"{len(dabs.position):,} dabs, {apart:.1f} units apart, {widths.min():.0f} to {widths.max():.0f} wide. {remark}",
                 classes="caption"), gap=6),
        kit.well(whole, height=130, padding=0), kit.well(closer, height=130, padding=0), spans=(2, 8, 2))


def covered(paint) -> Callable[[Graphics], object]:
    """What a tip or a paper lets through, as soot on the paper."""
    def draw(pen: Graphics):
        pen.clear(PAPER)
        pen.no_stroke()
        with pen.layer():
            pen.fill(SOOT)
            pen.rect(0, 0, pen.width, pen.height)
            with pen.layer(blend_mode="destination-in"):
                if isinstance(paint, Image):
                    pen.image(paint, 0, 0, pen.width, pen.height)
                else:
                    pen.fill(paint)
                    pen.rect(0, 0, pen.width, pen.height)
    return draw


def share_of(tip: Graphics | Image) -> float:
    """How much of its square a tip covers."""
    return np.frombuffer(seen(tip).rgba8(), np.uint8)[3::4].mean() / 255


def pictures():
    """The two pictures as they are drawn, and what is made of them."""
    def shown(draw, label, code, caption):
        return kit.figure(kit.well(draw, height=210, padding=0), label=label, code=code, caption=caption)

    def tiled(pen: Graphics):
        pen.no_stroke()
        pen.fill(tile(GRAINY, size=pen.width / 2))
        pen.rect(0, 0, pen.width, pen.height)

    grained = GRAINED()
    return kit.comparison(
        shown(lambda pen: pen.image(SHAPED, 0, 0, pen.width, pen.height), "Shape", f"SHAPE = {kit.source(SHAPE)}",
              "As it is drawn or scanned. The darker it is, the more it covers."),
        shown(covered(TIP), "Shape, as a tip", "cover(1 - light(SHAPE))", f"One dab, which covers {share_of(TIP):.0%} of its square."),
        shown(tiled, "Grain", f"GRAIN = {kit.source(GRAIN)}", "Laid as a tile. The lighter it is, the more a mark keeps."),
        shown(covered(TOOTH()), "Grain, as a paper", kit.source(TOOTH),
              "It stands still on the sheet. The deeper it is, the more of a stroke it holds back."),
        shown(covered(grained), "Both, as a tip", kit.source(GRAINED),
              f"The grain rides along. The dab covers {share_of(grained):.0%} of its square."),
        how_wide())


def pressed(tool: Brush) -> np.ndarray:
    """How wide the dabs of a brush are as a share of its size, over the pressure from none to all."""
    line = Path.line(0, 0, 400, 0)
    dabs = brush.dabs(line, tool, pressure=(0, 1))
    return np.stack([dabs.position[:, 0] / 400, dabs.scale[:, 0] / tool.size], 1)


def how_wide():
    """A line for every way that the brushes of the rows answer the hand, named by the rows that have it."""
    at, ways = np.linspace(0, 1, 9), []
    for place, row in enumerate(ROWS):
        line, name = pressed(row[3]()), chr(ord("A") + place)
        wide = np.interp(at, *line.T)
        same = next((names for names, other, _ in ways if np.abs(wide - other).max() < 0.03), None)
        if same:
            same.append(name)
        else:
            ways.append(([name], wide, line))
    lines = {" ".join(names): line for names, _, line in ways}
    *_, last = lines
    ends = "; ".join(f"{name}: {line[0, 1]:.0%} to {line[-1, 1]:.0%}" for name, line in lines.items())
    return kit.figure(kit.chart(lines, marked=last, height=196,
                                names_at={name: 0.72 - 0.62 * place / max(len(lines) - 1, 1) for place, name in enumerate(lines)},
                                x_ticks={0: "none", 1: "all"}, y_ticks=(0, 0.5, 1), y_tick_format=".0%"),
                      label="How wide, for a pressure", caption=f"As a share of the brush. {ends}.")


ROWS_OF_TOOLS = [
    rule(".cell", padding=0, justify_content="center"),
    rule(".cell.measured", padding=(0, 0, 0, 12)),
    rule(".cell.heads", padding=(0, 0, 5)),
    rule(".cell.heads.measured", padding=(0, 0, 5, 12)),
]

SHEET = [
    kit.STYLESHEET,
    rule(".code", font_size=10.5),
    rule(".listing", font_size=10.5, white_space="pre-wrap"),
]


STOCK_TALL, OWN_TALL, ACROSS_THE_SHEET = 60, 90, 4
HEIGHT = round(
    790 + max(len(STOCK) * (STOCK_TALL + 1), len(OWN) * (OWN_TALL + 1))
    + max(490, 240 * ceil((len(FIELDS) + 1) / ACROSS_THE_SHEET)) + max(740, 345 * ceil(len(WAYS) / ACROSS_THE_SHEET))
    + 142 * len(ROWS))


@sketch(size=(1440, HEIGHT), pixel_ratio=2, capture_at=9.0, tags=("Drawing/Brushes",))
def brush_engine_atlas():
    time = use_time()
    count = computed(lambda: min(1 + int(time() % LOOP), PASSES))
    written = computed(lambda: float(smoothstep(0.2, PASSES, time() % LOOP)))

    stock = {name: (tool, f"brush.{name.lower().replace(' ', '_')}") for name, tool in STOCK.items()}
    own = {name: (call(), kit.source(call)) for name, call in OWN.items()}
    return kit.stage(
        kit.columns(
            kit.section("The tools in stock", tools(stock, 0, count, tall=STOCK_TALL), index=1,
                        note="The bars are how much of the paper is hidden. Marker and watercolour multiply, and darken."),
            kit.section("Tools made of them", tools(own, len(stock), count, tall=OWN_TALL), index=2,
                        note="A few words changed, or a tip of one’s own. LEAD is the pencil with loose grain.")),
        kit.section("A field bends an outline", kit.columns(
            kit.figure(framed(pasted(laid(washed)), SIDE, 426), label=f"Bent by {FIELD}, and washed",
                       code=f'flood(pen, bent(OUTLINE, FIELDS["{FIELD}"]), WASH)',
                       caption="The wash runs on past the outline" + (", and the pencil goes round where the outline is." if RIM else ".")),
            kit.comparison(steps_turned(), [bending(name, field) for name, field in FIELDS.items()], columns=ACROSS_THE_SHEET), spans=(4, 8)),
            index=3, note="A field answers which way to turn at a place, and is asked at every step round."),
        kit.section("One region, every way of covering it", kit.columns(
            box(kit.figure(framed(pasted(laid(massed)), SIDE, SIDE), label="A mass, and a hatch over it", code=kit.source(HATCHING),
                           caption="Strokes that swing and are not pressed alike, then every edge, then one line laid back and forth, "
                                   "which goes on over whatever parts it."),
                kit.figure(kit.well(elbows, height=190, padding=0), code="swung(REGION, GAPS, turn, reach)",
                           caption="Each swing goes round an elbow of its own: " + " and ".join(
                               f"{len(swung(REGION, GAPS, *swing).subpaths())} strokes" for swing in SWINGS) + "."), gap=16),
            kit.comparison([covering(name, way) for name, way in WAYS.items()], columns=ACROSS_THE_SHEET), spans=(4, 8)),
            index=4, note="One outline, with whatever holes it has, given to each by its name.", code=f'FILL_RULE = "{FILL_RULE}"'),
        kit.section("A brush made of two pictures", pictures(),
                    [picture_row(chr(ord("A") + place), *row, written) for place, row in enumerate(ROWS)], index=5,
                    note="One arc, one hand, and each row changes what the brush says. The red frame is shown again, "
                         f"{LARGER} times as large."),
        title="The brush atlas", stylesheet=SHEET,
        subtitle="What a brush can be made of and what it can be laid on. Pressure tapers a stroke, and passes over one "
                 "another build the pigment up.",
        footer="Edit a tool, a field, a region or a picture, and its words, its marks and what is measured of it follow.")
