"""A fill is a rule that says what colour is at each place. Here is what such rules are for: paper, cloth, print, marbling, wood, floors and signs.

A maker of printed paper keeps four questions apart: what is cut on the block, where the block goes next, what lies under it, and what the stuff
does by itself. On the bench a length of paper comes off its roll with those four for its words, and at each red line one of them is another. The
rest of the sheet takes the rules one at a time. Each is seen as the thing that it stands for, on the shelf and then close. What it says is
stated by the call under it, with an ellipsis for what is left out, and what a caption counts is read from the pixels or worked out, and not
written by hand.

The folder beside this file has a trade to a file: ``blocks`` and ``roll`` the paper, ``wall`` how it is hung, ``cloth``, ``press``, ``fields`` and
``marble`` for noise, ``timber`` and ``boards``, ``floor``, ``sign``, ``dial`` and ``ramps`` for gradients, ``sampler``, ``stock``, and ``shelf`` for
the row of things. ``measured`` reads what a fill answers.

EDIT THESE FIRST: each is one word or one number, and everything else follows.
  In ``fills.roll``: OTHER, the four words that the paper goes over to; MOTIFS, REPEATS, GROUNDS and GRAINS, what each word may be.
  In ``fills.cloth``: SETTS and WEAVES. A line more is a row or a column more of the crossing.
  In ``fills.press``: SCREENS, any soft fill; PITCH, from dot to dot; PLATES, four inks and the angle of each.
  In ``fills.wall``: WALL, how high it is, in metres. What a roll yields follows.
  In ``fills.timber``: GROWN, a year of a tree. In ``fills.sign``: FIELD, NUMBER and RUST, each a list of colours by how far an edge is.
  PAPER_SPEED: how fast the paper runs, in units of its drawing a second.
"""

from __future__ import annotations

from math import tau

import numpy as np

from fills import boards, dial, fields, floor, marble, press, ramps, roll, sampler, shelf, sign, stock, timber, wall
from fills.blocks import CREAM, STRAW, block, impressed, pomegranate, sprig
from fills.cloth import ECRU, NAVY, RED as DYE, SETTS, WEAVES, WHITE, cloth, draft
from fills.marble import window
from fills.measured import again, mean_of, pixels, step_over, written
from sigil import Graphics, Path, kit, shapes, sketch, use_time
from sigil.color import mix
from sigil.compositor import solid, stack
from sigil.elements import box, canvas, column, grid, image, radial_gradient, row, rule, span, text
from sigil.fills import checker, distance, dots, frame, region, stripes, tile, turbulence
from sigil.signals import computed

WIDTH, GAP = 1360, 20
INK, RED, ASH, PAPER = kit.PALETTE.figure, kit.PALETTE.warm, kit.PALETTE.ash, kit.PALETTE.background
PAPER_SPEED = 26
BLOCK_OF_FLOOR = 156                                            # and of the block of floor that is laid flat
BLOCK = 58                                                      # the side of one impression in the crossing of repeats


# What a specimen is made of.

def swatch(fill, wide, high, *over, **declared):
    """A fill in a room of a size, and what is marked on it."""
    return box(box(background=fill, position="absolute", inset=0), *over, width=wide, height=high, position="relative", overflow="hidden",
               flex_shrink=0, **declared)


def under(picture, name="", code="", caption="", **declared):
    """A picture under its name, over its call and a sentence."""
    def said(words, kind):
        return [] if isinstance(words, str) and not words else [text(words, classes=kind)]
    return column(*said(name, "label"), picture, *said(code, "code"), *said(caption, "caption"), gap=5, flex_shrink=0, **declared)


def shown(call, wide, high, name="", caption="", over=(), **declared):
    """What a call answers, over the call."""
    return under(swatch(call(), wide, high, *over, **declared), name, kit.source(call), caption, width=wide)


def marks(draw):
    return canvas(draw, position="absolute", inset=0)


def label(name, *more):
    return text(span(name, font_weight=700), *(f"  {each}" for each in more), classes="label")


def side(name, words="", wide=92):
    return column(label(name), text(words, classes="caption") if words else [], width=wide, flex_shrink=0, justify_content="center", gap=3)


# The bench.

def four_words():
    """The same paper, and beside it the same but for one word of the four."""
    first = roll.Printed()
    wide, high = 257, 150
    cells = [under(swatch(roll.paper(first, 75), wide, high), "One paper", "Printed()", "Sprig, straight, plain and smooth.", width=wide)]
    for word in roll.WORDS:
        other = getattr(roll.OTHER, word)
        printed = roll.Printed(**{word: other})
        said = {"motif": "What is cut on the block.", "repeat": "Where the block goes next. Its pins leave the dots.",
                "ground": "What lies under it.",
                "grain": "What the stuff does by itself."}[word]
        cells.append(under(swatch(roll.paper(printed, 75), wide, high), span(word.capitalize(), color=RED), f'Printed({word}="{other}")', said,
                           width=wide))
    return row(*cells, gap=GAP - 1.2)


def bench(time):
    return column(box(roll.bench(computed(lambda: PAPER_SPEED * time())), height=530, overflow="hidden", flex_shrink=0), four_words(), gap=14)


# On the shelf.

def things():
    names = [row(kit.tag(str(index)), text(name, classes="label"), flex="1 1 0", gap=6, justify_content="center") for name, index in shelf.NAMES]
    return column(box(shelf.scene(), height=250, overflow="hidden", flex_shrink=0), row(*names, padding=(0, 24)), gap=8)


# The repeat.

DROPS = {"Straight": "", "Half drop": "half", "Brick": "brick"}
TURNS = {"Never": "", "Across": "across", "Across and down": "across and down"}


