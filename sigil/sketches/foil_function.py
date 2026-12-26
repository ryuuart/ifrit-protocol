"""Gold foil on paper, and nine other finishes of a printer and a gilder, each a few numbers of one material.

A hot die presses a film of metal off its carrier. It lies a hair under the sheet with a
crisp edge, stays off the valleys of a rough grain, and shows faint streaks where the
carrier was pulled away. Leaf is laid in squares over a raised red ground, and is
creased and soft until a stone has rubbed it to a mirror. A die and its counter push the
sheet itself up or down. Varnish is a film with a gloss of its own. The bronze of an ink
is flakes in a varnish, which never mirror. The paper is what makes any of them seen.

``sigil.finishing`` makes one material of all of it: one drawing of a die, one of the grain,
and for each property a drawing in which the die is filled with the amount its finish has there.
The table on the sheet is read from those finishes.

EDIT THESE FIRST
  card(): what is stamped on the large sheet, and with what.
  sheet(..., stock=): the paper it is stamped on, whose ``tooth`` is where foil breaks.
  lamp_at(), sheet_at(): where the lamp stands, and how the sheet is turned before it.
"""

from collections.abc import Callable
from dataclasses import replace
from math import atan, cos, degrees, pi, radians, sin, tau

from sigil import Gradient, Graphics, Path, kit, paths, sketch, use_time
from sigil.elements import box, canvas, grid, image, rule, text
from sigil.finishing import (
    BLIND_EMBOSS, BURNISHED_LEAF, CLAY, COTTON, DEBOSS, FILMED_FOIL, FOIL, INK, LAID, MATT_LEAF, METALLIC_INK, RAISED_FOIL,
    SMOOTH, VARNISH, Finish, Stock, sheet,
)
from sigil.signals import Readable, computed
from sigil.text import layout
from sigil.world import camera, directional_light, environment, lumens, material, plane, rect_light, scene

GOLD = "#ffd679"
NIGHT = "#15171f"  # the ink of the dark half


@sketch(size=(1440, 2220), capture_at=0.45)
def foil():
    time = use_time()
    return page(computed(lambda: lamp_at(time())), computed(lambda: sheet_at(time())))


def lamp_at(seconds: float) -> float:
    """How far round to the right the lamp before the sheet stands, in radians."""
    return radians(32) * sin(0.4 * seconds)


def sheet_at(seconds: float) -> float:
    """How far to the right the sheet is turned, as a hand turns foil to see it flash."""
    return radians(5.5) * sin(0.9 * seconds)


IMPORTS = """from math import cos, sin
from sigil import Graphics, kit, sketch, use_time
from sigil.finishing import FOIL, sheet
from sigil.signals import computed
from sigil.world import camera, lumens, plane, rect_light
"""


def gilt():
    title = Graphics(440, 110)
    title.text("Gold foil", 22, 82, font_family="Didot", font_size=92)
    time = use_time()
    turn = computed(lambda: 0.56 * sin(0.4 * time()))
    lamp = rect_light(computed(lambda: (4 * sin(turn()), 0, 4 * cos(turn()))),
                      width=1.6, height=4,
                      intensity=lumens(900, 4, width=1.6, height=4))
    return kit.studio(plane(4.4, 1.1, material=sheet((title, FOIL))), lamp,
                      camera((0, 0, 4), fov=0.273))


FINISHES = {
    "Ink": INK, "Metallic ink": METALLIC_INK, "Foil": FOIL, "Foil, raised": RAISED_FOIL, "Leaf, matt": MATT_LEAF,
    "Leaf, burnished": BURNISHED_LEAF, "Varnish": VARNISH, "Blind emboss": BLIND_EMBOSS, "Deboss": DEBOSS,
    "Foil with a film": FILMED_FOIL,
}


# The die: a sun, cut once. Its middle and its rays are apart, for they may be finished apart.


def heart(x: float, y: float, radius: float) -> Path:
    return Path.circle(x, y, 0.44 * radius)


