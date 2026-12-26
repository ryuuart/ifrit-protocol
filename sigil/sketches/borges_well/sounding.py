"""The line that measures the well: red, plumb, a knot at every floor, and on it the marks of a lead line and a few cards.

A card says which floor it hangs at and how deep; the farther down, the less can be read, so the lower floors have only the
marks that a hand would know in the dark. One card more is loose on the line and goes down beside whatever falls.
"""

from functools import cache
from math import cos, sin

import numpy as np

from sigil import Graphics, fills
from sigil.signals import computed
from sigil.world import cylinder, group, material, model, sphere

from .falling import HANGS
from .lettering import PAINTED, RED
from .sight import RIGHT, UP, level
from .storey import flat

#: The marks of a sounding line, by which a hand knows a depth: strips of leather, and rags of three stuffs.
RAGS = {2: ("#6b4a2e", 2), 3: ("#6b4a2e", 3), 5: ("#d8d2bf", 1), 7: (RED, 1), 10: ("#6b4a2e", 1), 13: ("#3c5a86", 1), 15: ("#d8d2bf", 1), 17: (RED, 1)}
CARDS = 5                                                    # the floors that have a card


def card(width, height, seed, point=0):
    """Pasteboard cut to a point at one end, with the hole that the line goes through, and foxed."""
    pen = Graphics(width, height)
    pen.no_stroke()
    tip, back = (0, width) if point == 0 else (width, 0)
    inner = tip + (26 if point == 0 else -26)
    outline = [(tip, height / 2), (inner, 6), (back, 6), (back, height - 6), (inner, height - 6)]
    pen.fill("#c9bd9c")
    pen.polygon(outline)
    pen.fill(fills.turbulence("#5a432000", "#5a4320c0", type="fractalNoise", num_octaves=4, seed=seed, base_frequency=(0.02, 0.03)))
    pen.polygon(outline)
    pen.fill("#1a1410")
    pen.circle(inner + (4 if point == 0 else -4), height / 2, 7)
    return pen


@cache
def tag(floor, deep):
    """The card at a knot: the floor, and how deep it is."""
    pen = card(300, 110, floor)
    pen.text_align("left", "alphabetic")
    pen.text(str(floor), 48, 82, font_family=PAINTED, font_size=78, font_weight=700)
    pen.text_align("right", "alphabetic")
    pen.text(f"{deep:.2f} m", 290, 78, font_family=PAINTED, font_size=52, font_weight=500)
    return pen


def reading(deep, fast):
    """The loose card, by the tenths of a metre that it is deep and of a metre a second that it goes."""
    pen = card(320, 190, 40, point=1)
    pen.fill(RED)
    pen.rect(0, 6, 294, 7)
    pen.rect(0, 177, 294, 7)
    pen.fill("#1a1410")
    pen.text_align("right", "alphabetic")
    pen.text(f"{deep / 10:.1f} m", 262, 90, font_family=PAINTED, font_size=84, font_weight=700)
    pen.text(f"{fast / 10:.1f} m / s", 262, 156, font_family=PAINTED, font_size=60, font_weight=500)
    return pen


def pasteboard(picture, clear):
    """What a card is made of: the lamps light it from below and so little of it that it gives off what it has of the light thrown about,
    less by what the dust keeps back of it."""
    return material(roughness=1, specular=0.1, color_texture=picture, double_sided=True, alpha_mode="mask", emissive="#c9bd9c", emissive_strength=clear)


def sounding(sight, floors, shown):
    """The line and what is tied to it. It hangs plumb, so on the sheet it runs to the nadir, and its knots stand as the rings do.
    ``shown`` says of a floor whether it has got there."""
    red, start = material(RED, roughness=0.9, emissive=RED, emissive_strength=0.0012), level(*HANGS)
    parts = [cylinder(0.0022, sight.of.storey * 90, position=tuple(start + (0, sight.up - 0.3 - sight.of.storey * 45, 0)), material=red)]
    for floor in range(1, floors):
        place = start - (0, sight.of.storey * floor, 0)
        knot = [sphere(0.0075, position=tuple(place), material=red)]
        if floor <= CARDS:
            deep = float(sight.below(floor))
            knot.append(model(flat(0.27, 0.099, place + RIGHT * 0.145, fold=0.006), material=pasteboard(tag(floor, deep), 0.0004 * float(sight.clear(deep)))))
        if floor in RAGS:
            paint, many = RAGS[floor]
            stuff = material(paint, roughness=1, double_sided=True)
            for index in range(many):
                turn = (index - (many - 1) / 2) * 0.5
                along = -RIGHT * cos(turn) + UP * sin(turn)
                knot.append(model(flat(0.13, 0.026, place + along * 0.07, along, np.cross(along, (0, 1, 0)), fold=0.012), material=stuff))
        parts.append(group(knot, visible=shown(floor)))
    return group(parts)


def sliding(sight, now, let_go, last):
    """The loose card. ``let_go`` holds of each thing that falls when it is at the height from which it is measured, how it falls and how
    far under the eye it began; the card is there from just under the rail until it is ``last`` metres down."""
    def deep_and_fast():
        for begins, fall, start in let_go:
            since = now() - begins
            deep = fall.after(since) + start
            if since > 0 and 1.45 < deep < last:
                return deep, fall.speed(since)
        return None
    found = computed(deep_and_fast)
    at = computed(lambda: found() or (1.0, 0.0))
    # Drawn anew for each tenth that it shows, and no finer than it can be read.
    picture = computed(lambda: reading(round(at()[0] * 10), round(at()[1] * 10)))
    body = model(flat(0.30, 0.178, level(HANGS[0] - 0.122, HANGS[1]), fold=0.006), material=pasteboard(picture, computed(lambda: 0.0005 * float(sight.clear(at()[0])))))
    return group(body, visible=computed(lambda: found() is not None), position=computed(lambda: (0, sight.up - at()[0], 0)))