def crossing():
    """Where the block goes next, by whether it is turned over."""
    wide, high = 246, 118
    called = [(drop, turned) for drop in DROPS.values() for turned in TURNS.values()]
    read = pixels([tile(block(sprig, drop, turned, BLOCK, ground=CREAM)) for drop, turned in called], 300, 300, 1)
    said = {each: again(found, 1)[0] for each, found in zip(called, read)}

    def outlined(drop, turned):
        rows, columns = 2 if drop == "brick" or "down" in turned else 1, 2 if drop == "half" or turned else 1

        def draw(pen: Graphics):
            pen.no_fill()
            pen.stroke(RED)
            pen.stroke_width(0.8)
            pen.stroke_dasharray([3, 2.5])
            pen.rect(BLOCK, BLOCK / 2, columns * BLOCK, rows * BLOCK)
            pen.stroke_dasharray(None)
            pen.stroke_width(1.8)
            pen.rect(BLOCK, BLOCK / 2, BLOCK, BLOCK)
        return marks(draw)

    def cell(drop, turned):
        words = ", ".join(["sprig"] + ([f'drop="{drop}"'] if drop else []) + ([f'turned="{turned}"'] if turned else []))
        start = -BLOCK, -BLOCK / 2                                   # so that the first of the repeat stands where the red is
        return under(swatch([tile(block(sprig, drop, turned, BLOCK), position=start), CREAM], wide, high, outlined(drop, turned)),
                     code=f"tile(block({words}, …))", caption=said[drop, turned], width=wide)
    causes = {"Straight": "The eye finds the row of flowers.", "Half drop": "Every other column is half a block down, and the row is gone.",
              "Brick": "Every other row is half a block along."}
    return column(row(side("Turned over"), *(text(name, classes="label", width=wide) for name in TURNS), gap=14),
                  *(row(side(name, causes[name]), *(cell(drop, turned) for turned in TURNS.values()), gap=14) for name, drop in DROPS.items()), gap=9)


def joins():
    """Where one impression meets the next, five times as large: two that hold, and two that give the block away."""
    size, cut, wide, high = 300, Graphics(120, 120), 217, 194
    impressed(cut, sprig)
    raw = turbulence(("#28405c", 0.30), ("#eadfc6", 0.70), type="fractalNoise", base_frequency=0.026, num_octaves=4)
    cases = {
        "Printed on": ([tile(block(sprig, side=size), position=(wide / 2, -0.44 * size)), CREAM],
                       "The leaf goes on over the edge, since it is printed again from the far side."),
        "Cut": ([tile(cut, size=size, position=(wide / 2, -0.44 * size)), CREAM], "The same leaf, and nobody printed the rest of it."),
        "Noise, laid raw": (tile(raw, size=(wide / 2, wide / 2)), "What leaves at one edge does not come in at the other."),
        "Noise, reflected": (tile(raw, size=(wide / 2, wide / 2), repeat="reflect"), "No step. But it is a mirror, and there are faces in it."),
    }
    read = pixels([fill for fill, _ in cases.values()], wide, high, 2)

    def ends(pen: Graphics):
        pen.stroke([(RED, 1.6), (PAPER, 4)])
        x = pen.width / 2
        pen.lines([(x, 0, x, 13), (x, pen.height - 13, x, pen.height)])
    cells = []
    for (name, (fill, why)), found in zip(cases.items(), read):
        over, beside = step_over(found, round(wide))
        cells.append(under(swatch(fill, wide, high, marks(ends)), name, "", f"{why} {over:.1f} levels over the join, {beside:.1f} beside it.",
                           width=wide))
    return grid(cells, grid_template_columns="1fr 1fr", gap=(12, 14), align_content="space-between")


def fitted():
    """A block on a wall that five and a half of it would cover."""
    wide, high = 153, 104
    leaf = block(pomegranate, side=28.5, ground="#eadfc4")
    names = {"As it comes": lambda: tile(leaf), "Air between": lambda: tile(leaf, repeat="space"), "Drawn to fit": lambda: tile(leaf, repeat="round"),
             "One row": lambda: tile(leaf, repeat="repeat-x"), "One column": lambda: tile(leaf, repeat="repeat-y"),
             "Once": lambda: tile(leaf, repeat="no-repeat", position="center"), "Turned": lambda: tile(leaf, repeat="reflect"),
             "Larger, moved": lambda: tile(leaf, size=44, position=(22, 0))}
    return row(*(shown(call, wide, high, name, border=(1, "solid", INK), box_sizing="border-box") for name, call in names.items()),
               gap=(WIDTH - 8 * wide) / 7)


def repeat():
    metre, high = 44, 84
    kinds = []
    for half in (False, True):
        count, lost = wall.yields(half)
        kinds.append(column(
            label("Half drop" if half else "Straight match", f"{count} drops from a roll, {lost:.0%} of it thrown away"),
            canvas(wall.unrolled(half, metre), width=wall.ROLL * metre, height=wall.BROAD * metre, margin_top=3),
            row(*(canvas(wall.hung(cut, high), width=wall.BROAD * high, height=wall.WALL * high) for cut in wall.drops(half)),
                *([canvas(wall.hung(wall.drops(False)[1], high, turned=True), width=wall.BROAD * high, height=wall.WALL * high,
                          margin_left=22)] if not half else []),
                text("Every other drop begins half a repeat on, and on this wall there is less to wait for. Five centimetres higher and a "
                     "roll gives three either way." if half else
                     "Each drop must begin where the block does, so what is left before it is waste. At the right the second drop turned over, "
                     "which is how it stands on the block. A roll is 10.05 m long and 0.53 broad, the block comes again every 0.53 m, and the "
                     "wall is 2.35 high.", classes="caption", flex="1 1 0", margin_left=14), gap=2.5),
            gap=8, width=wall.ROLL * metre))
    copies = column(
        label("One inking", "set down by equal steps"),
        canvas(wall.printed_on(wall.BY_SHARE(), 33, 0.34), height=42), text(kit.source(wall.BY_SHARE), classes="code"),
        text("Each takes an equal share of what is left. It is never quite gone.", classes="caption"),
        canvas(wall.printed_on(wall.BY_STEP(), 33, 0.34), height=42), text(kit.source(wall.BY_STEP), classes="code"),
        text("Equal steps of ink would run out at the ninth, as no ink does.", classes="caption"),
        canvas(wall.fern(), height=84, margin_top=2),
        text("A frond: each leaflet a step farther round and a share smaller.", classes="caption"), gap=5, flex="1 1 0")
    return (row(crossing(), joins(), gap=28), fitted(), row(*kinds, copies, gap=26))


