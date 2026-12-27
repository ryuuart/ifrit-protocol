"""Any move on anything: five moves across, four that wear them down, and any order on all of them.

A move is how far a thing has come, which is one number, from 0 to 1 at rest.
What that is on a card, a row, a letter and a body is said in the words each
of them has.
"""

from collections.abc import Callable

from sigil import Gradient, Graphics, Path, kit, motion
from sigil.elements import box, canvas, linear_gradient, text
from sigil.glyphs import Move
from sigil.signals import computed, signal
from sigil.world import camera, directional_light, group, instances, lathe, material, plane, scene

from entrances.drawing import ASH, CAUGHT, CURVE, INK, LASTS, OUTLINE, PAPER, RULE, filled, held_there, stroked, words

MOVES = ("Rises", "Is wiped", "Grows", "Drops", "Fades")
ORDER = "center"                                # the order that the table opens in
TOTAL = 0.34                                    # seconds from the first to set out to the last, however many there are
CHANCE = (4, 1, 7, 2, 8, 0, 5, 3, 6)            # who goes first, second and so on: an order that was drawn once
ORDERS = ("first", "last", "center", "edges", "chance")


def come(time: float, place: int, count: int, order: str) -> float:
    """How far one of a company has come."""
    if order == "chance":
        delay = motion.stagger([each for each in CHANCE if each < count].index(place), total=TOTAL, count=count)
    else:
        delay = motion.stagger(place, total=TOTAL, count=count, origin=order)
    return motion.tween(time, 0, 1, LASTS, delay, CURVE)


# How each of them says each move. `s` is how far it has come. At 0 each is out of sight by where it is, under what it
# stands on or over the top of its picture, or by how much of it there is.

CARD: tuple[Callable[[float], dict], ...] = (
    lambda s: dict(translate_y=50 * (1 - s)),
    lambda s: dict(mask_image=linear_gradient("to right", ("black", s), ("transparent", s))),
    lambda s: dict(scale=s, transform_origin="50% 100%"),
    lambda s: dict(translate_y=-64 * (1 - s)),
    lambda s: dict(opacity=s),
)
ROW: tuple[Callable[[float], dict], ...] = (
    lambda s: dict(translate_y=16 * (1 - s)),
    lambda s: dict(width=f"{100 * s}%", overflow="hidden"),
    lambda s: dict(scale_y=s, transform_origin="0 100%"),
    lambda s: dict(translate_y=-16 * (1 - s)),
    lambda s: dict(opacity=s),
)
LETTER: tuple[Callable, ...] = (
    lambda s, at: Move((0, 50 * (1 - s))),
    lambda s, at: dict(fill=Gradient.linear(at.x, 0, at.x + at.width, 0, [(INK, s), ("transparent", s)])),
    lambda s, at: dict(move=Move(scale=s), transform_origin="center baseline"),
    lambda s, at: Move((0, -50 * (1 - s))),
    lambda s, at: Move(opacity=s),
)
BODY: tuple[Callable[[float, float], dict], ...] = (
    lambda s, x: dict(position=(x, s - 1, 0)),
    lambda s, x: dict(color_texture=filled_to(s), alpha_mode="mask"),
    lambda s, x: dict(position=(x, 0, 0), scale=s),
    lambda s, x: dict(position=(x, 1.5 * (1 - s), 0)),
    lambda s, x: dict(color=(*COAT, s), alpha_mode="blend"),
)


def said(call: Callable) -> str:
    """The words of a call, without what it is handed and without the dictionary it answers."""
    code = kit.source(call)
    return code.removeprefix("dict(").removesuffix(")") if code.startswith("dict(") else code


# Who wears them.

BILLS = ("Morden", "Oval", "Kennington", "Euston", "Camden", "Barnet")
OPENED = (("Morden", 1926), ("Clapham North", 1900), ("Kennington", 1890), ("Bank", 1900), ("Camden Town", 1907), ("High Barnet", 1872))
WORD = "Entrances"


