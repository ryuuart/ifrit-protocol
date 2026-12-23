"""Who passes over whom, wherever strands cross.

``paths.crossings`` finds every place two strands cross, and a rule says of
each which of the two lies on top. A rule here is a function of the
crossing's place in the order along the strands and of the two strands'
numbers, the lower first, and answers whether the lower passes over. Three
subjects are woven by four rules: seven chords of a heptagon, which cross
an odd number of times, so that an alternation leaves a seam; three rings,
each over the next, which no order of drawing whole strands can show; and
three waves braided round a plaque. A ring marks the crossing that is
pinned. Nothing moves.

EDIT THESE FIRST
  CASING, CORE — how wide a strand's dark edge is, and the band on it.
  STRANDS, AMPLITUDE, WAVES — the braid: how many strands, how far each
    swings either side of the plaque's outline, and how often on its way round.
"""

from math import cos, pi, sin, sqrt, tan, tau

from sigil import Path, kit, paths, shapes, sketch
from sigil.elements import Tree, rule
from sigil.geometry import Transform

CELL = 240
CASING, CORE = 15, 10
STRANDS, AMPLITUDE = 3, 10
WAVES = 1000 / 84      # A wave every 84 units, of an outline counted as 1000 long whatever its size.
PLAQUE, CHAMFER = 168, 18
EDGE, BAND, PIN = "#0d0d0f", "#dbcca8", "#eb5c4d"


# The rules.


def sequence(*pattern: bool):
    return lambda index, lower, upper: pattern[index % len(pattern)]


def pairs(*dominance: tuple[int, int]):
    return lambda index, lower, upper: (lower, upper) in dominance


def pin(decide, place: int, over: bool):
    """Another rule, but for the one crossing at ``place``."""
    return lambda index, lower, upper: over if index == place else decide(index, lower, upper)


OVER, UNDER = True, False
ALTERNATE = sequence(OVER, UNDER)
CYCLE = pairs((0, 1), (1, 2), (2, 0))


# The strands.


def turned(radius: float, share: float, y: float = CELL / 2) -> tuple[float, float]:
    return CELL / 2 + radius * sin(share * tau), y - radius * cos(share * tau)


def heptagram() -> list[Path]:
    """A star of seven points as seven strands, each from one point to the next but one."""
    return [Path.lines([(*turned(CELL * 0.4, point / 7), *turned(CELL * 0.4, (point + 2) / 7))]) for point in range(7)]


def rings() -> list[Path]:
    radius = CELL * 0.24
    centers = [turned(radius * 0.62, ring / 3, CELL * 0.52) for ring in range(3)]
    return [shapes.circle(radius=radius, x=x, y=y) for x, y in centers]


def braid() -> list[Path]:
    """Waves either side of a chamfered plaque's outline, each a share of a wave behind the one before."""
    side, cut = PLAQUE - 2 * CHAMFER, CHAMFER * sqrt(2)
    whole = 4 * (side + cut)

    def wave(behind: float) -> Path:
        def swing(along: float) -> float:
            return AMPLITUDE * sin(tau * (WAVES * along / whole + behind))

        points, start, edge = [], 0.0, Transform.translate(CELL / 2 - side / 2, CELL / 2 - PLAQUE / 2)
        for length in (side, cut) * 4:
            # Inside a corner the waves of its edges run past each other: each stops short, and one point joins them.
            here, there = max(0, -swing(start)), max(0, -swing((start + length) % whole))
            if here:
                points.append(edge.apply(here * tan(pi / 8), here))
            count = round((length - here - there) / 2)
            for step in range(count + 1):
                along = here + (length - here - there) * step / count
                points.append(edge.apply(along, -swing(start + along)))
            start, edge = start + length, edge @ Transform.translate(length, 0) @ Transform.rotate(pi / 4)
        return shapes.polygon(points)

    return [wave(strand / STRANDS) for strand in range(STRANDS)]


# The weave.


