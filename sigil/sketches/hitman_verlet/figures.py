"""The figures of the paper, drawn as its author's were: black lines, a number or two, and a line of italics underneath.

Each is worked out by the rule that it is about, so that what stands in it is where the rule puts it.
"""

import numpy as np

from sigil import Path

from .run import CHAIN, CHAINS, STICKS, anatomy
from .solver import distance

TONER, FAINT = "#1b1a19", "#8d8a84"


def arrow(pen, start, end, head=6.0):
    """A line from one place to another, with a head as wide as half its length."""
    start, end = np.array(start, float), np.array(end, float)
    along = (end - start) / max(np.linalg.norm(end - start), 1e-6)
    aside = np.array([-along[1], along[0]]) * head * 0.36
    foot = end - along * head
    pen.line(*start, *foot)
    pen.no_stroke()
    pen.fill(TONER)
    pen.polygon([end, foot + aside, foot - aside])
    pen.no_fill()
    pen.stroke(TONER)


def ground(pen, left, right, y):
    """What is solid: a line, and strokes under it."""
    pen.stroke(TONER)
    pen.stroke_width(1.1)
    pen.line(left, y, right, y)
    pen.stroke_width(0.6)
    pen.lines([(x, y, x - 7, y + 7) for x in np.arange(left + 7, right + 1, 7)])


def dot(pen, x, y, full=True, radius=3.0):
    pen.fill(TONER if full else "#ffffff")
    pen.stroke(TONER)
    pen.stroke_width(1)
    pen.circle(x, y, radius)
    pen.no_fill()


def through(one, two, deep, shares=(0.75, 0.25)):
    """A stick that a corner of the world has come into, by ``deep``: where its particles go so that it lies on the corner.

    The answer is the place on the stick that goes, ``p``, where it goes to, ``q``, which is the corner, and the two particles after.
    """
    one, two = np.array(one, float), np.array(two, float)
    along = (two - one) / np.linalg.norm(two - one)
    way = deep * np.array([along[1], -along[0]])
    p = shares[0] * one + shares[1] * two
    large = 1 / (shares[0] ** 2 + shares[1] ** 2)            # lambda, with the way there as the direction
    return p, p + way, one + shares[0] * large * way, two + shares[1] * large * way


def penetration(pen, x, y, serif):
    """The particle that lies nearer to the corner is moved the more of the two, by its share in the place that goes."""
    one, two = np.array([x + 16.0, y - 7.0]), np.array([x + 170.0, y - 50.0])
    p, q, one_after, two_after = through(one, two, 19)
    pen.no_stroke()
    pen.fill("#dcdad5")
    pen.polygon([(q[0] - 27, y), q, (q[0] + 27, y)])
    pen.no_fill()
    ground(pen, x - 6, x + 186, y)
    pen.stroke_width(1.1)
    pen.polygon([(q[0] - 27, y), q, (q[0] + 27, y)], closed=False)
    pen.stroke_width(1)
    pen.stroke_dasharray([3, 3])
    pen.line(*one, *two)
    pen.stroke_dasharray(None)
    pen.stroke_width(2)
    pen.line(*one_after, *two_after)
    pen.stroke_width(0.8)
    for start, end in ((one, one_after), (two, two_after)):
        pen.line(*start, *end)
    for place, full in ((one, False), (two, False), (one_after, True), (two_after, True)):
        dot(pen, *place, full)
    dot(pen, *p, True, 1.8)
    dot(pen, *q, True, 1.8)
    for words, place, dx, dy in (("x₁", one, -17, 5), ("x₂", two, 7, 8), ("x₁′", one_after, -5, -8), ("x₂′", two_after, 5, -5), ("p", p, 3, 13), ("q", q, -3, -7)):
        serif(pen, words, place[0] + dx, place[1] + dy)


def thrown(pen, x, y, serif):
    """A particle that was thrown, a step to a dot: where it was, where it is, and that way once more and down by the pull."""
    places = [np.array([0.0, 0.0]), np.array([31.0, -38.0])]
    pull = np.array([0.0, 11.0])
    while len(places) < 8:
        places.append(2 * places[-1] - places[-2] + pull)
    at = np.array(places) + (x, y)
    was, now, then = at[4:7]
    straight = 2 * now - was
    pen.stroke(TONER)
    pen.stroke_width(0.9)
    pen.line(*was, *now)
    pen.stroke_dasharray([3, 3])
    pen.line(*now, *straight)
    pen.stroke_dasharray(None)
    arrow(pen, straight, then - (0, 4), 5)
    for index, place in enumerate(at):
        dot(pen, *place, index in (4, 5, 6), 3 if index in (4, 5, 6) else 2.2)
    for words, place in (("x*", was + (-3, -9)), ("x", now + (3, -9)), ("2x − x*", straight + (7, -2)), ("x′", then + (8, 6)), ("aΔt²", (straight + then) / 2 + (-34, 8))):
        serif(pen, words, *place)