def around(x: float, y: float, radius: float, turned: float) -> Callable[[float, float], tuple[float, float]]:
    """Places on a ray of the sun: so many of its radii out, and so many aside."""
    across, down = cos(turned), sin(turned)
    return lambda out, aside: (x + radius * (out * across - aside * down), y + radius * (out * down + aside * across))


def rays(x: float, y: float, radius: float) -> Path:
    cut = Path()
    for ray in range(24):
        at = around(x, y, radius, tau * ray / 24)
        if ray % 3 == 0:
            cut.extend(Path.polygon([at(0.52, 0.04), at(1, 0.003), at(1, -0.003), at(0.52, -0.04)]))
        else:
            cut.extend(Path.polygon([at(0.55, 0.01), at(0.82, 0.01), at(0.82, -0.01), at(0.55, -0.01)]))
            cut.extend(Path.circle(*at(0.88, 0), 0.024 * radius))
    return cut


def petals(x: float, y: float, radius: float) -> Path:
    cut = Path()
    for petal in range(24):
        at, leaf = around(x, y, radius, tau * (petal + 0.5) / 24), Path()
        leaf.move_to(*at(0.95, 0))
        leaf.quadratic_curve_to(*at(1.06, 0.105), *at(1.19, 0))
        leaf.quadratic_curve_to(*at(1.06, -0.105), *at(0.95, 0))
        leaf.close()
        cut.extend(leaf)
    return cut


def word(said: str, middle: float, line: float) -> Path:
    letters = layout(said, font_family="Didot", font_size=58, font_weight=700, letter_spacing=14)
    return letters.outline().transformed((1, 0, 0, 1, middle + 7 - letters.width / 2, line - letters.lines[0].baseline))


def sun(x: float, y: float, radius: float, finish: Finish, leaf: float = 24, seed: int = 0) -> list[tuple[Path, Finish]]:
    """The whole die in one finish. Leaf is laid on its heart alone, for a ray is narrower than a tear."""
    laid = replace(finish, leaf=leaf, seed=seed) if finish.leaf else finish
    return [(heart(x, y, radius), laid), (rays(x, y, radius), replace(finish, leaf=None))]


# The light: a tall lamp that goes to and fro, one low at the left for the grain, and a room for metal to mirror.


def light(away: float, turn: Readable[float] | float, shadows: bool = False):
    turned = turn if callable(turn) else lambda: turn
    return (
        rect_light(computed(lambda: (away * sin(turned()), 0.1 * away, away * cos(turned()))), (0, 0, 0),
                   width=0.3 * away, height=0.9 * away, intensity=lumens(470, away, width=0.3 * away, height=0.9 * away)),
        directional_light((1, -0.75, -0.62), intensity=3100, angular_size="4deg", shadows=shadows),
    )


def lit(made_of, wide: float, high: float, turn, held, close: float = 1.0):
    """A sheet seen from so far that every part of it is seen, lit and turned alike, so that finishes are compared."""
    across, down = wide * close / 100, high * close / 100
    turned = held if callable(held) else lambda: held
    # A sheet that is turned is seen narrower, so it is a little larger than what is seen.
    sheet_of = plane(across, down, material=made_of, scale=1.013, rotation=computed(lambda: (0, turned(), 0)))
    return scene(sheet_of, *light(60, turn), camera((0, 0, 20), orthographic=down), environment=ROOM, tonemap="neutral",
                 samples=4 if callable(turn) else 16,  # each place looked at is lit, and one that moves is lit in every frame
                 width=wide * close, height=high * close)


def held_up(made_of, wide: float, high: float, turn: Readable[float], held: Readable[float]):
    """A card in the hand, near enough to see each part of it from another side, over the table its shadow falls on."""
    away, margin = 11, 0.49
    return scene(
        plane(wide / 100, high / 100, material=made_of, rotation=computed(lambda: (0.02, held(), 0)), receive_shadow=False),
        plane(24, 18, position=(0, 0, -0.75), material=material("#cfc9bb", roughness=1, specular=0)),
        *light(8.3, turn, shadows=True), camera((0, 0, away), fov=2 * atan((high / 200 + margin) / away)),
        environment=ROOM, tonemap="neutral", width=WELL[0], height=WELL[1])


