"""How the tree grows: all of it with what is in view and what is taken marked on it, how many skills stand how far out, and
the six stages it was grown in, which it goes through once at the beginning of a round."""

from collections import Counter
from itertools import pairwise
from math import hypot

import numpy as np
from sigil import Path
from sigil.color import with_alpha
from sigil.elements import box, canvas, text
from sigil.motion import clamp
from sigil.signals import computed, when

from .medallion import OUTER, PAINTED, painting
from .page import NOTE, cells, figure, number, say, within
from .screen import FARTHEST
from .tree import (
    JOINED,
    LINES,
    MAIN,
    PILLAR,
    SKILLS,
    SMALL,
    TREE,
)

ROOM = cells(0, 0, 1, 6)
ACROSS, BARS, DOWN = 312, 74, 109  # the whole tree, the count by distance, and a stage with its words
# The stages as they are told: the last two of the grower are one here, and the calling's own little tree stands apart.
STAGES = [("six gates", 1), ("roads", 2), ("pillars", 3), ("clusters", 4), ("between", 5), ("settings", 7)]
METALS = ["#fff3d6", "#c9a65c", "#f4dfae", "#8d7747", "#5f5234", "#86a7c9"]  # of what each stage brings, wherever it is counted
TURN, GROWS = 2.0, 1.5  # seconds from one stage to the next, and how long each is seen to grow


def stage_ends():
    """How many skills and lines there are at the end of each stage."""
    return [(0, 0), *((TREE["stages"][at - 1]["skills"], TREE["stages"][at - 1]["lines"]) for _, at in STAGES)]


def ground_plan(pen, skills, lines, color, weight, dot):
    """Skills as dots by their rank and the lines between them, in units of the tree."""
    pen.no_fill()
    pen.stroke(color)
    pen.stroke_width(weight)
    for line in lines:
        if line.middle:
            pen.path(line.path)
    if straight := [(*line.start, *line.end) for line in lines if not line.middle]:
        pen.lines(straight)
    pen.no_stroke()
    pen.fill(color)
    for rank, size in ((SMALL, 0.62), (None, 1.0), (PILLAR, 1.9)):
        places = [SKILLS[one].at for one in skills
                  if (SKILLS[one].kind if SKILLS[one].kind in (SMALL, PILLAR) else None) == rank]
        if places:
            pen.instances(Path.circle(0, 0, dot * size), np.array(places))


def ring_of_gates(pen, color, ground):
    pen.no_fill()
    pen.stroke(color)
    pen.stroke_width(300)
    pen.circle(0, 0, (PAINTED + OUTER) / 2)
    if ground:
        pen.no_stroke()
        pen.fill(ground)
        pen.circle(0, 0, PAINTED)


def whole(pen):
    """All of it: the clusters quiet, the roads a step brighter over them, the pillars larger, and the painting in the middle."""
    ends = stage_ends()
    roads, stones = ends[2], ends[3]
    ground_plan(pen, MAIN[stones[0]:], LINES[stones[1]:ends[-1][1]], "#766a4f", 34, 92)
    ground_plan(pen, range(ends[1][0], roads[0]), LINES[ends[1][1]:roads[1]], "#b3924f", 56, 100)
    ground_plan(pen, range(roads[0], stones[0]), LINES[roads[1]:stones[1]], "#f4dfae", 40, 96)
    pen.draw(painting())
    ring_of_gates(pen, "#a98d55", None)


