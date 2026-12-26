"""How the tree grows: all of it with what is in view and what is taken marked on it, how many skills stand how far out, and
the six stages it was grown in."""

from collections import Counter
from math import hypot

import numpy as np
from sigil.color import with_alpha
from sigil.elements import canvas, text
from sigil.signals import when

from sigil import Path

from .medallion import OUTER, PAINTED, painting
from .page import WORDS, cells, figure, number, say, within
from .tree import (
    ATTRIBUTE,
    JOINED,
    LESSER,
    LINES,
    PILLAR,
    SKILLS,
    SMALL,
    TREE,
)

ROOM = cells(0, 0, 1, 3)
ACROSS, BARS, DOWN = 318, 62, 119  # the whole tree, the count by distance, and a stage with its words
# The stages as they are told: the last two of the grower are one here, and the calling's own little tree stands apart.
STAGES = [("six gates", 1), ("roads", 2), ("pillars", 3), ("clusters", 4), ("between those", 5), ("settings", 7)]
METALS = ["#fff3d6", "#c9a65c", "#f4dfae", "#8d7747", "#5f5234", "#86a7c9"]  # of what each stage brings, wherever it is counted
MAIN = [one for one, skill in enumerate(SKILLS) if skill.kind < LESSER]
FARTHEST = max(hypot(*SKILLS[one].at) for one in MAIN) + 130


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
        foot = BARS - 16
        for at in range(len(STAGES)):
            tall = ring[at] / most * (BARS - 30)
            foot -= tall
            pen.no_stroke()
            pen.fill(METALS[at])
            pen.rect(place * step + 1, foot, step - 3, tall)
        say(pen, number(ring.total()), (place + 0.5) * step, foot - 3, colors.cream, 12, "center")
        say(pen, f"{out + 1}", (place + 0.5) * step, BARS - 3, colors.ash, 12, "center")


def stages(pen, width, colors):
    """The tree at the end of each stage, what is new in it bright on what stood before."""
    ends, across = stage_ends(), width / 3
    size = DOWN - 18
    for at, (name, _) in enumerate(STAGES):
        (skills, lines), (new_skills, new_lines) = ends[at], ends[at + 1]
        left, top = at % 3 * across, at // 3 * DOWN
        with pen.state():
            pen.translate(left + size / 2, top + size / 2)
            pen.scale(size / 2 / FARTHEST)
            if skills:
                ground_plan(pen, range(skills), LINES[:lines], "#4a4434" if at < 5 else "#3c372b", 60, 70)
            ring_of_gates(pen, "#6d5b3c", "#0a0a0b")
            # The gates and the settings are few and small, so they are drawn larger than they are.
            ground_plan(pen, range(skills, new_skills), LINES[lines:new_lines], METALS[at], 70, 270 if at in (0, 5) else 120 if at < 3 else 90)
        say(pen, name, left, top + DOWN - 6, METALS[at] if at != 4 else "#8b7a50", 12)
        say(pen, f"+{new_skills - skills:,}", left + across - 10, top + DOWN - 6, colors.cream, 12, "right")


def on_sheet(down):
    """How far down the sheet it is, on the whole tree, that a place of the tree is so far down."""
    return ROOM.top + ROOM.height - within(ROOM)[1] + ACROSS / 2 + down * ACROSS / 2 / FARTHEST


def growing(number_of, showing):
    colors, (width, height) = showing.colors, within(ROOM)
    scale, middle = ACROSS / 2 / FARTHEST, (width / 2, ACROSS / 2)

    def standing(pen):
        with pen.state():
            pen.translate(*middle)
            pen.scale(scale)
            whole(pen)
        with pen.state():
            pen.translate(0, ACROSS + 2)
            by_distance(pen, width, colors)
        with pen.state():
            pen.translate(0, height - 2 * DOWN)
            stages(pen, width, colors)

    def played(pen):
        """What is taken, what is looked at and what the search finds, and round them what of the tree is on the screen."""
        now, way = showing.now(), showing.way()
        wide, tall = showing.view
        # The view ends in the line that joins it to the frame of the screen.
        edge = middle[0] + (showing.middle[0] + wide / 2) * scale, middle[1] + showing.middle[1] * scale
        pen.stroke([(colors.cream + "c0", 1.1), ("#0a0a0bd0", 4)])
        pen.line(*edge, width + 8, edge[1])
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
        for one, other in zip(way, way[1:]):
            if other not in now:
                pen.path(JOINED[one][other].path)
        if showing.searching():
            pen.no_stroke()
            pen.fill(colors.found)
            pen.instances(Path.circle(0, 0, 105), np.array([SKILLS[one].at for one in showing.found]))
            pen.no_fill()
        pen.stroke([(colors.cream, 80), (with_alpha("#000000", 0.7), 200)])
        pen.rect(showing.middle[0] - wide / 2, showing.middle[1] - tall / 2, wide, tall)

    main = TREE["stages"][-2]
    many = Counter(SKILLS[one].kind for one in MAIN)
    return figure(
        number_of, "Grown from six gates", f"{many[ATTRIBUTE]} attributes hold its roads, and all the rest hangs from them", ROOM, colors,
        canvas(standing, position="absolute", inset=0), canvas(played, position="absolute", inset=0),
        when(showing.searching, lambda: text(f"{len(showing.found)} found", color=colors.found, font_size=WORDS, position="absolute", right=0, top=0)),
        text("skills in each thousand units outward", width=122, position="absolute", left=0, top=ACROSS - 32, font_size=12, color=colors.ash, line_height=1.2),
        count=f"{main['skills']:,} skills")
