"""A glaze is a layer of glass on clay. How deep it lies, what is in it and what the fire did are all that is said; colour, shine and cracks follow.

One depth is worked out for every place of a pot, and all else is read from it. Glaze is laid on, melts and runs down: how much goes by a
place goes as the cube of how deep it is there. Its skin draws it off what bulges, and it lies level over what is cut. A recipe says what
is dissolved in it, which takes up light, and what hangs in it, which sends light back; the clay and the air of the kiln are two words more.
What comes back through so much of that glass over that clay is its colour. No glaze here is told one.

The library has a coat, which is colourless and has no depth, and glass, which has one depth for all of a body. So the colour is worked out
by a program, once for every pot, and is worn as a drawing under the coat. The coat is given where there is glass, how rough it cooled and
how it is cracked; the depth stands out of the clay in the mesh, so that a roll or a drop is seen against the paper too.

On the table are nine things that a potter has a name for. Under it is one jar a layer at a time; how a glaze runs; any glaze on any form;
the air and the clay; one firing, which a cup goes through; what cracks a glaze; what goes wrong with one; one number at a time; and the
light it is looked at in.

EDIT THESE FIRST: each is one word or one number, and everything else follows.
  STANDING    in ceramic_glaze.table, what stands on the table and where: each a form, a coat, a recipe, a clay and an air.
  GLAZES      in ceramic_glaze.recipe, a glaze is a name and what is in it, in per cent. A line more is a row more.
  OXIDES      what one per cent of a metal takes of red, green and blue in a millimetre, by the air it was fired in.
  FIRED       in ceramic_glaze.ware, how each is used: how thick, for how many minutes, on what, in what air, and what comes out of it.
  FORMS       what each glaze is laid on. A form is an outline, in ceramic_glaze.forms.
  HOLDS       in ceramic_glaze.runs, how much a roll holds before it goes over the foot in fingers. FATTEST is how deep it can be.
  HEAT        in ceramic_glaze.kiln, the firing, degrees by the hour. SAID is what the cup is at six of them.
  PANELS      in ceramic_glaze.light, the window, the strip and the bank behind. Leave one out.
  DIALS       the numbers that are changed one at a time, and their values.
  LOOP, TURN  in ceramic_glaze.table, seconds of a round, and how far a pot turns to each side in it. The light stands still.
"""

from collections.abc import Callable
from dataclasses import replace
from functools import cache
from math import cos, pi, sin, sqrt

import numpy as np

from ceramic_glaze import cuts, kiln
from ceramic_glaze.coat import Coat
from ceramic_glaze.flaws import crawled, pitted, shivered
from ceramic_glaze.flow import fired, moved
from ceramic_glaze.forms import BOTTLE, BOWL, CUP, LITTLE_JAR, MILLIMETRE, PIECE, STEPS, TILE, Form
from ceramic_glaze.light import PANELS, shelf
from ceramic_glaze.nets import LONGEST, cracks, crystals, drawn, grown, joints, opened, pane, sides, spots
from ceramic_glaze.recipe import BLACK, GLAZES, OXIDATION, PORCELAIN, RED, REDUCTION, STONEWARE, Glaze, comes_back, strip_of
from ceramic_glaze.table import STANDING, table
from ceramic_glaze.ware import CRYSTAL, FIRED, SILVER, SMALL, crackle, discs, ware
from ceramic_glaze.worn import body, field, glazed, picture
from sigil import kit, sketch, use_time
from sigil.compositor import shader
from sigil.elements import box, canvas, column, row, rule, span, text
from sigil.kit import LightPanel
from sigil.signals import computed
from sigil.world import environment, lumens, material, model, point_light, sphere, texture

WIDE = 1360
SIZES = {BOTTLE: 0.6, LITTLE_JAR: 0.9, TILE: 0.82, STEPS: 0.82}          # how large each is made beside the others, so that all have room


def sized(form: Form) -> float:
    return SIZES.get(form, 1.0)


def label(name, *more, **said):
    return text(span(name, font_weight=700), *(f"  {each}" for each in more), classes="label", **said)


# The table.

def bench():
    said = [column(label(name, stands.said), text(stands.cause, classes="caption"), flex="1 1 0", gap=4) for name, stands in STANDING.items()]
    rows = [row(text(where, classes="caption", width=76, flex_shrink=0), *each, gap=20)
            for where, each in (("Behind, from the left", said[:4]), ("In front, from the left", said[4:]))]
    return column(box(table(WIDE, 680), height=680, flex_shrink=0, overflow="hidden"), *rows, gap=14, flex_shrink=0)