def woven(strands: list[Path], decide, casing: float = CASING, core: float = CORE, pinned: int | None = None):
    """Every strand as a band on a dark edge, then the one that goes over at each crossing again, close about it."""
    def order(crossing):
        """How far along the lower strand it is, as a share of that strand, and then which two cross."""
        lower, upper = sorted(crossing[1:], key=lambda met: met.path)
        return round(lower.distance / strands[lower.path].length(), 6), lower.path, upper.path

    crossings = sorted(paths.crossings(*strands, width=4 * casing), key=order)
    repairs = []
    for index, crossing in enumerate(crossings):
        _, lower, upper = order(crossing)
        # A patch runs no further than half way to the crossing before or after, so the disc holds this one alone.
        room = min(2 * casing, *(met.patch.length() / 2 for met in crossing[1:]))
        repairs.append((lower if decide(index, lower, upper) else upper, crossing.point, room))

    def draw(pen):
        def strand(index: int):
            for color, weight in ((EDGE, casing), (BAND, core)):
                pen.stroke(color)
                pen.stroke_weight(weight)
                pen.path(strands[index])

        pen.no_fill()
        pen.stroke_cap("round")
        for index in range(len(strands)):
            strand(index)
        for over, (x, y), room in repairs:
            with pen.layer(clip=shapes.circle(radius=room, x=x, y=y)):
                strand(over)
        if pinned is not None:
            pen.stroke(PIN)
            pen.stroke_weight(1.5)
            pen.circle(*crossings[pinned].point, 2 * CASING)
    return draw


def cell(label: str, code: str, caption: str, draw):
    return kit.figure(kit.well(draw, height=CELL), label=label, code=code, caption=caption)


def sheet():
    star, three, plaque = heptagram(), rings(), braid()
    around = pairs(*((strand, (strand + 1) % 7) for strand in range(7)))
    return kit.stage(
        kit.section("SEVEN STRANDS · SEVEN CROSSINGS", kit.comparison(
            cell("ALTERNATE", "alternate()", "Seven crossings cannot close an alternating cycle; one seam repeats.",
                 woven(star, ALTERNATE)),
            cell("REPEAT A SEQUENCE", "sequence(Over, Over, Under)",
                 "Repeat over, over, under by the crossing ordinal.",
                 woven(star, sequence(OVER, OVER, UNDER))),
            cell("STRAND DOMINANCE", "pairs(i, i + 1)", "Each strand dominates the next around a cycle.",
                 woven(star, around)),
            cell("PIN ONE CROSSING", "alternate().except(0, Under)",
                 "The ring marks the crossing whose decision was overridden.",
                 woven(star, pin(ALTERNATE, 0, UNDER), pinned=0)),
        ), note="An odd cycle exposes the alternating seam", minor=True),
        kit.section("THREE RINGS · SIX CROSSINGS", kit.comparison(
            cell("ALTERNATE", "alternate()", "Alternating six crossing ordinals does not produce a cyclic weave.",
                 woven(three, ALTERNATE)),
            cell("REPEAT A SEQUENCE", "sequence(Over, Under, Under)",
                 "Repeat over, under, under across the six crossings.",
                 woven(three, sequence(OVER, UNDER, UNDER))),
            cell("STRAND DOMINANCE", "pairs(0→1, 1→2, 2→0)", "Every ring passes over one neighbour and under the other.",
                 woven(three, CYCLE)),
            cell("PIN ONE CROSSING", "pairs(...).except(3, Under)",
                 "The ring marks the corrected crossing in the cyclic weave.",
                 woven(three, pin(CYCLE, 3, UNDER), pinned=3)),
        ), note="The geometry stays fixed; only the policy changes", minor=True),
        kit.section("THE SAME RULES THROUGH brush::weave", kit.comparison(
            cell("ALTERNATE", "alternate()", "Over, under, over round the outline: the ordinary braid.",
                 woven(plaque, ALTERNATE, 6, 3.5)),
            cell("REPEAT A SEQUENCE", "sequence(Over, Over, Under)",
                 "The same sequence value as above, read along the plaque's knots.",
                 woven(plaque, sequence(OVER, OVER, UNDER), 6, 3.5)),
            cell("STRAND DOMINANCE", "pairs(0→1, 1→2, 2→0)",
                 "Each strand over the next, all the way round: the cycle a draw order cannot spell.",
                 woven(plaque, CYCLE, 6, 3.5)),
            cell("PIN ONE CROSSING", "alternate().except(0, Under)",
                 "The first knot overridden; the rest still alternate.",
                 woven(plaque, pin(ALTERNATE, 0, UNDER), 6, 3.5)),
        ), note="braid(3, 10, 84) round one plaque; the weave finds each knot", minor=True),
        title="Who passes over whom?",
        subtitle="Read down to compare topology. Read across to compare the rule that decides each crossing.",
        footer="A cyclic dominance relation cannot be expressed by painting whole strands in one global order.",
    )


@sketch(size=(1100, 1370))
class CrossingRule:
    def setup(self):
        self.tree = Tree(*self.context.size,
                         sheet=[kit.PLAIN_SHEET, rule(".content", gap=24), rule(".well", fill="#1c1c21")])
        self.tree.render(sheet())

    def draw(self):
        return self.tree