# Runs.

SETT = (NAVY, 26), (STRAW, 7), (DYE, 14), (ECRU, 5)


def runs():
    wide, high = (WIDTH - 6 * 16) / 7, 66
    settings = {
        "Ticking": lambda: stripes((ECRU, 12), (NAVY, 2), (ECRU, 2), (NAVY, 6), (ECRU, 2), (NAVY, 2), angle="90deg"),
        "Awning": lambda: stripes((DYE, 18), (WHITE, 18), angle="90deg"),
        "A sett of four": lambda: stripes(*SETT, angle="90deg"),
        "Begun farther on": lambda: stripes(*SETT, angle="90deg", x=-17),
        "Turned, enlarged": lambda: stripes(*SETT, scale=1.2),
        "With a gap": lambda: stripes((NAVY, 6), ("transparent", 12), angle="90deg"),
        "Crossed at an opacity": lambda: [stripes(*((dye + "8c", count) for dye, count in SETT)),
                                          stripes(*SETT, angle="90deg")],
    }
    said = {"A sett of four": "26 of navy, 7 of straw, 14 of red and 5 undyed.", "Ticking": "One dye, in three widths.",
            "Awning": "Two, and as wide.", "Begun farther on": "The same, moved along.",
            "Turned, enlarged": "No angle, so down the page, and all four of its runs.", "With a gap": "Clear between, and the ground shows.",
            "Crossed at an opacity": "An imitation: the upper always wins, and there is no thread in it."}
    first = row(*(shown(call, wide, high, name, said.get(name, ""), background=kit.PALETTE.cell) for name, call in settings.items()), gap=16)
    return first, row(weaving(), third_tone(), gap=30)


def weaving():
    """Any sett in any weave, close and at arm's length."""
    wide, high, near, far = 135, 118, 5.4, 1.0
    starts = {"Ticking": 6, "Gingham": 5, "Tartan": 25}
    causes = {"Ticking": "Warp alone. The weft is undyed.", "Gingham": "One sett crossed with itself.",
              "Tartan": "The same, of five dyes. Its lines are stairs."}
    head = [row(swatch(tile(draft(name), size=(WEAVES[name].shape[1] * 5, WEAVES[name].shape[0] * 5), image_rendering="pixelated"), 40, 40,
                       border=(1, "solid", INK)),
                column(text(name, classes="label"), text(f"{WEAVES[name].shape[1]} × {WEAVES[name].shape[0]}", classes="caption"), gap=2), gap=8,
                width=wide, align_items="center")
            for name in WEAVES]
    lines = [row(side(sett, causes[sett], 96),
                 *(swatch(cloth(sett, weave, near, (wide, high), True, starts[sett]), wide, high) for weave in WEAVES), box(width=6),
                 *(swatch(cloth(sett, weave, far, (wide, high)), wide, high) for weave in WEAVES), gap=8) for sett in SETTS]
    return column(row(side("The weave", "White where the warp is on top.", 96), *head, box(width=6),
                      text("The same nine at arm’s length. A thread is one unit now, and a check is a check still: the dyes do not run together "
                           "until it is finer than a pixel.", classes="caption",
                           width=3 * wide, align_self="flex-end"), gap=8),
                  *lines,
                  text('stack(stripes(*weft, …), mask(stripes(*warp, angle="90deg", …), tile(draft, image_rendering="pixelated", …), mode="luminance", …))',
                       classes="code", margin_left=104), gap=8)


def third_tone():
    """The tone of a gingham that nobody dyed: what two dyes come to as light, and what the page shows of threads that are too fine for it."""
    light, numbers = mix(DYE, WHITE, 0.5, "srgb-linear"), mix(DYE, WHITE, 0.5, "srgb")
    page = mean_of("threads", lambda: checker(DYE, WHITE, size=0.25))
    fine = 118

    def chip(color, name, why):
        return row(box(width=40, height=26, background="rgb({} {} {})".format(*(round(255 * part) for part in color[:3])), flex_shrink=0),
                   column(label(name, written(color)), text(why, classes="caption"), gap=1), gap=10, align_items="center")
    return column(
        kit.numeral(3,
                    caption="tones in a gingham, of two dyes. A thread is 12 units wide, then 1, then a quarter, and only there is the third to "
                            "be seen.", font_size=150,
                    aside=row(swatch(cloth("Gingham", "Plain", 12, (fine, fine), True, 9), fine, fine),
                              swatch(cloth("Gingham", "Plain", 1, (60, fine), start=6), 60, fine),
                              swatch(cloth("Gingham", "Plain", 0.25, (60, fine)), 60, fine), gap=6)),
        chip(light, "As two lamps", "What the eye makes of threads too fine to see."),
        chip(page, "As the page has it", "Fills finer than a pixel are mixed as numbers, and come out darker."),
        chip(numbers, "At an opacity of a half", "The same darkness, by the same mixing."),
        text("The small square at the top of each weave is an image of a few pixels, enlarged by its nearest one. Enlarged smoothly it says of no "
             "crossing which thread is on top:",
             classes="caption", margin_top=2),
        row(*(under(swatch(tile(draft("Twill, 2 over 2"), size=60, image_rendering=way), 60, 60), code=way) for way in ("pixelated", "auto")),
            gap=12),
        gap=9, flex="1 1 0", min_width=0)


# Dots.

