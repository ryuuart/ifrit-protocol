"""What glass does to light: a figure for each word, and under it a cut through what makes it."""

from math import cos, degrees, pi, radians, sin, sqrt

import numpy as np

from sigil import Gradient, Graphics, kit, shapes, solids
from sigil.elements import box, canvas, column, row, text
from sigil.text import layout
from sigil.world import material, model, plane

from .bodies import Body, about, box_of, flask, lowered, of_planes, pane, prism, round_ball, tumbler, turning
from .cuts import INK, PALE, RED, Cut, cutting, ground
from .light import AIR, CROWN, WATER, Cell, Stuff, follow, moved, turned
from .rooms import BEHIND, ROOMS, before, places, straight
from .seen import View, encoded, look, pixels
from .thrown import HUES, LENGTHS, bluer, hue, thrown

WIDE, GAP = 1360, 28
COLUMN, PICTURE, UNDER = (WIDE - 3 * GAP) // 4, 132, 164           # how wide a figure is, how high its picture, and how high its cut


def seen_in(units: float) -> View:
    return straight(units, COLUMN, PICTURE)


def cut_in(wide: float, top: float, **said) -> Cut:
    return Cut(-wide / 2, wide / 2, top - wide * UNDER / COLUMN, top, **said)


def letters(wide: float, high: float, step: float = 0.24) -> Graphics:
    """One letter over and over, with one of them in the middle."""
    page = Graphics(300 * wide, 300 * high)
    page.clear(PALE)
    page.fill(INK)
    page.no_stroke()
    page.text_style(font_family=kit.SANS, font_size=258 * step, font_weight=800)
    for across in range(-round(wide / step / 2) - 1, round(wide / step / 2) + 2):
        for down in range(-round(high / step / 2) - 1, round(high / step / 2) + 2):
            page.text("R", page.width / 2 + 300 * step * across - 83 * step, page.height / 2 + 300 * step * down + 92 * step)
    return page


def netted(view: View, words: str = "", size: float = 10, net: float = 0.11) -> Graphics:
    wide, high = round(720), round(720 / view.aspect)
    return said_on(wide, high, words, size, net=net * wide / (view.height * view.aspect))


def said_on(wide: float, high: float, words: str, size: float, net: float = 0, weight: int = 800) -> Graphics:
    """Paper with a net on it and a word in the middle."""
    pen = Graphics(wide, high)
    pen.clear(PALE)
    pen.no_stroke()
    if net:
        pen.fill("#8d9bb0")
        for x in np.arange(net / 2, wide, net):
            pen.rect(x - 0.8, 0, 1.6, high)
        for y in np.arange(high / 2 % net, high, net):
            pen.rect(0, y - 0.8, wide, 1.6)
    pen.fill(INK)
    pen.text_style(font_family=kit.SANS, font_size=size, font_weight=weight, letter_spacing=-0.03 * size)
    if words:
        length = layout(words, font_family=kit.SANS, font_size=size, font_weight=weight, letter_spacing=-0.03 * size).width
        pen.text(words, (wide - length) / 2, high / 2 + 0.35 * size)
    return pen


def one_look(view: View, body: Body, at, page: float, room="Studio", dots: float = 430, **said):
    seen = look(view, ROOMS[room](page), body.mesh, body.cells, at, dots)
    return model(seen.mesh, position=at, material=seen.worn(**said))


