"""The strip under the screen: all of the tree, one cluster set out, the five kinds of skill, and the search for the nearest way.

It is laid out twelve hundred units wide, and whoever draws it gives the drawings the scale it is wanted at.
"""

from collections import Counter
from math import cos, hypot, sin, sqrt, tau

import numpy as np
from sigil.color import mix, with_alpha

from sigil import Path, shapes

from .metal import FRAMES, bar, height, leaf, reach_of, struck
from .pictures import put, seen_of
from .tree import (
    ATTRIBUTE,
    GATE,
    GREATER,
    GROUPS,
    JOINED,
    LESSER,
    LINES,
    NAMED,
    PILLAR,
    SETTING,
    SKILLS,
    SMALL,
    TREE,
    WORDS,
    spread,
)

WIDTH, FOOT, HEIGHT = 1200, 9, 234  # where the panels begin under the bar, and where they end
COLUMNS = (0, 226, 618, 898, WIDTH)
IRON, GOLD, WAY, GROUND, DIM = "#6f6452", "#f2c14e", "#5b8dff", "#0b0a0a", "#6f644f"
CREAM, ASH, PALE = "#f8e6ca", "#9c917c", "#a9bcf5"
FACE = "Fontin, 'Iowan Old Style', Palatino, serif"
FIGURES = {"font_variant_numeric": "lining-nums tabular-nums"}


def moulding(cold, stands):
    """The bars between the parts of the strip, and a boss where they meet."""
    cold.no_stroke()
    cold.fill("#0d0c0c")
    cold.rect(0, 0, WIDTH, HEIGHT)
    stands.no_stroke()
    stands.fill("#000000")
    stands.rect(0, 0, WIDTH, HEIGHT)
    cold.no_fill()
    cold.stroke("#6d5b3c")
    lines = [(Path.line(0, 4, WIDTH, 4), 8, 0.9), (Path.line(0, 11, WIDTH, 11), 2, 0.4)]
    lines += [(Path.line(x, 4, x, HEIGHT), 4.5, 0.6) for x in COLUMNS[1:-1]]
    for path, width, high in reversed(lines):
        cold.stroke_width(width)
        cold.path(path)
        bar(stands, path, width, 0.1, high, 8)
    for x in COLUMNS[1:-1]:
        for pen in (cold, stands):
            with pen.state():
                pen.translate(x, 5)
                pen.scale(0.11)
                pen.instances(struck(GREATER, "flat"), [(0, 0)], tint=["#8a7349"]) if pen is cold else pen.draw(struck(GREATER, "raised"))
                pen.no_stroke()
                pen.fill("#1c1712" if pen is cold else height(0.3))
                pen.circle(0, 0, 60)


def into_whole(pen):
    pen.translate(COLUMNS[1] / 2, (FOOT + HEIGHT) / 2 + 1)
    pen.scale(0.0083)


def whole_tree(pen, view, group):
    """All of it as it is with the wheel turned right back, with what of it is in view above and the cluster set out beside it."""
    places = np.array([skill.at for skill in SKILLS])
    kinds = np.array([skill.kind for skill in SKILLS])
    with pen.state():
        into_whole(pen)
        pen.stroke("#7d7159")
        pen.stroke_width(50)
        pen.no_fill()
        for line in LINES:
            if line.middle:
                pen.path(line.path)
        pen.lines([(*line.start, *line.end) for line in LINES if not line.middle])
        pen.no_stroke()
        pen.fill("#2a2f3a")
        pen.circle(0, 0, 1500)
        pen.no_fill()
        pen.stroke("#a98d55")
        pen.stroke_width(260)
        pen.circle(0, 0, 1760)
        pen.no_stroke()
        for kind, reach, color in ((SMALL, 58, "#93866b"), (ATTRIBUTE, 62, "#c9bd9c"), (NAMED, 92, "#d3bd84"), (SETTING, 92, "#86a7c9"),
                                   (PILLAR, 170, "#f0ddb0"), (GATE, 130, "#f8e6ca")):
            pen.fill(color)
            pen.instances(Path.circle(0, 0, reach), places[kinds == kind])
        pen.no_fill()
        pen.stroke("#ff9a50")
        pen.stroke_width(80)
        pen.circle(*GROUPS[group], 620)
        pen.stroke("#f8e6ca")
        pen.stroke_width(80)
        pen.rect(*view)


