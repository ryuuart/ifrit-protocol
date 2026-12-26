"""The pictures in the wells of the skills, and the ones that lie behind their clusters.

Everything that is ever shown is one of the signs of signs.json, each an outline in a square of a hundred, what is cut into
it and its rods. A small skill shows the sign of what it gives. A named skill is a small scene made out of its name: the
first word says what ground it has, its subject's sign stands in front, and the last word is a thing that stands behind
that, dark against the light. A pillar has a scene of its own, set out in words.json: its ground, where its light is, and
what stands in it from the far to the near. The light of a scene falls from the side the middle of the tree is on.

``steps`` stops a scene short, so that it can be shown being made: 1 its ground's colour, 2 the light on the ground, 3 what
stands behind, and all of it at 4.
"""

import json
from contextlib import nullcontext
from functools import cache
from math import atan2, cos, hypot, pi, radians, sin, tau
from pathlib import Path as File

import numpy as np
from sigil.color import mix, rgba, with_alpha

from sigil import Gradient, Graphics, Path, brush, paths, shapes

from .metal import FRAMES, turned
from .tree import (
    ATTRIBUTE,
    GATE,
    GREATER,
    LESSER,
    MARK,
    NAMED,
    PILLAR,
    SETTING,
    SMALL,
    SUBJECTS,
    WORDS,
)

SIGNS = json.loads(File(__file__).with_name("signs.json").read_text(encoding="utf-8"))
PILLARS = {pillar["name"]: pillar for pillar in WORDS["pillars"]}
# What an attribute skill shows once it is chosen which of the three it is.
ATTRIBUTES = {"strength": ("#ff8a70", "#6d1410", "fist"), "dexterity": ("#a8f08c", "#14521f", "feather"),
              "intelligence": ("#9cc0ff", "#142a78", "star")}
ALL = 4


@cache
def sign(name):
    """A sign in a square of a hundred: what is filled, what is cut into that, and its rods with how thick each is."""
    said = SIGNS[name]
    turns = said.get("turns", [0])
    filled = [turned(Path.from_svg(said["body"]), turn) for turn in turns] if "body" in said else []
    cuts = [turned(Path.from_svg(said["cut"]), turn) for turn in turns] if "cut" in said else []
    rods = [(turned(Path.from_svg(line), turn), width) for turn in turns for line, width in said.get("rods", [])]
    return filled, cuts, rods


def greyed(color):
    """A colour as it is before its skill is taken: a clear cool grey, as light as the colour was but no brighter than slate."""
    red, green, blue, *_ = rgba(color)
    light = 0.03 + 0.60 * (0.3 * red + 0.59 * green + 0.11 * blue)
    return light * 0.90, light * 0.98, light * 1.12


def silvered(color):
    """The same for what stands nearest, which is told from its ground by being lighter."""
    return tuple(min(1.3 * part + 0.03, 1) for part in greyed(color))


def waking(color):
    return color


def laid(pen, name, color, x=0.0, y=0.0, scale=1.0, turn=0.0, cut=None, thicker=1.2):
    """A sign in one paint: its rods, its body, and what is cut into it in the colour ``cut``."""
    filled, cuts, rods = sign(name)
    with pen.state():
        pen.translate(x, y)
        pen.rotate(radians(turn))
        pen.scale(scale)
        pen.fill_rule("evenodd")
        pen.no_fill()
        pen.stroke(color)
        pen.stroke_linecap("round")
        pen.stroke_linejoin("round")
        for rod, width in rods:
            pen.stroke_width(width * thicker)
            pen.path(rod)
        pen.no_stroke()
        pen.fill(color)
        for body in filled:
            pen.path(body)
        if cut:
            pen.no_fill()
            pen.stroke(cut)
            pen.stroke_width(2.6)
            for line in cuts:
                pen.path(line)


DISC = Path.circle(0, 0, 50)


def within(outline):
    """What of an outline lies in the round of the well."""
    return paths.intersect(DISC, outline)


def ridge(level, swing, seed, count=9):
    """Land whose back goes up and down about ``level``, to the foot of the picture."""
    chance = np.random.default_rng(seed)
    back = [(x, level + swing * chance.uniform(-1, 1)) for x in np.linspace(-52, 52, count)]
    return within(Path.polygon([*back, (52, 52), (-52, 52)]))


