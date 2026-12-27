"""What glass does to light: a figure for each word, and under it a cut through what makes it."""

from math import cos, degrees, pi, radians, sin, sqrt

import numpy as np

from sigil import Graphics, kit, solids
from sigil.elements import box, canvas, column, row, text
from sigil.text import layout
from sigil.world import Mesh, material, model

from .bodies import Body, about, box_of, carried, flask, lowered, of_planes, prism, round_ball, tumbler, turning
from .cuts import INK, PALE, RED, Cut, cutting, ground
from .light import AIR, CROWN, WATER, Cell, Side, Stuff, ball, flat, follow, moved, turned
from .rooms import around, before, places, sheet_of, straight, whole
from .seen import Sheet, View, encoded, look, pixels
from .thrown import HUES, LENGTHS, bluer, hue, thrown

WIDE, GAP = 1360, 28
COLUMN, PICTURE, UNDER = (WIDE - 3 * GAP) // 4, 132, 164           # how wide a figure is, how high its picture, and how high its cut
PER = 330                                       # units of a page to each unit of a scene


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


def page_for(view: View, words: str = "", size: float = 0, net: float = 0.22) -> Graphics:
    """Paper with a net on it and a word in the middle, as large as what is behind a picture. Lengths are units of the scene."""
    return said_on(sheet_of(view), words, size, net)


def said_on(sheet: Sheet, words: str = "", size: float = 0, net: float = 0, weight: int = 800) -> Graphics:
    wide, high, size, net = (each * PER for each in (sheet.wide, sheet.high, size, net))
    pen = Graphics(wide, high)
    pen.clear(PALE)
    pen.no_stroke()
    if net:
        pen.fill("#8d9bb0")
        for x in np.arange(wide / 2 % net, wide, net):
            pen.rect(x - 1.2, 0, 2.4, high)
        for y in np.arange(high / 2 % net, high, net):
            pen.rect(0, y - 1.2, wide, 2.4)
    pen.fill(INK)
    if words:
        styled = {"font_family": kit.SANS, "font_size": size, "font_weight": weight, "letter_spacing": -0.03 * size}
        pen.text_style(**styled)
        pen.text(words, (wide - layout(words, **styled).width) / 2, high / 2 + 0.35 * size)
    return pen


def one_look(view: View, body: Body, at, page, sheet: Sheet, room="Studio", dots: float = 2 * PICTURE, **said):
    """A body before a page that a program can read, in glass that is told what else it is."""
    seen = look(view, around(room, sheet), body.mesh, body.cells, at, dots, fine=3)
    return model(seen.mesh, position=at, material=seen.worn(page, **said))


def shifts():
    view, turns, thick = seen_in(3.6), (0, 30, 60), 0.34
    slabs = [turning(of_planes(box_of(0.86, 1.1, thick, CROWN, cut=0.012), deep=thick), (1, radians(turn))) for turn in turns]
    page, sheet = page_for(view), sheet_of(view, -0.8)
    page.fill(RED)
    for x in places(3):
        page.rect(page.width / 2 + PER * x - 5, 0, 10, page.height)
    shown = whole(page, sheet.wide, sheet.high)
    looks = [one_look(view, slab, (x, 0, 0), shown, sheet) for slab, x in zip(slabs, places(3))]
    picture = before(view, *looks, page=shown, behind=-0.8, wide=COLUMN)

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
    things, page = [], whole(letters(4, 4), 4, 4, 420)
    across, up = (pitch - 0.02) / 2, view.height / 2
    corners = [(-1, 1), (1, 1), (1, -1), (-1, -1)]
    middle = Mesh.triangles([(x * across, y * up, 0) for x, y in corners], [0, 2, 1, 0, 3, 2], [(0, 0, 1)] * 4,
                            [(0.5 + x * across / 4, 0.5 - y * up / 4) for x, y in corners])
    for x, times in zip(xs, stands):
        behind = -times * size
        things += [model(middle, position=(x, 0, behind), material=material(color_texture=page, unlit=True)),
                   one_look(view, round_ball(CROWN, size), (x, 0, 0), page, Sheet((x, 0, behind), 4, 4))]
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
        " radii away: " + ", ".join(magnified) + " times as large. At the focus its middle is one point of the page. Its rim is not, "
        "since light farther out crosses sooner.")