def dots_that_print(time):
    pictured, wide = press.picture(), (WIDTH - 5 * 14) / 6
    high = wide * press.SHEET[1] / press.SHEET[0]
    size = wide / press.SHEET[0]
    lens, zoom, corner = (press.SHEET[0] / 7, 70 / size / 7), 7, (112, 92)
    piece = press.part(pictured, *corner, lens)

    def close(screen):
        pitch = press.PITCH * zoom
        made = press.SCREENS[screen](pitch, x=-corner[0] * zoom, y=-corner[1] * zoom)
        return stack(solid(press.PAPER), press.printed(piece, made))

    def framed(pen: Graphics):
        pen.no_fill()
        pen.stroke(RED)
        pen.stroke_width(1.4)
        pen.rect(corner[0] * size, corner[1] * size, lens[0] * size, lens[1] * size)
    cells = [under(column(box(image(pictured, width=wide, height=high), marks(framed), position="relative", width=wide, height=high),
                          image(piece, width=wide, height=70, object_fit="fill"), gap=6), "The picture", "",
                          "A pear, a plum and a cloth, in light from one window. Below, a piece of it seven times as large.", width=wide)]
    said = {"Dots at 45": "Turned so that no row lies level, where the eye would find it.",
            "Dots at 0": "The same dots in rows and columns, and they show.",
            "Lines": "An engraver’s line, that swells in the dark.", "Rings": "The same, all from one centre.",
            "Noise": "No order at all: a mezzotint’s tooth."}
    # The picture is asked for in its own units, so a print of it is drawn that large and shown smaller.
    for name, make in press.SCREENS.items():
        fine = make(press.PITCH * size)
        cells.append(under(column(swatch(stack(solid(press.PAPER), press.printed(pictured, fine)), wide, high), swatch(close(name), wide, 70), gap=6),
                           name, kit.source(make).replace(", **at", ""), said[name], width=wide))
    return row(*cells, gap=14), row(tones(), beats(time), one_dot(time), gap=26), four_inks(pictured)


def tones():
    wide = 190
    high = wide * 0.75
    prints = [under(swatch(stack(solid(press.PAPER), press.printed(made, press.SCREENS["Dots at 45"](3.4))), wide, high), code=code, width=wide)
              for made, code in ((press.picture(), "as it was asked"), (press.answered("Dots at 45"), "through its own curve"))]
    return column(label("Tone asked, and tone laid", "in per cent of the paper"),
                  row(kit.chart({name: press.curve(name) for name in ("Dots at 45", "Lines")}, x=(0, 100), y=(0, 100), marked="Dots at 45",
                                names_at={"Dots at 45": 44, "Lines": 84}, x_ticks={0: "0", 50: "50", 100: "100"}, y_ticks=[0, 50, 100],
                                height=high + 14, width=250), *prints, gap=16),
                  text("A dot is a hill of light, and the shape of the hill is the curve. A cone prints the pale paler and the dark darker, and a "
                       "ridge nearly "
                       "what it was asked. The second print is of the picture made wrong the other way first.", classes="caption"), gap=7, width=662)


def beats(time):
    """Two equal screens, one turned from the other, and how far it is from where they agree to where they agree again."""
    wide, high, pitch = 116, 142, 6.0

    def measure(degrees):
        def draw(pen: Graphics):
            long = press.beat(pitch, degrees())
            pen.stroke([(RED, 2), (PAPER, 5)])
            pen.line(8, pen.height - 9, min(8 + long, pen.width + 4), pen.height - 9)
        return marks(draw)

    def one(degrees):
        return under(swatch(press.two(degrees, pitch), wide, high, measure(lambda: degrees)), code=f"{degrees}°: {press.beat(pitch, degrees):.1f}",
                     width=wide)
    turning = computed(lambda: 16.5 - 13.5 * np.cos(tau * time() / 24))
    live = under(swatch(computed(lambda: press.two(round(turning(), 2), pitch)), wide, high, measure(turning)),
                 code=computed(lambda: f"{turning():.1f}°: {press.beat(pitch, turning()):.1f}"), width=wide)
    return column(label("Two screens", "one turned from the other"), row(one(5), one(30), live, gap=10),
                  text("They agree again every p / 2 sin(a / 2), the red length. So strong colours are kept 30° apart, where it is about two dots.",
                       classes="caption"),
                  gap=7, width=3 * wide + 20)


def one_dot(time):
    """Dots that swell until they touch and past it, and of one of them the part that its own square has."""
    spacing = 34.75

    def radius(place):
        return spacing * (0.385 - 0.325 * np.cos(tau * (time() / 12 + place / 8 + 0.383)))

    def draw(pen: Graphics):
        pen.no_stroke()
        pen.fill(INK)
        for down in range(4):
            for across in range(8):
                pen.circle((across + 0.5) * spacing, (down + 0.5) * spacing - 1, radius(across + 0.6 * down))
        x, y = 3 * spacing, spacing - 1
        with pen.layer(clip=Path.rect(x, y, spacing, spacing)):
            pen.fill(press.PAPER)
            pen.rect(x, y, spacing, spacing)
            pen.fill(RED)
            pen.circle(x + spacing / 2, y + spacing / 2, radius(3.6))
        pen.no_fill()
        pen.stroke(RED)
        pen.stroke_width(1.5)
        pen.rect(x - 0.75, y - 0.75, spacing + 1.5, spacing + 1.5)
    return column(label("One dot", "in its square"), box(canvas(draw, height=4 * spacing), height=4 * spacing - 1, overflow="hidden",
                                                         background=press.PAPER),
                  text(computed(lambda: f"inked({radius(3.6):.1f}, {spacing}) = {press.inked(radius(3.6), spacing):.0%}"), classes="code",
                       font_variant_numeric="tabular-nums"),
                  text("There is one ink. A tone is how much of its square the dot has. At 79% it touches its neighbours, and from there on what "
                       "is left is a "
                       "white dot, at the corners.", classes="caption"), gap=7, flex="1 1 0", min_width=0)