# One jar, a layer at a time.

GREY = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let field = sample(input0, uv);
    return vec4<f32>(vec3<f32>(1.0 - 0.92 * smoothstep(0.0, params.most, field.r + field.g / 255.0)), 1.0);
}
"""


@cache
def jar() -> Coat:
    return fired(LITTLE_JAR, 0.8, 6, uneven=0.35)


def layers():
    coat, glaze, white = jar(), GLAZES["Celadon"], "white"
    net = drawn(coat, cracks(coat, 0.13))
    bare = replace(coat, depth=np.zeros_like(coat.depth))
    grey = material(color_texture=texture(shader(GREY, field(coat), most=1.7 / 6), *reversed(coat.depth.shape)), unlit=True)
    steps = [
        ("Clay", "Porcelain, dull and rough, with the marks of the fingers that drew it up.",
         lambda **placed: glazed(bare, glaze, PORCELAIN, **placed)),
        ("How deep", "The one drawing that all the rest is read from. Black is 1.7 mm and over.",
         lambda **placed: model(body(coat), material=grey, **placed)),
        ("Colour", "The clay seen through so much of that glass, in at the top and out again. No colour was told.",
         lambda **placed: glazed(coat, glaze, PORCELAIN, shine=0, **placed)),
        ("Shine", "A coat wherever there is glass. The foot was wiped, so there is none on it.",
         lambda **placed: glazed(coat, glaze, PORCELAIN, **placed)),
        ("Cracks", "In the coat alone: the window breaks along them, and the colour under them does not.",
         lambda **placed: glazed(coat, glaze, PORCELAIN, net=net, early=white, late=white, **placed)),
        ("Stain", "Ink rubbed into the first cracks, and what tea left in the later ones.",
         lambda **placed: glazed(coat, glaze, PORCELAIN, net=net, **placed)),
    ]
    each = (WIDE - 5 * 20) // 6
    figures = [kit.figure(shelf([(LITTLE_JAR, make)], each, 240, each=1.0), index=str(at + 1), label=name, caption=why)
               for at, (name, why, make) in enumerate(steps)]
    return kit.comparison(*figures), reached(coat)


def reached(coat: Coat):
    """What one depth comes to in every word, at four places of the jar, and what of the light comes back at every depth."""
    glaze = GLAZES["Celadon"]
    places = {"Lip": coat.at(0.872), "Belly": coat.at(0.45), "Roll": float(coat.depth[coat.grid.outside].max(0).mean()),
              "Wiped foot": coat.at(0.015)}

    def line(name, word, of):
        return (name, text(word, classes="code"), *(of(depth) for depth in places.values()))
    rows = [line("How deep, in millimetres", "", lambda depth: f"{depth:.2f}"),
            line("Colour", "color_texture", lambda depth: box(width=70, height=14, background=solid_of(glaze, depth), align_self="flex-end")),
            line("How much coat", "clearcoat_texture", lambda depth: f"{np.clip((depth - 0.015) / 0.075, 0, 1):.0f}"),
            line("Which way the coat faces: how wide a pane is", "clearcoat_normal_texture",
                 lambda depth: f"{pane(depth, 0.13) / MILLIMETRE:.0f} mm" if depth > 0.06 else "none"),
            line("What a stain leaves in it", "color_texture", lambda depth: "a net" if depth > 0.06 else "none"),
            line("Outline: how far out", "the mesh", lambda depth: f"{depth:.2f}")]
    back = {name: [(depth, 100 * comes_back(glaze, depth)[at]) for depth in np.linspace(0, 4, 60)]
            for at, name in enumerate(("red", "green", "blue"))}
    return kit.columns(
        kit.table(rows, heads=("One depth reaches", "said as", *places), left=(1,)),
        column(label("What comes back, in per cent", "by how deep it is"),
               kit.chart(back, x=(0, 4), y=(0, 80), marked="green", names_at={"red": 0.75, "green": 1.4, "blue": 0.12},
                         x_ticks={0: "0", 1: "1", 2: "2", 3: "3", 4: "4 mm"}, y_ticks=[0, 40, 80], height=150, y_margin=30),
               box(height=14, margin_right=30, background=strip_of(glaze, longest=4)), gap=9),
        spans=(8, 4))


SWATCH = """
fn shade(uv: vec2<f32>) -> vec4<f32> { return sample(input0, vec2<f32>(params.at, 0.5)); }
"""


def solid_of(glaze: Glaze, depth: float, clay: str = PORCELAIN, air: str = REDUCTION):
    """The one colour that a glaze has where it is so deep."""
    return shader(SWATCH, strip_of(glaze, clay, air, 6), at=min(depth / 6, 1))


# How it runs.

MINUTES = (0, 3, 8, 45)


def running():
    each, times = 213, tuple(map(float, MINUTES))
    coats = [fired(LITTLE_JAR, 0.7, minutes, times=times, uneven=0.4, seed=5) for minutes in times]
    glaze = GLAZES["Honey"]
    figures = []
    for minutes, coat in zip(MINUTES, coats):
        def make(coat=coat, **placed):
            return [glazed(coat, glaze, STONEWARE, OXIDATION, **placed), *poured(coat, glaze, STONEWARE, OXIDATION)]
        figures.append(kit.figure(
            column(shelf([(LITTLE_JAR, make)], each, 244, each=1.0), canvas(cuts.half(coat, 1.0, puddle=max((reach for *_, reach in landed(coat)), default=0)), height=190), gap=10),
            label=f"{minutes} minutes" if minutes else "Laid on",
            caption=("Dipped: as thick everywhere as the bucket and the hand made it.", "The lip is bare first. What left it is on its way down.",
                     "A roll stands over the bare foot, as much of it as will hang there.",
                     "It could hold no more. Fingers went down over the foot and stuck the jar to the shelf.")[MINUTES.index(minutes)]))
    heights = (("Lip", 0.872), ("Shoulder", 0.70), ("Belly", 0.45))
    rows = [(name, *(f"{coat.at(height):.2f}" for coat in coats)) for name, height in heights]
    rows += [("The roll over the foot, at its deepest", *(f"{coat.depth[coat.grid.outside].mean(1).max():.2f}" for coat in coats)),
             ("The pool on the floor inside, in its middle", *(f"{coat.depth[0].mean():.2f}" for coat in coats)),
             ("How far over the shelf it stops", *(f"{lowest(coat):.0f}" for coat in coats))]
    return kit.columns(
        column(kit.comparison(*figures, gap=16),
               text("The cuts have their glaze four times too deep, and their clay as it is. What has run is worked out for every place by "
                    "itself, and what leaves one comes to the next, so none is made and none is lost. A pool inside lies level. A roll is "
                    "no deeper than 2.7 mm and holds so much and no more; what is over goes down in fingers at even distances, "
                    "each as far as there is glaze for.", classes="caption"), gap=10),
        column(kit.numeral("8×", caption="Twice as thick runs eight times as much. So a thin glaze stands still for an hour, and one laid on "
                                          "with a heavy hand is on the shelf."),
               kit.table(rows, heads=("Millimetres deep, after", *(f"{minutes} min" for minutes in MINUTES))),
               kit.listing(kit.source(moved), marked=("depth", "3"), font_size=10.5), gap=14),
        spans=(8, 4))


def lowest(coat: Coat) -> float:
    """How many millimetres over the shelf the lowest of a glaze is, on the outside of a pot."""
    grid = coat.grid
    return float(grid.line[grid.outside & (coat.depth.max(1) > 0.15), 1].min()) / MILLIMETRE


def landed(coat: Coat) -> list[tuple[float, float, float]]:
    """Where a finger came down on the shelf, and how far round it what it brought has spread: a lens of glaze, two millimetres high."""
    foot = float(coat.grid.line[coat.grid.line[:, 1] < 0.02, 0].max())
    return [(*((around, foot) if coat.form.width else (foot * sin(around), foot * cos(around))), sqrt(volume / (2 / 3 * pi * 2 * MILLIMETRE)))
            for around, volume in coat.spilt]


def poured(coat: Coat, glaze: Glaze, clay: str, air: str) -> list:
    thick = material(color_texture=texture(solid_of(glaze, 2.2, clay, air), 8, 8), roughness=0.9, clearcoat=1,
                     clearcoat_roughness=glaze.gloss)
    return [sphere(1, scale=(reach, 2 * MILLIMETRE, reach), position=(x, 0, z), material=thick) for x, z, reach in landed(coat)]


# Any glaze on any form.

FORMS = {"Tile, carved": TILE, "Tile, stepped": STEPS, "Bowl": BOWL, "Cup": CUP, "Bottle": BOTTLE, "Jar": LITTLE_JAR}
ASIDE, HIGH_EACH = 210, 164
NAMES = list(GLAZES)[:8]


def scale_of(glaze: Glaze, clay: str, air: str, wide: float):
    """All the colours of a glaze, from none of it to three millimetres."""
    return column(box(height=18, width=wide, background=strip_of(glaze, clay, air)),
                  row(*(text(words, classes="caption") for words in ("0", "1", "2", "3 mm")), justify_content="space-between", width=wide), gap=2)


UNITS = {"iron": " %", "copper": " %", "cobalt": " %", "titanium": " %", "zinc": " %", "milk": "/mm", "grains": "/mm", "lost": " mm", "rust": "",
         "streaks": "", "gloss": ""}


def in_words(glaze: Glaze) -> str:
    """Every part of a recipe that there is any of. A space in a part is one that no line is broken at."""
    return "  ".join(f"{word}\u00a0{getattr(glaze, word):g}{unit}".replace(" ", "\u00a0") for word, unit in UNITS.items() if getattr(glaze, word))


def told_once(form: Form):
    """The library's own glass for it: a shell of glass on bare clay, with one thickness for the whole of the body."""
    bare = fired(form, 0.02, 0, fine=SMALL)
    shell = replace(bare, depth=bare.depth + 0.6)
    glass = material(transmission=1, roughness=0, ior=1.5, thickness=0.006 / sized(form), attenuation_color="#6fae95",
                     attenuation_distance=0.006)
    return form, lambda **placed: [model(body(bare), material=material(PORCELAIN, roughness=0.9), **placed),
                                   model(body(shell), material=glass, cast_shadow=False, **placed)]


