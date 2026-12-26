"""The paper: a sheet of A4 from a laser printer, set as papers of its kind were by the word processor of the day, and what a
reader who tried its code has written on it.

What is printed says in other words what the paper says, with the code of its sticks as it stands there. What is in ink is the
reader's: a sign that is wrong in two lines, a factor that goes missing when one number is changed as the paper says, the sums that
show it, and every number that the paper does not give.
"""

import numpy as np

from . import figures
from .debug import tints
from .hand import Hand
from .lettering import CODE, SANS, TONER, notation, says, serif, small
from .room import METRE
from .run import STICKS, TALL, anatomy
from .solver import SIDE

WIDE, HIGH = 810, 1146                                       # as 210 is to 297
LEFT, MARGIN = 60, 478                                       # where the words stand, and where there is room to write beside them
PAPER = "#f3f2ee"


def exact(share):
    """What a stick is put right by, of its length now, when that is ``share`` of what it should be."""
    return 0.5 - 1 / (2 * share)


def approximate(share):
    """The same without the square root."""
    return 0.5 - 1 / (1 + share * share)


class Sheet:
    """What is printed, set once, and where the lines of it are that something is written on."""

    def __init__(self):
        self.set, self.program, self.at = [], [], {}

    def put(self, words, x, y):
        self.set.append((words, x, y))
        return words

    def line(self, words, x, y, size=10.6, family=SANS, **style):
        """A line whose baseline is at ``y``."""
        return self.put(says(words, size, family, **style), x, y)

    def middle(self, words, x, y, size=10.6, family=SANS, **style):
        made = says(words, size, family, **style)
        return self.put(made, x - made.width / 2, y)

    def heading(self, words, y):
        self.line(words, LEFT, y, 12.6, font_weight=700)

    def words(self, words, y, x=LEFT, width=392, size=10.6):
        made = self.put(says(words, size, width=width, text_align="justify", line_height=1.24), x, y)
        return y + made.height

    def equation(self, words, y, x=LEFT + 26, size=15):
        """An equation, in the notation of ``lettering``."""
        return self.put(notation(words, size), x, y)

    def code(self, lines, y):
        """Lines of a program; ``at`` keeps where each begins, a letter being three fifths of their size."""
        for index, line in enumerate(lines):
            self.at[line] = (LEFT + 26, y + 13.4 * index)
            self.program.append((says(line, 11.2, CODE), LEFT + 26, y + 13.4 * index))
        return y + 13.4 * len(lines)

    def caption(self, words, x, y):
        self.middle(words, x, y, 10.2, font_style="italic")

    def draw(self, pen):
        pen.no_stroke()
        pen.fill(TONER)
        for words, x, y in self.set:
            pen.text(words, x, y)
        pen.stroke(TONER)                                    # a face as thin as the typewriter's is thicker by what the toner spreads
        pen.stroke_width(0.4)
        for words, x, y in self.program:
            pen.text(words, x, y)


def curves(pen, x, y, wide, high):
    """How much a stick is put right by, as it is worked out and as it shipped."""
    share = np.linspace(0.5, 2.0, 61)

    def put(u, value):
        return np.column_stack([x + (np.atleast_1d(u) - 0.5) / 1.5 * wide, y - np.atleast_1d(value) / 0.55 * high])

    pen.stroke(TONER)
    pen.stroke_width(0.7)
    pen.line(x, y, x + wide, y)
    pen.line(x, y - high * 0.56, x, y + high * 0.98)
    for tick in (0.5, 1.0, 1.5, 2.0):
        at = put(tick, 0)[0][0]
        pen.line(at, y, at, y + 4)
        if tick > 0.5:                                       # the axis itself stands at the first
            small(pen, f"{tick:g}", at - 3 if tick < 2 else at - 6, y + 14)
    small(pen, "0.3", x - 4, put(1, 0.3)[0][1] + 3, -1)
    small(pen, "-0.5", x - 4, put(1, -0.5)[0][1] + 3, -1)
    pen.line(x - 3, put(1, 0.3)[0][1], x, put(1, 0.3)[0][1])
    pen.line(x - 3, put(1, -0.5)[0][1], x, put(1, -0.5)[0][1])
    pen.stroke_width(1.5)
    pen.polygon(put(share, approximate(share)), closed=False)
    pen.stroke_width(1.0)
    pen.stroke_dasharray([4, 3])
    pen.polygon(put(share, exact(share)), closed=False)
    pen.stroke_dasharray(None)
    figures.dot(pen, *put(1, 0)[0], False, 3)
    serif(pen, "‖x_2 − x_1‖ / r", x + wide - 62, y + 28)
    small(pen, "as shipped", x + wide * 0.42, put(1.62, approximate(1.62))[0][1] - 4)
    small(pen, "exact", x + wide - 26, put(1.9, exact(1.9))[0][1] + 13)