def four_inks(pictured):
    names, wide = list(press.PLATES), 200
    high = wide * 0.75
    cells = []
    for count in range(1, 5):
        ink, _, _, angle = press.PLATES[names[count - 1]]
        cells.append(under(swatch(press.proof(pictured, *names[:count], pitch=3.2), wide, high), f"{'+ ' if count > 1 else ''}{names[count - 1]}",
                           f'dots(…, angle="{angle}deg")', width=wide))
    zoom, corner = 9, (172, 118)
    lens = wide / zoom, high / zoom
    pitch = 3.2 * press.SHEET[0] / wide
    cells.append(under(swatch(press.proof(press.part(pictured, *corner, lens), *names, pitch=pitch * zoom * wide / press.SHEET[0],
                                          x=-corner[0] * zoom, y=-corner[1] * zoom), wide, high),
                       "The four, close", "nine times as large", width=wide))
    lines = kit.source(press.printed).split("\n") + press.CUT.strip().split("\n")
    program = column(label("A screen, whole"), kit.listing(*lines, marked=("smoothstep", "hill", "light"), font_size=7.7, accent=INK),
                     text("Ink where the light is below the hill, and an edge a pixel wide. The library has a screen to read from and no word for "
                          "this.", classes="caption"), gap=6, flex="1 1 0", min_width=0)
    return row(*cells, program, gap=14)


# Noise.

def noises(time):
    found = fields.measured()
    wide, high = fields.SMALL[0], 116

    def specimen(name):
        call, why = fields.KINDS[name]
        return column(under(swatch(call(), wide, 92), name, kit.source(call), why, width=wide), fields.channels(found[name]),
                      fields.agreement(found[name]),
                      gap=10)

    def put(name, title, why):
        call = fields.USES[name]
        return under(box(window(call(), wide, high), fields.looks(found[name]), position="relative",
                         overflow="hidden") if "push" in name else swatch(call(), wide, high),
                     title, kit.source(call), why, width=wide)
    kinds = row(*(specimen(name) for name in fields.KINDS), gap=GAP)
    reach = {name: fields.reach_of(found[name]) for name in ("push apart", "push alike")}
    uses = row(
        put("push apart", "Pushed by the first",
            "Each drop goes its own way: {:.1f} units along one diagonal and {:.1f} along the other.".format(*reach["push apart"])),
        put("push alike", "Pushed by the third",
            "As far across as down, so all on one slant: {:.1f} units, and {:.1f} beside it.".format(*reach["push alike"])),
        column(put("lit apart", "Shaded by the first",
                   f"The paper changes its hue, over {fields.hues(found['lit apart']):.0f}° of the circle."), fields.colors_of(found["lit apart"]),
                   gap=7),
        column(put("lit alike", "Shaded by the third",
                   f"One hue, within {fields.hues(found['lit alike']):.0f}°, lighter and darker."), fields.colors_of(found["lit alike"]), gap=7),
                   gap=GAP)
    turned = computed(lambda: turbulence(*fields.SUMMED, type="fractalNoise", base_frequency=0.03, num_octaves=4, evolution=(time() / 10) % 1))
    noise = turbulence(*fields.SUMMED, type="fractalNoise", base_frequency=0.03, num_octaves=4)
    closed = lambda: tile(noise, size=(108, 104))
    summed = row(column(*fields.octaves(2 * wide + GAP, 104), gap=5),
                 under(swatch(turned, wide, 104), "As it goes on", computed(lambda: f"turbulence(…, evolution={time() / 10 % 1:.2f})"),
                       "It changes where it stands, and at every whole number is what it was at nothing.", width=wide),
                 under(swatch(closed(), wide, 104), "As it does not", kit.source(closed),
                       "It comes round in time and not in space, so a tile of it shows its joins.", width=wide), gap=GAP)
    return summed, kinds, uses


def marbling(time):
    wide, high = 232, 100
    said = {"Thrown": "Bands of paint on a bath of size. A stripe and no more.",
            "Stirred": "Each place now shows the colour that a noise sends it for.",
            "Raked": "A few teeth, drawn down the bath. Each runs the bands to a point.", "Combed": "Many, and close: nonpareil."}
    paint, made = None, []
    for at, (name, step) in enumerate(marble.STEPS.items()):
        paint = step(paint) if at else step()
        made.append(under(window(paint, wide, high), f"{at + 1}  {name}", kit.source(step).split("return ", 1)[1], said[name], width=wide))
    steps = grid(made,
                 grid_template_columns="1fr 1fr", gap=(12, 14), width=2 * wide + 14)
    phase = computed(lambda: time() / 9 + 0.6)
    look = under(box(canvas(fields.one_look(phase), width=330, height=186), background=marble.BUFF, overflow="hidden", width=330, height=186),
                 "Where a place looks", "green = 1 - drag(turn)",
                 "Nothing is moved. A place shows the paint at the other end of its line, so a straight stroke, dashed, is seen as tongues that "
                 "hang from the teeth. "
                 "A tooth drags the paint most where it goes, and less the farther off.", width=330)
    large = under(window(marble.paper(), 516, 296), "The paper", kit.source(marble.paper).split("return ", 1)[1],
                  "The rows are the bands that were thrown, and every point of them faces the way the comb went.", width=516)
    return row(steps, look, large, gap=(WIDTH - 2 * wide - 14 - 330 - 516) / 2)


# Grain.