def bill(place: int):
    """A small poster of a station: the line as it comes to it, a ring and the name."""
    def draw(pen: Graphics):
        filled(pen, INK)
        pen.rect(0, 0, pen.width, pen.height)
        stroked(pen, PAPER, 2.4)
        pen.polygon([(0, 9), (8 + 2 * place, 9), (14 + 2 * place + 2, 17), (pen.width, 17)], closed=False)
        pen.fill(INK)
        pen.stroke_width(1.6)
        pen.circle(*((5, 9), (9, 9), (12, 9), (29, 17), (31, 17), (31, 17))[place], 3)
        words(pen, BILLS[place], 3, pen.height - 5, 5.7, PAPER, 700)
    return draw


def followed(say: Callable[..., dict], there, *more) -> dict:
    """The words of a call, each of which follows how far the thing has come."""
    return {word: computed(lambda word=word: say(there(), *more)[word]) for word in say(1.0, *more)}


def cards(say, now, order):
    def one(place: int):
        there = computed(lambda: come(now(), place, len(BILLS), order()))
        return box(canvas(bill(place), height=50), width=36, height=50, flex_shrink=0, **followed(say, there))
    return box(*map(one, range(len(BILLS))), flex_direction="row", justify_content="space-between", align_items="flex-end", height=64, overflow="hidden",
               border_width=(0, 0, 1, 0), border_color=INK)


def rows(say, now, order):
    def one(place: int, name: str, year: int):
        there = computed(lambda: come(now(), place, len(OPENED), order()))
        line = box(text(name, white_space="nowrap"), text(str(year), color=ASH, position="absolute", left=208, top=0), height=16, position="relative",
                   **followed(say, there))
        return box(line, height=17, overflow="hidden", border_width=(0, 0, 1, 0), border_color=RULE)
    return box(*(one(place, *each) for place, each in enumerate(OPENED)), font_size=11, line_height="16px", font_variant_numeric="tabular-nums")


def letters(say, now, order):
    def go(piece):
        there = come(now(), piece.index, piece.count, order())
        return say(there, piece.bounds)
    return box(text(WORD, font_size=49, font_weight=700, letter_spacing="-0.035em", line_height="50px", white_space="nowrap", move=go),
               height=47, overflow="hidden", border_width=(0, 0, 1, 0), border_color=INK)


LEFT, BETWEEN = 104, 16                         # of the table: how wide the names are, and the gutter
WIDE = 1360 - LEFT - BETWEEN
CELL = (WIDE - 4 * BETWEEN) / 5
UNIT, STAGE = 54, 104                           # how many units of the page a doll is high, and the picture
COUNT = 9
COAT = (0.115, 0.108, 0.098)


def filled_to(share: float) -> Graphics:
    """The coat of a doll as far up it as a share, and nothing over that."""
    drawn = Graphics(8, 256)
    drawn.no_stroke()
    drawn.fill(COAT)
    drawn.rect(0, 256 * (1 - share), 8, 256 * share)
    return drawn


def bodies(now, order):
    """Five companies on one floor, seen with no perspective so that all of them are seen alike."""
    apart, painted = CELL / UNIT / COUNT, dict(roughness=0.42, clearcoat=0.7, clearcoat_roughness=0.12)
    there = [computed(lambda place=place: come(now(), place, COUNT, order())) for place in range(COUNT)]
    across = [apart * (place - (COUNT - 1) / 2) for place in range(COUNT)]
    each = lambda move, word: computed(lambda: [BODY[move](there[place](), x)[word] for place, x in enumerate(across)])
    doll = lambda **worn: lathe(OUTLINE, segments=48, material=material(**{"color": COAT, **painted, **worn}))
    size = computed(lambda: [one() for one in there])

    companies = (
        instances(doll(), each(0, "position")),
        # A coat that is another on each of them is a material for each, so these are nine bodies and not one nine times.
        group(*(lathe(OUTLINE, segments=48, position=(x, 0, 0),
                      material=material("white", **painted, double_sided=True, **followed(BODY[1], there[place], x))) for place, x in enumerate(across))),
        instances(doll(), each(2, "position"), scale=size),
        instances(doll(), each(3, "position")),
        # The colour of a place stands for the material's, so it is said again to have it fade.
        instances(doll(color="white", alpha_mode="blend"), [(x, 0, 0) for x in across], color=each(4, "color")),
    )
    pitch = (CELL + BETWEEN) / UNIT
    return box(
        scene(*(group(company, position=((place - 2) * pitch, 0, 0)) for place, company in enumerate(companies)),
              plane(60, 60, rotation=(-1.5707963, 0, 0), material=material("#b2aea5", roughness=1, specular=0)),
              directional_light((-0.1, -1.1, -0.75), intensity=4300, shadows=True), directional_light((0.9, -0.5, 0.6), intensity=1500),
              camera((0, 3.2, 12), target=(0, 0.52, 0), orthographic=STAGE / UNIT), environment=kit.studio_surroundings(ground="#d9d4c6", diffuse=0.45), tonemap="neutral",
              background="#d9d4c6", width=WIDE, height=STAGE),
        *(box(position="absolute", top=0, bottom=0, left=CELL * (gap + 1) + BETWEEN * gap, width=BETWEEN, background=PAPER) for gap in range(4)),
        position="relative", height=STAGE, grid_column="2 / -1")


