"""His handwriting: upright, round and joined, with a steel nib cut broad, and no typeface.

A letter is the strokes that make it, as places the pen goes through in heights of an o. The weight is the nib's own, which is held
at one angle: a stroke across it is broad and one along it a hair. A one has its long upstroke and a seven its bar.
"""

from dataclasses import replace

import numpy as np
from borges_library.hands import smooth

from sigil import Path, brush

#: How far on the next letter stands, and the strokes. A place given twice is a corner.
LETTERS = {
    " ": (0.62, []),
    "\N{OPEN BOX}": (0.86, [[(.06, .10), (.10, -.20), (.10, -.20), (.70, -.18), (.70, -.18), (.74, .12)]]),
    "a": (1.10, [[(.00, .10), (.34, .66), (.76, .94), (.42, 1.02), (.12, .62), (.20, .10), (.50, .02), (.78, .42), (.86, .98), (.86, .98), (.84, .30), (.96, .02), (1.16, .20)]]),
    "b": (1.00, [[(.00, .10), (.34, .80), (.46, 1.62), (.30, 1.84), (.17, 1.40), (.16, .40), (.34, .00), (.68, .10), (.80, .58), (.62, .92), (.68, .74), (1.04, .80)]]),
    "c": (1.02, [[(.00, .10), (.34, .70), (.72, .76), (.60, 1.02), (.26, .90), (.12, .46), (.28, .04), (.58, -.02), (.90, .08), (1.08, .24)]]),
    "d": (1.12, [[(.00, .10), (.34, .66), (.76, .94), (.42, 1.02), (.12, .62), (.20, .10), (.50, .02), (.80, .50), (.92, 1.78), (.92, 1.78), (.86, .30), (.98, .02), (1.18, .20)]]),
    "e": (1.06, [[(.00, .10), (.22, .34), (.66, .44), (.86, .78), (.56, 1.10), (.20, .84), (.14, .32), (.44, -.04), (.82, .02), (1.08, .20)]]),
    "f": (0.76, [[(.00, .10), (.34, .80), (.52, 1.58), (.38, 1.84), (.25, 1.40), (.24, .20), (.20, -.62), (.32, -.80), (.42, -.44), (.28, .02), (.52, .06), (.82, .24)]]),
    "g": (1.06, [[(.00, .10), (.34, .66), (.76, .94), (.42, 1.02), (.12, .62), (.20, .12), (.50, .06), (.78, .46), (.86, .98), (.86, .98), (.82, -.10), (.66, -.74), (.36, -.76), (.34, -.44), (.76, -.06), (1.12, .20)]]),
    "h": (1.06, [[(.00, .10), (.32, .80), (.44, 1.62), (.30, 1.84), (.18, 1.40), (.14, .00), (.14, .00), (.24, .60), (.52, .98), (.76, .82), (.78, .26), (.92, .02), (1.12, .20)]]),
    "i": (0.56, [[(.00, .10), (.24, .98), (.24, .98), (.22, .24), (.36, .02), (.62, .20)], [(.24, 1.38), (.32, 1.46)]]),
    "j": (0.56, [[(.00, .10), (.26, .98), (.26, .98), (.26, .00), (.14, -.70), (-.12, -.74), (-.10, -.44), (.30, -.04), (.62, .20)], [(.26, 1.38), (.34, 1.46)]]),
    "l": (0.66, [[(.00, .10), (.34, .80), (.46, 1.62), (.32, 1.84), (.19, 1.40), (.18, .34), (.36, .00), (.72, .20)]]),
    "m": (1.56, [[(.00, .60), (.18, .96), (.24, .70), (.22, .00), (.22, .00), (.34, .66), (.56, .98), (.72, .76), (.72, .00), (.72, .00), (.84, .66), (1.06, .98), (1.24, .78), (1.26, .24), (1.40, .02), (1.62, .20)]]),
    "n": (1.08, [[(.00, .60), (.18, .96), (.24, .70), (.22, .00), (.22, .00), (.34, .66), (.58, .98), (.78, .78), (.80, .24), (.94, .02), (1.14, .20)]]),
    "o": (0.98, [[(.00, .10), (.30, .74), (.56, 1.00), (.24, .90), (.12, .44), (.34, .00), (.68, .14), (.76, .62), (.54, .98), (.52, .78), (1.02, .82)]]),
    "p": (1.02, [[(.00, .10), (.22, .98), (.22, .98), (.20, -.80), (.20, -.80), (.24, .50), (.48, 1.00), (.76, .84), (.76, .24), (.50, .00), (.30, .10)], [(.62, .02), (1.06, .22)]]),
    "r": (0.84, [[(.00, .10), (.20, .94), (.26, 1.10), (.32, .90), (.58, .86), (.58, .86), (.52, .24), (.64, .02), (.90, .20)]]),
    "s": (0.82, [[(.00, .10), (.30, .66), (.42, 1.10), (.42, 1.10), (.62, .52), (.56, .06), (.26, -.02), (.12, .14)], [(.56, .02), (.88, .20)]]),
    "t": (0.70, [[(.00, .10), (.26, .80), (.32, 1.46), (.32, 1.46), (.26, .30), (.42, .00), (.76, .20)], [(.04, 1.06), (.60, 1.12)]]),
    "u": (1.10, [[(.00, .10), (.20, .98), (.20, .98), (.18, .30), (.36, .00), (.64, .20), (.80, .98), (.80, .98), (.80, .26), (.94, .02), (1.16, .20)]]),
    "v": (0.98, [[(.02, .84), (.12, 1.02), (.12, 1.02), (.42, .00), (.42, .00), (.66, .62), (.74, 1.08)]]),
    "w": (1.36, [[(.00, .10), (.18, .98), (.18, .98), (.18, .24), (.38, .00), (.62, .26), (.68, .96), (.68, .96), (.70, .22), (.90, .00), (1.10, .38), (1.14, .98), (1.12, .78), (1.40, .82)]]),
    "y": (1.06, [[(.00, .10), (.20, .98), (.20, .98), (.18, .36), (.38, .06), (.64, .28), (.82, .98), (.82, .98), (.80, -.10), (.64, -.74), (.34, -.76), (.34, -.44), (.74, -.06), (1.12, .20)]]),
    "z": (0.90, [[(.02, .84), (.30, 1.00), (.72, .94), (.72, .94), (.12, .04), (.12, .04), (.44, .10), (.96, .04)], [(.22, .50), (.62, .54)]]),
    "0": (0.98, [[(.54, 1.50), (.20, 1.26), (.12, .60), (.34, .00), (.72, .22), (.82, .98), (.62, 1.50), (.44, 1.44)]]),
    "1": (0.74, [[(.04, .86), (.30, 1.18), (.50, 1.54), (.50, 1.54), (.46, .00)]]),
    "2": (0.96, [[(.12, 1.18), (.30, 1.50), (.66, 1.40), (.66, .92), (.10, .04), (.10, .04), (.44, .12), (.84, .02)]]),
    "3": (0.90, [[(.14, 1.44), (.70, 1.50), (.70, 1.50), (.36, .90), (.36, .90), (.72, .70), (.66, .12), (.28, -.04), (.08, .18)]]),
    "4": (0.98, [[(.44, 1.54), (.10, .50), (.10, .50), (.86, .52)], [(.64, .96), (.58, -.10)]]),
    "5": (0.92, [[(.26, 1.46), (.18, .84), (.18, .84), (.52, .96), (.74, .58), (.56, .02), (.10, .10)], [(.26, 1.46), (.80, 1.52)]]),
    "6": (0.92, [[(.66, 1.52), (.28, 1.10), (.12, .44), (.36, -.02), (.72, .24), (.62, .74), (.30, .72), (.14, .42)]]),
    "7": (0.88, [[(.08, 1.32), (.14, 1.50), (.78, 1.46), (.78, 1.46), (.44, .74), (.32, -.08)], [(.24, .74), (.70, .80)]]),
    "8": (0.94, [[(.72, 1.30), (.44, 1.54), (.20, 1.24), (.44, .84), (.76, .40), (.46, -.02), (.14, .32), (.44, .82), (.74, 1.32)]]),
    "9": (0.94, [[(.74, 1.24), (.44, 1.52), (.14, 1.18), (.34, .76), (.70, .98), (.78, 1.44), (.78, 1.44), (.72, .40), (.50, -.12)]]),
    ".": (0.50, [[(.14, .02), (.26, .00), (.26, .12), (.14, .10)]]),
    ",": (0.42, [[(.20, .08), (.18, -.10), (.06, -.28)]]),
}
ROUND = frozenset("acdgo")                                  # a word that begins with one of these begins at its head
RUNS_ON = frozenset("abcdefghijlmnortuwy")                   # after these the pen is not lifted, and before the next it need not be
FOLLOWS = frozenset("abcdefghijlmnoprstuwy")


