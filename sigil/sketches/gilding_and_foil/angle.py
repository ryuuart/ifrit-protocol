"""What comes back from a sheet: by the angle of the lamp, by what stands where it is mirrored, and from a clear film by its thickness."""

from dataclasses import replace
from functools import lru_cache
from math import asin, cos, radians, sin, tan

import numpy as np

from sigil import Graphics, Path, kit, render, sketch
from sigil.elements import box, canvas, grid, text
from sigil.finishing import BURNISHED_LEAF, FILMED_FOIL, FOIL, INK, METALLIC_INK, SMOOTH, VARNISH, sheet
from sigil.scales import log
from sigil.world import camera, lumens, plane, rect_light, scene

from gilding_and_foil.artwork import FINISHES, NIGHT, SHELL
from gilding_and_foil.die import pomegranate
from gilding_and_foil.flat import even, lit, low, room
from gilding_and_foil.look import ASH, INKED, RED, filled, stroked, words

# A lamp that goes round, and one plain patch of each finish that looks straight at the eye.

PATCH, FAR = 40, 60
PATCHES = {"foil": FOIL, "burnished leaf": replace(BURNISHED_LEAF, leaf=None, raised=0), "shell gold": FINISHES[SHELL], "varnish on ink": VARNISH, "metallic ink": METALLIC_INK, "plain ink": None}
LAMPS = 24, 480                         # lux: foil is brighter by far than a picture can hold beside ink, so each is looked at twice
ANGLES = np.concatenate([np.arange(-70, -20, 10), np.arange(-20, -10, 3), np.arange(-10, 10.1, 1), np.arange(13, 21, 3), np.arange(30, 71, 10)])


@lru_cache(maxsize=1)
def sent_back() -> dict[str, list[tuple[float, float]]]:
    """How bright each patch is for a lamp at each angle, as many times as bright as white paper with the lamp straight before it.

    Nothing else is lit, and each number is the mean over the patch in a picture of it."""
    whole = Path.rect(0, 0, PATCH, PATCH)
    # Each patch is a sheet of its own, so that all of them lean alike, and is read about its middle.
    ink = whole, replace(INK, color=NIGHT)
    made = [sheet(*((ink,) if finish is None else (ink, (whole, replace(finish, bowed=0))) if finish.clearcoat else ((whole, replace(finish, bowed=0)),)),
                  stock=SMOOTH, width=PATCH, height=PATCH, density=2) for finish in PATCHES.values()]
    made.append(sheet(stock=replace(SMOOTH, color="#ffffff"), width=PATCH, height=PATCH, density=2))
    wide = PATCH * len(made)
    places = [(PATCH * (place + 0.5) - wide / 2) / 100 for place in range(len(made))]
    size, strip = {"width": 6, "height": 20}, 12

    @sketch(size=(wide, strip * len(ANGLES) * len(LAMPS)))
    def round_about():
        return box(*(scene(
            *(plane(PATCH / 100, PATCH / 100, material=worn, position=(x, 0, 0)) for x, worn in zip(places, made)), rect_light((FAR * sin(angle), 0, FAR * cos(angle)), (0, 0, 0), intensity=lumens(lux, FAR, **size), **size),
            camera((0, 0, 20), orthographic=strip / 100), tonemap="none", ambient_intensity=0, background="black", samples=1, width=wide, height=strip) for lux in LAMPS for angle in np.radians(ANGLES)))

    drawn = render(round_about)
    light = np.frombuffer(drawn.rgba8(), np.uint8).reshape(len(LAMPS) * len(ANGLES), strip, wide, 4)[:, 2:-2, :, :3] / 255
    linear = np.where(light <= 0.04045, light / 12.92, ((light + 0.055) / 1.055) ** 2.4) @ (0.2126, 0.7152, 0.0722)
    dim, bright = np.split(np.stack([linear[:, :, PATCH * place + 13:PATCH * (place + 1) - 13].mean(axis=(1, 2)) for place in range(len(made))], axis=1), 2)
    # The colour of gold is white first in its red, so what is near white under the strong lamp is taken from under the weak one.
    found = np.where(bright < 0.35, bright, dim * LAMPS[1] / LAMPS[0])
    found /= found[:, -1].max()
    # A patch that lies aside of the middle has the lamp a little further round, so each is read between its angles at those of the middle.
    asked = ANGLES[np.abs(ANGLES) <= 60]
    return {name: list(zip(asked.tolist(), np.exp(np.interp(asked, ANGLES - np.degrees(np.arctan(x / FAR)), np.log(np.maximum(found[:, place], 1e-6)))).tolist()))
            for place, (name, x) in enumerate(zip(PATCHES, places))}


FAINTEST = 0.001


def by_angle():
    # Rubbed leaf sends nearly nothing aside, less than the foot of the chart.
    found = {name: [(angle, share) for angle, share in each if share >= FAINTEST] for name, each in sent_back().items()}
    return kit.chart(found, x=(-60, 60), x_ticks={angle: f"{angle}°".replace("-", "−") for angle in (-60, -40, -20, 0, 20, 40, 60)}, y=log((FAINTEST, 100)),
                     y_ticks={0.001: "1/1000", 0.01: "1/100", 0.1: "1/10", 1: "paper", 10: "10 times", 100: "100"}, marked="foil", height=386,
                     names_at={"foil": 7, "burnished leaf": 19, "shell gold": -40, "metallic ink": 42, "varnish on ink": 50, "plain ink": -46})


# The same three finishes, before four different things.