def on_ground(pen, ground, tone, high, base, deep, light):
    """What each of the seven grounds is: a few large shapes, lighter toward the light."""
    x, y = light[0] * 100, light[1] * 100
    pen.no_stroke()
    pale, dark, darker = tone(mix(base, high, 0.42)), tone(mix(base, deep, 0.45)), tone(mix(base, deep, 0.85))
    if ground == "rays":
        pen.fill(tone(mix(base, high, 0.36)))
        for at in range(9):
            turn = tau * (at + 0.5) / 9
            pen.path(within(Path.polygon([(x, y), (x + 140 * sin(turn - 0.15), y - 140 * cos(turn - 0.15)),
                                          (x + 140 * sin(turn + 0.15), y - 140 * cos(turn + 0.15))])))
    elif ground == "hall":
        # A wall with an arch in it, and a floor in courses.
        pen.fill(dark)
        pen.path(within(Path.rect(-52, 22, 104, 32)))
        pen.fill(pale)
        pen.path(within(Path.from_svg("M-30 22V-12C-30-34-14-46 0-48C14-46 30-34 30-12V22Z")))
        pen.fill(darker)
        for left, wide in ((-41, 7), (34, 7)):
            pen.path(within(Path.rect(left, -52, wide, 74)))
        pen.path(within(Path.polygon([(-14, 30), (14, 30), (20, 40), (-20, 40)])))
    elif ground == "field":
        pen.fill(dark)
        pen.path(within(Path.rect(-52, 8, 104, 46)))
        pen.fill(pale)
        for at in range(-4, 5):
            pen.path(within(Path.polygon([(at * 5 - 0.8, 8), (at * 5 + 0.8, 8), (at * 21 + 5, 54), (at * 21 - 5, 54)])))
    elif ground == "night":
        pen.fill(darker)
        pen.path(ridge(30, 4, 3))
        pen.fill(tone(mix(high, "#ffffff", 0.4)))
        for at, (across, down) in enumerate(np.random.default_rng(5).uniform(-44, 44, (22, 2))):
            if hypot(across, down) < 44 and down < 22:
                pen.path(shapes.star(4, inner_radius=0.3, radius=3.4 if at % 3 == 0 else 1.9, x=across, y=down))
    elif ground == "storm":
        pen.fill(dark)
        for level, wide in ((-36, 40), (-27, 30), (-33, 22)):
            pen.path(within(shapes.rounded(Path.rect(-wide - level * 0.4, level, wide * 2, 14), 7)))
        pen.fill(pale)
        for at in range(9):
            left = -58 + at * 14
            pen.path(within(Path.polygon([(left + 22, -16), (left + 23.6, -16), (left + 2, 50), (left - 1, 50)])))
    elif ground == "hills":
        for level, swing, seed, color in ((2, 12, 4, pale), (18, 9, 9, dark), (33, 6, 2, darker)):
            pen.fill(color)
            pen.path(ridge(level, swing, seed))
    elif ground == "sea":
        pen.fill(dark)
        pen.path(within(Path.rect(-52, 6, 104, 46)))
        pen.fill(pale)
        for at, down in enumerate((9, 14, 21, 30, 41)):
            wide = 10 + 6 * at
            middle = x * (1 - at / 5) + (-1) ** at * at * 3
            pen.path(within(Path.from_svg(f"M{middle - wide} {down}Q{middle} {down - 1.5} {middle + wide} {down}"
                                          f"Q{middle} {down + 1.6 + at * 0.6} {middle - wide} {down}Z")))