def saws():
    """The end of a log and where three saws went through it, and the face that each of them left."""
    size, high = 262, 196

    def log(pen: Graphics):
        x, y, radius = pen.width / 2 - 14, pen.height / 2, 94
        with pen.layer(clip=Path.ellipse(x, y, radius, radius * 0.97)):
            pen.image(timber.across(x + 60, y + 60), -60, -60, pen.width + 120, pen.height + 120)
        pen.no_fill()
        pen.stroke("#5b3b22")
        pen.stroke_width(6)
        pen.ellipse(x, y, radius, radius * 0.97)
        pen.stroke([(RED, 2), (PAPER, 5)])
        pen.line(x + 34, y - 87, x + 34, y + 87)
        pen.line(x - 92, y, x - 8, y)
        pen.stroke([(RED, 1.2), (PAPER, 4)])
        pen.stroke_dasharray([5, 3])
        pen.ellipse(x, y, radius + 6, radius * 0.97 + 6)
        pen.stroke_dasharray(None)
        pen.no_stroke()
        pen.text_style(kit.SANS, 12, font_weight=700)
        for words, at in (("A", (x + 84, y - 76)), ("B", (x + 42, y + 79)), ("C", (x - 87, y - 9))):
            pen.fill(PAPER)
            pen.circle(at[0] + 4, at[1] - 4, 9)
            pen.fill(RED)
            pen.text(words, *at)
    wide = (WIDTH - size - 3 * GAP) / 3
    faces = [
        ("A  Across", timber.across(wide * 0.38, -20 + 60), "stack(…, rings(*year(), …), rays(…, count=96, …))",
         "The rings as they are, the rays on edge out from the pith, and the mouths of the pores in each spring."),
        ("B  Flat", timber.flat(wide / 2 + 60, 640), "layer(rings(*year(), …), transform=Transform.scale(1, 7))",
         "Met at so little a slant that a ring is drawn out into a tongue. The rays are cut through, and are short dark ticks."),
        ("C  On the quarter", timber.quarter(), "stack(…, stripes(*year(), …), flecks())",
         "Met square, so they are straight; and the rays lie along the board as ribbons, large, middling and as fine as hairs."),
    ]
    return row(under(canvas(log, width=size, height=high), "One log, three saws", "",
                     "All three have one year, eleven units wide, and its pores in its spring. Pores and rays are drawn again for each face.",
                     width=size),
               *(under(window(fill, wide, high), name, code, why, width=wide) for name, fill, code, why in faces), gap=GAP)


def growth(time):
    wide = (WIDTH - 5 * 14) / 6
    said = {"Year rings": ('stripes(*year(), softness=1.6, angle="90deg")', "Pale in spring, dark by autumn, and pale again at one stroke."),
            "+ pores": ("turbulence(…, base_frequency=(0.75, 0.035), …)",
                        "Pipes along the trunk, under the dark wood: they show in the springs alone."),
            "+ rays": (f'turbulence(…, base_frequency={timber.FLECKS[0][0]}, angle="-11deg", …)',
                       "Drawn out across the grain; and two more, finer, over it."),
            "+ wear": ("grain(…, amount=0.07, size=(1.4, 46))", "Lighter and darker by chance, in lines.")}
    built = [under(window(make(), wide, 124), name, *said[name], width=wide) for name, make in timber.GROWTH.items()]
    leaf = timber.quarter()

    def veneer(repeat):
        cut = Graphics(72, 124)
        cut.image(leaf, -40, -40, 152, 204)
        return tile(cut, repeat=(repeat, "repeat"))
    joined = [under(swatch(veneer("repeat"), wide, 124), "Slipped", 'tile(leaf, repeat=("repeat", "repeat"))',
                    "Leaves cut one after another and laid side by side.", width=wide),
              under(swatch(veneer("reflect"), wide, 124), "Opened as a book", 'tile(leaf, repeat=("reflect", "repeat"))',
                    "Every other one turned over. Here the faces are what is wanted.", width=wide)]
    each = (WIDTH - 3 * GAP) / 4
    worn = [under(box(boards.piece(material, time), width=each, height=164, overflow="hidden"), name, code, why, width=each) for name,
            (material, code, why) in boards.pieces().items()]
    return row(*built, *joined, gap=14), row(*worn, gap=GAP)


# Speckle, and distance.

def terrazzo(time):
    wide = 328
    scattered = shown(lambda: dots("#efe9dc", "#c7a27c", "#8f3d2e", "#2f3a3c", spacing=11, radius=(1, 8), jitter=1, background="#bdb5a6"), wide, 176,
                      "Scattered",
                      "Discs, some over others. It is a spatter of paint, and no floor.")
    found, laid = one_block(20, 9), lambda: tile(floor.block(), size=BLOCK_OF_FLOOR, position=(20, 9))
    packed = under(swatch(laid(), wide, 176, found), "Broken, packed and ground", kit.source(laid),
                   f"Angular, in three grades, none over another and none cut. {floor.share():.0%} is stone. The red square is all of it; find it "
                   f"again.", width=wide)
    slab = under(box(boards.slab(time), width=2 * wide + 14, height=286, overflow="hidden"), "The same block three times",
                 'roughness_texture=texture(tile(block(("#141414",), "#dcdcdc")), …)',
                 "In its colours; in white on black for how high it stands; in two greys for how rough. All were ground to one plane, so three "
                 "windows lie "
                 "across them unbroken, and stop at the cement, which is dull and a hair lower.", width=2 * wide + 14)
    return column(row(scattered, packed, gap=14), slab, gap=12)


def one_block(x: float, y: float):
    def draw(pen: Graphics):
        pen.no_fill()
        pen.stroke([(RED, 2), (PAPER, 4.5)])
        pen.rect(x, y, BLOCK_OF_FLOOR, BLOCK_OF_FLOOR)
    return marks(draw)


def enamel(time):
    """The number, and the edge that is nearest to a place that wanders over it."""
    wide, high = sign.WIDE, sign.HIGH
    def at():
        turn = tau * time() / 22 + 0.4
        return wide / 2 + 232 * np.sin(turn), high / 2 + 118 * np.sin(2 * turn + 0.5)

    def draw(pen: Graphics):
        x, y = at()
        _, near_x, near_y, away = sign.nearest(x, y)
        pen.no_fill()
        pen.stroke([(RED, 1.8), (PAPER, 4.5)])
        pen.circle(x, y, abs(away))
        pen.line(x, y, near_x, near_y)
        pen.no_stroke()
        for place in ((x, y), (near_x, near_y)):
            pen.fill(PAPER)
            pen.circle(*place, 5)
            pen.fill(RED)
            pen.circle(*place, 3.4)
    said = computed(lambda: "{0} is nearest, {1:.0f} units {2}".format(*(lambda name, _, __,
                                                                         away: (f"The {name}", abs(away),
                                                                                "within" if away < 0 else "off"))(*sign.nearest(*at()))))
    star = shapes.star(6, inner_radius=0.62, radius=40, x=79, y=60)
    card, fading = shapes.xywh(27, 24, 104, 64, corner_radius=10), sign.fading("#1b140c", 22, 0.5)
    small = 158
    cells = [
        ("Contours", lambda: distance(star, (INK, 0), (INK, 1), ("#eadfc4", 1), ("#eadfc4", 8), repeat=True), "Two colours, over and over."),
        ("A glow", lambda: distance(star, ("#fff2cf", 0), ("#e8a33c", 5), ("#7c3b1c", 22), ("#191512", 48)), "Bright at the edge, and dying away."),
        ("A border", lambda: distance(star, ("#e8c35a", -8), ("#22395c", -8), ("#22395c", 0), ("#eadfc4", 0)), "Two stops at one place are an edge."),
        ("A card, raised", lambda: stack(distance(card, *fading, y=6),
                                          distance(card, ("#fbfaf5", 0), ("transparent", 0))), "One outline twice: soft and lower, then hard."),
    ]
    return column(
        under(box(swatch(sign.sign(), wide, high, marks(draw), margin=(-30, 0)), width=WIDTH / 2 - 10, height=high - 60, overflow="hidden",
                  background=sign.WALL), "A house number", said,
              "Three outlines, and to each a list of colours by how far away it is: the plate has its field, the dark where the stencil lay, the "
              "white margin, the thin glass "
              "that rolls over the rim, and its shadow on the wall. Rust starts from the two holes and is broken by a noise.", width=wide),
        row(*(shown(call, small, 116, name, why, background="#eadfc4") for name, call, why in cells), gap=(wide - 4 * small) / 3), gap=12)