def caption(pen, words, x, y, size=9.5, color=ASH, align="left", **style):
    with pen.state():
        pen.no_stroke()
        pen.fill(color)
        pen.text_style(FACE, size, **style)
        pen.text_align(align)
        pen.text(words, x, y)


def set_in_iron(cold, stands, skills, lines):
    """Skills and lines as they are before any is taken, into a drawing of colours and one of heights."""
    for paint, width in ((GROUND, 22), (DIM, 9.5)):
        cold.no_fill()
        cold.stroke(paint)
        cold.stroke_width(width)
        for line in lines:
            cold.path(line.path)
    looks = {}
    for one in skills:
        looks.setdefault((SKILLS[one].kind, seen_of(SKILLS[one], False)), []).append(SKILLS[one].at)
    for (kind, seen), places in looks.items():
        cold.instances(struck(kind, "flat"), places, tint=[IRON] * len(places))
        put(cold, seen, kind, places)
        stands.instances(struck(kind, "flat"), places, tint=["#000000"] * len(places))
        stands.instances(struck(kind, "raised"), places)


def worth_setting_out(play):
    """The group that is drawn out: of those the build goes into, the one that most different things are to be seen in."""
    groups = {SKILLS[one].group for one in play.hands if SKILLS[one].kind == NAMED}
    if not groups:
        groups = {next(skill.group for skill in SKILLS if skill.kind == NAMED)}

    def worth(group):
        mine = [one for one, skill in enumerate(SKILLS) if skill.group == group]
        bent = {line.radius for one in mine for other, line in JOINED[one].items() if other in mine and line.orbit is not None}
        return len({SKILLS[one].orbit for one in mine}) + len(bent) + 0.3 * len(mine)

    return max(sorted(groups), key=worth)