def scene(pen, reach, subject, ground, light, things, awake, steps=ALL):
    """A picture in a well: a ground with a light in it, and what stands before that from the far to the near.

    A thing is its sign, its middle and its size in hundredths of the well, its turn and how far off it is."""
    high, base = SUBJECTS[subject]["hue"], SUBJECTS[subject]["ground"]
    deep, tone = mix(base, "#000000", 0.75), waking if awake else greyed
    x, y = light[0] * 100, light[1] * 100
    with pen.state():
        pen.scale(reach / 50)
        pen.no_stroke()
        pen.fill(tone(mix(base, high, 0.12)))
        pen.path(DISC)
        if steps < 2:
            return
        pen.fill(Gradient.radial(x, y, 92, [(tone(mix(base, high, 0.72)), 0), (tone(mix(base, high, 0.34)), 0.3), (tone(base), 0.66), (tone(deep), 1)]))
        pen.path(DISC)
        on_ground(pen, ground, tone, high, base, deep, light)
        front = waking if awake else silvered
        away = hypot(x, y) or 1
        with nullcontext() if ground == "plain" else pen.layer(clip=DISC):
            for name, across, down, size, turn, far in things:
                if steps < (3 if far != "near" else 4):
                    continue
                scale = size / 100
                fall = -x / away * 3.4, -y / away * 3.4
                if far != "near":
                    # What is behind stands dark against the light, with a thin bright edge on the side that light comes from.
                    back = tone(mix(mix(base, high, 0.62 if far == "far" else 0.85), "#ffffff", 0.0))
                    laid(pen, name, back, across - fall[0] * 0.35, down - fall[1] * 0.35, scale, turn)
                    laid(pen, name, tone(mix(deep, base, 0.55 if far == "far" else 0.2)), across, down, scale, turn, back if size > 60 else None)
                    continue
                laid(pen, name, tone(mix(deep, "#000000", 0.5)), across + fall[0], down + fall[1], scale, turn, thicker=1.7)
                paint = Gradient.linear(x / scale * 0.5, y / scale * 0.5, -x / scale * 0.6, -y / scale * 0.6,
                                        [(front(mix(high, "#ffffff", 0.62)), 0), (front(high), 0.5), (front(mix(high, base, 0.42)), 1)])
                laid(pen, name, paint, across, down, scale, turn, tone(mix(base, "#000000", 0.45)))
        # The scene goes dark toward its rim.
        pen.no_stroke()
        pen.fill(Gradient.radial(0, 0, 50, [(with_alpha("#000000", 0), 0.72), (with_alpha("#000000", 0.5), 1)]))
        pen.path(DISC)


def of_a_name(picture, light):
    """The scene a named skill has from the words of its name: what stands behind, off to the side of the light, and its sign."""
    ground, front, behind = picture
    lean = 1 if light[0] < 0 else -1
    return ground, light, [(behind, lean * 9, -9, 74, 0, "far"), (front, -lean * 5, 8, 58, 0, "near")]


def toward_middle(at):
    """Where the light of a scene is, for a skill at this place of the tree: in one of eight parts, on the side of the middle."""
    turn = round(atan2(-at[1], -at[0]) / (pi / 4)) * pi / 4
    return round(0.34 * cos(turn), 3), round(0.34 * sin(turn) - 0.12, 3)


def picture(pen, kind, subject, name, shown, light, awake, steps=ALL):
    """What is in the well of a skill of ``kind`` that has a picture."""
    reach = FRAMES[kind][0] + 2
    if kind == PILLAR:
        own = PILLARS[name]
        scene(pen, reach, subject, own["ground"], own["light"], own["things"], awake, steps)
    elif kind in (NAMED, GREATER):
        scene(pen, reach, subject, *of_a_name(shown, light), awake, steps)
    else:
        scene(pen, reach, subject, "plain", (-0.14, -0.2), [(shown, 0, 0, 76 if kind != ATTRIBUTE else 72, 0, "near")], awake, steps)


def plus(pen, awake=False):
    """What an attribute skill shows until one of the three is chosen."""
    pen.no_stroke()
    pen.fill(Gradient.radial(-8, -12, 48, [("#6c7aa8", 0), ("#2b355c", 0.65), ("#101426", 1)] if awake else
                             [("#3b4048", 0), ("#1c1f25", 0.65), ("#0b0c0f", 1)]))
    pen.circle(0, 0, 36)
    for away, color in ((3, "#050404"), (0, "#e6ecff" if awake else "#a3aab6")):
        pen.fill(color)
        pen.path(paths.union(Path.rect(-4.5 + away * 0.6, -21 + away, 9, 42), Path.rect(-21 + away * 0.6, -4.5 + away, 42, 9)))


def hollow(pen):
    """The setting with no stone in it."""
    pen.no_stroke()
    pen.fill(Gradient.radial(6, 14, 60, [("#23252b", 0), ("#0c0d10", 0.6), ("#020202", 1)]))
    pen.circle(0, 0, 55)
    # The step its stone would lie on.
    pen.no_fill()
    pen.stroke("#3a3e47")
    pen.stroke_width(2.5)
    pen.path(shapes.star(4, inner_radius=0.98, waist=-0.12, radius=34))