def crossing():
    wide = WIDE - ASIDE

    def line(pieces):
        return shelf(pieces, wide, HIGH_EACH, each=1.18, size=sized)

    def headed(name):
        how, glaze = FIRED[name], GLAZES[name]
        return column(label(name), text(in_words(glaze), classes="code"), scale_of(glaze, how.clay, how.air, ASIDE - 26),
                      text(f"{how.coat:g} mm, {how.minutes:g} min, {how.air}", classes="caption"),
                      width=ASIDE, flex_shrink=0, justify_content="center", padding_right=14, gap=5)
    return column(
        row(box(width=ASIDE), *(text(name, classes="label", flex="1 1 0", text_align="center") for name in FORMS)),
        *(row(headed(name), line([ware(form, name) for form in FORMS.values()])) for name in NAMES),
        row(column(label("The library's glass"), text("transmission=1, thickness=0.006", classes="code"),
                   text("A shell of glass on the clay. It has one thickness for a whole body, so there is one colour from the lip to the foot.",
                        classes="caption"), width=ASIDE, flex_shrink=0, padding_right=22, justify_content="center", gap=5),
            line([told_once(form) for form in FORMS.values()]), margin_top=12),
        text("So that all have room, the tiles are drawn at " f"{SIZES[TILE]:g} of the size of the bowl and the cup, the bottle at "
             f"{SIZES[BOTTLE]:g} and the jar at {SIZES[LITTLE_JAR]:g}. Their glaze and the window in it are finer by as much. In a recipe, milk and "
             "grains are what a millimetre sends back, lost is how deep the copper has left it, streaks how unevenly it was stirred and gloss how "
             "rough it cooled.", classes="caption", margin_left=ASIDE, margin_top=6),
        gap=3)


