"""One rewriting rule and one turtle, read from two grammars: a space-filling curve and a branching tree.

A Lindenmayer system is a word rewritten in parallel: every letter with a
rule becomes that rule's word, every other letter is copied, and the
result is rewritten again. A turtle reads the word that comes out: ``F``
steps forward drawing, ``+`` and ``-`` turn, ``[`` remembers where the
turtle is and ``]`` returns there. The curve is shown along its word as
the clock runs, with a leaf wherever the turtle met ``A`` or ``B``, and
the tree breathes as the angle of its turns does.

EDIT THESE FIRST
  CURVE, TREE — each grammar's word: where it starts, its rules, and how many times it is rewritten.
"""

import cmath
import math

import numpy as np

from sigil import Path, kit, motion, sketch
from sigil.elements import Tree, rule

WIDTH, HEIGHT = 560, 460  # each panel's size
GROUND = "rgb(10 11 15)"
SHADES = 6  # how many shades the tree has, from its trunk to its last twigs

SHEET = [
    kit.PLAIN_SHEET,
    rule(".title", letter_spacing=-0.4),
    rule(".header", gap=8),
    rule(".comparison", gap=40),
]


def rewrite(word, rules, generations):
    """The word after every letter with a rule has been replaced by its rule's word, ``generations`` times."""
    for _ in range(generations):
        word = word.translate(str.maketrans(rules))
    return word


CURVE = rewrite("A", {"A": "-BF+AFA+FB-", "B": "+AF-BFB-FA+"}, 5)
TREE = rewrite("F", {"F": "FF+[+F-F-F]-[-F+F+F]"}, 4)


def walk(word, degrees):
    """What the turtle leaves: its steps and the letters that drew them, its leaves and the letters they stand at.

    A step is a row ``(x0, y0, x1, y1)`` and a leaf ``(x, y)``, in steps of length 1. The turtle starts facing up.
    """
    turn = cmath.rect(1, math.radians(degrees))
    at, heading, remembered = 0j, -1j, []
    steps, drew, leaves, met = [], [], [], []
    for index, letter in enumerate(word):
        if letter == "F":
            steps.append((at, at + heading))
            drew.append(index)
            at += heading
        elif letter == "+":
            heading *= turn
        elif letter == "-":
            heading /= turn
        elif letter == "[":
            remembered.append((at, heading))
        elif letter == "]":
            at, heading = remembered.pop()
        else:
            leaves.append((at,))
            met.append(index)
    return np.array(steps).view(float), np.array(drew), np.array(leaves, complex).view(float), np.array(met)


def fit(places, steps, margin):
    """Rows of places, moved and scaled as the whole of ``steps`` is to fill a panel inside its margin."""
    corners = steps.reshape(-1, 2)
    low, high = corners.min(axis=0), corners.max(axis=0)
    scale = ((WIDTH - 2 * margin, HEIGHT - 2 * margin) / (high - low)).min()
    return (places.reshape(-1, 2) - (low + high) / 2) * scale + (WIDTH / 2, HEIGHT / 2)


@sketch(size=(1240, 720), capture_at=7.48)
class LSystems:
    def setup(self):
        self.tree = Tree(*self.context.size, sheet=SHEET)
        steps, self.drew, leaves, self.met = walk(CURVE, 90)
        self.steps, self.leaves = fit(steps, steps, 30).reshape(-1, 4), fit(leaves, steps, 30)
        self.sizes = motion.random(self.met, 3, 9)

    def curve(self, graphics):
        shown = int(len(CURVE) * (0.59 - 0.41 * math.cos(self.context.clock.time * 0.42)))
        graphics.clear(GROUND)
        graphics.stroke("rgb(230 212 173)")
        graphics.stroke_weight(1.2)
        graphics.stroke_cap("round")
        graphics.lines(self.steps[self.drew < shown])
        graphics.no_stroke()
        graphics.fill("rgb(240 200 120 / 0.784)")
        met = self.met < shown
        graphics.instances(Path.circle(0, 0, 0.5), self.leaves[met], scale=self.sizes[met])

    def crown(self, graphics):
        steps, drew, _, _ = walk(TREE, 25 + 3 * math.sin(self.context.clock.time * 0.55))
        shade = (90 + 165 * (drew * SHADES // len(TREE) + 0.5) / SHADES) / 255
        graphics.clear(GROUND)
        graphics.stroke("white")
        graphics.stroke_weight(1)
        graphics.stroke_cap("round")
        graphics.lines(fit(steps, steps, 24).reshape(-1, 4), stroke=np.outer(shade, (0.82, 0.92, 0.70)))

    def draw(self):
        self.tree.render(kit.stage(
            kit.comparison(
                kit.figure(kit.well(self.curve, height=HEIGHT), label="A SPACE-FILLING CURVE",
                           code="A → −BF+AFA+FB− · B → +AF−BFB−FA+ · 5 generations · 90°",
                           caption="Read along the word as the clock runs; a leaf stands wherever the turtle meets "
                                   "A or B."),
                kit.figure(kit.well(self.crown, height=HEIGHT), label="A BRACKETED TREE",
                           code="F → FF+[+F−F−F]−[−F+F+F] · 4 generations · 25° ± 3°",
                           caption="Brackets branch: the turtle returns to where it stood, so one rule grows a crown."),
            ),
            title="L-systems",
            subtitle="A word rewritten in parallel, then read by a turtle",
            footer="F steps forward drawing · + and − turn · [ remembers the turtle · ] returns to it",
            ruled=True,
        ))
        return self.tree
