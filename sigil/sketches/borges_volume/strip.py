"""How many books there are, to the last figure, on the paper strip of an adding machine.

The count is worked out as a whole number, not estimated. It has so many figures that the strip they are printed on is wound to a
reel as wide as a plate; the figures at the loose end are the last ones. Paper that comes off a reel is not flat. It falls back and
forth on itself, in bends as wide as its stiffness makes them against its weight.
"""

import decimal
from functools import cache
from math import cos, pi, sin, sqrt

import numpy as np
from borges_library.numbering import LETTERS, SYMBOLS

from sigil import Gradient, Graphics, color, fills, motion
from sigil.solids import lathe
from sigil.world import group, material, model, texture

from .lying import STRETCHES, WEIGHS
from .surface import lengths, sheet

WIDE, ROW, FIGURES, THIN = 5.7, 0.47, 12, 0.007              # the strip, a row of figures, how many stand in it, and the paper, in centimetres
BEND = 1.05                                                  # for which its bends are set out here, in centimetres
CORE = 1.1                                                   # the wooden core of the reel


@cache
def count():
    """How many books there are: every way to fill a book with the twenty-five signs."""
    with decimal.localcontext(prec=1_900_000, Emax=decimal.MAX_EMAX, Emin=decimal.MIN_EMIN):
        return format(decimal.Decimal(len(SYMBOLS))**LETTERS, "f")


def over_the_edge(last, near):
    """The rest of the strip from where the last fold ends: along the slate, over its edge at ``near``, and down, with which way it is
    headed at each place, as an angle from straight toward the reader."""
    near, bend = near + 0.55, 0.9                            # it comes to the edge a little aslant, and one side of it is past that first
    z = np.linspace(last[2], near, 90)[1:]
    share = (z - z[0]) / (z[-1] - z[0])
    x = last[0] - 5.0 * share + 0.8 * np.sin(share * 5.0)
    y = last[1] * (1 - share) + 0.6 * np.sin(np.pi * share)**2 * (0.5 + 0.5 * np.sin(share * 9 - 1.2)) + 0.12 * share
    heads = np.arctan2(np.gradient(x), np.gradient(z))
    # Paper bends over an edge about a line square to itself, and hangs straight from there.
    turn = np.linspace(0, np.pi / 2, 16)[1:]
    ahead = np.concatenate([bend * np.sin(turn), np.full(9, bend)])
    down = np.concatenate([bend * (1 - np.cos(turn)), bend + np.linspace(0, 14, 10)[1:]])
    past = np.column_stack([x[-1] + np.sin(heads[-1]) * ahead, y[-1] - down, z[-1] + np.cos(heads[-1]) * ahead])
    return np.concatenate([np.column_stack([x, y, z]), past]), np.concatenate([heads, np.full(len(past), heads[-1])])


def steadied(along, values, over=1.6):
    """Values along a line, each the mean of those about it, so many centimetres either way."""
    near = np.exp(-0.5 * ((along[:, None] - along[None]) / over)**2) * np.gradient(along)
    return near @ values / near.sum(1)