def set_out(cold, stands, dress, glow, words, group):
    """One cluster drawn as it is divided: the middle of its group, its orbits with every slot, and what each line turns about."""
    mine = [one for one, skill in enumerate(SKILLS) if skill.group == group]
    inner = {line for one in mine for other, line in JOINED[one].items() if other in mine}
    entries = [line for one in mine for other, line in JOINED[one].items() if other not in mine]
    goal = next((one for one in mine if SKILLS[one].kind == NAMED), mine[0])
    orbits = sorted({SKILLS[one].orbit for one in mine}, key=lambda orbit: TREE["orbits"][orbit][0])
    scale, (x, y) = 0.24, GROUPS[group]
    centre = COLUMNS[1] + 122, (FOOT + HEIGHT) / 2 + 5
    with cold.layer(clip=Path.rect(COLUMNS[1] + 3, FOOT + 3, COLUMNS[2] - COLUMNS[1] - 6, HEIGHT - FOOT)):
        for pen in (cold, stands, dress, glow):
            pen.push()
            pen.translate(*centre)
            pen.scale(scale)
            pen.translate(-x, -y)
        cold.no_fill()
        for orbit in orbits:
            reach, slots = TREE["orbits"][orbit]
            if not reach:
                continue
            cold.stroke("#4d4636")
            cold.stroke_width(3)
            cold.circle(x, y, reach)
            for count, long in (slots, 13), (4, 26):
                cold.path(shapes.ticks(count, inner_radius=reach / (reach + long), radius=reach + long, x=x, y=y))
        # From the middle to each slot that is filled, and the slot by its number.
        for one in mine:
            skill = SKILLS[one]
            if not skill.orbit:
                continue
            reach, slots = TREE["orbits"][skill.orbit]
            angle = tau * skill.slot / slots
            cold.stroke("#8a7c5e")
            cold.stroke_width(2.4)
            cold.stroke_dasharray((14, 9))
            cold.line(x, y, *skill.at)
            cold.stroke_dasharray(None)
        # A line whose ends share no orbit still turns about a middle, a whole orbit's radius from both.
        for line in inner:
            if line.orbit is None:
                continue
            cold.stroke("#39425e")
            cold.stroke_width(3)
            cold.circle(*line.middle, line.radius)
            cold.stroke("#7f95d8")
            cold.stroke_dasharray((8, 8))
            for end in (line.start, line.end):
                cold.line(*line.middle, *end)
            cold.stroke_dasharray(None)
            cold.no_stroke()
            cold.fill("#a9bcf5")
            cold.circle(*line.middle, 9)
            cold.no_fill()
        set_in_iron(cold, stands, mine, [*inner, *entries])
        for pen, strokes in (dress, [(mix(GOLD, "#ffffff", 0.3), 5), (GOLD, 12)]), (glow, [(with_alpha(GOLD, 0.5), 20)]):
            pen.no_fill()
            pen.stroke(strokes)
            for line in inner:
                pen.path(line.path)
        for one in mine:
            skill = SKILLS[one]
            dress.instances(struck(skill.kind, "flat"), [skill.at], tint=[GOLD])
            put(dress, seen_of(skill, True), skill.kind, [skill.at])
            glow.instances(struck(skill.kind, "bare"), [skill.at], tint=[with_alpha(GOLD, 0.33)])
        for pen in (cold, stands, dress, glow):
            pen.pop()
    for one in mine:
        skill = SKILLS[one]
        if skill.orbit:
            reach, slots = TREE["orbits"][skill.orbit]
            angle, away = tau * skill.slot / slots, reach + FRAMES[skill.kind][0] + 46
            caption(words, str(skill.slot), centre[0] + away * scale * sin(angle), centre[1] - away * scale * cos(angle) + 3, 9, CREAM, "center")
    left, top = COLUMNS[1] + 240, FOOT + 24
    caption(words, SKILLS[goal].name, left, top, 13, CREAM)
    caption(words, f"Group {group:,}  at  {x:,}, {y:,}".replace("-", "\u2212"), left, top + 15)
    for column, head in zip((0, 36, 76, 111), ("Orbit", "Radius", "Slots", "Filled")):
        caption(words, head, left + column, top + 38, 8.6, ASH)
    for line_down, orbit in enumerate(orbits):
        reach, slots = TREE["orbits"][orbit]
        filled = sum(SKILLS[one].orbit == orbit for one in mine)
        for column, said in zip((0, 36, 76, 111), (orbit, reach, slots, filled)):
            caption(words, f"{said:,}", left + column, top + 53 + 13 * line_down, 10.5, CREAM, font_variant_numeric="lining-nums tabular-nums")
    straight = sum(line.middle is None for line in [*inner, *entries])
    counts = ((GOLD, sum(line.middle is not None and line.orbit is None for line in inner), "along an orbit"),
              (PALE, sum(line.orbit is not None for line in [*inner, *entries]), "between orbits"), (ASH, straight, "straight"))
    for line_down, (color, many, said) in enumerate(counts):
        caption(words, f"{many} {'arc' + 's' * (many != 1) + ' ' if color != ASH else ''}{said}", left, top + 110 + 13 * line_down, 9.8, color)
    bent = [line for line in inner if line.orbit is not None]
    for line_down, (radius, chord) in enumerate(sorted({(line.radius, round(hypot(line.end[0] - line.start[0], line.end[1] - line.start[1]))) for line in bent})[:4]):
        rise = sqrt(max(radius ** 2 - chord ** 2 / 4, 0))
        caption(words, f"\u221a({radius}\u00b2 \u2212 {chord}\u00b2/4) = {rise:.0f}", left, top + 158 + 13 * line_down, 9.8, "#a9bcf5",
                font_variant_numeric="lining-nums")