# Gradients.

def past_the_ends():
    wide, high = 184, 84
    return column(
        row(box(width=92), *(text(spread, classes="code", width=wide) for spread in ramps.SPREADS), gap=12),
        *(row(side(name, why), *(swatch(make(spread), wide, high, ramps.handles(name, wide, high)) for spread in ramps.SPREADS), gap=12)
          for (name, make), why in zip(ramps.MADE.items(), ("linear_gradient", "radial_gradient", "conic_gradient"))),
        text("Three colours stand between the two rings. Past those a gradient stops, begins again, or runs back. Where one begins again its edge "
             "is a stair of "
             "pixels, slanted or bent: a fill softens its edges and a gradient has nothing to soften this one with.", classes="caption",
             margin_left=104, width=3 * wide + 24), gap=9)


def light_on_a_ball(time):
    wide = 154
    names = ("focus = the middle", "focus = 0.58 r", "focus = 0.92 r")
    cells = [under(canvas(lambda pen, lamp=lamp: ramps.lamped(pen, lamp), width=wide, height=148, background="#dcd6c8"), code=name,
                   width=wide) for lamp, name in zip(ramps.LAMPS, names)]
    cells.append(under(canvas(ramps.going_round(time), width=wide, height=148, background="#dcd6c8"), code="live", width=wide))
    sizes = [("closest-side", "To the side"), ("farthest-corner", "To the corner"), ("28px", "To a length")]
    small = 120
    low = [under(swatch(radial_gradient(ramps.YELLOW, "#d8643a", ramps.BLUE, size=size, **({"shape": "circle"} if size == "closest-side" else {})),
                        small, 84), code=f'radial_gradient(…, size="{size}")', width=small) for size, _ in sizes]
    return column(label("The light on a ball", "Gradient.radial(x, y, r, stops, focus=…)"), row(*cells, gap=10),
                  text("The outline, in red, is one circle in all four. The lamp moves and the colours lean toward it, crowded on its side and "
                       "drawn out on the other. "
                       "A centre that moved would carry the whole ball away.", classes="caption"),
                  row(*low,
                      under(canvas(ramps.cone, width=646 - 3 * small - 3 * 12, height=84), code="focus outside the circle: a cone",
                            width=646 - 3 * small - 3 * 12), gap=12), gap=7, width=646)


def swept(time):
    wide, high = 196, 96
    windows = [under(canvas(ramps.windowed(start, end), width=wide, height=high), code=code, caption=why, width=wide) for code,
               (start, end, why) in ramps.WINDOWS.items()]
    return row(under(canvas(ramps.reading(time), width=230, height=230), "A gauge",
                     f"Gradient.conic(x, y, radians({dial.FROM}), radians({dial.TO}), stops)",
                     "Its colour is a sweep of 270°. The brushed face is another, of 90°, reflected.", width=230),
               column(label("Which way a part of a turn is said", "decides what the gap is"), row(*windows, gap=14), taken_by(), gap=6), gap=24)


#: What each kind of paint may be given to: a one for each of PLACES that takes it.
PLACES = "background", "a pen", "text", "tile", "grain", "stack", "a filter", "a mask", "a texture"
TAKEN = {"A colour": "111010000", "A gradient of the box": "100000010", "A gradient of the pen": "111000010",
         "An image, a drawing, a fill, a stack": "111111111",
         "A list of layers": "100000000"}


def taken_by():
    """Which paint may be given where: a dot where it is taken."""
    first, across, down = 176, 25.4, 13.5

    def draw(pen: Graphics):
        pen.text_style(kit.SANS, 10)
        pen.fill(ASH)
        for at, place in enumerate(PLACES):
            with pen.state():
                pen.translate(first + (at + 0.7) * across, 46)
                pen.rotate(-0.9)
                pen.text(place, 0, 0)
        for line, (paint, takes) in enumerate(TAKEN.items()):
            y = 62 + line * down
            pen.no_stroke()
            pen.fill(INK)
            pen.text(paint, 0, y)
            for at, taken in enumerate(takes):
                x = first + (at + 0.5) * across
                pen.fill(INK if taken == "1" else kit.PALETTE.rule)
                pen.circle(x, y - 3.5, 3.6 if taken == "1" else 1)
    return column(label("What may be given where"), canvas(draw, height=122), gap=0, margin_top=8)