# The kiln's air, and the clay.

def air_and_clay():
    recipes = {"Iron 1.4 %": (Glaze(iron=1.4, milk=0.2, grains=0.1), 0.85), "Iron 8 %": (GLAZES["Iron black"]._replace(iron=8), 0.8),
               "Copper 0.55 %": (GLAZES["Oxblood"], 0.85)}
    airs = {"Reduction": REDUCTION, "Oxidation": OXIDATION}
    clays = {"Porcelain": PORCELAIN, "Stoneware": STONEWARE, "Red clay": RED, "Black clay": BLACK}

    def rows(names, lines, aside, wide, high):
        return column(row(box(width=aside), *(text(name, classes="label", flex="1 1 0", text_align="center") for name in names)),
                      *(row(column(label(name), text(words, classes="caption"), width=aside, justify_content="center", padding_right=10, gap=3),
                            shelf(pieces, wide, high, each=1.0)) for name, words, pieces in lines), gap=3)
    airs_ = rows(airs, [(name, "Celadon, or honey" if at == 0 else "Black, or brown" if at == 1 else "Oxblood, or green",
                         [ware(CUP, "Celadon", glaze=glaze, coat=coat, air=air, clay=PORCELAIN) for air in airs.values()])
                        for at, (name, (glaze, coat)) in enumerate(recipes.items())], 130, 416, 162)
    clays_ = rows(clays, [(name, words, [ware(CUP, name, clay=clay, coat=0.9) for clay in clays.values()])
                          for name, words in (("Clear", "The clay itself, but darker: under glass it looks wet."),
                                              ("Celadon", "Green only where there is white to send it back."),
                                              ("Jun", "Milk hides the clay but at the lip."))], 130, 664, 162)
    return row(column(airs_, text("The same bucket in two kilns. With little air the fire takes oxygen out of the glaze. Iron then takes up red "
                                  "and not blue, and copper parts into specks far smaller than a wave of light, which are red.",
                             classes="caption"), gap=9, width=546),
               column(clays_, text("One word changed: what lies under the glass.", classes="caption"), gap=9, width=794), gap=20)