def turns_one_way():
    view, behind = seen_in(2.6), -1.5
    sheet = sheet_of(view, behind)
    page = said_on(sheet)
    for x in places(2):
        middle, top = page.width / 2 + PER * x, page.height / 2 - 30
        page.fill(INK)
        page.polygon([(middle + across, top + up) for across, up in ((-76, -20), (6, -20), (6, -62), (84, 0), (6, 62), (6, 20), (-76, 20))])
        page.fill(RED)
        page.rect(middle - 70, top + 84, 140, 12)
    shown = whole(page, sheet.wide, sheet.high)
    glasses = [lowered(tumbler(CROWN)), lowered(tumbler(CROWN, holds=WATER, level=0.86))]
    picture = before(view, *(one_look(view, glass, (x, 0, 0), shown, sheet) for glass, x in zip(glasses, places(2))), page=shown, behind=behind,
                     wide=COLUMN)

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
    view, deep, size = seen_in(2.6), 1.0, 0.42
    sheet = sheet_of(view)
    page = said_on(sheet, net=0.3)
    page.fill(RED)
    page.rect(0, page.height / 2 - 6, page.width, 12)
    block = box_of(3.4, 2.4, deep, CROWN, cut=0)
    bubble = Body(of_planes(block, deep=deep).mesh, [block, Cell([ball((0, 0, 0), size)], AIR)], deep)
    shown = whole(page, sheet.wide, sheet.high)
    picture = before(view, one_look(view, bubble, (0, 0, 0), shown, sheet), page=shown, wide=COLUMN)
    ball_ = round_ball(CROWN, 3, (((0, 0, 0), 0.5),)).cells

    def draw(pen, cut):
        cut.draw(pen, ball_)
        edge = 0.5 / 1.5
        for x in np.linspace(-0.47, 0.47, 15):
            cut.light(pen, ball_, [x], 0.9, (0, -1), -0.9, color=RED if abs(x) > edge else INK)
    return picture, cutting(cut_in(2.5, 0.66), draw, COLUMN), "⅔", "of the way out, and it is a mirror: 1 / ior", (
        "Mirrors inside", "A bubble in a block. It is a lens the other way, so it makes small. Farther out than two thirds light meets it "
                          "too flat to go in, and all of it is sent back to the side.")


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
    page, sheet = page_for(view), sheet_of(view)
    shown = whole(page, sheet.wide, sheet.high)
    picture = before(view, *(one_look(view, step, (x, 0, 0), shown, sheet, kept=green) for step, x in zip(wedge, xs)), page=shown, wide=COLUMN)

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
    view, lean, rough = seen_in(2.7), 0.5, 0.13
    sheet = sheet_of(view, 0)
    shown = whole(page_for(view, "FROST", 0.66), sheet.wide, sheet.high)

    def leaning(body: Body, across: float, up: float, rough: float, by: float = 0):
        """Glass on a sheet whose foot is close before the word and whose top stands away from it."""
        turn, there = about(0, lean), (across, up, by)
        body = Body(carried(carried(body.mesh, by=there), turn), turned(moved(body.cells, there), turn), 0)
        return one_look(view, body, (0, -0.42, 0.03), shown, sheet, rough=rough)
    round_ = Cell([Side(np.diag([1.0, 1, 0]), np.zeros(3), -0.2 ** 2), flat((0, 0, 1), 0.01), flat((0, 0, -1), 0.01)], CROWN)
    disc = Body(carried(solids.lathe([(0, 0.01), (0.2, 0.01), (0.2, -0.01), (0, -0.01)], segments=96), about(0, pi / 2)), [round_], 0)
    sheets = leaning(of_planes(box_of(2.5, 0.92, 0.02, CROWN, cut=0), deep=0), 0, 0.46, rough), leaning(disc, -0.68, 0.44, 0, 0.004)
    picture = before(view, *sheets, page=shown, behind=0, wide=COLUMN)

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
        "Scatters", "A frosted sheet, leaning away from the word: sharp at its foot, where it touches. Each place of it sends light to all "
                    "sides alike, and what is behind it is the less sharp the farther off it is. A round in it is polished.")


def share(part: float) -> str:
    return f"{100 * part:.0f}%" if part >= 0.01 else "<1%"


def gathers(amber):
    names = "Ball", "Tumbler", "Flask"
    down = np.array([0.42, -0.86, 0.28])
    made = [round_ball(CROWN, 0.4).cells, tumbler(CROWN, holds=WATER, level=0.6).cells, flask(CROWN._replace(kept=amber)).cells]
    lights = [thrown(moved(cells, (0, 0.4, 0) if at == 0 else (0, 0, 0)), down, 0.8, wide=2.0, dots=560, rays=1000, soft=1.0, height=0.5)
              for at, cells in enumerate(made)]

    def draw(pen):
        side = pen.width / 3
        for at, light in enumerate(lights):
            pen.image(pixels(encoded(light.light * np.array([0.30, 0.29, 0.27]))), at * side, 0, side - 1, pen.height,
                      source_rect=(280 * (1 - side / pen.height), 0, 560 * side / pen.height, 560))
            pen.fill("#f4f2ed")
            pen.no_stroke()
            pen.text_style(font_family=kit.SANS, font_size=11, font_weight=600)
            pen.text(f"{names[at]}  {share(light.gathered(0.04))}", at * side + 9, pen.height - 11)

    def below(pen, cut):
        cells = moved(made[0], (0, 0.4, 0))
        cut.draw(pen, cells)
        cut.light(pen, cells, np.linspace(-0.75, 0.75, 25) - 0.26, 0.98, (0.44, -0.9), 0)
        ground(pen, cut, 0)
    return (canvas(draw, width=COLUMN, height=PICTURE), cutting(cut_in(2.05, 1.03, upright=True), below, COLUMN),
            share(lights[0].gathered(0.04)), "of its light, on a round a tenth as wide", (
        "Gathers", "What a body takes from the light round it is its shade, and where that comes down is its light. Of the two "
                   "there is as much, but for what the glass has taken and what its surfaces mirror away. The numbers are how "
                   "much of it comes down on one round 0.08 wide, where the ball is 0.8."))


def effects(green, amber):
    """The eight, side by side. Each colour is what a glass keeps of red, green and blue after one unit of it."""
    figures = [shifts(), enlarges(), turns_one_way(), mirrors_inside(), splits(), takes_up(green), scatters(), gathers(amber)]
    return kit.comparison(
        *(column(box(picture, height=PICTURE, overflow="hidden", background="#0b0b0d"), cut,
                 row(text(number, font_size=30, font_weight=700, letter_spacing=-1, color=RED, line_height=1), text(unit, classes="caption"),
                     gap=8, align_items="flex-end", margin_top=4),
                 text(name, classes="label"), text(why, classes="caption"), gap=8)
          for picture, cut, number, unit, (name, why) in figures), columns=4, gap=GAP, row_gap=36)
