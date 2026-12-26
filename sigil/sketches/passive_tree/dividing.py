"""The dividing plate: the ten orbits that every place of the tree is one slot of, and on it, by a turning arm, the place of
the skill that was taken last."""

from collections import Counter
from math import cos, degrees, sin, tau

import numpy as np
from sigil.color import with_alpha
from sigil.elements import box, canvas, grid, span, text
from sigil.motion import smoothstep
from sigil.signals import computed, each

from sigil import Path, shapes

from .page import NOTE, WORDS, cells, figure, number, say, within
from .tree import CENTRE, GROUPS, MAIN, SKILLS, TREE

ROOM = cells(0, 6, 1, 6)
REACH = 171
MIDDLE = (182, REACH + 9)
ORBITS = TREE["orbits"]
BY_REACH = sorted(range(len(ORBITS)), key=lambda orbit: ORBITS[orbit][0])
ODD = 7  # the orbit that was given its number after the rest
SWINGS = 0.35  # seconds from one slot to another


def worked(now):
    """The skill whose place is worked out: of those that stand on an orbit, the one that was taken last, or while none is, one of
    the calling's that stands furthest out."""
    taken = [one for one in now if SKILLS[one].orbit]
    if taken:
        return min(taken, key=now.get)
    return max((one for one, skill in enumerate(SKILLS) if skill.group == SKILLS[CENTRE].group and skill.orbit), key=lambda one: ORBITS[SKILLS[one].orbit][0])


def arm_of(one):
    skill = SKILLS[one]
    reach, slots = ORBITS[skill.orbit]
    return tau * skill.slot / slots, reach


def dividing(number_of, showing):
    colors, (width, height) = showing.colors, within(ROOM)
    scale = REACH / ORBITS[BY_REACH[-1]][0]
    standing, filled = Counter(SKILLS[one].orbit for one in MAIN), Counter((SKILLS[one].orbit, SKILLS[one].slot) for one in MAIN)
    shown = computed(lambda: worked(showing.now()))

    def arm():
        """The bearing and the length of the arm, on its way from the skill before."""
        now, one = showing.now(), shown()
        turn, reach = arm_of(one)
        age = now.get(one, 9)
        if age >= SWINGS:
            return turn, reach
        before, far = arm_of(worked({other: since for other, since in now.items() if other != one}))
        share = float(smoothstep(0.0, SWINGS, age))
        return before + ((turn - before + tau / 2) % tau - tau / 2) * share, far + (reach - far) * share

    arm = computed(arm)

    def plate(pen):
        x, y = MIDDLE
        pen.no_fill()
        for orbit in BY_REACH[1:]:
            reach, count = ORBITS[orbit][0] * scale, ORBITS[orbit][1]
            color = colors.saying if orbit == ODD else colors.struck
            pen.stroke(with_alpha(color, 0.65))
            pen.stroke_width(0.9)
            pen.circle(x, y, reach)
            # A tick to each slot, longer the more skills of the whole tree stand in that slot of some group.
            most = max((filled[orbit, slot] for slot in range(count)), default=0) or 1
            ends = []
            for slot in range(count):
                long, bearing = 1.8 + 6.5 * filled[orbit, slot] / most * (standing[orbit] > 20), tau * slot / count
                ends.append((x + reach * sin(bearing), y - reach * cos(bearing), x + (reach + long) * sin(bearing), y - (reach + long) * cos(bearing)))
            pen.stroke(color)
            pen.lines(np.array(ends))

    def turning(pen):
        """The place: from the first slot round to its own, and out along that to its orbit."""
        (x, y), (turn, radius) = MIDDLE, arm()
        # The numbers of the orbits stand on a ray of their own, on the side that the arm is not on.
        side = -1 if 0.12 < turn / tau % 1 < 0.38 else 1
        for orbit in BY_REACH[1:]:
            at = x + side * ORBITS[orbit][0] * scale
            pen.no_stroke()
            pen.fill(colors.ground)
            pen.rect(at - 5, y - 9, 10, 18)
            say(pen, str(orbit), at, y + 5, colors.saying if orbit == ODD else colors.cream, NOTE, "center")
        end = x + radius * scale * sin(turn), y - radius * scale * cos(turn)
        pen.no_fill()
        pen.stroke([(colors.way, 1.7), (colors.ground, 5)])
        pen.path(Path.polygon([(x, y - REACH - 7), (x, y), end], closed=False))
        if turn % tau > 0.02:
            pen.path(shapes.sector(start=-tau / 4, end=turn % tau - tau / 4, inner_radius=1, radius=72, x=x, y=y))
        pen.fill(colors.ground)
        pen.stroke(colors.way)
        pen.stroke_width(1.7)
        pen.circle(*end, 5.5)
        pen.no_stroke()
        pen.fill(colors.way)
        pen.circle(x, y, 3)
        half = turn % tau / 2
        for letter, along, bearing, aside in (("\u03b8", 88, half, 0), ("R", radius * scale * 0.62, turn, 13)):
            px, py = x + along * sin(bearing) + aside * cos(bearing), y - along * cos(bearing) + aside * sin(bearing)
            if letter == "R" and radius * scale < 40:
                continue
            pen.no_stroke()
            pen.fill(colors.ground)
            pen.circle(px, py, 9)
            say(pen, letter, px, py + 5.5, colors.pale, WORDS, "center", font_style="italic")

    rows = [text(number(said), color=colors.saying if orbit == ODD else colors.cream, font_size=NOTE)
            for orbit in BY_REACH for said in (orbit, ORBITS[orbit][0], ORBITS[orbit][1], standing[orbit])]
    heads = [text(head, color=colors.ash, font_size=NOTE) for head in ("orbit", "radius", "slots", "skills")]
    letter = lambda of: span(of, font_style="italic")

    def sums(one):
        skill = SKILLS[one]
        radius, slots = ORBITS[skill.orbit]
        (gx, gy), (px, py) = GROUPS[skill.group], skill.at
        line = lambda *parts, color=colors.pale: text(*parts, font_size=NOTE, color=color, line_height=1.27, white_space="nowrap")
        return box(text(skill.name, font_size=WORDS, color=colors.cream, line_height=1.2, margin="0 0 3px"),
                   line(letter("\u03b8"), f" = {skill.slot} \u00d7 360\u00b0 / {slots}"), line(f"   = {degrees(tau * skill.slot / slots):g}\u00b0"),
                   line(letter("x"), f" = {number(gx)} + {number(radius)} sin ", letter("\u03b8")), line(f"   = {number(round(px))}"),
                   line(letter("y"), f" = {number(gy)} \u2212 {number(radius)} cos ", letter("\u03b8")), line(f"   = {number(round(py))}"),
                   line("Orbit 7 came last, and", color=colors.saying), line("lies between 2 and 3.", color=colors.saying))

    top = MIDDLE[1] + REACH + 18
    return figure(
        number_of, "The dividing plate", "every skill has a centre, an orbit and a slot", ROOM, colors,
        canvas(plate, position="absolute", inset=0), canvas(turning, position="absolute", inset=0),
        grid(*heads, *rows, position="absolute", left=0, top=top, width=180, grid_template_columns="36px 1fr 0.9fr 1fr", row_gap=0, text_align="right",
             line_height=1.27, font_variant_numeric="lining-nums tabular-nums"),
        box(each(computed(lambda: [shown()]), sums), position="absolute", left=204, top=top, width=width - 204))