def table(time):
    """Every wearer under every move, in the order that is pressed."""
    now, order = computed(lambda: held_there(time())), signal(ORDER)

    def pressed(name: str):
        return box(text(f"“{name}”" if name != "chance" else "a seed", font_weight=computed(lambda: 700 if order() == name else 400)),
                   background=computed(lambda: INK if order() == name else "transparent"), color=computed(lambda: PAPER if order() == name else INK), border=(1, "solid", INK),
                   padding=(4, 11), font_size=12, on_click=lambda: order.set(name))

    wearers = (("Cards", CARD, cards), ("Rows", ROW, rows), ("Letters", LETTER, letters))
    code = lambda calls: [text(said(call), font_family=kit.MONO, font_size=9, line_height=1.25, color=ASH, margin_top=-7) for call in calls]
    name = lambda word, count: box(text(word, font_size=12.5, font_weight=700), text(count, classes="caption"), border_width=(1, 0, 0, 0), border_color=RULE, padding_top=6, grid_column=1, align_self="stretch")
    lines = []
    for word, calls, wear in wearers:
        lines += [name(word, f"{ {'Cards': 6, 'Rows': 6, 'Letters': 9}[word]} of them"), *(box(wear(say, now, order), justify_content="flex-end", border_width=(1, 0, 0, 0), border_color=RULE, padding_top=10) for say in calls),
                  box(), *code(calls)]
    lines += [name("Bodies", "9 of them"), bodies(now, order), box(), *code(BODY)]
    return (
        box(text("In order of", font_size=12, color=ASH), *map(pressed, ORDERS), flex_direction="row", gap=8, align_items="center"),
        box(box(), *(text(move, font_size=12.5, font_weight=700) for move in MOVES), *lines, display="grid", grid_template_columns=f"{LEFT}px repeat(5, minmax(0px, 1fr))",
            column_gap=BETWEEN, row_gap=12),
    )


def orders_and_moves():
    """Every order under every move, nine small cards of each."""
    def cell(order: str, move: int):
        def draw(pen: Graphics):
            with pen.layer(clip=Path.rect(0, 0, pen.width, 31)):
                company(pen)
            stroked(pen, INK, 1)
            pen.line(0, 30.5, pen.width, 30.5)

        def company(pen: Graphics):
            wide, high, floor = 18, 24, 30
            for place in range(COUNT):
                s = come(CAUGHT, place, COUNT, order)
                x = pen.width / COUNT * (place + 0.5)
                filled(pen, INK)
                if move == 0:
                    pen.rect(x - wide / 2, floor - high * s, wide, high * s)
                elif move == 1:
                    pen.rect(x - wide / 2, floor - high, wide * s, high)
                elif move == 2:
                    pen.rect(x - wide / 2 * s, floor - high * s, wide * s, high * s)
                elif move == 3:
                    pen.rect(x - wide / 2, floor - high - 34 * (1 - s), wide, high)
                else:
                    pen.fill(kit.PALETTE.figure + f"{round(255 * s):02x}")
                    pen.rect(x - wide / 2, floor - high, wide, high)
        return canvas(draw, height=32)
    lines = [part for order in ORDERS for part in (text("From a seed" if order == "chance" else f"“{order}”", font_size=12, align_self="end"), *(cell(order, move) for move in range(5)))]
    return box(*lines, display="grid", grid_template_columns=f"{LEFT}px repeat(5, minmax(0px, 1fr))", column_gap=BETWEEN, row_gap=9)
