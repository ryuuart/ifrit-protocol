"""The dividing plate: the ten orbits that every place of the tree is one slot of, and one place worked out on it."""

from collections import Counter
from math import cos, degrees, radians, sin, tau

import numpy as np
from sigil.color import with_alpha
from sigil.elements import canvas, grid, span, text

from sigil import shapes

from .page import NOTE, WORDS, cells, figure, number, say, within
from .tree import CENTRE, GROUPS, LINES, SKILLS, TREE

ROOM = cells(0, 3, 1, 2)
MIDDLE, REACH = (194, 170), 158
ORBITS = TREE["orbits"]
BY_REACH = sorted(range(len(ORBITS)), key=lambda orbit: ORBITS[orbit][0])


def worked():
    """The skill whose place is worked out: of the calling's, whose middle is the middle of all, one on the widest orbit that
    any of them stands on, the furthest to the left below the middle, since the table has the quarter of the plate above that."""
    mine = [one for one, skill in enumerate(SKILLS) if skill.group == SKILLS[CENTRE].group and skill.orbit]
    return min((one for one in mine if SKILLS[one].at[1] > 0), key=lambda one: (-ORBITS[SKILLS[one].orbit][0], SKILLS[one].at[0]))


def dividing(number_of, showing):
    colors, width = showing.colors, within(ROOM)[0]
    scale = REACH / ORBITS[BY_REACH[-1]][0]
    one = worked()
    skill = SKILLS[one]
    radius, slots = ORBITS[skill.orbit]
    turn = tau * skill.slot / slots
    standing, filled = Counter(other.orbit for other in SKILLS), Counter((other.orbit, other.slot) for other in SKILLS)
    of_radius = {reach: orbit for orbit, (reach, _) in enumerate(ORBITS)}
    turning = Counter(of_radius[line.radius] for line in LINES if line.middle)
    odd = 7  # the orbit that was given its number after the rest

    def plate(pen):
        x, y = MIDDLE
        pen.no_fill()
        for orbit in BY_REACH[1:]:
            reach, count = ORBITS[orbit][0] * scale, ORBITS[orbit][1]
            color = colors.saying if orbit == odd else colors.struck
            with pen.layer(clip=shapes.sector(start=radians(-90), end=radians(180), inner_radius=0, radius=REACH + 14, x=x, y=y)):
                pen.stroke(with_alpha(color, 0.65))
                pen.stroke_width(0.8)
                pen.circle(x, y, reach)
                # A tick to each slot, longer the more skills of the whole tree stand in that slot of some group.
                most = max((filled[orbit, slot] for slot in range(count)), default=0) or 1
                ends = []
                for slot in range(count):
                    long, bearing = 1.6 + 6.5 * filled[orbit, slot] / most * (standing[orbit] > 20), tau * slot / count
                    ends.append((x + reach * sin(bearing), y - reach * cos(bearing), x + (reach + long) * sin(bearing), y - (reach + long) * cos(bearing)))
                pen.stroke(color)
                pen.stroke_width(0.9)
                pen.lines(np.array(ends))
        for orbit in BY_REACH[2:]:
            say(pen, str(orbit), x + 3.5, y - ORBITS[orbit][0] * scale + 11, colors.saying if orbit == odd else colors.cream, 12)
        # The place: from the first slot round to its own, and out along that to its orbit.
        pen.no_fill()
        pen.stroke(colors.way)
        pen.stroke_width(1.4)
        end = x + radius * scale * sin(turn), y - radius * scale * cos(turn)
        pen.line(x, y, *end)
        pen.line(x, y, x, y - 83)
        pen.path(shapes.sector(start=radians(-90), end=turn - tau / 4, inner_radius=1, radius=82, x=x, y=y))
        pen.fill(colors.ground)
        pen.circle(*end, 5)
        pen.no_stroke()
        pen.fill(colors.way)
        pen.circle(x, y, 2.6)
        half = turn / 2
        say(pen, "\u03b8", x + 71 * sin(half), y - 71 * cos(half) + 5, colors.pale, 14, "center", font_style="italic")
        say(pen, "R", x + 108 * sin(turn) + 9 * cos(turn), y - 108 * cos(turn) + 9 * sin(turn) + 9, colors.pale, 14, "center", font_style="italic")

    rows = []
    for orbit in BY_REACH:
        reach, count = ORBITS[orbit]
        color = colors.saying if orbit == odd else colors.cream
        for said in (orbit, reach, count, standing[orbit], turning[orbit]):
            rows.append(text(number(said), color=color, font_size=NOTE))
    heads = [text(head, color=colors.ash, font_size=NOTE) for head in ("orbit", "R", "slots", "skills", "lines")]
    (gx, gy), (px, py) = GROUPS[skill.group], skill.at
    angle = round(degrees(turn), 1)

    def sum_of(*parts):
        return text(*parts, font_size=WORDS, color=colors.pale, line_height=1.3)

    letter = lambda of: span(of, font_style="italic")
    foot = MIDDLE[1] + REACH + 14
    return figure(
        number_of, "The dividing plate", "no place is free: each is a centre, one of ten orbits and a slot", ROOM, colors,
        canvas(plate, position="absolute", inset=0),
        grid(*heads, *rows, position="absolute", left=0, top=0, width=MIDDLE[0] - 14,
             grid_template_columns="28px 1.15fr 0.95fr 1.1fr 1.1fr", row_gap=0, text_align="right", line_height=1.24, font_variant_numeric="lining-nums tabular-nums"),
        grid(sum_of(letter("\u03b8"), f" = {skill.slot} \u00d7 360\u00b0 / {slots} = {angle:g}\u00b0"),
             sum_of(letter("x"), f" = {number(gx)} + {number(radius)} sin ", letter("\u03b8"), f" = {number(round(px))}"),
             text("7 lies between 2 and 3", font_size=WORDS, color=colors.saying, line_height=1.3),
             sum_of(letter("y"), f" = {number(gy)} \u2212 {number(radius)} cos ", letter("\u03b8"), f" = {number(round(py))}"),
             grid_template_columns="1fr 1fr", column_gap=12, position="absolute", left=0, top=foot, width=width),
        count="ten orbits")