# One firing.

def firing():
    hour = kiln.hour_of(use_time())
    heat = computed(lambda: kiln.heat(hour()))
    curve = kit.chart(list(kiln.HEAT.items()), x=(0, 24), y=(0, 1400), at=hour, marked=True,
                      x_ticks={**{at: f"{at:g}" for at in (0, 6, 12, 18)}, 24: "24 hours"}, y_ticks=[0, 573, 1080, 1280], height=190, y_margin=34)
    wide = 900
    shown = shelf(kiln.cups(), wide, 178, each=1.0)
    said = row(*(column(label(name, f"{at:g} h", f"{kiln.heat(at):,.0f}°"), text(why, classes="caption"), flex="1 1 0", gap=3, padding_right=12)
                 for at, name, why in kiln.SAID))
    live = shelf([kiln.live(hour)], 440, 330, each=1.12)
    name = computed(lambda: kiln.said_at(hour())[0])
    return row(column(curve, canvas(cuts.hours(tuple(at for at, *_ in kiln.SAID), 24, 34), height=30), shown, said, width=wide, gap=8),
               column(live, row(kit.numeral(computed(lambda: f"{heat():,.0f}"), "°C", font_size=84), align_items="flex-end"),
                      text(computed(lambda: f"{name()}, after {hour():.1f} hours"), classes="label"),
                      text(computed(lambda: kiln.said_at(hour())[1]), classes="caption"), width=440, gap=8), gap=20)


# What cracks it.

FLAT = Form(TILE.outline, bare=0.05, width=0.78)