def three_spaces():
    wide = 168
    heads = row(box(width=78), *(text(name, classes="label", width=wide) for name in ramps.PAIRS), gap=12)
    lines = [row(column(text(space, classes="code"), text(said, classes="caption"), width=78, gap=0),
                 *(swatch(ramps.mixed(*pair, space), wide, 30) for pair in ramps.PAIRS.values()), gap=12, align_items="center")
             for space, said in ramps.SPACES.items()]
    threads = [column(swatch(stripes((one, 1.5), (other, 1.5), angle="45deg"), wide, 30), gap=2) for one, other in ramps.PAIRS.values()]
    chart = kit.chart(ramps.curves(*ramps.PAIRS["Blue, yellow"]), x=(0, 1), y=(30, 85), marked="srgb-linear, as light",
                      x_ticks={0: "blue", 0.5: "half way", 1: "yellow"}, y_ticks=[40, 60, 80], height=96,
                      names_at={"srgb-linear, as light": 0.3, "oklab, as the eye": 0.86, "srgb, as numbers": 0.42})
    return column(label("Two colours, mixed", "color.mix(one, other, share, space)"), heads, *lines,
                  row(text("half threads", classes="caption", width=78), *threads, gap=12, align_items="center"),
                  text("How light each looks on its way from blue to yellow, by L*:", classes="caption", margin_top=2), chart,
                  text("As numbers it sinks into a grey, as light it is pale almost at once, and as the eye measures it goes evenly. A gradient "
                       "here has no word for it: "
                       "it mixes as numbers, and the others are seventeen colours mixed first. Threads seen from afar mix as light.",
                       classes="caption"), gap=7, width=620)


# Pixels.

def pixels_of(chart=sampler.CHART):
    wide, high = (WIDTH - 5 * 16) / 6, 62
    cells = [
        ("The chart, by its stitches", lambda: tile(chart, size=(wide, wide / 8), repeat="no-repeat", position=(0, 17), image_rendering="pixelated"),
         "Eight marks in one image of 64 by 8 pixels."),
        ("And smoothly", lambda: tile(chart, size=(wide, wide / 8), repeat="no-repeat", position=(0, 17)),
         "Each pixel is mixed with those beside it."),
        ("A mark, by its rectangle", lambda: tile(region(chart, 40, 0, 8, 8), size=high, image_rendering="pixelated"),
         "Cut out, and repeated by itself."),
        ("The same, by its number", lambda: tile(frame(chart, 5, columns=8), size=high, repeat="space", image_rendering="pixelated"),
         "The sixth of a sheet of eight."),
    ]
    made = [shown(call, wide, high, name, why, background=kit.PALETTE.cell) for name, call, why in cells]
    made.append(under(canvas(sampler.band(side=wide / 9), width=wide, height=high, background="#f1e8d4"), "A border worked from it",
                      "pen.image(chart, …, source_rect=(mark * 8, 0, 8, 8))",
                      "One mark cut after another.", width=wide))
    third = (high - 6) / 3
    edges = column(*(box(canvas(patterned(spread), width=wide, height=third), overflow="hidden") for spread in ramps.SPREADS), gap=3)
    made.append(under(edges, "Past its edge", 'chart.pattern("pad" | "repeat" | "reflect", …)', "As a gradient goes on, so does an image.",
                      width=wide))
    return row(*made, gap=16)


def patterned(spread):
    def draw(pen: Graphics):
        pen.scale(pen.height / 8)
        pen.no_stroke()
        pen.fill(sampler.CHART.pattern(spread, image_rendering="pixelated"))
        pen.rect(0, 0, pen.width, 8)
    return draw


LOOK = [kit.STYLESHEET, rule(".code", font_size=9.5, overflow_wrap="anywhere"), rule(".title", font_size=72), rule(".content", gap=20),
        rule(".section", gap=13)]


@sketch(size=(1440, 8190), capture_at=6.2, pixel_ratio=2, tags=("Materials/Fills",))
def fills():
    time = use_time()
    return kit.stage(
        bench(time),
        kit.section("At arm’s length",
                    things(), index=1, note="What the rules stand for. Each thing wears the fill of the section whose number it has."),
        kit.section("The repeat",
                    *repeat(),
                    index=2,
                    note="Where a block goes next is one question, whether it is turned over another, and how it is made to fit a wall a third. "
                    "In red is one block, and dashed the least that comes round again."),
        kit.section("Runs",
                    *runs(),
                    index=3,
                    note="A sett is how many threads of each dye. Crossed with another it is cloth, and which thread lies on top is all that a "
                         "weave says."),
        kit.section("Dots that print a picture", *dots_that_print(time), index=4,
                    note="Ink is there or it is not. It is laid wherever the picture is darker than the screen, and any soft fill is a screen."),
        kit.section("Noise",
                    *noises(time),
                    index=5, note="Is it one number at each place, or several that owe each other nothing? The one shades, and the others push."),
        kit.section("What a push is for: marbled paper", marbling(time), minor=True),
        kit.section("Grain",
                    saws(),
                    *growth(time),
                    index=6,
                    note="A board is one tree, and which way it was sawn. In the last row one drawing says what colour a place is, how high it "
                         "stands and how rough it is."),
        kit.columns(kit.section("Speckle", terrazzo(time), index=7),
                    kit.section("Distance", enamel(time), index=8, note="How far is the nearest edge?")),
        kit.section("Gradients", row(past_the_ends(), light_on_a_ball(time), justify_content="space-between"),
                    row(swept(time), three_spaces(), justify_content="space-between"), index=9,
                    note="How far along, how far out, or how far round. What is past the end is a question of its own, and so is what lies half "
                         "way."),
        kit.section("Pixels", pixels_of(), index=10, note="A small image enlarged is smeared or it is squares, and a chart wants squares."),
        kit.section("In stock", grid(stock.shelf(time), grid_template_columns="repeat(7, 1fr)", gap=(16, 16)), index=11,
                    note="Every fill over its call. The red line asks all of them what colour is here; under each are its answers, and a line "
                         "that is high where they are light."),
        title="Fills",
        subtitle="A rule that covers a surface and is never drawn. It is asked what colour is at each place, and paper, cloth, wood and floors "
                 "are what it answers.",
        footer="Made here by hand, for want of a word: a half drop and a brick, a picture cut by a screen, and a gradient told in which space to "
               "mix. Not to be had: a noise that closes on itself.",
        stylesheet=LOOK)