def softened(pen, x, y, wide):
    """What is left of a deviation when each frame takes half of it."""
    for index in range(5):
        done = 1 - 0.8 * 0.5 ** (index + 1)
        top = y + 12.5 * index
        pen.stroke_width(0.7)
        pen.stroke(TONER)
        pen.rect(x, top, wide, 8)
        pen.no_stroke()
        pen.fill(TONER if index == 4 else "#b9b6b0")
        pen.rect(x, top, wide * done, 8)
        pen.no_fill()
        small(pen, f"{100 * done:g}%", x + wide + 6, top + 7.5)


#: What the figures are of, and the rules that the two about contact are drawn by.
CONTACT = [
    "p = c_1x_1 + c_2x_2,   c_1 = {0},  c_2 = {1}",
    "Δ = q − p,   λ = (q − p)·Δ / (c_1² + c_2²)Δ² = {2:.1f}",
    "x′_1 = x_1 + c_1λΔ,   x′_2 = x_2 + c_2λΔ",
]
SLIDES = ("The depth d is taken before the point is put back on the ground. By k·d the slide is less: it may be stopped, and is "
          "never turned round. Nothing bounces.")
THE_GAME = ("The game: IO Interactive and Eidos, 19 November 2000; its engine Glacier, on DirectX 7.0a. The press wrote of “lifelike "
            "death animations”. Its solver goes round 1 to 10 times, by the kind of object. With enableconsole 1 and consolecmd "
            "ip_debug 1 in hitman.ini, shift and F9 bomb whoever is there, and K frees the camera.")