def shifts():
    view, turns, thick = seen_in(3.6), (0, 30, 60), 0.34
    slabs = [turning(of_planes(box_of(0.86, 1.1, thick, CROWN, cut=0.012), deep=thick), (1, radians(turn))) for turn in turns]
    page = netted(view)
    page.fill(RED)
    for x in places(3):
        page.rect((x / 3.6 + 0.5) * 720 - 3, 0, 6, page.height)
    picture = before(view, *(one_look(view, slab, (x, 0, 0), -0.8) for slab, x in zip(slabs, places(3))), page=page, behind=-0.8, wide=COLUMN)

    def draw(pen, cut):
        cells = [cell for slab, x in zip(slabs, places(3)) for cell in moved(slab.cells, (x, 0, 0))]
        cut.draw(pen, cells)
        ground(pen, cut, -0.8)
        for x, turn in zip(places(3), turns):
            middle = x + 0.0014 * turn
            cut.light(pen, cells, np.linspace(middle - 0.07, middle + 0.07, 3), 0.56, (0, -1), -0.8, marked=True)
    slant = radians(60)
    aside = sin(slant) * (1 - cos(slant) / sqrt(1.5 ** 2 - sin(slant) ** 2))
    return picture, cutting(cut_in(3.6, 0.56), draw, COLUMN), f"{aside:.2f}", "of its thickness aside, at 60°", (
        "Shifts", "Two faces that are parallel undo each other's turn. What is behind keeps its way and is moved aside, "
                  "the more the farther the slab is turned: 0°, 30°, 60°.")


def enlarges():
    size, stands, pitch = 0.4, (1.05, 1.5, 2.25, 4.5), 0.95
    view, xs = seen_in(4 * pitch), [pitch * (at - 1.5) for at in range(4)]
    things, page = [], letters(pitch, view.height)
    for x, times in zip(xs, stands):
        behind = -times * size
        things += [plane(pitch - 0.02, view.height, position=(x, 0, behind), material=material(color_texture=page, unlit=True)),
                   one_look(view, round_ball(CROWN, size), (x, 0, 0), behind)]
    picture = before(view, *things, page=None, wide=COLUMN)

    def draw(pen, cut):
        cells = round_ball(CROWN, size).cells
        cut.draw(pen, cells)
        cut.light(pen, cells, np.linspace(-0.3, 0.3, 9), 0.55, (0, -1), -2.6)
        for times in stands:
            ground(pen, cut, -times * size, RED if times == 1.5 else INK, -0.7, 0.7)
    magnified = [f"{1 / (1 - times / 1.5):+.1f}".replace("-", "−") if times != 1.5 else "∞" for times in stands]
    return picture, cutting(cut_in(4.7, 0.46), draw, COLUMN), "1.5", "radii from its middle: where it burns", (
        "Enlarges, then turns over", "One ball before one page of letters, " + ", ".join(f"{times:g}" for times in stands) +
        " radii away: " + ", ".join(magnified) + " times as large. At the focus all of the ball is one point of the page.")


def turns_one_way():
    view = seen_in(2.6)
    page = Graphics(620, 620 / view.aspect)
    page.clear(PALE)
    page.no_stroke()
    for middle in (310 - 0.6 * 620 / 2.6, 310 + 0.6 * 620 / 2.6):
        page.fill(INK)
        page.polygon([(middle + x, y) for x, y in ((-56, 118), (4, 118), (4, 88), (62, 136), (4, 184), (4, 154), (-56, 154))])
        page.fill(RED)
        page.rect(middle - 50, 197, 100, 6)
    glasses = [lowered(tumbler(CROWN)), lowered(tumbler(CROWN, holds=WATER, level=0.86))]
    picture = before(view, *(one_look(view, glass, (x, 0, 0), -1.5) for glass, x in zip(glasses, places(2))), page=page, behind=-1.5, wide=COLUMN)

    def draw(pen, cut):
        cells = [cell for glass, x in zip(glasses, places(2)) for cell in moved(glass.cells, (x, 0, 0))]
        cut.draw(pen, cells)
        ground(pen, cut, -1.05)
        for x in places(2):
            cut.light(pen, cells, np.linspace(x - 0.24, x + 0.24, 7), 0.5, (0, -1), -1.05, marked=True)
    return picture, cutting(cut_in(3.2, 0.52), draw, COLUMN), "2.0", "radii: the focus of a round of water", (
        "Turns one way only", "A tumbler, empty and full. Full, it is a lens from side to side and none from top to foot: "
                              "the arrow turns about, and the line under it stays under it.")