def room():
    """Behind the one who looks, where a sheet faces: a pale wall over a dark floor, and what stands before it."""
    pen = Graphics(1024, 512)
    pen.no_stroke()
    pen.fill(Gradient.linear(0, 0, 0, 512, [("#e6e0d4", 0), ("#8a8072", 0.42), ("#4a4137", 0.56), ("#241e18", 1)]))
    pen.rect(0, 0, 1024, 512)
    for middle in (0, 1024):  # the two edges of a panorama are one place, straight behind
        pen.fill(Gradient.linear(0, 170, 0, 340, [("#e6dac4", 0), ("#b3a284", 0.4), ("#7f6d52", 0.62), ("#2e251c", 1)]))
        pen.rect(middle - 100, 140, 200, 210)
        with pen.layer(blur=4):  # windows, each with the dark of its frame
            for left, wide in ((-92, 22), (-50, 24), (8, 32), (66, 22)):
                pen.fill("#3a2e22")
                pen.rect(middle + left - 7, 140, wide + 14, 170)
                pen.fill("#fffaf0")
                pen.rect(middle + left, 140, wide, 170)
    pen.fill("white")
    pen.rect(420, 70, 180, 110)
    return environment(pen, intensity=1150)


ROOM = room()


# What is stamped on the large sheet.

WIDE, HIGH = 900, 590
WELL = (900, 648)  # what is seen of the table it is held over, in units of the page
DARK = 560         # where the ink begins


def card() -> list[tuple[Path, Finish]]:
    middle, moon = (281, 246, 166), (731, 246)
    night, orbits, points = Path.rect(DARK, 0, WIDE - DARK, HIGH), Path(), Path()
    for radius in range(20, 460, 26):
        orbits.extend(paths.subtract(Path.circle(*moon, radius + 6.5), Path.circle(*moon, radius - 6.5)))
    for step in range(36):
        points.extend(Path.circle(*around(*middle, tau * step / 36)(0.38, 0), 1.8))
    crescent = paths.subtract(Path.circle(*moon, 96), Path.circle(moon[0] + 37, moon[1] - 14, 78))
    border = paths.union(*(paths.subtract(Path.rect(near, near, WIDE - 2 * near, HIGH - 2 * near),
                                          Path.rect(far, far, WIDE - 2 * far, HIGH - 2 * far)) for near, far in ((22, 27), (33, 34.8))))
    lettered = replace(FOIL, reach=0.16, bowed=0.12)  # small work is pressed harder, and little of it breaks
    return [
        (night, replace(INK, color=NIGHT)),
        (paths.intersect(orbits, Path.rect(DARK, 44, WIDE - DARK - 44, HIGH - 88)), VARNISH),
        (petals(*middle), BLIND_EMBOSS), (border, lettered), (rays(*middle), FOIL),
        (heart(*middle), replace(BURNISHED_LEAF, leaf=62, seed=3)), (points, replace(BURNISHED_LEAF, leaf=None, struck=-1.6)),
        (crescent, FILMED_FOIL),
        (word("SOL", middle[0], 530), lettered), (word("LUNA", moon[0], 530), replace(lettered, color="#f4f4f6")),
    ]


def strip() -> list[tuple[Path, Finish]]:
    """The one die under every finish, each in a column of the table."""
    stamps = []
    for place, finish in enumerate(FINISHES.values()):
        middle = CELL * (place + 0.5)
        if finish.clearcoat:  # varnish is laid over the sheet and over ink, for it shows best on what is dark
            stamps.append((Path.rect(middle, 4, 0.5 * CELL - 4, 124), replace(INK, color=NIGHT)))
        stamps += sun(middle, 66, 0.46 * min(CELL, 122), finish, leaf=27, seed=place)
    return stamps


# The page around it: nothing below is needed for the sheet.