def kinds(cold, stands, dress, glow, words):
    """Every kind of skill from its circles up: how it is struck, and then untaken, on the way, and taken."""
    count = Counter(skill.kind for skill in SKILLS)
    scale = 0.176
    lefts = (26, 69, 117, 172, 231)
    shown = [next(skill for skill in SKILLS if skill.kind == kind) for kind in (SMALL, ATTRIBUTE, NAMED, SETTING, PILLAR)]
    rows = [FOOT + 33 + 48.5 * at for at in range(4)]
    for skill, left in zip(shown, lefts):
        kind, name = skill.kind, WORDS["kinds"][TREE["kinds"][skill.kind]]
        x = COLUMNS[2] + left
        _, parts = FRAMES[kind]
        half = reach_of(kind)
        with cold.state():
            cold.translate(x, rows[0])
            cold.scale(scale)
            cold.no_fill()
            cold.stroke("#a99a78")
            cold.stroke_width(2.6)
            for what, *sizes in parts:
                if what == "bar":
                    cold.circle(0, 0, sizes[0] - sizes[1] / 2)
                    cold.circle(0, 0, sizes[0] + sizes[1] / 2)
                elif what == "leaves":
                    for at in range(sizes[0]):
                        cold.path(leaf(sizes[1] + 360 * at / sizes[0], *sizes[2:5]))
                else:
                    cold.circle(0, 0, sizes[0])
            cold.stroke("#5f5744")
            cold.stroke_dasharray((9, 7))
            cold.line(-half - 14, 0, half + 14, 0)
            cold.line(0, -half - 14, 0, half + 14)
            cold.stroke_dasharray(None)
        for place, down in enumerate(rows[1:]):
            for pen in (cold, stands, dress, glow):
                pen.push()
                pen.translate(x, down)
                pen.scale(scale)
            cold.instances(struck(kind, "flat"), [(0, 0)], tint=[IRON])
            cold.draw(seen_of(skill, False))
            stands.draw(struck(kind, "raised"))
            if place:
                color = (WAY, GOLD)[place - 1]
                dress.instances(struck(kind, "flat"), [(0, 0)], tint=[color])
                glow.instances(struck(kind, "bare"), [(0, 0)], tint=[with_alpha(color, 0.5)])
                # A setting that is only on the way has no stone in it yet, and an attribute has not been asked.
                dress.draw(seen_of(skill, kind != SETTING or place == 2, "intelligence" if place == 2 else None))
            for pen in (cold, stands, dress, glow):
                pen.pop()
        caption(words, f"{2 * half:.0f}", x + half * scale + 3, max(rows[0] - half * scale + 2, FOOT + 14), 8.6, ASH, font_variant_numeric="lining-nums")
        caption(words, f"{count[kind]:,}", x, HEIGHT - 17, 11.5, CREAM, "center", font_variant_numeric="lining-nums")
        caption(words, name, x, HEIGHT - 6, 8.6, ASH, "center")


def headings(words, asking):
    """What the first panel and the last are called, and their counts."""
    main = sum(skill.kind < LESSER for skill in SKILLS)
    caption(words, f"{main:,}", 10, FOOT + 20, 13, CREAM)
    caption(words, "skills", 10, FOOT + 31, 8.6)
    caption(words, f"{sum(SKILLS[line.ends[0]].kind < LESSER for line in LINES):,}", COLUMNS[1] - 10, FOOT + 20, 13, CREAM, "right")
    caption(words, "lines", COLUMNS[1] - 10, FOOT + 31, 8.6, ASH, "right")
    caption(words, "Nearest way", COLUMNS[3] + 14, FOOT + 20, 13, CREAM)
    points = len(asking.aim.way) - 1
    caption(words, f"{len(asking.far) - len(asking.now)} skills reached, {points} point{'s' * (points != 1)}", WIDTH - 12, FOOT + 20, 9.8, PALE, "right")