def stone(pen):
    """The stone that is set, cut in eight: a table, and thirty-two facets round it, each as bright as it leans to the light."""
    hollow(pen)
    pen.no_stroke()

    def corner(reach, eighths):
        return reach * sin(tau * eighths / 8), -reach * cos(tau * eighths / 8)

    for at in range(8):
        for facet, rises in (([corner(48, at), corner(48, at + 1), corner(33, at + 0.5)], 1.0),
                             ([corner(48, at), corner(33, at - 0.5), corner(33, at + 0.5)], 0.72),
                             ([corner(33, at - 0.5), corner(33, at + 0.5), corner(19, at)], 0.45),
                             ([corner(33, at + 0.5), corner(19, at), corner(19, at + 1)], -0.5)):
            across, down = np.mean(facet, axis=0)
            leans = -(across * 0.6 + down * 0.8) / hypot(across, down) * rises
            pen.fill(mix("#032713", "#a6f7c1", min(max(0.36 + 0.5 * leans, 0), 1)))
            pen.path(Path.polygon(facet))
    pen.fill(Gradient.linear(-12, -14, 12, 16, [("#e6fff0", 0), ("#57d98c", 0.4), ("#0d5e32", 1)]))
    pen.path(Path.polygon([corner(19, at) for at in range(8)]))


@cache
def seen(kind, subject, name, shown, light, awake):
    """What is seen in the well of a skill, as a mark. ``shown`` is its picture, or the attribute it is chosen to be."""
    pen = Graphics(400, 400)
    if kind == SETTING:
        (stone if awake else hollow)(pen)
    elif kind in (GATE, MARK):
        pen.no_stroke()
        pen.fill("#d9c79a" if awake else "#7d818c")
        pen.path(shapes.star(4, inner_radius=0.3, radius=FRAMES[kind][0]))
    elif kind == ATTRIBUTE and shown is None:
        plus(pen, awake)
    elif kind == ATTRIBUTE:
        high, base, front = ATTRIBUTES[shown]
        reach, tone = FRAMES[kind][0] + 2, waking if awake else greyed
        pen.no_stroke()
        pen.fill(Gradient.radial(-reach * 0.25, -reach * 0.35, reach * 1.35,
                                 [(tone(mix(base, high, 0.42)), 0), (tone(base), 0.6), (tone(mix(base, "#000000", 0.7)), 1)]))
        pen.circle(0, 0, reach)
        laid(pen, front, tone(mix(base, "#000000", 0.75)), 1.6, 2.4, 0.52)
        laid(pen, front, Gradient.linear(-14, -44, 16, 44, [(tone(mix(high, "#ffffff", 0.45)), 0), (tone(high), 0.45), (tone(mix(high, base, 0.45)), 1)]),
             0, 0, 0.52, cut=tone(mix(base, "#000000", 0.35)))
    else:
        picture(pen, kind, subject, name, shown, light, awake)
    return pen


def seen_of(skill, awake, chosen=None):
    """The mark for a skill, one mark serving all that look alike."""
    if skill.kind in (NAMED, GREATER):
        return seen(skill.kind, skill.subject, skill.name, tuple(skill.picture), toward_middle(skill.at), awake)
    return seen(skill.kind, skill.subject, skill.name if skill.kind == PILLAR else None,
                chosen if skill.kind == ATTRIBUTE else skill.picture if skill.kind in (SMALL, LESSER) else None, None, awake)


def put(pen, seen, kind, places):
    """What is seen in the wells of a kind of skill, at each of ``places``. A scene is cut to its well, which a mark that is
    drawn at many places at once may not be, and there is seldom more than one of it."""
    if kind not in (NAMED, PILLAR, GREATER):
        pen.instances(seen, places)
        return
    for place in places:
        with pen.state():
            pen.translate(*place)
            pen.draw(seen)


@cache
def lines_of(name):
    """A sign as lines: its outlines, what is cut in it, and the hatching of what it fills, its rods opened to their width."""
    filled, cuts, rods = sign(name)
    bars = [brush.ribbon(rod, max(width, 3.4) * 1.24) for rod, width in rods]
    hatched = [brush.hatch(body, 3.1, angle="-45deg", fill_rule="evenodd") for body in filled]
    hatched += [brush.hatch(rod, 3.1, angle="-45deg") for rod in bars]
    return [*filled, *bars], cuts, hatched


def emblem(pen, name, size, color, weight=1.0, ground=None):
    """The line picture that lies behind a cluster, as wide as ``size``: the outline of a sign, hatched, over a soft ground.

    ``color`` is any paint in the units of the sign, so the light in it can come from one place."""
    outlines, cuts, hatched = lines_of(name)
    with pen.state():
        pen.scale(size / 100)
        if ground:
            pen.no_stroke()
            pen.fill(ground)
            pen.fill_rule("evenodd")
            for body in outlines:
                pen.path(body)
        pen.no_fill()
        pen.stroke(color)
        pen.stroke_linejoin("round")
        pen.stroke_linecap("round")
        for width, drawn in ((0.95, outlines), (0.7, cuts), (0.42, hatched)):
            pen.stroke_width(width * weight)
            for line in drawn:
                pen.path(line)