def mirrors_inside():
    view, deep = seen_in(2.6), 0.9
    bubbles = ((-0.66, 0.05), 0.28), ((0.05, 0.1), 0.34), ((0.72, 0.02), 0.2)
    block = Body(pane(CROWN, 2.3, 0.94, deep).mesh, [*pane(CROWN, 2.3, 0.94, deep).cells, *(round_ball(AIR, r).cells[0]._replace(
        sides=moved(round_ball(AIR, r).cells, (x, y, 0))[0].sides, stuff=AIR) for (x, y), r in bubbles)], deep)
    page = netted(view)
    picture = before(view, one_look(view, block, (0, 0, 0), BEHIND), page=page, wide=COLUMN)
    ball_ = round_ball(CROWN, 3, (((0, 0, 0), 0.5),)).cells

    def draw(pen, cut):
        cut.draw(pen, ball_)
        edge = 0.5 / 1.5
        for x in np.linspace(-0.47, 0.47, 15):
            cut.light(pen, ball_, [x], 0.9, (0, -1), -0.9, color=RED if abs(x) > edge else INK)
    return picture, cutting(cut_in(2.5, 0.66), draw, COLUMN), "41.8°", "the steepest slant that still gets out", (
        "Mirrors inside", "Bubbles in a block. A bubble is a lens the other way, so it makes small. From two thirds of the "
                          "way out light meets it too flat to go in, and it is a mirror.")


def splits():
    prisms = [("Crown", 1.517, 64.2), ("Flint", 1.62, 36.4), ("Dense flint", 1.785, 25.8)]
    slant = radians(32)                         # how steeply the light comes up to the prism
    way = np.array([cos(slant), 0, sin(slant)])

    def left(index, abbe, bluer):
        return follow([np.array([-0.25, 0, 0.03]) - way], [way], prism(Stuff(index, abbe=abbe), 1, 1, turn=pi).cells, bluer)

    def draw(pen):
        pen.clear("#0b0b0d")
        side = 78
        pen.text_style(font_family=kit.SANS, font_size=11, font_weight=600)
        with pen.layer(blend_mode="plus-lighter"):
            pen.push()
            pen.translate(74, 54)
            pen.scale(side, -side)
            pen.no_stroke()
            pen.fill("#2b2e33")
            pen.polygon([(-0.5, -0.289), (0.5, -0.289), (0, 0.577)])
            pen.no_fill()
            pen.stroke_width(1.6 / side)
            pen.stroke("#e9e6de")
            begun = left(1.5, 60, 0).first[0]
            pen.line(*(begun - 3 * way)[[0, 2]], *begun[[0, 2]])
            for _, index, abbe in prisms:
                for length, color in list(zip(LENGTHS, HUES))[::4]:
                    found = left(index, abbe, bluer(length))
                    red, green, blue = 255 * encoded(color / HUES.max() * 0.5)
                    with pen.layer(blend_mode="plus-lighter"):
                        pen.stroke(f"rgb({red:.0f} {green:.0f} {blue:.0f})")
                        pen.polygon([begun[[0, 2]], found.at[0][[0, 2]], (found.at[0] + 5 * found.way[0])[[0, 2]]], closed=False)
            pen.pop()
        pen.no_stroke()
        pen.fill("#b9b6ae")
        for (name, _, _), (x, y) in zip(prisms, ((272, 70), (287, 106), (112, 124))):
            pen.text(name, x, y)

    def spreads(index, abbe):
        ends = [left(index, abbe, bluer(length)).way[0] for length in (440, 690)]
        return degrees(np.arccos(np.clip(ends[0] @ ends[1], -1, 1)))

    def strips(pen):
        pen.no_stroke()
        lengths = np.linspace(440, 690, 120)
        for at, (name, index, abbe) in enumerate(prisms):
            y, turns = 22 + at * 44, []
            for length in lengths:
                out = left(index, abbe, bluer(length)).way[0]
                turns.append(degrees(np.arctan2(-out[2], out[0])))
            turns = np.array(turns) - turns[-1]
            for start, stop, length in zip(turns, turns[1:], lengths):
                red, green, blue = 255 * encoded(np.maximum(hue(length), 0) * 0.9)
                pen.fill(f"rgb({red:.0f} {green:.0f} {blue:.0f})")
                pen.rect(92 + 22 * stop, y, 22 * (start - stop) + 0.6, 20)
            pen.fill(INK)
            pen.text_style(font_family=kit.SANS, font_size=11.5, font_weight=500)
            pen.text(name, 0, y + 14)
            pen.text(f"{turns[0]:.1f}°", 92 + 22 * turns[0] + 8, y + 14)
    return (canvas(draw, width=COLUMN, height=PICTURE), canvas(strips, width=COLUMN, height=UNDER),
            f"{spreads(*prisms[2][1:]):.1f}°", "from violet to red, in dense flint", (
        "Splits", "Violet is bent more than red. How much more is a property of the glass by itself, as small as here: one ray, "
                  "through three prisms of one shape. The strips are the three fans, to one measure."))


