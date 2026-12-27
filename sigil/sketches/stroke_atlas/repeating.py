"""Making it come out: a side is as long as it is, and what repeats along it is stretched to end where the side does."""

from math import sin, tau

from sigil import Graphics, Path, arrange, kit, paths
from sigil.elements import canvas
from sigil.signals import computed
from stroke_atlas import cover, weaving
from stroke_atlas.drawings import BUD
from stroke_atlas.layers import INK, RED, Line, Marks, fitted, lay, sides, wave

HAIR = kit.PALETTE.rule

ASKED = 24


def side_of(long, way: str):
    """One side of a cover, its two corners turned down, with a roll laid along it one way."""
    def draw(pen: Graphics):
        length, down = long(), 30
        left, right, top = 1, 1 + length, 18
        pen.no_fill()
        pen.stroke(HAIR)
        pen.stroke_width(1)
        pen.path(Path.polygon([(left, top + down), (left, top), (right, top), (right, top + down)], closed=False))
        piece = 14 if way == "corner" else 0
        step = ASKED if way == "asked" else fitted(length - 2 * piece, ASKED)
        count = int(length // ASKED) + 1 if way == "asked" else round((length - 2 * piece) / step)
        for place in range(count):
            start = left + piece + place * step
            over_it = start + step > right + 0.5
            # A layer keeps no placement of its own, so what is moved inside one is put back by the state round it.
            with pen.state(), pen.layer(clip=Path.rect(left - 1, 0, length + (30 if way == "asked" else 2), top + down)):
                pen.translate(start, top)
                pen.scale(step / ASKED, 1)
                lay(pen, Path.line(0, 0, ASKED, 0), [
                    Line(1.4, RED if over_it else INK, across=wave(4, ASKED)),
                    Marks(BUD.transformed((0.8, 0, 0, -0.8, 6, 0)), at=0, paint=RED if over_it else INK),
                    Marks(BUD.transformed((0.8, 0, 0, 0.8, 18, 0)), at=0, paint=RED if over_it else INK)])
        if piece:
            pen.no_fill()
            pen.stroke(INK)
            pen.stroke_width(1.5)
            for x in (left, right):
                pen.path(Path.polygon([(x - 9, top), (x, top - 9), (x + 9, top), (x, top + 9)]))
            pen.no_stroke()
            pen.fill(INK)
            pen.circle(left, top, 3)
            pen.circle(right, top, 3)
    return canvas(draw, height=48, overflow="visible")


RING = 47


def round_a_ring(way: str):
    """A roll that has to meet itself: as it was cut, and stretched."""
    def draw(pen: Graphics):
        line = Path.circle(0, 0, RING)
        pen.translate(pen.width / 2, pen.height / 2)
        if way == "fitted":
            lay(pen, line, [Marks(BUD, ASKED, paint=INK), Line(1.5, across=wave(4, ASKED))])
            return
        whole = line.length()
        cut = paths.displace(line, lambda distance: 4 * sin(tau * distance / ASKED), step=1)
        Line(1.5).lay(pen, cut)
        for distance in range(0, int(whole), ASKED):
            with pen.state():
                pen.apply(arrange.on_path(line, distance).transform)
                pen.no_stroke()
                pen.fill(RED if distance + ASKED > whole else INK)
                pen.path(BUD)
        pen.no_fill()
        pen.stroke(RED)
        pen.stroke_width(1.5)
        pen.circle(RING, 0, 13)
    return kit.well(draw, height=136)


def came_out():
    """A table of what was asked and what it came to, for each thing on the sheet that repeats."""
    long, short = cover.HIGH - 2 * cover.ROLL_AT, cover.WIDE - 2 * cover.ROLL_AT
    braided = weaving.braid_frame()
    braid_sides = [end - start for start, end in sides(braided)]
    rows = [("The cover's roll, a long side", cover.ROLL_EVERY, long), ("The same, a short side", cover.ROLL_EVERY, short),
            ("The rings above, a wave", ASKED, tau * RING), ("Dots round such a ring", 7.5, tau * RING), ("Links down a frame", 11.5, 80),
            ("The braid below, one side", weaving.BRAID_EVERY, braid_sides[0]), ("One side, one repeat", 24, 15)]
    return kit.table([(name, f"{asked:g}", f"{side:.1f}", max(1, round(side / asked)), f"{fitted(side, asked):.2f}",
                       f"{fitted(side, asked) / asked - 1:+.1%}") for name, asked, side in rows],
                     heads=("", "asked", "length", "whole", "came to", "stretched"), marked=len(rows) - 1,
                     grid_template_columns="1fr 48px 56px 48px 58px 66px")


def coming_out(time):
    long = computed(lambda: 400 + 170 * sin(tau * time() / 14 - 0.9))
    stretch = lambda length: 100 * (fitted(length, ASKED) / ASKED - 1)
    return [
        kit.numeral(computed(lambda: f"{long():.0f}"), "long", minor=True,
                    caption=f"A side of a cover, and a roll that repeats every {ASKED}."),
        *(kit.figure(side_of(long, way), caption=said, gap=2) for way, said in (
            ("asked", computed(lambda: f"As it was cut. {long() % ASKED:.0f} of the last repeat lie on the side, "
                                       "and the rest hangs over.")),
            ("fitted", computed(lambda: f"Stretched. {round(long() / ASKED)} of {fitted(long(), ASKED):.2f} each, "
                                        "and both corners are alike.")),
            ("corner", computed(lambda: f"Stopped short of a piece in each corner: {round((long() - 28) / ASKED)} "
                                        f"of {fitted(long() - 28, ASKED):.2f}.")))),
        kit.figure(kit.chart(stretch, x=(24, 580), y=(-34, 52), at=long, marked=True,
                             x_ticks=[24, 120, 240, 360, 480, 580], y_ticks=(-25, 0, 25, 50), y_tick_format="+d", height=150),
                   label="How far a repeat is stretched, in per cent, by how long the side is",
                   caption="Worst half way between two whole numbers, and less with every repeat there is to share it."),
        kit.comparison(
            kit.figure(round_a_ring("asked"), caption=f"Round a ring of {RING}, as it was cut: the last meets the first half way."),
            kit.figure(round_a_ring("fitted"),
                       caption=f"{round(tau * RING / ASKED)} of {fitted(tau * RING, ASKED):.2f}. No one can say where it starts.")),
        came_out(),
    ]
