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

import math

import numpy as np

from sigil import Path, arrange, kit, motion, sketch
from sigil.elements import Tree, rule

WIDTH, HEIGHT = 560, 460  # each panel's size
GROUND = "rgb(10 11 15)"
SHADES = 6  # how many shades the tree has, from its trunk to its last twigs

STYLESHEET = [
    kit.PLAIN_STYLESHEET,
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


@sketch(size=(1240, 720), capture_at=7.48)
class LSystems:
    def setup(self):
        self.tree = Tree(*self.context.size, stylesheet=STYLESHEET)
        self.walk = arrange.turtle(CURVE, "90deg")
        self.steps = arrange.contain(self.walk.lines, 0, 0, WIDTH, HEIGHT, padding=30)
        self.leaves = arrange.contain(self.walk.places, 0, 0, WIDTH, HEIGHT, padding=30, of=self.walk.lines)
        self.sizes = motion.random(self.walk.place_letters, 3, 9)

    def curve(self, graphics):
        shown = int(len(CURVE) * (0.59 - 0.41 * math.cos(self.context.clock.time * 0.42)))
        graphics.clear(GROUND)
        graphics.stroke("rgb(230 212 173)")
        graphics.stroke_width(1.2)
        graphics.stroke_linecap("round")
        graphics.lines(self.steps[self.walk.line_letters < shown])
        graphics.no_stroke()
        graphics.fill("rgb(240 200 120 / 0.784)")
        met = self.walk.place_letters < shown
        graphics.instances(Path.circle(0, 0, 0.5), self.leaves[met], scale=self.sizes[met])

    def crown(self, graphics):
        walk = arrange.turtle(TREE, math.radians(25 + 3 * math.sin(self.context.clock.time * 0.55)))
        shade = (90 + 165 * (walk.line_letters * SHADES // len(TREE) + 0.5) / SHADES) / 255
        graphics.clear(GROUND)
        graphics.stroke("white")
        graphics.stroke_width(1)
        graphics.stroke_linecap("round")
        graphics.lines(arrange.contain(walk.lines, 0, 0, WIDTH, HEIGHT, padding=24),
                       stroke=np.outer(shade, (0.82, 0.92, 0.70)))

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