def takes_up(green):
    steps, plate = 5, 0.24
    view = seen_in(2.8)
    cells = [box_of(0.5, 0.8, plate * (at + 1), Stuff(1.5), cut=0) for at in range(steps)]
    wedge = [of_planes(cell, deep=1) for cell in cells]
    xs = [0.5 * (at - 2) for at in range(steps)]
    page = netted(view)
    picture = before(view, *(one_look(view, step, (x, 0, 0), BEHIND, kept=green) for step, x in zip(wedge, xs)), page=page, wide=COLUMN)

    def draw(pen, cut):
        placed = [cell for cell, x in zip(cells, xs) for cell in moved([cell], (x, 0, -plate / 2 * (round(x / 0.5) + 3)))]
        cut.draw(pen, placed)
        pen.no_stroke()
        for x, at in zip(xs, range(1, 6)):
            for channel, color in enumerate(("#e4002b", "#1c8f5c", "#2456c8")):
                left = green[channel] ** (plate * at)
                pen.fill(color)
                pen.rect(x - 0.15 + 0.11 * channel, 0.08, 0.08, 0.5 * left)
        pen.stroke(INK)
        pen.line(cut.left, 0.08, cut.right, 0.08)
    left = green[0] ** (steps * plate)
    return picture, cutting(cut_in(3.8, 0.7), draw, COLUMN), f"{100 * left:.0f}%", "of red is left after five steps", (
        "Takes up colour", "One glass, one to five plates deep. Each plate takes the same part of what comes to it, never the same amount, "
                           "so the depth of the glass is its colour. The bars are what is left of red, green and blue.")


