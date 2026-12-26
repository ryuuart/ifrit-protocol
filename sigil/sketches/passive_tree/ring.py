"""How the ring of six gates is set out, raised and lit, and how the painting in it is laid on: a sixth of the one, since the
other five are the same, and the other after three of its passes."""

from math import hypot, radians

from sigil.compositor import shader
from sigil.elements import box, canvas

from sigil import Path, paths, shapes

from .medallion import (
    BOSSES,
    BRUSHES,
    INNER,
    OUTER,
    PAINTED,
    STRAND,
    gate,
    laid,
    medallion,
    plait,
    polar,
    thorns,
)
from .page import NOTE, WORDS, Bench, cells, figure, number, say, within
from .striking import HEIGHTS

ROOM = cells(1, 8, 1, 5)
# From the one side of a gate round to where the next one begins: the bearing in the middle of that, and how much it is.
SHOWN, ABOUT = 64, 14
SCALE = 0.1665
RELIEF = 150  # how tall the sixth that is raised and lit is
PASSES = 1, 2, len(BRUSHES)


def ring_of(number_of, showing, hour):
    colors, (width, height) = showing.colors, within(ROOM)
    sixth = 0
    strands = plait(sixth)
    crossings = paths.crossings(*strands, width=STRAND)

    def goes_out(crossing):
        """Whether the strand that lies over at a crossing is on its way from the middle of the ring there."""
        over = crossing.first if crossing.order == "over" else crossing.second
        near, far = (hypot(*strands[over.path].point_at_length(over.distance + along)[:2]) for along in (-4, 4))
        return far > near

    outward = [goes_out(crossing) for crossing in crossings]
    band = 142  # how tall a sixth is, from its corners to its top
    foot = polar(INNER - 40, SHOWN / 2)[1]

    def set_on(pen, down, turn=ABOUT):
        """Puts the pen where a sixth is drawn upright, its lowest corners ``down`` the figure."""
        pen.translate(width / 2, down)
        pen.scale(SCALE)
        pen.translate(0, -foot)
        pen.rotate(-radians(turn))

    slice_of = lambda turn, spread=SHOWN: shapes.sector(start=radians(turn - spread / 2 - 90), end=radians(turn + spread / 2 - 90), inner_radius=(INNER - 190) / (OUTER + 110), radius=OUTER + 110)

    def drawn(pen):
        top = 12
        with pen.state():
            set_on(pen, top + band)
            thin = 1 / SCALE
            with pen.layer(clip=slice_of(ABOUT)):
                pen.no_fill()
                pen.stroke(colors.faint)
                pen.stroke_width(0.9 * thin)
                for reach in (INNER - 25, INNER + 25, OUTER - 27, OUTER + 27, (INNER + OUTER) / 2):
                    pen.circle(0, 0, reach)
                pen.stroke(colors.struck)
                for reach in (INNER, OUTER):
                    pen.circle(0, 0, reach)
                for thorn in thorns():
                    pen.path(thorn)
                for one in (0, 1):
                    pen.fill(colors.ground)
                    pen.stroke_width(1.2 * thin)
                    pen.path(gate(one))
                    for reach, turn, size in BOSSES:
                        pen.circle(*polar(reach, 60 * one + turn), size)
                pen.no_fill()
                paths.weave(pen, plait(sixth), [(colors.ground, STRAND - 7), (colors.struck, STRAND + 5)])
            # The two angles of a gate, each between its own pair of rays, and the sixth from one gate to the next.
            pen.stroke(colors.pale)
            pen.stroke_width(1 * thin)
            for half, near, far in ((18, INNER + 90, OUTER + 84), (8.5, INNER - 178, INNER + 60)):
                for side in (-half, half):
                    pen.line(*polar(near, side), *polar(far, side))
            for half, reach in ((18, OUTER + 70), (8.5, INNER - 160)):
                pen.path(shapes.sector(start=radians(-half - 90), end=radians(half - 90), inner_radius=1, radius=reach))
            pen.no_stroke()
            for crossing, out in zip(crossings, outward):
                pen.fill(colors.taken if out else colors.way)
                pen.circle(*crossing.point, 2.5 * thin)

        def at(reach, turn):
            """Where a place of the ring is on the figure."""
            x, y = polar(reach, turn - ABOUT)
            return width / 2 + x * SCALE, top + band + (y - foot) * SCALE

        x, y = at(OUTER + 76, 0)
        say(pen, "36\u00b0", x - 4, y - 6, colors.pale, NOTE, "center")
        x, y = at(INNER - 172, 0)
        say(pen, "17\u00b0", x + 3, y + 17, colors.pale, NOTE, "center")
        x, y = at(OUTER + 60, 42)
        say(pen, f"radius {number(OUTER)}", width, y - 24, colors.cream, NOTE, "right")
        x, y = at(INNER - 60, 33)
        say(pen, number(INNER), x - 6, y + 14, colors.cream, NOTE, "center")
        said = ((f"{len(crossings)} crossings:", colors.cream), (f"{sum(outward)} over going out,", colors.taken), (f"{len(outward) - sum(outward)} over going in", colors.way))
        for (words, color), align, x in zip(said, ("left", "center", "right"), (0, width * 0.53, width)):
            say(pen, words, x, top + band + 34, color, NOTE, align)

    bench = Bench(width, RELIEF)
    with bench.cold.state(), bench.stands.state():
        for pen in (bench.cold, bench.stands):
            set_on(pen, band + 1)
        with bench.cold.layer(clip=slice_of(ABOUT)), bench.stands.layer(clip=slice_of(ABOUT)):
            medallion(bench.cold, bench.stands, 0, lambda line: None, painted=False)
    raised = shader(HEIGHTS, bench.stands, size=bench.size)
    lit_top = 190

    def passes(pen):
        size = (width - 24) / 3
        for place, many in enumerate(PASSES):
            x = place * (size + 12) + size / 2
            strokes = laid(many)[1]
            with pen.state():
                pen.translate(x, size / 2)
                pen.scale(size / 2 / (PAINTED + 30))
                pen.draw(laid(many)[0])
                pen.no_fill()
                pen.stroke(colors.struck)
                pen.stroke_width(18)
                pen.circle(0, 0, PAINTED + 16)
            say(pen, ("broad", "middle", "fine")[place], x, size + 18, colors.cream, WORDS, "center")
            say(pen, number(strokes), x, size + 36, colors.ash, NOTE, "center")

    size = (width - 24) / 3
    foot_top = height - size - 40
    half = {"position": "absolute", "top": lit_top, "height": RELIEF, "overflow": "hidden"}

    return figure(
        number_of, "The ring of six gates", "one sixth of it, six times over", ROOM, colors,
        canvas(drawn, position="absolute", inset=0),
        box(box(position="absolute", left=0, top=0, width=width, height=RELIEF, background=raised), left=0, width=width / 2, **half),
        box(box(position="absolute", left=-width / 2, top=0, width=width, height=RELIEF, background=bench.shown()), left=width / 2, width=width / 2, **half),
        canvas(passes, position="absolute", left=0, top=foot_top, width=width, height=size + 42),
        count=f"{sum(1 for _ in thorns())} thorns, {6 * len(BOSSES)} beads")