CELL = 1210 / len(FINISHES)  # how wide a column of the table is
STILL = radians(17), radians(4)  # where the lamp and the sheet are held for the figures


def grey(share: float) -> str:
    light = 255 * min(max(share, 0), 1)
    return f"rgb({light:.2f} {light:.2f} {light:.2f})"


def level(units: float) -> str:
    """A height over the sheet, which is a middle grey, white being 4 units up."""
    return grey(0.5 + units / 8)


def running(first: float, last: float, down: int = 0):
    """A grey that runs across what it fills, or across and down it."""
    def over(shape: Path):
        left, top, wide, high = shape.bounds()
        return Gradient.linear(left, top, left + wide, top + down * high, [(grey(first), 0), (grey(last), 1)])

    return over


def signed(units: float) -> str:
    return f"{units:+g}".replace("-", "−")


def nothing_or(value: float) -> str:
    return "–" if value == 0 else f"{value:g}"


# A property, what of the material takes it, how a bare sheet is painted, how much each finish has, how that is painted and said.
ROWS = [
    ("Colour", "color_texture", COTTON.color, lambda finish: finish.color, str, str),
    ("Metal", "metallic_texture", "black", lambda finish: finish.metallic if finish.color else None, grey, "{:g}".format),
    ("Roughness", "roughness_texture", grey(0.95), lambda finish: finish.roughness if finish.color else None, grey, "{:g}".format),
    ("Reach into the grain", "in the three above", "white", lambda finish: (finish.reach or 1) if finish.color else None, grey,
     lambda reach: "to the bottom" if reach == 1 else f"{reach:g}"),
    ("Grain pressed flat", "normal_texture", "black", lambda finish: finish.pressed, grey, nothing_or),
    ("Struck, sharp", "normal_texture", level(0), lambda finish: finish.struck or None, level, signed),
    ("Raised, round", "normal_texture", level(0), lambda finish: finish.raised or None, level, signed),
    ("Bowed face", "normal_texture", grey(0.5), lambda finish: finish.bowed or None, lambda bowed: running(0.5 - bowed / 0.6, 0.5 + bowed / 0.6), signed),
    ("Face of the film", "normal_texture", grey(0.5), lambda finish: finish.skin, None, str),
    ("Drawn out", "anisotropy_texture", "black", lambda finish: finish.anisotropy or None, grey, "{:g}".format),
    ("Varnish", "clearcoat_texture", "black", lambda finish: finish.clearcoat or None, grey, "{:g}".format),
    ("Clear film, nm", "iridescence_thickness_texture", "black", lambda finish: finish.film,
     lambda film: running(film[0] / film[1], 1, 1), lambda film: f"{film[0]}–{film[1]}"),
]