def scatters():
    view = seen_in(2.7)
    rough = Graphics(480, 180)
    rough.fill(Gradient.linear(0, 0, 0, 180, [("white", 0), ("black", 1)]))
    rough.no_stroke()
    rough.rect(0, 0, 480, 180)
    rough.fill("black")
    rough.circle(120, 74, 44)
    page = netted(view, "FROST", 178)
    # A map of roughness is read from its green part, and is a part of what the material says.
    sheet = model(solids.extrude(shapes.xywh(-1.25, -0.46, 2.5, 0.92, corner_radius=0.02), 0.03, bevel_size=0.01), material=material(
        transmission=1, roughness=0.75, roughness_texture=rough, thickness=0.05, clearcoat=0.3, clearcoat_roughness=0.4))
    picture = before(view, sheet, page=page, wide=COLUMN)

    def draw(pen, cut):
        tilt = [Cell([*turned([box_of(0.035, 1.05, 0.5, CROWN, cut=0)], about(2, 0.42))[0].sides], CROWN)]
        cut.draw(pen, tilt)
        chance = np.random.default_rng(3)
        pen.stroke_width(0.6 * (cut.right - cut.left) / pen.width)
        for y in (0.36, 0.0, -0.36):
            hit = -0.42 * 1.06 * y + 0.02
            pen.stroke(INK)
            pen.line(cut.left, y, hit, y)
            for turn in chance.normal(0, 0.09, 15):
                pen.stroke("rgb(20 20 16 / 0.5)")
                pen.line(hit, y, 1.05, y + (1.05 - hit) * np.tan(turn))
            pen.stroke(RED)
            spread = (1.05 - hit) * 0.14
            pen.stroke_width(3 * (cut.right - cut.left) / pen.width)
            pen.line(1.06, y - spread, 1.06, y + spread)
            pen.stroke_width(0.6 * (cut.right - cut.left) / pen.width)
    return picture, cutting(cut_in(2.2, 0.57, upright=True), draw, COLUMN), "×2", "as wide a blur, twice as far behind", (
        "Scatters", "A frosted sheet with a polished round in it, leaning away from the word: sharp at its foot, where it touches. "
                    "The library's blur knows no distance, so here the sheet is told to be rougher where it is farther off.")


def gathers(amber):
    names = "Ball", "Tumbler", "Flask"
    down = np.array([0.42, -0.86, 0.28])
    made = [round_ball(CROWN, 0.4).cells, tumbler(CROWN, holds=WATER, level=0.6).cells, flask(CROWN._replace(kept=amber)).cells]
    lights = [thrown(moved(cells, (0, 0.4, 0) if at == 0 else (0, 0, 0)), down, 0.8, wide=2.0, dots=420, rays=620, soft=1.2, height=0.5)
              for at, cells in enumerate(made)]

    def draw(pen):
        side = pen.width / 3
        for at, light in enumerate(lights):
            pen.image(pixels(encoded(light.light * np.array([0.30, 0.29, 0.27]))), at * side, 0, side - 1, pen.height,
                      source_rect=(210 * (1 - side / pen.height), 0, 420 * side / pen.height, 420))
            pen.fill("#f4f2ed")
            pen.no_stroke()
            pen.text_style(font_family=kit.SANS, font_size=11, font_weight=600)
            pen.text(f"{names[at]}  ×{light.most:.0f}", at * side + 9, pen.height - 11)

    def below(pen, cut):
        cells = moved(made[0], (0, 0.4, 0))
        cut.draw(pen, cells)
        cut.light(pen, cells, np.linspace(-0.75, 0.75, 25) - 0.26, 0.98, (0.44, -0.9), 0)
        ground(pen, cut, 0)
    return (canvas(draw, width=COLUMN, height=PICTURE), cutting(cut_in(2.05, 1.03, upright=True), below, COLUMN),
            f"×{lights[0].most:.0f}", "as bright as the bare table, under the ball", (
        "Gathers", "What a body takes from the light round it is its shade, and where that comes down is its light. Of the two "
                   "there is as much, but for what the glass has kept."))


def effects(green, amber):
    """The eight, side by side. Each colour is what a glass keeps of red, green and blue after one unit of it."""
    figures = [shifts(), enlarges(), turns_one_way(), mirrors_inside(), splits(), takes_up(green), scatters(), gathers(amber)]
    return kit.comparison(
        *(column(box(picture, height=PICTURE, overflow="hidden", background="#0b0b0d"), cut,
                 row(text(number, font_size=30, font_weight=700, letter_spacing=-1, color=RED, line_height=1), text(unit, classes="caption"),
                     gap=8, align_items="flex-end", margin_top=4),
                 text(name, classes="label"), text(why, classes="caption"), gap=8)
          for picture, cut, number, unit, (name, why) in figures), columns=4, gap=GAP, row_gap=36)