def friction(pen, x, y, serif):
    """A particle that has gone in by d: it is put back on the ground, and what it slides by is less by a share of d."""
    ground(pen, x - 6, x + 158, y)
    was, now = np.array([x + 26, y - 50]), np.array([x + 108, y + 24])
    out = np.array([now[0], y])
    pen.stroke_width(1)
    pen.stroke_dasharray([3, 3])
    pen.line(*was, *now)
    pen.stroke_dasharray(None)
    pen.stroke_width(0.8)
    pen.lines([(now[0] + 12, y, now[0] + 12, now[1]), (now[0] + 9, y, now[0] + 15, y), (now[0] + 9, now[1], now[0] + 15, now[1])])
    slid = out[0] - was[0]
    arrow(pen, (was[0], y - 12), (was[0] + slid, y - 12))
    kept = slid - 0.9 * 24
    pen.stroke_width(1.8)
    arrow(pen, (was[0], y - 26), (was[0] + kept, y - 26), 8)
    pen.stroke_width(0.7)
    pen.stroke_dasharray([1.5, 2.5])
    pen.line(was[0] + kept, y - 26, out[0], y - 26)
    pen.stroke_dasharray(None)
    dot(pen, *was, False)
    dot(pen, *now, False)
    dot(pen, *out, True)
    for words, place in (("x*", (was[0] - 5, was[1] - 7)), ("d", (now[0] + 20, y + 16)), ("vₜ", (out[0] + 6, y - 9)), ("vₜ − k·d", (out[0] + 6, y - 23)), ("x′", (now[0] - 17, now[1] + 5))):
        serif(pen, words, *place)


def figure(pen, x, y, scale, small):
    """The anatomy, by its own numbers. Every length that is written beside it is the one that the solver holds the stick to."""
    places = np.array(anatomy())[:, :2]
    put = lambda place: (x + place[0] * scale, y - place[1] * scale)
    at = np.array([put(place) for place in places])
    pen.stroke(TONER)
    pen.stroke_width(1.3)
    pen.stroke_linecap("round")
    pen.lines(at[np.array(STICKS)].reshape(-1, 4))
    pen.stroke_width(1.1)
    pen.stroke_dasharray([1.5, 3.5])
    pen.line(*at[12], *at[13])
    pen.stroke_dasharray(None)
    for place in at:
        dot(pen, *place, False, 3.6)
    long = lambda a, b: f"{distance(anatomy()[a], anatomy()[b]):.1f}"

    def measured(a, b, off, words, side):
        """A length by a line of its own beside what it measures, from an upright drawn out of either end."""
        (_, top), (_, foot) = put(places[a]), put(places[b])
        pen.stroke(FAINT)
        pen.stroke_width(0.6)
        pen.lines([(at[a][0] + side * 6, top, x + off + side * 4, top), (at[b][0] + side * 6, foot, x + off + side * 4, foot), (x + off, top, x + off, foot),
                   (x + off - 2.5, top + 2.5, x + off + 2.5, top - 2.5), (x + off - 2.5, foot + 2.5, x + off + 2.5, foot - 2.5)])
        small(pen, f"{words} {long(a, b)}", x + off + side * 6, (top + foot) / 2 + 3, side)

    measured(0, 1, 62, "head-neck", 1)
    measured(11, 13, 68, "hip-knee", 1)
    measured(13, 15, 68, "knee-foot", 1)

    small(pen, f"shoulders {long(2, 3)}", x - 64, at[2][1] - 6, -1)
    small(pen, f"neck-waist {long(1, 8)}", x - 76, at[8][1] - 26, -1)
    small(pen, f"hips {long(10, 11)}", x - 64, at[10][1] + 3, -1)
    small(pen, "|LK-RK| >= 100", x - 64, at[12][1] + 3, -1)


def chains(run, x, y, small, tints):
    """Three chains that swing from one hand, given one round, four and ten. How far each of their links is out, in colour."""
    def draw(pen):
        for index, (body, rounds) in enumerate(zip(run.chains, CHAINS)):
            places = np.array(body.now)[:, :2] + (x, y)
            links = np.hstack([places[:-1], places[1:]])
            paint = np.column_stack([tints(body.errors(), 0.78), np.ones(len(links))])
            pen.stroke_linecap("round")
            pen.stroke_width(2)
            pen.lines(links, stroke=paint)
            pen.no_stroke()
            pen.fill(TONER)
            pen.instances(Path.circle(0, 0, 2.1), places)
            pen.instances(Path.rect(-6, -3, 12, 3), places[:1])
            left = x + (60, 162, 264)[index] - 30
            small(pen, f"{rounds} round{'' if rounds == 1 else 's'}", left, y + CHAIN * 12 + 24, 1, True)
            small(pen, f"mean e {100 * run.mean[index]:.2f}%", left, y + CHAIN * 12 + 37, 1)
            small(pen, f"max e {100 * run.most[index]:.2f}%", left, y + CHAIN * 12 + 49, 1)
    return draw