def printed():
    """The sheet as it left the printer, and the function that draws it."""
    s = Sheet()
    centre = WIDE / 2
    s.middle("State and contact", centre, 31, 11.4)
    s.middle("The Hitman Ragdoll, 2000", centre, 61, 29, font_weight=700)
    s.middle("after Thomas Jakobsen, Advanced Character Physics", centre, 79, 11.4)
    s.middle("IO Interactive, GDC 2001. Set again, in other words.", centre, 93, 10.2, font_style="italic")

    s.heading("1. Verlet: no velocity variable", 118)
    y = s.words("A particle is the place it is at and the place it was at one step before. Their difference is all the velocity there "
                "is, so a place may be changed by anything at all and the velocity comes right by itself.", 132)
    s.equation("|x|′ = 2|x| − |x|* + |a|Δt²,     |x|* = |x|", y + 8)
    y = s.code(["temp = x[i];", "x[i] += DRAG*(x[i]-oldx[i]) + g;", "oldx[i] = temp;"], y + 27)
    s.line("Some drag is had by lowering the 2 to 1.99:", LEFT, y + 6)
    s.equation("|x|′ = 1.99|x| − |x|* + |a|Δt²", y + 25)
    s.at["damped"] = LEFT + 26 + notation("|x|′ = 1.99|x| − ").width, y + 25

    s.heading("2. The stick constraint", y + 53)
    y = s.words("Two particles are held a length apart by moving both, half the way each. One stick put right puts others wrong, so "
                "they are gone through again and again: that is all the solver there is.", y + 67)
    y = s.code([
        "delta = x2-x1;",
        "deltalength = sqrt(delta*delta);",
        "diff = (deltalength-restlength)",
        "       /deltalength;",
        "x1 -= delta*0.5*diff;",
        "x2 += delta*0.5*diff;",
    ], y + 6)

    s.heading("3. The square root goes", y + 18)
    s.at["third"] = LEFT, y + 18
    y = s.words("The root is taken by one step of Newton's method from the rest length, where it nearly is already. Nothing can be "
                "divided by nought.", y + 32, width=300)
    s.code(["delta *= r*r/(delta*delta+r*r)-0.5;", "x1 -= delta;", "x2 += delta;"], y + 5)
    s.words("A soft constraint goes part of the way. When it goes half in each frame, it is this near after one, two, three, four "
            "and five:", 622, MARGIN, 262)

    one, two = figures.SHARES
    for index, line in enumerate(CONTACT):
        s.equation(line.format(one, two, 1 / (one**2 + two**2)), 654 + 14.5 * index, LEFT, 11.5)
    too_long = f"The stick is {100 * figures.lengthened():.1f}% too long after that, and is put right in the next round."
    s.words(too_long, 699, LEFT, 216, 9.4)
    s.words(SLIDES, 676, LEFT + 232, 170, 9.4)
    s.caption("Figure 4b, 5b. The place p goes to the corner q.", LEFT + 108, 730)
    s.caption("Figure 10. Friction, by the depth d.", LEFT + 320, 730)
    s.caption("Figure 1. As it was going, and down.", 606, 197)
    s.caption("Figure 9. The particles and sticks of the body.", LEFT + 176, 1080)
    s.caption("Figure 11. Eleven links, listed from the free end.", 606, 1080)
    s.words(THE_GAME, 1096, LEFT, WIDE - 2 * LEFT, 8.8)

    def draw(pen):
        s.draw(pen)
        pen.no_fill()
        pen.stroke_linecap("round")                          # the staple, and the dent beside it
        pen.stroke([("#c3c1bb", 4.4)])
        pen.line(31, 44.5, 51, 25.5)
        pen.stroke([("#77777a", 2.6), ("#d6d8dc", 1.0)])
        pen.line(30, 43, 50, 24)
        pen.stroke_linecap("butt")
        curves(pen, MARGIN, s.at["third"][1] + 56, 190, 78)
        softened(pen, MARGIN, 660, 222)
        figures.penetration(pen, LEFT + 14, 631)
        figures.friction(pen, LEFT + 238, 631)
        figures.figure(pen, LEFT + 176, 1046, 0.59)
        figures.thrown(pen, 500, 180)
    return s, draw