def by_distance(pen, width, colors):
    """How many skills stand in each thousand units outward, each bar in layers by the stage that they came in."""
    ends = [skills for skills, _ in stage_ends()]
    rings = [Counter() for _ in range(int(FARTHEST // 1000) + 1)]
    for one in MAIN:
        rings[int(hypot(*SKILLS[one].at) // 1000)][next(at for at, end in enumerate(ends[1:]) if one < end)] += 1
    rings = [(out, ring) for out, ring in enumerate(rings) if ring]
    most, step = max(ring.total() for _, ring in rings), width / len(rings)
    for place, (out, ring) in enumerate(rings):
        foot = BARS - 18
        for at in range(len(STAGES)):
            tall = ring[at] / most * (BARS - 34)
            foot -= tall
            pen.no_stroke()
            pen.fill(METALS[at])
            pen.rect(place * step + 1, foot, step - 3, tall)
        say(pen, number(ring.total()), (place + 0.5) * step, foot - 3, colors.cream, NOTE, "center")
        say(pen, f"{out + 1}", (place + 0.5) * step, BARS - 3, colors.ash, NOTE, "center")


def stage(at, width, colors, share):
    """The tree at the end of one stage, what is new in it bright on what stood before. ``share`` is how much of that has come."""
    (name, _), (skills, lines), (new_skills, new_lines) = STAGES[at], stage_ends()[at], stage_ends()[at + 1]
    left, top, size = at % 3 * width / 3, at // 3 * DOWN, DOWN - 20

    def draw(pen):
        come = skills + round((new_skills - skills) * share()), lines + round((new_lines - lines) * share())
        with pen.state():
            pen.translate(size / 2 + 8, size / 2)
            pen.scale(size / 2 / FARTHEST)
            if skills:
                ground_plan(pen, range(skills), LINES[:lines], "#4a4434" if at < 5 else "#3c372b", 60, 70)
            ring_of_gates(pen, "#6d5b3c", "#0a0a0b")
            # The gates and the settings are few and small, so they are drawn larger than they are.
            ground_plan(pen, range(skills, come[0]), LINES[lines:come[1]], METALS[at], 70, 270 if at in (0, 5) else 120 if at < 3 else 90)
        say(pen, name, 0, DOWN - 7, METALS[at] if at != 4 else "#9a895c", NOTE)
        say(pen, number(come[0] - skills), width / 3 - 12, DOWN - 7, colors.cream, NOTE, "right")

    return canvas(draw, position="absolute", left=left, top=top, width=width / 3, height=DOWN)


def growing(number_of, showing):
    colors, (width, height) = showing.colors, within(ROOM)
    scale, middle = ACROSS / 2 / FARTHEST, (width / 2, ACROSS / 2)

    def standing(pen):
        with pen.state():
            pen.translate(*middle)
            pen.scale(scale)
            whole(pen)
        with pen.state():
            pen.translate(0, ACROSS + 4)
            by_distance(pen, width, colors)

    def played(pen):
        """What is taken, what is looked at and what the search finds, and round them what of the tree is on the screen."""
        now, way, ((x, y), wide, tall) = showing.now(), showing.way(), showing.seen()
        pen.translate(*middle)
        pen.scale(scale)
        pen.no_fill()
        pen.stroke_width(120)
        for one in now:
            for other, line in JOINED[one].items():
                if other in now and other > one:
                    hand = {showing.hands[showing.play.hands[end]] for end in (one, other)} - {colors.taken}
                    pen.stroke(hand.pop() if hand else colors.taken)
                    pen.path(line.path)
        pen.stroke(colors.way)
        for one, other in pairwise(way):
            if other not in now:
                pen.path(JOINED[one][other].path)
        if showing.searching():
            pen.no_stroke()
            pen.fill(colors.found)
            pen.instances(Path.circle(0, 0, 105), np.array([SKILLS[one].at for one in showing.found]).reshape(-1, 2))
            pen.no_fill()
        # While the whole tree is on the screen its edges are further out than this drawing goes.
        if wide * scale < width:
            pen.stroke([(colors.cream, 90), (with_alpha("#000000", 0.7), 210)])
            pen.rect(x - wide / 2, y - tall / 2, wide, tall)

    # Each stage grows once, in its turn, and stays; the steps are coarse enough that nothing is drawn again for no reason.
    grown = lambda at: computed(lambda: round(clamp((showing.seconds() - 0.5 - TURN * at) / GROWS, 0, 1) * 30) / 30)
    ends = stage_ends()
    return figure(
        number_of, "Grown from six gates", f"{ends[2][0]} skills make its roads, {len(TREE['hung'])} clusters hang on them", ROOM, colors,
        canvas(standing, position="absolute", inset=0), canvas(played, position="absolute", inset=0),
        box(*[stage(at, width, colors, grown(at)) for at in range(len(STAGES))], position="absolute", left=0, top=height - 2 * DOWN, width=width, height=2 * DOWN),
        when(showing.searching, lambda: text(f"{len(showing.found)} found", color=colors.found, font_size=NOTE, position="absolute", right=0, top=0)),
        text("skills in each thousand units outward", width=118, position="absolute", left=0, top=ACROSS - 50, font_size=NOTE, color=colors.ash, line_height=1.15))