def cracking():
    coat = fired(FLAT, 0.9, 2, uneven=0.2)
    lines = cracks(coat, 0.13, seed=6)
    met = joints(coat, lines)
    whole, celadon, each = drawn(coat, lines), GLAZES["Celadon"], (WIDE - 4 * 20) // 5
    high = 236
    ramp = np.interp(np.linspace(0, 1, coat.depth.shape[1]), (0.06, 0.94), (0.05, 2.6))[None].astype(np.float32)
    wedge = replace(coat, depth=ramp * (coat.depth > 0.05))
    square = sum(abs(joint.square) < 20 for joint in met)

    def tile(coat, net):
        return shelf([(FLAT, lambda **placed: glazed(coat, celadon, PORCELAIN, net=net, **placed))], each, high, each=0.94)
    net = cracks(wedge, 0.14, seed=3)
    figures = [
        kit.figure(canvas(cuts.tension, height=high), label="The pull", caption="One part in a million more for each degree, over 600 degrees, is "
                   "0.06 %. That is about as far as a glass can be stretched."),
        kit.figure(tile(coat, opened(whole, 0.09)), label="The first cracks", caption=f"The whole tile is stretched, so each runs on until it comes "
                   f"to an edge or to another. {sum(line.early for line in lines)} of {len(lines)}."),
        kit.figure(tile(coat, whole), label="And the later ones", caption="Each opens in the middle of the largest pane that is left, and "
                   "crosses it by the shorter way. A pane has " f"{sides(lines):.1f} sides, one with another."),
        kit.figure(canvas(cuts.net_of(lines, met, (0.5, 0.72), 0.42, (FLAT.width, FLAT.length)), height=high), label="Where they meet",
                   caption=f"Along a crack there is no pull left, so a later one turns to it and ends square. Of {len(met)} joints {square} are "
                   "within 20° of square, and have a box here. Three cells meet at 120°."),
        kit.figure(tile(wedge, drawn(wedge, net)), label="On a wedge of glaze", caption=f"From nothing at the left to 2.6 mm at the right. The "
                   f"deeper it is the wider the pane: {pane(0.3, 0.14) / MILLIMETRE:.0f} mm at the one side, and "
                   f"{pane(2.2, 0.14) / MILLIMETRE:.0f} mm at the other."),
    ]
    cup = fired(CUP, 0.85, 4.5, uneven=0.3)
    fits = [("Squeezed too hard", "It shrinks less than its clay, and flakes off at an edge.", shivered(cup), None),
            ("Squeezed a little", "Sound. This is what a potter wants of a cup.", cup, None),
            ("Stretched a little", "A wide net, that may open a year later.", cup, 0.26),
            ("Stretched", "Crackle, which is sought.", cup, 0.13),
            ("Stretched hard", "A fine net. It lets water through.", cup, 0.07)]
    pieces = [(CUP, lambda coat=coat, apart=apart, **placed: glazed(coat, celadon, "#d3c4ab", **(crackle(coat, apart) if apart else {}), **placed))
              for *_, coat, apart in fits]
    return column(kit.comparison(*figures), shelf(pieces, WIDE, 200, each=1.2),
                  row(*(column(label(name), text(why, classes="caption"), flex="1 1 0", gap=3, padding_right=20) for name, why, *_ in fits)), gap=14)


# What goes wrong.

ACROSS, NEAR = 0.2, 0.0005                      # 25 mm, and how much of it one point of the picture shows
HIGH_FOOT = Form(TILE.outline, bare=0.25, width=0.8)     # a slab that was wiped far up, as a pot is whose glaze is known to run
RAKING = {"Window": LightPanel("-62deg", "26deg", 5, 1.4, 1.8, "#fff8ee", 7400), "Strip": PANELS["Strip"]}


def flaws():
    each, high, fine = (WIDE - 5 * 20) // 6, 206, (900, 900)

    def near(make, form=PIECE, up=0.14, across=ACROSS, ink=cuts.PAPER):
        seen = shelf([(form, make)], each, high, each=across, up=up, lean=20, panels=RAKING)
        return box(seen, canvas(cuts.scale(5, across, ink), position="absolute", left=0, top=0, width=each, height=high), position="relative",
                   width=each, height=high)
    plain = fired(PIECE, 0.9, 1.5, uneven=0.25, fine=fine)
    pin = pitted(plain, 0.012, 0.55, seed=11)
    islands = crawled(fired(PIECE, 1.1, 0.5, uneven=0.1, fine=fine), 0.105, -0.001, seed=6, everywhere=True)
    blisters = pitted(pitted(plain, 0.024, 0.75, seed=4, whole=True), 0.013, 0.12, seed=12)
    over = fired(HIGH_FOOT, 1.0, 3.5, uneven=0.6, seed=5, fine=(1200, 1200))
    dots, discs_ = spots(fired(PIECE, 0.9, 0.3, uneven=0.25, fine=fine), 0.02, amount=0.85), crystals(plain, count=11, size=0.075, seed=3)
    middle = 0.64                               # how far down the outline the middle of the picture is

    def cut(coat, **said):
        return cuts.close(coat, **{"down": middle, "across": ACROSS} | said)
    figures = [
        ("Pinhole", "A bubble that broke too late to heal: a bare floor, and a lip round it.",
         near(lambda **placed: glazed(pin, GLAZES["Celadon"], "#d9c3a4", pixel=NEAR, **placed)), cut(pin)),
        ("Crawl", "A raw coat that cracked as it dried, and when it melted drew back from each crack to a fat edge.",
         near(lambda **placed: glazed(islands, GLAZES["Shino"], "#b98a68", OXIDATION, grained=4, pixel=NEAR, **placed), ink=cuts.INK), cut(islands)),
        ("Blister", "It was too stiff, or fired too fast. The bubbles rose, and most did not break.",
         near(lambda **placed: glazed(blisters, GLAZES["Honey"], STONEWARE, OXIDATION, pixel=NEAR, **placed)), cut(blisters, bubbles=1)),
        ("Run", "Laid on too thick. What the roll could not hold went down in fingers, each led by a bead. The cut goes down one of them.",
         near(lambda **placed: [glazed(over, GLAZES["Oxblood"], PORCELAIN, pixel=2 * NEAR, **placed), *poured(over, GLAZES["Oxblood"], PORCELAIN, REDUCTION)],
              HIGH_FOOT, 0.15, 0.36), cut(over, down=foot_of(over), across=0.36, along=True)),
        ("Oil spot", "Sought, and only with air to spare: the bubbles are oxygen that the iron itself lets go near the top, and each brings iron up.",
         near(lambda **placed: glazed(plain, GLAZES["Iron black"], "#6b5546", OXIDATION, event=picture(dots), **SILVER, **placed)),
         cut(plain, bubbles=0.4, grains=dots[..., 0])),
        ("Crystals that met", "Sought. Two discs grew alike, so they stopped on a straight line between their seeds.",
         near(lambda **placed: glazed(plain, GLAZES["Crystal"], PORCELAIN, OXIDATION, event=grown(picture(discs_), 3.9), **CRYSTAL, **placed)),
         cut(plain, grains=(discs_[..., 0] * LONGEST < 3.9).astype(np.float32))),
    ]
    return kit.comparison(*(column(label(name), seen, canvas(under, height=84), text(why, classes="caption"), gap=8)
                            for name, why, seen, under in figures))