BEFORE = {
    "nothing": even("#0b0a09", 400),
    "a pale wall": even("#b9ad9b", 1100),
    "a lamp": room(((14, 4, 5, 60),), light=1500, soft=2),
    "a window": room(((7, 6, 9, 13), (18, 6, 9, 13), (7, 21, 9, 13), (18, 21, 9, 13)), light=1500, soft=2),
}
SHOWN = {"Foil": FOIL, "Metallic ink": METALLIC_INK, "Varnish": replace(VARNISH, bowed=0.09)}
CELL, TALL = 143, 122
BRIGHTER = 6                            # a varnish sends back a twentieth of what a metal does, so its row is shown with a longer exposure


def answered():
    """A row for a finish and a column for what stands where it is mirrored. The sheet, its low light and the eye are the same all through."""
    cells = []
    for name, finish in SHOWN.items():
        stamps = [(Path.rect(0, 0, CELL, TALL), replace(INK, color=NIGHT)), (pomegranate(CELL / 2, TALL / 2, 53, solid=True), replace(finish, bowed=0.10))]
        made = sheet(*stamps, stock=SMOOTH, width=CELL, height=TALL, density=3)
        cells += [box(text(name, classes="small"), *([text(f"seen {BRIGHTER} times as bright", classes="tiny")] if finish.clearcoat else []), padding_top=44, gap=1),
                  *(lit(made, CELL, TALL, lamps=(low(1500),), around=around, exposure=BRIGHTER if finish.clearcoat else 1) for around in BEFORE.values())]
    return grid(text(""), *(text(name, classes="small") for name in BEFORE), *cells, grid_template_columns=f"82px repeat({len(BEFORE)}, {CELL}px)", gap=(5, 4))


# A clear film on silver.

THICK, TURNS, BENDS = (100, 150, 200, 250, 300, 350, 400), (0, 30, 60), 2.3
WIDE, DEEP = 116, 74
PALE = even("#ffffff", 900)


def lost(thick: float, turn: float) -> list[int]:
    """The colours, in nanometres, that a film so thick takes out of white light seen so far aside: those for which the way there and back is a half wave over."""
    way = 2 * BENDS * thick * cos(asin(sin(radians(turn)) / BENDS))
    return [round(way / (order + 0.5)) for order in range(4) if 400 <= way / (order + 0.5) <= 700]


def films():
    """A column for how thick the film is and a row for how far the sheet is turned, before a wall that is white all over."""
    long = WIDE * len(THICK)
    made = sheet(*((Path.rect(WIDE * place, 0, WIDE - 4, DEEP), replace(FILMED_FOIL, film=(thick, thick), reach=None, bowed=0)) for place, thick in enumerate(THICK)),
                 stock=SMOOTH, width=long, height=DEEP, density=2)
    rows = []
    for turn in TURNS:
        angle = radians(turn)
        # A sheet that is turned is seen narrower, and is made as much wider here, so that the columns stand.
        seen = scene(plane(long / 100 / cos(angle), DEEP / 100, material=made, rotation=(0, angle, 0)), camera((0, 0, 20), orthographic=DEEP / 100),
                     environment=PALE, tonemap="neutral", width=long, height=DEEP)
        rows += [box(text(f"{turn}°", classes="small"), padding_top=28), box(seen, grid(*(text(" and ".join(map(str, lost(thick, turn))) or "none", classes="tiny", color=ASH) for thick in THICK),
                                                                                    grid_template_columns=f"repeat({len(THICK)}, {WIDE}px)"), gap=2)]
    heads = grid(*(text(f"{thick} nm", classes="small") for thick in THICK), grid_template_columns=f"repeat({len(THICK)}, {WIDE}px)")
    return grid(text(""), heads, *rows, grid_template_columns=f"44px {long}px", gap=(6, 4))


def parted():
    """One ray at a clear film: a part is sent back by its face and a part by the metal under it, which goes a longer way."""
    def drawing(pen: Graphics) -> None:
        turn, top, deep = radians(38), 140, 92
        bent = asin(sin(turn) / BENDS * 1.45)               # drawn as in a film that bends less, so that the two rays stand apart
        step = 2 * deep * tan(bent)
        filled(pen, "#dfe6ea")
        pen.rect(0, top, pen.width, deep)
        filled(pen, "#8d9298")
        pen.rect(0, top + deep, pen.width, 26)
        at, up = 118, 134
        stroked(pen, INKED, 1.6)
        pen.line(at - up * tan(turn), top - up, at, top)
        pen.line(at, top, at + up * tan(turn), top - up)
        stroked(pen, RED, 1.6)
        way = [(at, top), (at + step / 2, top + deep), (at + step, top), (at + step + up * tan(turn), top - up)]
        for start, end in zip(way, way[1:]):
            pen.line(*start, *end)
        stroked(pen, ASH, 0.8, (3, 3))
        pen.line(at, top - 70, at, top + deep)
        words(pen, "light", at - 74, top - 78, 11, INKED, 500, "right")
        words(pen, "from the face", at + up * tan(turn) - 16, top - up + 12, 11, INKED, 500, "right")
        words(pen, "from the metal", at + step + up * tan(turn) + 8, top - up + 12, 11, RED, 500)
        words(pen, "clear film", pen.width - 8, top + 18, 11, INKED, 500, "right")
        words(pen, "metal", pen.width - 8, top + deep + 17, 11, INKED, 500, "right")

    return (canvas(drawing, height=268),
            text(f"A colour goes out where the way through the film, there and back, is half a wave over: 2\u00a0·\u00a0{BENDS:g}\u00a0·\u00a0thickness\u00a0·\u00a0cos(inside) is ½, 1½ or 2½ of its waves. "
                 "Turned, the way that counts is shorter, and every colour moves toward the blue.", classes="caption"))