def reach(words):
    """How long words come to, in heights of an o."""
    return sum(LETTERS[letter][0] for letter in words)


def written(words, chance):
    """The strokes of some words as lines of places, in heights of an o from where they begin, no letter made twice alike: each is a
    little larger or smaller than it should be, leans and sits otherwise, and is not closed or not reached quite as the last was."""
    strokes, x, before = [], 0.0, None                       # the stroke and the letter from which the line may run on
    for letter in words:
        wide, shape = LETTERS[letter]
        large, tall, lean, drop = chance.normal((1, 1, 0.02, 0), (.05, .05, .045, .03))
        placed = [np.array(stroke, float) for stroke in shape]
        for index, points in enumerate(placed):
            points = points + chance.normal(0, .022, points.shape) * ((points != np.roll(points, 1, 0)) & (points != np.roll(points, -1, 0))).any(1)[:, None]
            placed[index] = np.column_stack([x + points[:, 0] * large + points[:, 1] * lean, points[:, 1] * tall + drop])
        if before and letter in FOLLOWS:
            # The way out of one letter is the way into the next, but an e and a c are left with their mouths open.
            joined, last = before
            come = strokes[joined] if last in "ce" else strokes[joined][:-1]
            strokes[joined] = np.vstack([come, placed[0] if letter in "mn" else placed[0][1:]])
            placed = placed[1:]
        elif placed:
            joined = len(strokes)
            strokes.append(placed[0][2 if letter in ROUND else 0:])
            placed = placed[1:]
        strokes += placed
        # What is left for the end of a letter, a dot, a bar or a tail, is written when the letter is, but the line runs on from the first.
        before = (joined, letter) if letter in RUNS_ON else None
        x += wide * large
    return strokes, x


class Pen:
    """One man writing: his chance and his nib."""

    def __init__(self, graphics, seed):
        self.on, self.chance = graphics, np.random.default_rng(seed)

    def write(self, words, x, y, size, ink, align="left", share=1.0, angle=0.0, broad=0.20):
        """Writes words, ``share`` of them, with the height of an o for their ``size``, and answers how long they came to."""
        strokes, long = written(words, self.chance)
        begins = {"left": 0.0, "center": -long / 2, "right": -long}[align]
        nib = replace(brush.nib, size=max(broad * size, 1.08), roundness=0.20, spacing=0.10, rotate="-38deg")
        done = share * len(strokes)
        with self.on.state():
            self.on.translate(x, y)
            self.on.rotate(angle)
            whole = Path()
            for stroke in strokes[:int(done)]:
                whole.extend(self.line(stroke, begins, size))
            if strokes[:int(done)]:
                brush.paint(self.on, whole, nib, color=ink)
            if done % 1:
                brush.paint(self.on, self.line(strokes[int(done)], begins, size), nib, color=ink, end=done % 1)
        return long * size

    @staticmethod
    def line(stroke, begins, size):
        return Path.polygon((smooth(stroke, closed=False, steps=6) + (begins, 0)) * (size, -size), closed=False)
