"""The traveller's notebook: squared leaves sewn between two boards of blue cloth, lying open on the drawing with its left side
folded under. What he writes in it is what the numbering says, a letter to a square, with a pen that he dips.
"""

from functools import cache
from math import radians

import numpy as np
from sigil.compositor import shader

from sigil import Gradient, Graphics, Path

from .hands import JOINS, WRITTEN, Hand
from .numbering import COLUMNS, LETTERS, LINES, SYMBOLS, grouped, holds, spelled
from .sheet import CHANCE

ACROSS, DOWN = 6.7, 8.4                                      # a square: a letter fits it with what it has over the line and under
WIDE, HIGH = 616, 452
LEFT, TOP = 58.0, 51.0                                       # where the copied page begins
AT, LIES = (976, 842), radians(-1.1)
FOLD, LEAVES = 24.0, 9.0                                     # where the leaves are sewn, and how far their edges stand out in a pile
PAPER = LEAVES / 2, 4.0, WIDE - LEAVES - 6, HIGH - LEAVES - 7

LEAF_OF_IT = CHANCE + """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let unit = frame.pixel_ratio / frame.resolution;
    let p = uv / unit;
    let page = sample(input0, uv);
    let ink = sample(input1, uv).rgb;
    let on_leaf = page.a * step(params.paper.x, p.x) * step(p.x, params.paper.x + params.paper.z) * step(params.paper.y, p.y) * step(p.y, params.paper.y + params.paper.w);
    let height = 0.6 * noise(p * 1.3) + 0.4 * noise(p * 2.7 + 9.0);
    // A full pen floods the paper; one that is nearly dry touches only what stands up in it.
    let caught = smoothstep(vec3<f32>(height * 0.36 - 0.20), vec3<f32>(height * 0.36 + 0.06), ink);
    let laid = ink * caught;
    var color = page.rgb * (1.0 + 0.025 * (noise(p * 0.9) - 0.5) * on_leaf);
    // The leaf comes up out of the fold and lies down again: it is dark in the hollow and catches the light on its back.
    let from_fold = p.x - params.fold;
    let hollow = 0.62 * exp(-abs(from_fold) / 5.0) + 0.24 * exp(-abs(from_fold) / 24.0) - 0.05 * exp(-pow((from_fold - 62.0) / 30.0, 2.0));
    color *= exp(-hollow * on_leaf * vec3<f32>(0.80, 1.0, 1.35));
    color *= 1.0 - 0.05 * on_leaf * smoothstep(0.55, 1.0, p.x * unit.x) - 0.03 * on_leaf * p.y * unit.y;
    color *= exp(-laid.r * 2.7 * vec3<f32>(1.02, 0.94, 0.70)) * exp(-laid.g * 2.3 * vec3<f32>(0.22, 1.05, 1.15)) * exp(-ink.b * vec3<f32>(0.03, 0.42, 0.40));
    return vec4<f32>(color, page.a);
}
"""


@cache
def bound():
    """The book without a word in it: the cloth, the pile of leaves by their edges, and the uppermost with its squares."""
    pen = Graphics(WIDE, HIGH)
    pen.no_stroke()
    pen.fill("#2c3a52")
    pen.path(Path.rounded_rect(0, 0, WIDE, HIGH, 5))
    chance = np.random.default_rng(3)
    pen.stroke_width(0.5)                                    # threads of the cloth, where the cover stands out
    for shade in ("#ffffff14", "#00000026"):
        pen.stroke(shade)
        across = np.arange(0, WIDE + HIGH, 2.4) + chance.uniform(0, 1)
        pen.lines(np.column_stack([across, 0 * across, across - HIGH, 0 * across + HIGH]))
    pen.no_stroke()
    x, y, wide, high = PAPER
    leaves = 9
    for depth in range(leaves, 0, -1):                       # each leaf of the pile lies a hair farther out than that on it
        out = depth * LEAVES / leaves
        slip = chance.uniform(-0.5, 0.5)
        pen.fill("#8d8061" if depth % 2 else "#e6dbbf")
        pen.path(Path.rounded_rect(x + 14, y + 1, wide - 14 + out + slip, high + out * 0.8 - slip - 1, 2))
        if depth % 2 == 0:
            pen.fill("#d6c9a8")
            pen.rect(x + 14, y + high + out * 0.8 - slip - 0.6, wide - 14 + out, 0.5)
    pen.fill(Gradient.linear(0, 0, WIDE, HIGH, [("#f4edd8", 0), ("#f1e8d0", 0.7), ("#e9dfc4", 1)]))
    pen.path(Path.rounded_rect(x, y, wide, high, 2.5))
    with pen.layer(clip=Path.rect(x, y, wide, high)):
        pen.stroke("#5f8aa866")
        pen.stroke_width(0.42)
        across, down = np.arange(LEFT - 4 * ACROSS, x + wide, ACROSS), np.arange(TOP - 5 * DOWN, y + high, DOWN)
        pen.lines(np.concatenate([np.column_stack([across, 0 * across, across, 0 * across + HIGH]), np.column_stack([0 * down + FOLD, down, 0 * down + WIDE, down])]))
        pen.stroke("#b8483a80")
        pen.line(LEFT - ACROSS, 0, LEFT - ACROSS, HIGH)
        pen.stroke("#4a3b2690")
        pen.stroke_width(0.8)
        pen.line(FOLD, 0, FOLD, HIGH)
        pen.stroke("#f7f2e4")
        pen.stroke_width(1.0)
        for stitch in np.linspace(40, HIGH - 60, 5):         # the thread that they are sewn with
            pen.line(FOLD - 0.4, stitch, FOLD - 0.4, stitch + 22)
        pen.no_stroke()
    return pen