CLOSED = {"first": "#9c3a2e", "second": "#357f49", "calling": GOLD}


class Asking:
    """The search for the nearest way to the last goal: every skill it comes to before that, by how many points off it is."""

    def __init__(self, play):
        self.aim = play.aims[-1]
        taken = play.taken(self.aim.begins + 0.01)
        self.now = {one for one in taken if play.hands[one] == "common"}
        # What a set or the calling has paid for is taken, and is no way through for a common point.
        self.closed = {one: CLOSED[play.hands[one]] for one in taken if one not in self.now}
        _, self.far = spread(self.now, self.aim.goal, self.closed)
        near = [SKILLS[one].at for one in self.aim.way]
        (left, right), (top, foot) = ((min(of), max(of)) for of in zip(*near))
        self.middle = (left + right) / 2, (top + foot) / 2
        self.scale = min((WIDTH - COLUMNS[3] - 60) / max(right - left, 1), (HEIGHT - FOOT - 70) / max(foot - top, 1), 0.052)
        self.inside = [one for one, skill in enumerate(SKILLS) if skill.kind < LESSER and skill.kind != GATE and
                       COLUMNS[3] + 8 < self.at(skill.at)[0] < WIDTH - 6 and FOOT + 26 < self.at(skill.at)[1] < HEIGHT - 6]

    def at(self, point):
        return ((point[0] - self.middle[0]) * self.scale + (COLUMNS[3] + WIDTH) / 2,
                (point[1] - self.middle[1]) * self.scale + (FOOT + HEIGHT) / 2 + 9)


def spreading(pen, asking, step):
    """The search for the nearest way, going out one point at a time from all that is taken, and the way it finds."""
    front = step if 0 <= step < 10 else 50
    inside, far, last, now = asking.inside, asking.far, asking.aim, asking.now
    own = set(inside)
    pen.no_fill()
    with pen.state():
        pen.translate(*asking.at((0, 0)))
        pen.scale(asking.scale)
        for line in LINES:
            one, other = line.ends
            if one not in own or other not in own:
                continue
            steps = max(far.get(one, 99), far.get(other, 99))
            sets = [asking.closed[end] for end in line.ends if end in asking.closed]
            if all(end in now or end in asking.closed for end in line.ends):
                color = sets[0] if sets else GOLD
            else:
                color = mix(WAY, "#1b2340", min(steps / 8, 1)) if steps <= front else "#3a352b"
            pen.stroke(color)
            pen.stroke_width(20)
            pen.path(line.path)
        if front > len(last.way):
            pen.stroke("#a9c4ff")
            pen.stroke_width(52)
            for one, other in zip(last.way, last.way[1:]):
                pen.path(JOINED[one][other].path)
    pen.no_stroke()
    way = set(last.way) if front > len(last.way) else ()
    pen.text_style(FACE, 6.6, font_weight=700, font_variant_numeric="lining-nums")
    pen.text_align("center", "middle")
    for one in inside:
        x, y = asking.at(SKILLS[one].at)
        steps = far.get(one, 99)
        if one in now or one in asking.closed:
            pen.fill(asking.closed.get(one, GOLD))
            pen.circle(x, y, 3.2)
        elif steps <= front:
            pen.fill("#e8efff" if one in way else mix(WAY, "#202a4c", min((steps - 1) / 7, 1)))
            pen.circle(x, y, 6 if one == last.goal else 4.7)
            pen.fill("#0c1226" if one in way else "#dfe8ff")
            pen.text(str(steps), x, y + 0.2)
        else:
            pen.fill("#4b4538")
            pen.circle(x, y, 2.6)