def page(turn: Readable[float], held: Readable[float]):
    made = sheet(card(), width=WIDE, height=HIGH, density=2)
    return kit.stage(
        kit.columns(
            kit.section("One sheet, stamped, gilded, embossed and varnished", held_up(made, WIDE, HIGH, turn, held),
                        code="plane(9, 5.9, material=sheet(card(), width=900, height=590))"),
            kit.columns(
                kit.section("The fewest lines", kit.listing(IMPORTS + "\n@sketch(size=(1100, 275))\n" + kit.source(gilt), font_size=9.2, line_height=1.425,
                                                            marked=("FOIL", "sheet", "rect_light")),
                            box(gilt(), height=110)),
                kit.section("The lamp", kit.numeral(computed(lambda: f"{round(degrees(turn())) + 0}°"), font_size=92,
                                                    aside=canvas(lambda pen: seen_from_above(pen, turn(), held()), width=250, height=98)),
                            text("from the middle. The sheet is turned to and fro as well. Where the line of "
                                 "sight is mirrored into the lamp, metal and varnish flash; paper hardly changes.", classes="caption"),
                            grid(*(box(passed(degree), text(f"{degree}°".replace("-", "−"), classes="caption"), gap=3) for degree in (-16, 0, 16)),
                                 grid_template_columns="repeat(3, 1fr)", column_gap=10),
                            code="rect_light(computed(…))"),
                spans=(12, 12)),
            spans=(8, 4)),
        kit.section(f"One die, {len(FINISHES)} finishes", table(turn, held), index=1,
                    note="In every row the same die is filled with another amount. That is the drawing the property takes."),
        kit.columns(
            figure(2, "What the sheet does to the foil", "sheet(…, stock=LAID)", ["smooth", "cotton", "laid"], [FOIL] * 3,
                   "Foil bridges the valleys of the grain. On a rough sheet it breaks there.", stocks=(SMOOTH, COTTON, LAID)),
            figure(3, "How far down the die drives it", "replace(FOIL, reach=0.03)", ["0.03", "0.07", "0.15"],
                   [replace(FOIL, reach=reach) for reach in (0.03, 0.07, 0.15)],
                   "A light or a cool die leaves pinholes. A hot one closes them."),
            figure(4, "Leaf, from the clay up", "replace(MATT_LEAF, leaf=24)", ["red clay", "laid", "burnished"], [CLAY, MATT_LEAF, BURNISHED_LEAF],
                   "The stone presses the creases out. Points are struck after it.", tooled=True),
        ),
        kit.columns(
            figure(5, "A die and its counter", "Finish(raised=-4, …)", ["4", "−4", "in the press"], [BLIND_EMBOSS, DEBOSS],
                   "Nothing is printed. On a smooth sheet only the shoulder is seen, lit on one side.", stocks=(SMOOTH,),
                   beside=canvas(in_the_press, width=140, height=180)),
            figure(6, "The same metal under a clear film", "film=(200, 200)", ["200 nm", "240 nm", "280 nm"],
                   [replace(FILMED_FOIL, film=(thick, thick)) for thick in (200, 240, 280)],
                   "Light from both faces of the film meets, and one colour is lost."),
            figure(7, "Foil is not metallic ink", 'metallic=0.6, skin="flakes"', ["ink", "metallic ink", "foil"], [INK, METALLIC_INK, FOIL],
                   "Flakes lie every way in a varnish: they shine dully, and never mirror."),
        ),
        kit.columns(
            kit.section("What the sheet above wears", kit.comparison(*(kit.figure(image(shows(getattr(made, name)), width="100%"),
                                                                                  code=broken(name)) for name in WORN), columns=len(WORN)), index=8),
            kit.section("What it is not", text(LIMITS, classes="caption"), index=9), spans=(8, 4)),
        title="Gold foil on paper",
        subtitle="A finish is not a picture of gold. It is what the sheet is in that place: metal or not, smooth or rough, high or "
                 "low. The lamp does the rest.",
        stylesheet=STYLESHEET,
    )


LIMITS = ("An emboss is lit as raised and stays flat: it throws no shadow. A foil that is a grating, which parts light by ruled "
          "lines, is not here; a clear film is, and its colours hardly turn with the angle. Rubbing draws out what the leaf mirrors "
          "of the room, and not this lamp, whose light has a face. The grain, the flakes and the creases are noise, not the scan of a sheet.")

WORN = ("color_texture", "metallic_texture", "roughness_texture", "normal_texture", "anisotropy_texture", "clearcoat_texture",
        "clearcoat_normal_texture", "iridescence_thickness_texture")

STYLESHEET = [
    *kit.STYLESHEET,
    rule(".title", font_size=72),
    rule(".finishes", display="grid", grid_template_columns=f"150px repeat({len(FINISHES)}, {CELL}px)", font_size=11.5,
         font_variant_numeric="tabular-nums", position="relative"),
    rule(".property", height=29, border_top=(1, "solid", kit.PALETTE.rule), justify_content="center"),
    rule(".amount", padding_left=33, white_space="nowrap"),
    rule(".bare", color=kit.PALETTE.rule),
    rule(".named", font_weight=700, height=24, padding_top=6),
]


def broken(name: str) -> str:
    """A long word of code, which may go to a second line after any of its parts."""
    return name.replace("_", "_\u200b")