def corrected(s):
    """What the reader has written, in the order that it was written in."""
    hand = Hand(4)
    letter = 11.2 * 0.6

    def struck(line, index, right):
        """A letter struck through where it stands, and in the margin what is to be there instead."""
        x, y = s.at[line]
        x += index * letter
        hand.stroke((x - 1.5, y + 2), (x + letter + 1.5, y - 9), round_=False)
        end = hand.write(right, 290, y + 1, 11)
        hand.stroke((end + 5, y + 3), (end + 11, y - 12), round_=False)

    def lines(words, y, apart=14.5, x=MARGIN, size=9.4):
        for index, line in enumerate(words):
            hand.write(line, x, y + apart * index, size)

    # The factor that is missing: a caret where it goes in.
    x, y = s.at["damped"]
    x -= 1
    hand.stroke((x - 5, y + 9), (x, y + 1), (x + 5, y + 9), round_=False, shake=0.3)
    end = hand.write("0.99", 290, y + 1, 11)
    hand.stroke((end + 5, y + 3), (end + 11, y - 12), round_=False)
    lines([
        "AS IT SAYS, X AT REST AT 500",
        f"GOES TO 1.99 * 500 - 500 = {1.99 * 500 - 500:.0f}:",
        "IT DRIFTS 5 A STEP TO THE ORIGIN.",
        "1.99 DAMPS THE VELOCITY: IT IS",
        "X + 0.99 (X - X*) + A, AS IN THE CODE",
    ], y - 39)

    # The sign, in both of the lines that move something.
    struck("x1 -= delta*0.5*diff;", 3, "+")
    struck("x2 += delta*0.5*diff;", 3, "-")
    _, y = s.at["delta = x2-x1;"]
    x = MARGIN
    first, second, rest = 0.0, 120.0, 100.0
    move = (second - first) * 0.5 * ((second - first) - rest) / (second - first)
    hand.write(f"R = {rest:.0f}, D = {second:.0f}: MOVE EACH BY {move:.0f}", x, y - 40, 9.4)

    def stick(level, from_, to, words):
        """The sum as a drawing: where two particles that are 120 apart end up."""
        def put(place):
            return x + 30 + place * 1.05

        hand.stroke((put(from_), level), (put(to), level), shake=0.4, round_=False)
        for place in (from_, to):
            hand.ring(put(place), level, 3.2, 3.2)
        hand.write(words, x + 178, level + 4, 9.4)
    stick(y - 22, first, second, "D = 120")
    stick(y - 2, first - move, second + move, f"-/+  D = {second - first + 2 * move:.0f} !")
    stick(y + 18, first + move, second - move, f"+/-  D = {second - first - 2 * move:.0f}")
    hand.write("IT PUSHES WHEN IT SHOULD PULL.", x, y + 44, 11.5)
    hand.stroke((x, y + 49), (x + 120, y + 51), (x + 262, y + 48.5))
    hand.write("SAME IN THE BOX, THE CLOTH, THE MASSES.", x, y + 66, 9.0)

    # The one that is right.
    _, y = s.at["third"]
    _, code = s.at["x1 -= delta;"]
    brace = [(0, -8), (7, -6), (9, 3), (15, 4), (9, 6), (7, 14), (0, 15)]
    hand.stroke(*(np.array(brace) + (LEFT + 122, code)), shake=0.3)
    lines(["THESE SIGNS ARE RIGHT:", "THE FACTOR IS NEGATIVE"], code + 2, 14, LEFT + 146, 9.2)

    def ratio(share):
        """How much the approximate goes, of what the exact would."""
        return f"{approximate(share) / exact(share):.2f}"

    lines([f"{ratio(2.0)} OF", "THE EXACT"], y + 22, 14, 686, 9)
    hand.stroke((684, y + 14), (677, y + 13), (671, y + 15))
    hand.write(f"{ratio(0.5)} OF THE EXACT", 528, y + 120, 9)
    hand.stroke((525, y + 116), (512, y + 112), (490, y + 98))
    hand.write(f"{ratio(0.8)} AT 0.8, {ratio(1.2)} AT 1.2, {ratio(1.5)} AT 1.5", 528, y + 136, 8.4)

    # What the paper does not count.
    points = len(anatomy())
    lines([
        f"{points} PARTICLES, {len(STICKS)} STICKS,",
        "1 INEQUALITY AT THE KNEES.",
        f"3 * {points} - {len(STICKS)} = {3 * points - len(STICKS)} FREE.",
        f"A TETRAHEDRON: 3 * 4 - 6 = {3 * 4 - 6}.",
    ], 742, 14.5)
    lines([
        f"THIGH = 100 MAKES HIM {TALL:.1f} TALL,",
        f"{100 * TALL / SIDE:.1f}% OF THE CUBE: 1 UNIT = {1000 * METRE:.1f} MM",
    ], 804, 14.5)
    return hand


def live(run):
    """What moves on the sheet."""
    return figures.chains(run, 440, 838, tints)