@cache
def letter_marks():
    """Each letter as he makes it when he copies, upright and small, one to a square, four times over, since he never makes it twice
    alike. What goes over an o or under the line is kept short, or it would run into the next line."""
    marks = {}
    for letter in SYMBOLS[1:]:
        for turn in range(4):
            chance = np.random.default_rng((ord(letter), turn))
            hand = Hand(None, (ord(letter), turn), nib=0.20, lean=0.0)
            wide, strokes = WRITTEN[letter]
            path = Path()
            for stroke in strokes:
                points = np.array(stroke, float)
                points = points[:-1] if letter in JOINS and stroke is strokes[0] and len(points) > 6 else points
                up = points[:, 1]
                up = np.where(up > 1, 1 + 0.60 * (up - 1), np.where(up < 0, 0.75 * up, up))
                points = np.column_stack([(points[:, 0] - wide / 2) * 1.06 + up * 0.04, up]) + chance.normal(0, .028, points.shape)
                one, other, _ = hand.outline(points, 1)
                ring = np.concatenate([one, other[::-1]]) * (1, -1)
                path.move_to(*ring[0])
                for corner in ring[1:]:
                    path.line_to(*corner)
                path.close()
            if letter in "ij":                               # over the line and round, where a full stop is on it
                x = np.mean(strokes[1], 0)[0]
                path.extend(Path.circle(float((x - wide / 2) * 1.06 + 0.06 + chance.normal(0, .03)), -1.44, 0.125))
            marks[letter, turn] = path
    return marks