def table(turn: Readable[float], held: Readable[float]):
    """The dies on their sheet, and under each what it is filled with for every property."""
    wide = CELL * len(FINISHES)
    made = sheet(strip(), width=wide, height=132, density=2)
    cells = []
    for title, word, _, read, _, says in ROWS:
        cells.append(box(text(title, font_weight=500, line_height=1.1), text(word, classes="code", font_size=8.2, letter_spacing=-0.1), classes="property"))
        for finish in FINISHES.values():
            value = read(finish)
            said = "–" if value is None else says(value)
            cells.append(box(text(said), classes="property amount" + (" bare" if said == "–" else "")))
    return box(
        grid(box(image(artwork(), width=78, height=78),
                 text("The die: a heart, 8 wedges, 16 hairlines and 16 points, cut once.", classes="caption", line_height=1.2),
                 gap=6, padding=(0, 16, 0, 0)),
             box(lit(made, wide, 132, turn, held), grid_column=f"span {len(FINISHES)}"),
             text(""), *(text(name, classes="named") for name in FINISHES), *cells, classes="finishes"),
        image(fillings(wide), position="absolute", left=150, top=156, width=wide, height=29 * len(ROWS)),
        text(f"Leaf is laid in squares: where two lap it is a little higher until it is burnished, and smoother; where one is torn "
             f"the clay is seen. Varnish wets the fibres, so its colour is a faint brown that darkens what is under it. For the whole sheet: "
             f"grain {COTTON.tooth:g} units from valley to peak, varnish {made.clearcoat_roughness:g} rough, a film that bends light "
             f"{made.iridescence_ior:g} times.", classes="caption", padding_top=8),
        position="relative")


def artwork() -> Graphics:
    pen = Graphics(78, 78)
    pen.no_stroke()
    pen.fill(kit.PALETTE.figure)
    pen.path(paths.union(heart(39, 39, 38), rays(39, 39, 38)))
    return pen


def fillings(wide: float) -> Graphics:
    pen = Graphics(wide, 29 * len(ROWS))
    pen.no_stroke()
    for down, (_, _, bare, read, paint, _) in enumerate(ROWS):
        for across, finish in enumerate(FINISHES.values()):
            left, top = CELL * across, 29 * down + 4
            pen.fill(bare)
            pen.rect(left, top, 25, 22)
            if (value := read(finish)) is not None:
                die = paths.union(heart(left + 12.5, top + 11, 10.5), rays(left + 12.5, top + 11, 10.5))
                if paint is None:  # what a face is shaped as is seen in the drawing the sheet has of it
                    worn = sheet((die.transformed((1, 0, 0, 1, -left, -top)), Finish(GOLD, skin=value)), stock=SMOOTH, width=25, height=22, density=2)
                    pen.image(worn.normal_texture.source, left, top, 25, 22)
                    continue
                filled = paint(value)
                pen.fill(filled(die) if callable(filled) else filled)
                pen.path(die)
    return pen


def figure(index: int, heading: str, word: str, says: list[str], finishes: list[Finish], note: str, stocks=(COTTON,),
           tooled: bool = False, beside=None):
    """A corner of the die, close to, once for each finish on one sheet, or each on a sheet of its own stock."""
    close, high = 2.5, 72
    share = 176 / len(says)

    def cell(place: int, finish: Finish, column: int) -> list[tuple[Path, Finish]]:
        at = (share * (column + 0.5), high - 21, 50 if beside else 58)
        (middle, laid), (beams, pressed) = sun(*at, finish, seed=place)
        stamps = [(middle, laid), (paths.intersect(beams, Path.rect(share * column + 2, -9, share - 4, at[1] - 8)), pressed)]
        if tooled and finish is BURNISHED_LEAF:
            points = Path()
            for step in range(24):
                points.extend(Path.circle(*around(*at, tau * step / 24)(0.36, 0), 0.75))
            stamps.append((points, replace(BURNISHED_LEAF, leaf=None, struck=-1.2)))
        return stamps

    def shown(stamps: list, stock: Stock, wide: float):
        return lit(sheet(stamps, stock=stock, width=wide, height=high, density=close), wide, high, *STILL, close)

    if len(stocks) == 1:
        seen = shown([cell(place, finish, place) for place, finish in enumerate(finishes)], stocks[0], share * len(finishes))
    else:
        seen = grid(*(shown(cell(place, finish, 0), stock, share) for place, (finish, stock) in enumerate(zip(finishes, stocks))),
                    grid_template_columns=f"repeat({len(stocks)}, 1fr)")
    return kit.section(heading, grid(seen, beside, grid_template_columns="auto 1fr") if beside else seen,
                       grid(*(text(each, font_weight=500, font_size=12.5) for each in says),
                            grid_template_columns=f"repeat({len(says)}, 1fr)"),
                       text(note, classes="caption"), index=index, code=word)