def foot_of(coat: Coat) -> float:
    """How far down its outline a pot is a finger's breadth over the shelf."""
    grid = coat.grid
    rows = np.flatnonzero(grid.outside & (grid.line[:, 1] < 0.17))
    return float(rows[0] / (len(grid.line) - 1))


# One number at a time.

DIALS: list[tuple[str, str, tuple, tuple, Callable]] = [
    ("coat", "Millimetres of it. One recipe from white to dark.", (0.1, 0.3, 0.6, 1, 1.6, 2.6), ("wash", "", "", "dipped", "twice", ""),
     lambda value: ware(CUP, "Celadon", coat=value, minutes=1.5)),
    ("iron", "Per cent of it, in a kiln short of air. Past some nine no glass holds it all, and the rest comes out on the face as it cools.", (0.5, 1, 2, 4, 8, 12),
     ("blue-white", "celadon", "", "bottle green", "black", "rust"),
     lambda value: ware(CUP, "Celadon", glaze=Glaze(iron=value, grains=0.12, milk=0.05))),
    ("minutes", "At the top. Bubbles come up where they did, and the face slides past: a spot is as long as it slid.", (0.3, 1.5, 4, 8, 16, 32),
     ("oil spot", "", "", "hare's fur", "", ""),
     lambda value: ware(CUP, "Iron black", coat=0.85, minutes=value)),
    ("milk", "Droplets that part from the melt. There is no blue in it.", (0, 0.3, 0.8, 1.6, 3, 6), ("clear", "", "", "", "Jun", ""),
     lambda value: ware(CUP, "Jun", glaze=GLAZES["Jun"]._replace(milk=value))),
    ("hold", "Hours near 1,080 °C on the way down.", (0.3, 1, 1.8, 2.6, 3.6, 5), ("none yet", "", "", "", "they meet", ""),
     lambda value: ware(CUP, "Crystal", comes=lambda coat, glaze: discs(coat, glaze, value))),
    ("gloss", "How rough its face cooled. Left slowly, it fills with crystals too fine to see.", (0.02, 0.08, 0.18, 0.32, 0.5, 0.75),
     ("fast: glass", "", "", "satin", "", "slow: matt"),
     lambda value: ware(LITTLE_JAR, "Celadon", glaze=GLAZES["Celadon"]._replace(gloss=value))),
]


def dials():
    wide = 900 - 150

    def dial(word, remark, values, names, make):
        return row(column(text(word, classes="label"), text(remark, classes="caption"), width=150, flex_shrink=0, padding_right=14, gap=4),
                   column(shelf([make(value) for value in values], wide, 132, each=1.0, size=lambda form: 0.74 if form is LITTLE_JAR else 1.0),
                          row(*(text(span(f"{value:g}", font_weight=700, color=kit.PALETTE.foreground), f"  {name}", classes="caption", flex="1 1 0",
                                     text_align="center") for value, name in zip(values, names))), gap=5))
    return [dial(*each) for each in DIALS]


