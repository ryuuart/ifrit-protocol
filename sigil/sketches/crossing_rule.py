"""Who passes over whom, wherever strands cross.

``paths.crossings`` finds every place two strands cross, and a rule says of
each which of the two lies on top: it is a function of a ``Crossing`` that
answers what the first of its two strands does there, ``"over"`` or
``"under"``, and ``sigil.paths`` has four ways to make one. Three subjects are woven by four rules: seven chords of a heptagon, which cross
an odd number of times, so that an alternation leaves a seam; three rings,
each over the next, which no order of drawing whole strands can show; and
three waves braided round a plaque. A ring marks the crossing that is
pinned. Nothing moves.

EDIT THESE FIRST
  CASING, CORE — how wide a strand's dark edge is, and the band on it.
  STRANDS, AMPLITUDE, WAVES — the braid: how many strands, how far each
    swings either side of the plaque's outline, and how often on its way round.
"""

from math import cos, sin, tau

from sigil import Path, kit, paths, shapes, sketch
from sigil.elements import Tree, rule
from sigil.paths import alternate, pairs, pinned, sequence

CELL = 240
CASING, CORE = 15, 10
STRANDS, AMPLITUDE = 3, 10
WAVES = 1000 / 84      # A wave every 84 units, of an outline counted as 1000 long whatever its size.
PLAQUE, CHAMFER = 168, 18
EDGE, BAND, PIN = "#0d0d0f", "#dbcca8", "#eb5c4d"


#: Each of three strands over the next, all the way round.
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


def braid():
    plaque = shapes.inset(PLAQUE, PLAQUE, corner_radius=CHAMFER, corner_shape="bevel")
    plaque = plaque.transformed((1, 0, 0, 1, (CELL - PLAQUE) / 2, (CELL - PLAQUE) / 2))
    whole = plaque.length()
    return [paths.displace(plaque, lambda along: AMPLITUDE * sin(tau * (WAVES * along / whole + strand / STRANDS)))
            for strand in range(STRANDS)]


# The weave.


def woven(strands, rule, casing=CASING, core=CORE, ringed=None):
    marked = None if ringed is None else paths.crossings(*strands, width=casing, rule=rule)[ringed].point

    def draw(pen):
        pen.stroke_linecap("round")
        paths.weave(pen, strands, [(EDGE, casing), (BAND, core)], rule=rule)
        if marked is not None:
            pen.no_fill()
            pen.stroke([(PIN, 1.5)])
            pen.circle(*marked, 2 * CASING)
    return draw


def cell(label: str, code: str, caption: str, draw):
    return kit.figure(kit.well(draw, height=CELL), label=label, code=code, caption=caption)


def sheet():
    star, three, plaque = heptagram(), rings(), braid()
    around = pairs(*((strand, (strand + 1) % 7) for strand in range(7)))
    return kit.stage(
        kit.section("SEVEN STRANDS · SEVEN CROSSINGS", kit.comparison(
            cell("ALTERNATE", "alternate", "Seven crossings cannot close an alternating cycle; one seam repeats.",
                 woven(star, alternate)),
            cell("REPEAT A SEQUENCE", 'sequence("over", "over", "under")',
                 "Repeat over, over, under by the crossing ordinal.",
                 woven(star, sequence("over", "over", "under"))),
            cell("STRAND DOMINANCE", "pairs((i, i + 1), ...)", "Each strand dominates the next around a cycle.",
                 woven(star, around)),
            cell("PIN ONE CROSSING", 'pinned({0: "under"})',
                 "The ring marks the crossing whose decision was overridden.",
                 woven(star, pinned({0: "under"}), ringed=0)),
        ), note="An odd cycle exposes the alternating seam", minor=True),
        kit.section("THREE RINGS · SIX CROSSINGS", kit.comparison(
            cell("ALTERNATE", "alternate", "Alternating six crossing ordinals does not produce a cyclic weave.",
                 woven(three, alternate)),
            cell("REPEAT A SEQUENCE", 'sequence("over", "under", "under")',
                 "Repeat over, under, under across the six crossings.",
                 woven(three, sequence("over", "under", "under"))),
            cell("STRAND DOMINANCE", "pairs((0, 1), (1, 2), (2, 0))", "Every ring passes over one neighbour and under the other.",
                 woven(three, CYCLE)),
            cell("PIN ONE CROSSING", 'pinned({3: "over"}, pairs(...))',
                 "The ring marks the corrected crossing in the cyclic weave.",
                 woven(three, pinned({3: "over"}, CYCLE), ringed=3)),
        ), note="The geometry stays fixed; only the policy changes", minor=True),
        kit.section("THE SAME RULES THROUGH paths.weave", kit.comparison(
            cell("ALTERNATE", "alternate", "Over, under, over round the outline: the ordinary braid.",
                 woven(plaque, alternate, 6, 3.5)),
            cell("REPEAT A SEQUENCE", 'sequence("over", "over", "under")',
                 "The same sequence value as above, read along the plaque's knots.",
                 woven(plaque, sequence("over", "over", "under"), 6, 3.5)),
            cell("STRAND DOMINANCE", "pairs((0, 1), (1, 2), (2, 0))",
                 "Each strand over the next, all the way round: the cycle a draw order cannot spell.",
                 woven(plaque, CYCLE, 6, 3.5)),
            cell("PIN ONE CROSSING", 'pinned({0: "under"})',
                 "The first knot overridden; the rest still alternate.",
                 woven(plaque, pinned({0: "under"}), 6, 3.5)),
        ), note="Three waves displaced along one plaque; the weave finds each knot", minor=True),
        title="Who passes over whom?",
        subtitle="Read down to compare topology. Read across to compare the rule that decides each crossing.",
        footer="A cyclic dominance relation cannot be expressed by painting whole strands in one global order.",
    )


@sketch(size=(1100, 1370))
class CrossingRule:
    def setup(self):
        self.tree = Tree(*self.context.size,
                         stylesheet=[kit.PLAIN_STYLESHEET, rule(".content", gap=24),
                                     rule(".well", background="#1c1c21")])
        self.tree.render(sheet())

    def draw(self):
        return self.tree