def in_the_press(pen: Graphics):
    """A sheet between the die that pushes it and the counter that lets it."""
    def profile(lift: float) -> list[tuple[float, float]]:
        def rise(x: float) -> float:
            share = min(max((abs(x - 74) - 34) / 16, 0), 1)
            return 1 - share * share * (3 - 2 * share)

        return [(x, lift - 26 * rise(x)) for x in range(8, 141, 2)]

    pen.no_stroke()
    pen.fill(kit.PALETTE.figure)
    pen.polygon([*profile(74), (140, 14), (8, 14)])
    pen.polygon([*profile(130), (140, 164), (8, 164)])
    pen.no_fill()
    pen.stroke(kit.PALETTE.warm)
    pen.stroke_width(5)
    pen.path(Path.polygon(profile(102), closed=False))
    pen.no_stroke()
    pen.fill("white")
    pen.text_style(font_size=10.5, font_weight=500)
    pen.text("counter", 14, 28)
    pen.text("die", 14, 157)
    pen.fill(kit.PALETTE.warm)
    pen.text("sheet", 60, 95)


def seen_from_above(pen: Graphics, turn: float, held: float):
    """The sheet, the eye and the lamp, and where the line of sight goes once it is mirrored."""
    middle, down, long = 130, 12, 62

    def at(turned: float, far: float) -> tuple[float, float]:
        return middle + far * sin(turned), down + far * cos(turned)

    flashes = abs(2 * held - turn) < atan(0.15)
    pen.stroke(kit.PALETTE.sky)
    pen.stroke_width(1)
    pen.line(middle, down, *at(0, long + 10))
    pen.stroke(kit.PALETTE.warm if flashes else kit.PALETTE.rule)
    pen.stroke_width(2 if flashes else 1)
    pen.line(middle, down, *at(2 * held, long))
    pen.stroke(kit.PALETTE.figure)
    pen.stroke_width(3)
    pen.line(*at(held + pi / 2, 44), *at(held - pi / 2, 44))
    pen.stroke(kit.PALETTE.warm)
    pen.stroke_width(5)
    pen.line(*at(turn - atan(0.15), long), *at(turn + atan(0.15), long))
    pen.no_stroke()
    pen.fill(kit.PALETTE.figure)
    pen.circle(*at(0, long + 14), 3)
    pen.text_style(font_size=10)
    pen.text("sheet", 190, 15)
    pen.text("eye", middle + 7, 92)
    pen.fill(kit.PALETTE.warm)
    pen.text_align("left" if turn > 0 else "right")
    pen.text("lamp", at(turn, long)[0] + (14 if turn > 0 else -14), at(turn, long)[1] + 4)


def passed(degree: float):
    """Foil and ink with the lamp at one place, on a sheet that is held still."""
    return lit(sheet(sun(38, 36, 33, FOIL), sun(103, 36, 33, INK), width=140, height=72, density=2), 140, 72, radians(degree), 0.0)


def shows(drawing) -> Graphics:
    pen = Graphics(138, 138 * HIGH / WIDE)
    pen.scale(138 / WIDE)
    pen.image(drawing.source, 0, 0, WIDE, HIGH)
    return pen