# The light.

CLOTH = "fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4<f32>(vec3<f32>(0.955), 1.0); }"


def lighting():
    each = 210
    pots = [ware(BOTTLE, "Oxblood"), ware(LITTLE_JAR, "Celadon")]

    def finished(**said):
        return [ware(BOTTLE, "Oxblood", **said), ware(LITTLE_JAR, "Celadon", **said)]
    # White over, round and under: a studio's room has a floor, which is darker than its walls, and glass shows where the two meet.
    tent = environment(texture(shader(CLOTH), 64, 32), intensity=1700)
    bulb = point_light((-2.6, 3.6, 3.2), intensity=lumens(3400, 5.5), radius=0.02, range=14, shadows=True)
    views = [
        ("A window, a strip, dark between", "How a museum does it. The edge of the window says glass, and how it bends says form.", pots, {}),
        ("The window alone", "The far side of each is lost in the dark.", pots, {"panels": {"Window": PANELS["Window"]}}),
        ("A bare bulb", "A point. It says glossy, and nothing about the form.", pots, {"lamps": bulb}),
        ("A white tent", "There is nothing to mirror that has an edge, and the glass is gone.", pots, {"lamps": None, "environment": tent, "wall": "#c4c2bd"}),
        ("The colour alone", "As through crossed polarisers. This is what was worked out from the depth.",
         finished(shine=0, finish={"specular": 0}), {}),
        ("The shine alone", "As on black glass. This is what the coat has of it.", finished(finish={"color": "black"}), {}),
    ]
    return kit.comparison(*(kit.figure(shelf(pieces, each, 190, each=0.78, size=lambda form: {BOTTLE: 0.69, LITTLE_JAR: 0.84}[form], **said),
                                       label=name, caption=why) for name, why, pieces, said in views), columns=2)


def left_out():
    return column(
        text("What is not shown", classes="label"),
        text("Colour is deeper on a slant, up to a third more of the way through at the edge of a pot. Here it goes by the depth alone. Pots are not "
             "mirrored in one another or in the paper. The melt is of one stiffness from the lip to a centimetre over the foot, and no hotter on one "
             "side. What each metal takes of light was fitted by eye to photographs of pots, and not measured. The jar on the table is as large as "
             "the bowls beside it, and should be four times that. The needles of a crystal are a drawing of light and dark, and do not flash as it "
             "turns. The cup in the kiln has one outline all through its firing, and what glows round it in the kiln is left out.", classes="caption"), gap=8)


LOOK = [kit.STYLESHEET, rule(".code", font_size=10.5, overflow_wrap="anywhere")]


@sketch(size=(1440, 7160), capture_at=3, pixel_ratio=2)
def ceramic_glaze():
    return kit.stage(
        bench(),
        kit.section("One jar, a layer at a time", *layers(),
                    note="One depth is worked out for every place, and every word of the material is read from it."),
        kit.section("How it runs", running(), note="The same jar out of the same bucket, taken from the kiln after so many minutes at the top."),
        kit.section("Any glaze on any form", crossing(), note="A row is one glaze and a column one form. Beside its name is its recipe, and "
                    "its colour by how deep it is. Spots, discs and ash come out of the melt, and are not on that scale."),
        kit.section("The kiln's air, and the clay", air_and_clay(),
                    note="One recipe across each row. Neither the air nor the clay is any part of it."),
        kit.section("One firing", firing(), note="Twenty-four hours in sixteen seconds. The six cups have been drawn out and are cold; the one at the "
                    "right is as hot as it says, and gives out light of its own."),
        kit.section("What cracks it", cracking(), note="A glaze that shrinks more than its clay is stretched as it cools. Cells would be the wrong "
                    "drawing for cracks, and are the right one for crystals."),
        kit.section("What goes wrong, and what of it is sought", flaws(),
                    note="An inch or so of each, in light from the side. Under it is a cut, with the glaze half as deep again as it is."),
        kit.columns(
            kit.section("One number at a time", *dials(), note="Everything else in a row stays as it was."),
            column(kit.section("How it is lit", lighting(), note="One bottle and one jar."), left_out(), gap=20),
            spans=(8, 4)),
        title="Ceramic glaze",
        subtitle="A layer of glass on clay. How deep it lies, what is in it and what the fire did are all that is said; "
                 "colour, shine and cracks follow.",
        stylesheet=LOOK)