class Strip:
    """The strip for a count: how long it is, how large a reel it makes, and how it lies between the two."""

    def __init__(self):
        self.rows = -(-len(count()) // FIGURES)
        self.long = self.rows * ROW
        self.reel = sqrt(self.long * THIN / pi + CORE**2)
        #: How long a piece of it is before it droops.
        self.stands = (STRETCHES * (THIN / 100)**2 / 12 / (WEIGHS * 9.81))**(1 / 3) * 100

    def printed(self, long, density=4):
        """The last piece of it, ``long`` centimetres, with the end of the count at its lower end. The keys do not all strike alike, and
        the ribbon runs dry and is moved on."""
        pen = Graphics(WIDE * 10, long * 10)
        pen.no_stroke()
        pen.fill("#eee5cf")
        pen.rect(0, 0, pen.width, pen.height)
        pen.fill(fills.turbulence(("#9a7a4a00", 0.35), ("#9a7a4a34", 0.8), type="fractalNoise", base_frequency=(0.08, 0.02), num_octaves=4, seed=2))
        pen.rect(0, 0, pen.width, pen.height)
        pen.fill(Gradient.linear(0, 0, WIDE * 10, 0, [("#8a652c40", 0), ("#8a652c00", 0.07), ("#8a652c00", 0.93), ("#8a652c40", 1)]))
        pen.rect(0, 0, pen.width, pen.height)
        rows = int(long / ROW)
        figures = count().rjust(self.rows * FIGURES)[-rows * FIGURES:]
        chance = np.random.default_rng(8)
        ribbon = 0.80 + 0.18 * np.sin(np.arange(rows) / 9.0) + chance.normal(0, 0.05, rows)
        pen.text_align("right")
        for row in range(rows):
            told = " ".join(figures[row * FIGURES + group:row * FIGURES + group + 3] for group in range(0, FIGURES, 3))
            pen.fill(color.with_alpha("#2a2448", float(np.clip(ribbon[row], 0.4, 1))))
            pen.text(told, WIDE * 10 - 4.5 + chance.normal(0, 0.12), (long - (rows - row - 0.75) * ROW) * 10, font_family="Courier New", font_weight=700, font_size=4.9)
        return texture(pen, density=density)

    def way(self, reel, falls, near):
        """How it lies: the middle of it, and which way it is wide. It leaves the ``reel`` standing on its edge, falls on to its back
        where ``falls`` says, comes back over itself twice in bends as wide as it can make them, and goes on over the edge of the desk at ``near``."""
        bend = 0.24 * self.stands
        up, off = np.array([0, 1.0, 0]), -0.62               # and where on the reel it comes away, seen from above
        leaves = np.array([reel[0] + (self.reel + 0.02) * sin(off), WIDE / 2 + 0.05, reel[1] + (self.reel + 0.02) * cos(off)])
        heading = np.array([cos(off), 0, -sin(off)])
        first = np.array([falls[0], 0.06, falls[1]])
        share = np.linspace(0, 1, 60)[:, None]
        smooth = motion.smoothstep(0, 1, share)
        run = (2 * share**3 - 3 * share**2 + 1) * leaves + (share**3 - 2 * share**2 + share) * heading * 15 + (3 * share**2 - 2 * share**3) * first + (share**3 - share**2) * np.array([0, 0, 14.0])
        # It is still wound to a bend, and turns over as it falls.
        run = run + up * np.sin(np.pi * share) * 0.9
        wide = up * np.cos(smooth * pi / 2) + np.array([1.0, 0, 0]) * np.sin(smooth * pi / 2)
        # Back and forth, seen from its side: how far along, and how high, in bends.
        fold = np.array([(0, 0.06), (3, 0.05), (6.5, 0.05), (9.0, 0.10), (10.6, 0.7), (10.4, 1.8), (8.8, 2.25), (6.4, 1.6), (3.6, 1.25), (1.4, 1.35), (-0.2, 1.75), (-1.0, 2.65), (0.0, 3.6),
                         (2.0, 3.5), (4.4, 2.85), (7, 2.55), (9.6, 2.75), (12.2, 2.5), (14.4, 1.4), (16.4, 0.45), (18.6, 0.08), (20.5, 0.05)])
        fold[:, 1] *= bend / BEND
        for _ in range(4):                                   # corners cut until there are none
            fold = np.concatenate([fold[:1], np.stack([0.75 * fold[:-1] + 0.25 * fold[1:], 0.25 * fold[:-1] + 0.75 * fold[1:]], axis=1).reshape(-1, 2), fold[-1:]])
        gone = lengths(fold)
        slew = np.interp(gone / gone[-1], (0, 0.22, 0.34, 0.60, 0.72, 1), (0, 0.02, 0.10, 0.26, 0.20, 0.06))
        aside = np.interp(gone / gone[-1], (0, 0.25, 0.36, 0.62, 0.75, 1), (0, 0, 0.7, 2.7, 2.3, 2.1))
        middle = first + (0, 0, 4)
        ahead = np.column_stack([np.sin(slew), np.zeros(len(fold)), np.cos(slew)])
        folded = middle + ahead * (fold[:, :1] - 4) + np.outer(fold[:, 1] - 0.06, up) + np.column_stack([aside, np.zeros((len(fold), 2))])
        rest, heads = over_the_edge(folded[-1], near)
        lying = np.concatenate([folded, rest])
        heads = steadied(lengths(lying), np.concatenate([slew, heads]))
        across = np.column_stack([np.cos(heads), np.zeros(len(heads)), -np.sin(heads)])
        places, sides = np.concatenate([run[:-1], lying]), np.concatenate([wide[:-1], across])
        return places, sides / np.linalg.norm(sides, axis=1, keepdims=True)

    def body(self, reel, falls, near):
        """The strip as it lies, and the reel."""
        places, sides = self.way(reel, falls, near)
        gone = lengths(places)
        across = np.linspace(-0.5, 0.5, 9)
        grid = places[:, None] + sides[:, None] * (across[None, :, None] * WIDE)
        uv = np.dstack(np.meshgrid(across + 0.5, gone / gone[-1]))
        # Only one side of it goes under the keys.
        printed = material(roughness=0.92, specular=0.2, diffuse_transmission=0.12, color_texture=self.printed(gone[-1]))
        return group(model(sheet(grid, uv), material=printed), model(sheet(grid, uv, flip=True), material=material("#e6dcc4", roughness=0.92, specular=0.2, diffuse_transmission=0.12)), self.wound(reel))

    def wound(self, at):
        """The reel on its side: thousands of turns, some wound tighter than others, so that some stand a little up of the rest."""
        chance = np.random.default_rng(4)
        r = np.linspace(CORE, self.reel, 120)
        slow = np.interp(r, np.linspace(0, self.reel, 14), np.cumsum(chance.normal(0, 0.035, 14)))
        up = WIDE + slow - slow[-1] + chance.normal(0, 0.006, len(r))
        profile = np.column_stack([np.concatenate([[CORE], r, [self.reel, self.reel]]), np.concatenate([[WIDE - 0.4], up, [WIDE - 0.03, 0.02]])])
        # A mesh of a turned profile has what goes round it across its drawing, and what runs along the profile down it.
        pen = Graphics(400, 400)
        pen.no_stroke()
        pen.fill("#e6dbc0")
        pen.rect(0, 0, 400, 400)
        gone = lengths(profile)
        for _ in range(900):
            at_, tone = chance.uniform(0, 400), chance.choice(["#5a431f", "#fff8e6"])
            pen.fill(color.with_alpha(tone, float(chance.uniform(0.05, 0.30))))
            pen.rect(0, at_, 400, float(chance.uniform(0.15, 0.7)))
        side = gone[-3] / gone[-1] * 400                     # the outermost turn, which is a surface and no edge
        pen.fill("#ebe2cb")
        pen.rect(0, side, 400, 400 - side)
        reel = model(lathe(profile, segments=128), material=material(roughness=0.95, specular=0.15, double_sided=True, color_texture=texture(pen, density=3)))
        core = model(lathe(np.array([(0.35, WIDE - 0.1), (CORE, WIDE - 0.1), (CORE, 0.0)]), segments=40), material=material("#8a6a44", roughness=0.7, double_sided=True))
        return group(reel, core, position=(at[0], 0, at[1]))