@cache
def copied(search, room):
    """The page itself, whole. One dip lasts for more than a line, and he dips again before the ink is pale."""
    pen = Graphics(WIDE, HIGH)
    pen.no_stroke()
    leaf = search.opened(room)[2]
    chance = np.random.default_rng(room)
    index = np.arange(len(leaf))
    letters, turns = np.array(list(leaf)), chance.integers(4, size=len(leaf))
    places = np.column_stack([LEFT + (index % COLUMNS + .5) * ACROSS, TOP + (index // COLUMNS + .70) * DOWN]) + chance.normal(0, .16, (len(leaf), 2))
    starts = np.concatenate([[0], np.cumsum(chance.integers(90, 150, 60))])
    begun = np.searchsorted(starts, index, "right") - 1
    share = (index - starts[begun]) / (starts[begun + 1] - starts[begun])
    ink = 1.0 - 0.32 * share ** 1.5
    for (letter, turn), mark in letter_marks().items():
        some = index[(letters == letter) & (turns == turn)]
        if len(some):
            pen.instances(mark, places[some], scale=3.75, fill=np.column_stack([ink[some], 0 * some, 0 * some]))
    return pen


@cache
def noted(search, room):
    """What he writes round the page that he copies: before it, and after."""
    word, page, _, matched, (line, place), _, back = search.opened(room)
    before, after = Graphics(WIDE, HIGH), Graphics(WIDE, HIGH)
    hand, late = Hand(before, room), Hand(after, room + 1)
    wall, shelf, volume = search.place
    hand.write(f"Room {grouped(room)}, which they write {spelled(room)}. Wall {wall}, shelf {shelf}, volume {volume}, page {page}.", LEFT, TOP - 3 * DOWN, 7.7)
    at = hand.write(f"I look for {word}.", LEFT, TOP - DOWN, 6.7, ink=(0, 1))
    whole = matched == len(word)
    at = late.write("Here it is, whole." if whole else f"It has {word[:matched]} and no more.", at + 12, TOP - DOWN, 6.7, ink=(0, 1))
    late.write(f"One book in {holds(len(word)):.1f} would have it.", at + 12, TOP - DOWN, 6.7)
    # A coat of thin red over the word, two lines in the gap under it, and a stroke in the margin to find it by.
    left, right, over = LEFT + place * ACROSS, LEFT + (place + matched) * ACROSS, TOP + line * DOWN
    with after.layer(blend_mode="plus-lighter"):
        after.fill((0, 0, 1.0 if whole else 0.6))
        after.path(Path.rounded_rect(left - 1.6, over - 0.9, right - left + 3.2, DOWN + 0.8, 1.2))
    for drop in (0, 1.6)[:1 + whole]:
        late.line([(left - 1.5, over + DOWN + 0.5 + drop), (right + 1.5, over + DOWN + 0.4 + drop)], ink=(0, 1), width=.75)
    late.line([(LEFT - 17, over + DOWN * 0.55), (LEFT - 9, over + DOWN * 0.5)], ink=(0, 1), width=1.5)
    foot = TOP + (LINES + 1.9) * DOWN                         # on the ruled rows, with one free between
    at = late.write("Till now: ", LEFT, foot, 6.6)
    for earlier in range(max(search.start, room - 3), room + 1):
        sought, found, _, got, *_ = search.opened(earlier)
        at = late.write(f"{earlier} {sought[:got]} p. {found}   ", at, foot, 6.6, ink=(0, 1) if got == len(sought) else (1, 0))
    late.write(f"Its text leads back to room {grouped(back[0])} and no other. All the books, as they write it: a, then {grouped(LETTERS)} spaces.", LEFT, foot + 2 * DOWN, 6.6)
    return before, after


def shown(pen, search, room, share, after, turned=1.0):
    """The notebook where it lies, with so much of a room's page copied and, when he has looked it through, what he writes after.
    Before that the leaf of the room before is ``turned`` over."""
    count = int(share * LINES * COLUMNS)
    line, place = divmod(count, COLUMNS)
    with pen.state():
        pen.translate(*AT)
        pen.rotate(LIES)
        pen.no_stroke()
        with pen.layer(shadow=(3, 6, 15, "#2a1c1080")):
            pen.fill("#2c3a52")
            pen.path(Path.rounded_rect(0, 0, WIDE, HIGH, 5))
        pen.image(shader(LEAF_OF_IT, bound(), written(search, room, count, after), paper=PAPER, fold=FOLD), 0, 0, WIDE, HIGH)
        if turned < 1 and room > search.start:               # a leaf that stands up from its fold is seen narrower, till it is on its edge
            narrow = max(np.cos(turned * np.pi / 2), 0.01)
            with pen.state():
                pen.translate(FOLD, -7 * np.sin(turned * np.pi / 2))
                pen.scale(narrow, 1)
                pen.translate(-FOLD, 0)
                x, y, wide, high = PAPER
                with pen.layer(clip=Path.rect(FOLD, y, x + wide - FOLD, high)):
                    pen.image(shader(LEAF_OF_IT, bound(), written(search, room - 1, LINES * COLUMNS, True), paper=PAPER, fold=FOLD), 0, 0, WIDE, HIGH)
                    pen.fill((0.16, 0.10, 0.04, 0.30 * turned))
                    pen.rect(0, 0, WIDE, HIGH)
        if 0 < count < LINES * COLUMNS:
            steel_pen(pen, LEFT + (place + 0.5) * ACROSS, TOP + (line + 0.7) * DOWN)


def written(search, room, count, after):
    """The ink on a leaf, with so many signs of its page copied."""
    before, last = noted(search, room)
    ink = Graphics(WIDE, HIGH)
    ink.clear("black")
    ink.draw(before)
    line, place = divmod(count, COLUMNS)
    if count >= LINES * COLUMNS:
        ink.draw(copied(search, room))
    elif count:
        # The page is written whole once, and as much of it is let through as he has come to.
        down, across = TOP + line * DOWN, LEFT + place * ACROSS
        with ink.layer(clip=Path.polygons([[(0, TOP - 3), (WIDE, TOP - 3), (WIDE, down), (0, down)], [(0, down), (across, down), (across, down + DOWN), (0, down + DOWN)]])):
            ink.draw(copied(search, room))
    if after:
        ink.draw(last)
    return ink


def steel_pen(pen, x, y):
    """The pen he writes with: a steel nib in a holder of turned wood, seen from over his shoulder."""
    with pen.state():
        pen.translate(x, y)
        pen.rotate(radians(38))
        with pen.layer(blur=5):
            pen.fill("#00000050")
            pen.polygon([(4, 8), (30, 14), (210, 34), (210, 44), (30, 22)])
        pen.fill("#6d7074")
        pen.polygon([(0, 0), (12, -2.6), (24, -3.6), (24, 3.6), (12, 2.6)])
        pen.fill("#c8ccd0")
        pen.polygon([(2, -.3), (12, -2.0), (24, -2.6), (24, -.6)])
        pen.fill("#1c1c22")
        pen.rect(1, -.25, 13, .5)
        pen.circle(14.5, 0, .9)
        pen.fill(Gradient.linear(0, -4.4, 0, 4.4, [("#cdb27a", 0), ("#97773c", .6), ("#54401c", 1)]))
        pen.rect(22, -4.2, 15, 8.4)
        pen.fill(Gradient.linear(0, -6, 0, 6, [("#54443a", 0), ("#8f6f58", .25), ("#43302a", .8), ("#231815", 1)]))
        pen.path(Path.from_svg("M 37 -4.2 C 60 -6.4 100 -6 210 -3 C 214 -2 214 2 210 3 C 100 6 60 6.4 37 4.2 Z"))
