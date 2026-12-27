"""An audio level meter, made: a block is cut, brushed, blasted, dyed and cut again, and each surface looks as what was done to it last left it.

The instrument is an invention, and so are its maker's name and its legends. Its parts are written as operations in the order they
were done. An operation is a word that says which surfaces it reaches and what colour, roughness, brushing and tool marks it leaves
there, so moving one word in one list changes several words of a material together. What a tool does to a shape is geometry: the
bright edge, the cone of a screw, the knurl, and letters that are opened by the width of the cutter that went round them.

The meter works. A signal is played to it, its needle has the mass of a real one and runs its scale even in volts, and beside it
the peaks are read that the needle is too slow for: a lamp lights by them. Everything on the sheet that shows a level asks the same function.

The folder beside this file has the instrument in it, a file for each side of it: ``finishes`` is what an operation leaves, ``forms`` the bodies,
``meter`` the movement and its law, ``instrument`` the arrangement of the panel, ``samples`` the small pieces, ``cuts`` the
drawings of what is cut through, and ``room`` the light.

EDIT THESE FIRST
  INSTRUMENT: how it is made, a list of operations for each part and the sizes that a tool was set to. Move ``chamfer`` before the
    dye, or say another dye: "clear", "black", "red", "gold".
  FINISHES, CUTS: the columns and the rows of the crossing, a list of operations each, and a piece of metal each with the word it was cut by.
  LIGHTS: what stands round it, each panel once. SWING, ROUND: how far it goes to each side, in degrees, and the seconds it takes.
  EYE: from where it is seen.
  In ``finishes``, OPERATIONS and BATHS: an entry more is a word more that a list can have.
  In ``meter``, SIGNAL and RANGES: what is played and where the knob stands, from when. In ``instrument``, the places on the panel.
"""

from __future__ import annotations

import gc
from collections.abc import Callable, Sequence
from dataclasses import replace
from math import atan2, cos, degrees, pi, radians, sin, tau

import numpy as np

from sigil import Frame, Graphics, Session, kit, sketch, use_frame, use_time
from sigil.elements import Tree, box, canvas, image, rule, text
from sigil.kit import LightPanel
from sigil.signals import computed, signal
from sigil.world import camera, group, lumens, spot_light
from metal_instrument import cuts, meter, samples
from metal_instrument.finishes import BORE, EDGE, FACE, OPERATIONS, SURFACES, WALL, done
from metal_instrument.forms import CUTTER, shade
from metal_instrument.instrument import (
    DEEP, HIGH, METER, RANGE, READOUT, READOUT_CORNER, TALL, TRIM, WIDE, WINDOW_CORNER, Making, assembled, back, detent, knob,
)
from metal_instrument.room import BENCH, PANELS, bright, row, stand

INSTRUMENT = Making()
LIGHTS = PANELS
TENT = {name: LightPanel(azimuth, elevation, 4, 7, 7, "#ffffff", 1500, shadows=name == "Front") for name, azimuth, elevation in
        (("Front", "0deg", "35deg"), ("Left", "-75deg", "20deg"), ("Right", "75deg", "20deg"), ("Top", "180deg", "80deg"))}
SWING, ROUND = 20, 16.0
EYE = (-330, 262, 900), (37, 41, 0), "10.9deg"         # where the eye is, what it looks at and how much of it it takes in

FINISHES = {
    "As cut": "chamfer", "Brushed": "chamfer brush clear", "Blasted, clear": "chamfer blast clear",
    "Blasted, black": "chamfer blast black", "Brushed, red": "chamfer brush red", "Polished": "chamfer polish",
}
CUTS = {
    "A plate": (samples.flat, "mill", "Milled, its edge at 45 degrees."), "A boss": (samples.boss, "turn", "Turned, its face dished."),
    "A knurled band": (samples.band, "turn", "Turned and rolled, pitch 1.3."), "A pocket": (samples.pocketed, "mill", "Milled by a cutter of 6."),
    "A figure": (samples.lettered, "mill", "Milled, then cut 0.8 deep and filled."), "A nut": (samples.nut, "mill", "Milled, bored and threaded."),
}
LAMP = 170                                      # in lux, of the small lamp that hangs over each piece of the crossing
EDGES = 0, 0.1, 0.2, 0.4, 0.8, 1.6, 3
GAPS = (0.1, 0), (0.3, 0), (0.6, 0), (1.2, 0), (0.3, 0.2)

WIDTH, SIDE = 1360, 124                         # of the sheet's content, and of the names at the left of a crossing
INK = kit.PALETTE.figure
CAPTURE = 6.735                                 # the needle is on its way up, and the lamp still holds a burst that it missed
STEADY = 8.0                                    # 0 dB has been played for more than a second, so needle and peak agree and the lamp is dark


def eye(position, target, fov: str):
    return camera(position, target, fov=fov, near=20, far=4000)


# Pictures that hold still, and what stands over and under them.

def taken(made: Callable, wide: float, high: float):
    """What a function makes, drawn once by a renderer that is then let go: the picture and its pixels."""
    @sketch(size=(round(wide), round(high)), pixel_ratio=2)
    def one():
        return made()

    drawn = Session(one).frame(0).draw("device", pixel_ratio=2).image()
    gc.collect()
    pixels = np.frombuffer(drawn.rgba8(), np.uint8).reshape(drawn.height, drawn.width, 4)[..., :3]
    return image(drawn, width=wide, height=high), pixels


def still(made: Callable, wide: float, high: float):
    return taken(made, wide, high)[0]


def laid(things: Sequence, pitch: float, high: float, wide: float = WIDTH, **words):
    """Pieces in a row on paper, ``pitch`` apart, in a picture so many units wide and ``high`` millimetres high."""
    return still(lambda: row(things, pitch, high, **words), wide, wide * high / (pitch * len(things)))


def across(cells: Sequence, **declared):
    """Cells of one width that touch, so that each stands over its own part of one wide picture."""
    return box(*cells, classes="across", **{"grid_template_columns": f"repeat({len(cells)}, minmax(0px, 1fr))"} | declared)


def said(*words, code: str = "", caption: str = ""):
    return box(*(text(each, classes="label") for each in words), text(code, classes="code") if code else [],
               text(caption, classes="caption") if caption else [], classes="said")


def range_of(pixels: np.ndarray, at: int, of: int, spread: float = 0.17) -> str:
    """How dark and how bright the middle of a piece is, as parts of white, by the light and not by the number of the colour. It is taken in
    squares of 8, so that the grain of a finish is evened out and its shine is what is left."""
    high, wide, _ = pixels.shape
    x, y, reach = (at + 0.5) * wide / of, 0.46 * high, spread * high
    part = pixels[int(y - reach):int(y + reach), int(x - reach):int(x + reach)] / 255
    lit = part.astype(float) ** 2.2 @ (0.2126, 0.7152, 0.0722)
    down, over = lit.shape[0] // 8, lit.shape[1] // 8
    low, top = np.percentile(lit[:8 * down, :8 * over].reshape(down, 8, over, 8).mean((1, 3)), (3, 97))
    low, top = (f"{100 * each:.0f}" for each in (low, top))
    return f"{low}%" if low == top else f"{low} to {top}%"


def drawing(draw: Callable[[Graphics], None], high: float = 100, **declared):
    return kit.well(draw, **{"height": high} | declared)


# The instrument on its stage.

def readout(time):
    """The page behind the small window: the loudest of the last second, on the scale of the range."""
    def loudest() -> str:
        level = meter.peak_at(time())
        return "−−.−" if level < -40 else f"{level:+.1f}".replace("-", "−")
    return box(box(text("PEAK", font_size=22, font_weight=600, color="#c98336"), text("HOLD 1 s", font_size=15, color="#8a5a28"), gap=2),
               text(computed(loudest), font_size=48, font_weight=600, color="#ffb35a", font_variant_numeric="tabular-nums"),
               width="100%", height="100%", padding=(0, 18), background="black", flex_direction="row", justify_content="space-between",
               align_items="center", font_family=kit.SANS)


def beside():
    """What is left on the table: what the block was sawn from, a knob to be fitted, two screws and their key."""
    return [
        group(samples.offcut(), shade(60, 34, 4, 0.8, square=True), position=(158, 0, -34), rotation=(0, -0.35, 0)),
        group(group(samples.spare(INSTRUMENT), rotation=(0, 3.6, 0)), shade(26, 14, 4, 0.85), position=(150, 0, 34)),
        group(samples.key(), group(shade(56, 1.6, 1.4, 0.75, square=True), position=(31, 0, 0)), position=(14, 0, 60), rotation=(0, 0.25, 0)),
        *(group(samples.loose(), group(shade(9, 2.4, 1.2, 0.75), position=(-4, 0, 0)), position=(x, 0, z), rotation=(0, turn, 0))
          for x, z, turn in ((98, 52, 0.5), (121, 66, -1.3))),
    ]


PANE = (-68, 52, -0.7)                          # where a window is seen in the meter's glass, from the eye

NAMED = (                                       # a name, what was done, where its words stand and what they point at
    ("Blasted, dyed black", "no way of its own, so no shine that turns", (24, 36), (-70, 89, -22)),
    ("Cut after the dye, 0.8", "bright, for the metal is bare", (330, 24), (-14, 88.7, -0.4)),
    ("Knurled, pitch 1.0", f"{round(2 * pi * RANGE[2] / INSTRUMENT.pitch)} pyramids in a round", (1128, 640), (128, 24, 46)),
    ("Spun face", "lit across the way it was turned", (850, 24), (84, 69, 11)),
    ("Sawn, one face milled", "the block it was cut from", (1128, 128), (146, 24, -30)),
    ("Cut and filled", f"by a tool of {CUTTER} and one half as wide", (720, 640), (36, 11.6, 0)),
    ("Countersunk, 90 degrees", "each stopped where it was tight", (24, 640), (-97.2, 13.8, 0)),
    ("Brushed, clear", "along, so the shine on it stands upright", (330, 640), (4, 15, 0)),
)


def seen_at(space, places: Sequence[tuple[float, float, float]]):
    """A signal of where places in a scene are on its picture."""
    found = signal(())

    @use_frame
    def ask(frame: Frame):
        found.set(tuple(tuple(space.to_local(*space.project(place)[:2])) for place in places))
    return found


def named(space):
    """Words with a hairline each to a place in a scene, wherever that is on the picture."""
    ends = seen_at(space, [place for *_, place in NAMED])

    def draw(pen: Graphics):
        for (name, more, (x, y), _), (to_x, to_y) in zip(NAMED, ends()):
            color = "#ffffff" if y < 350 else INK          # on what is dark at the back of the paper, and pale in front
            pen.text_style(font_family=kit.SANS, font_size=12, font_weight=700)
            pen.no_stroke()
            pen.fill(color)
            pen.text(name, x, y)
            pen.text_style(font_size=11, font_weight=400)
            pen.text(more, x, y + 14)
            pen.stroke(color)
            pen.stroke_width(0.7)
            under = to_y > y
            pen.line(x, y + (20 if under else -13), to_x, to_y)
            pen.no_stroke()
            pen.fill("#ffffff")
            pen.circle(to_x, to_y, 2)
    return canvas(draw, position="absolute", inset=0)


# What is said of it.

def surfaces(before, after) -> str:
    """What an operation changed, in the words of a material, by the surfaces it reached."""
    found: dict[str, list[str]] = {}
    for name in SURFACES:
        old, new = before.skins.get(name) if before else None, after.skins.get(name)
        # Until something is opened a bore is only spoken for, by the walls.
        if new and old != new and (name != BORE or "pocket" in after):
            words = [f"rough {new.roughness:.2f}"] * (not old or old.roughness != new.roughness)
            words += [f"brush {new.brush:g}"] * bool(old and old.brush != new.brush)
            words += [new.color] * (not old or old.color != new.color)
            found.setdefault(", ".join(words), []).append(name)
    return "\n".join(f"{' '.join(names)}: {words}" for words, names in found.items()) or "paint, in the cut"


ORDER = (*INSTRUMENT.body.split(), "engrave", "fill")
STEP_WORDS = {
    "saw": "Slanted grooves, one every 0.9.", "square": "The saw is gone from its sides.", "mill": "Arcs of a cutter 34 across.",
    "pocket": "A slot, and a hole for a screw. Outside nothing changed.",
    "blast": "Craters of a tenth, facing every way.", "black": "The dye is in the skin: every surface has it.",
    "chamfer": "The dye is cut away with the metal.", "engrave": "Bare metal again, 0.45 down.", "fill": "Enamel, wiped off level.",
}


def in_what_order():
    steps = [" ".join(ORDER[:at + 1]) for at in range(len(ORDER))]
    folded = [done(each) for each in steps]
    lead = [group(samples.corner(each), position=(0, 0, 14)) for each in steps]
    pair = [("Edge, then dye", "saw square mill pocket chamfer blast black"), ("Dye, then edge", INSTRUMENT.body)]
    two = [group(samples.corner(each, fine=8), position=(0, 0, 14)) for _, each in pair]
    return kit.section(
        "In what order",
        box(across([said(f"{at + 1}  {step.capitalize()}") for at, step in enumerate(ORDER)]),
            laid(lead, 60, 52, tall=14),
            across([said(code=surfaces(folded[at - 1] if at else None, folded[at]), caption=STEP_WORDS[step]) for at, step in enumerate(ORDER)]), gap=6),
        kit.columns(
            box(across([said(name, code=f'"{each}"') for name, each in pair]), laid(two, 60, 55, 670, tall=14), gap=6),
            box(kit.table([(step, *("yes" if reached is None or name in reached else "" for name in SURFACES),
                            text("everything there is yet" if reached is None else "opens it" if step in ("chamfer", "engrave", "pocket") else
                                 "lies in the cut" if step == "fill" else "", classes="caption"))
                           for step, (reached, _) in OPERATIONS.items() if step not in ("clear", "red", "gold")],
                          heads=("An operation reaches", *SURFACES, ""), left=(6,)),
                text("The two at the left had the same seven things done to them. Only the place of the last word is another.", classes="caption"), gap=10),
            spans=(6, 6)),
        note="One corner of the case, and what each operation in the list changed of its material.", code=f'body="{INSTRUMENT.body}"')


def crossing():
    wide = WIDTH - SIDE
    rows = []
    for name, (made, first, words) in CUTS.items():
        things = [group(made(done(f"{first} {steps}")), position=(0, 0, 8)) for steps in FINISHES.values()]
        picture, pixels = taken(lambda: row(things, 38, 31, lamp=LAMP), wide, wide / 228 * 31)
        rows.append(box(said(name, caption=words), box(picture, across([said(caption=range_of(pixels, at, len(FINISHES))) for at in range(len(FINISHES))]), gap=3),
                        classes="crossed"))
    return kit.section(
        "Any cut in any finish",
        box(box(box(), across([said(name, code=f'"... {steps}"') for name, steps in FINISHES.items()]), classes="crossed"), *rows, gap=8),
        note="Neither knows the other. Over each hangs one small lamp: a mirror shows it, brushing draws it out, blasting takes it away. "
             "Under each, how dark and how bright its middle is, as parts of white.",
        code="CUTS × FINISHES")


def how_wide():
    turns = (-60, -40, -20, 20, 40)
    turned_by = [group(samples.edged(0.8, rounded), position=(0, 0, 7), rotation=(0, 0, radians(each))) for rounded in (False, True) for each in turns]
    return kit.section(
        "How wide an edge",
        box(across([said("None" if not each else f"{each:g}") for each in EDGES]),
            across([drawing(cuts.edge_cut(each), 92) for each in EDGES], column_gap=8),
            laid([group(samples.edged(each), position=(0, 0, 7)) for each in EDGES], 29, 26, tall=7),
            across([said(caption=each) for each in (
                "Where the metal stops is a guess.", "A thread, gone from two steps away.", "Enough to show the outline.", "What the panel has.",
                "What the case has. It reads across a room.", "A second face, no line.", "The part is a gem now.")]), gap=6),
        box(across([said("Cut at 45 degrees, 0.8"), said("Turned over, 0.8")]),
            laid(turned_by, 29, 28, tall=7, turn=0),
            across([said(caption=f"{each:+d}°".replace("-", "−").replace("+0", "0")) for _ in range(2) for each in turns]), gap=6),
        note="Taken off after the dye, in millimetres. A cut edge is one small mirror, all lit or all dark as it turns. "
             "One turned over has a line of light in it at every turn, and a thinner one.", code=f"chamfer={INSTRUMENT.chamfer}, edge={INSTRUMENT.edge}")


def spun(turn):
    """Two of one knob, the second a quarter round, straight on, under one lamp that moves."""
    one = {"Key": replace(LIGHTS["Key"], illuminance=4200)}
    two = [group(knob(RANGE[2], TALL, INSTRUMENT), rotation=(0, 0, each), position=(x, 0, 0)) for x, each in ((-24, 0), (24, -pi / 2))]
    return stand(*two, camera((0, 0, 900), (0, 0, 0), orthographic=48, near=20, far=2000), panels=one, reach=300, turn=turn, target=(0, 0, 0), floor=False,
                 height=330)


def the_knob(time, turn):
    def lean() -> float:
        way = replace(LIGHTS["Key"]).direction
        x = way[0] * cos(turn()) + way[2] * sin(turn())
        return degrees(atan2(x, way[1]))

    silver = done(INSTRUMENT.knob)
    drums = [samples.drum(**each) for each in samples.KNURLS.values()]
    pair = [samples.drum(**samples.KNURLS["Diamond, coarse"]),
            samples.drawn_on()]
    return kit.section(
        "The knob",
        kit.columns(
            box(kit.numeral(computed(lambda: f"{abs(lean()):.0f}"), "°"),
                text("from upright is the way to the lamp, which moves, and the bright fan on both faces lies along that line. The knob at the right is turned a "
                     "quarter from the other, and its fan is where it was: each groove shines where it lies square to the lamp. The faces are dished, so the "
                     "end away from the lamp leans toward it and is the brighter.", classes="lead"),
                kit.table([(name, text(steps, classes="code"), f"{skin.roughness:.2f}", f"{skin.brush:g}") for name, steps, skin in (
                    ("Face", INSTRUMENT.knob, silver.skins[FACE]), ("Edge", INSTRUMENT.knob, silver.skins[EDGE]), ("Groove", INSTRUMENT.knob, silver.skins[WALL]),
                    ("Skirt", INSTRUMENT.skirt, done(INSTRUMENT.skirt).skins[FACE]))], 
                          heads=("A knob, from the front", "what was done", "rough", "brush"), left=(1,)), gap=16),
            kit.figure(spun(turn), code="rotation=(0, 0, 0)   rotation=(0, 0, -pi / 2)", 
                       caption="One lamp and nothing else. The skirt, the knurl, the groove, the edge and the face are five turned bodies."), spans=(5, 7)),
        kit.columns(
            box(across([said(name, code=", ".join(f"{word}={value}" for word, value in each.items())) for name, each in samples.KNURLS.items()]),
                laid(drums, 32, 32, 903, tall=21, lean=66, turn=0),
                text("Two rollers of opposite hand leave rows of pyramids, one roller leaves ridges. A crest that is pressed flat holds a point of light, and a sharp one none.",
                     classes="caption"), gap=6),
            box(across([said("Cut", code="a mesh"), said("Drawn on", code="normal_texture=")]),
                laid(pair, 28, 24.5, 440, tall=21, lean=80, turn=0),
                text("A drawing of the slopes takes the light too. Its outline gives it away: it is a circle, and no crest hides what is behind it.", classes="caption"), gap=6),
            spans=(8, 4)),
        note="A lathe leaves a groove round everything it touches.", code=f"pitch={INSTRUMENT.pitch}")


def engraved():
    letters, lost = cuts.lettering()
    kinds = {"printed": ("Printed", "It lies on the face and has no edge."), "cut": ("Cut", "One wall lit, one dark. From below they change places."),
             "filled": ("Cut and filled", f"The paint is {samples.WIPED:g} down, and the wall over it has a line of light.")}
    raking = {name: replace(panel, illuminance=0.35 * panel.illuminance) for name, panel in BENCH.items() if name != "Over"}
    high, low = ({**raking, "Key": replace(LIGHTS["Key"], azimuth="-28deg", elevation=elevation, illuminance=5200)} for elevation in ("68deg", "-24deg"))

    def lit_by(panels):
        return laid([group(samples.legend(each), position=(0, 0, 6)) for each in kinds], 20.3, 13.2, 892, tall=6, turn=0, lean=22, panels=panels)
    grooves = {"empty": "Square", "v": "V", "flush": "Filled level", "sunk": "Wiped hollow"}
    return kit.section(
        "Engraved and filled",
        drawing(letters, 176),
        kit.columns(
            box(across([said(name) for name, _ in kinds.values()]), lit_by(high), lit_by(low),
                across([said(caption=words) for _, words in kinds.values()]), text("The lamp above, and then below.", classes="caption"), gap=6),
            box(across([box(said(name), drawing(cuts.groove(kind, samples.WIPED), 184), gap=4) for kind, name in grooves.items()],
                       grid_template_columns="repeat(2, minmax(0px, 1fr))", gap=(10, 10)), gap=6), spans=(8, 4)),
        note=f"Words are cut by a tool {CUTTER} wide that goes round inside them. In ink is what it leaves, in red what it cannot enter: of letters 2 high, {lost[-1]:.0%}. "
             "The panel's small words had one half as wide.", code="reached(words(...), cutter=0.3)")


def behind_glass(time):
    needle = computed(lambda: -meter.angle_of(meter.needle_at(time())))
    aside = radians(35)
    # What each has, whether a window is there for its pane to mirror, and how far it is turned: the last to the viewer's left, so that the eye
    # stands at the right of it, as it does in the drawing.
    shown = [("Bare", dict(glass=False, lamp=0), False, 0), ("Under glass", dict(lamp=0), False, 0), ("With a window to mirror", dict(lamp=0), True, 0),
             ("Lit from inside", {}, True, 0), (f"From {degrees(aside):.0f}° aside", {}, False, -aside)]
    each = [group(group(meter.movement(needle, METER, **said), meter.tray(METER), samples.bezel(), rotation=(0, turned, 0)),
                  bright((-19, 3, 0), None, 300, 17, 62) if window else [], position=(80 * (at - 2), 0, 0))
            for at, (_, said, window, turned) in enumerate(shown)]
    scene = stand(*each, camera((0, 0, 1200), (0, 0, 0), orthographic=56, near=20, far=2000), panels=LIGHTS, reach=400, target=(0, 0, 0),
                  floor=False, far=True, height=WIDTH / 400 * 56)
    hidden, wrong = meter.misread(aside, METER)
    marks = np.linspace(0, meter.LOOP, 721)

    def held(at: float) -> float:
        return max(-24.0, meter.peak_at(at))
    series = {
        "played": [(at, -24.0 if (level := meter.played(at)) is None else level - meter.range_at(at)) for at in marks],
        "needle": [(at, max(-24.0, min(7, meter.reading(meter.needle_at(at + meter.LOOP))))) for at in marks],
        "peak": [(at, held(at)) for at in marks],
    }

    def threshold(pen: Graphics, field):
        """The level at which the lamp lights."""
        level = field.y(meter.OVER)
        pen.stroke(INK)
        pen.stroke_width(0.8)
        pen.stroke_dasharray([2, 3])
        pen.line(field.left, level, field.right, level)
        pen.stroke_dasharray(None)
        pen.no_stroke()
        pen.fill(INK)
        pen.text_style(font_family=kit.SANS, font_size=10, font_weight=500)
        pen.text(f"OVER lights at {meter.OVER:+.0f}", field.x(7.5), level - 4)

    def now(what: Callable[[float], float]):
        return computed(lambda: f"{what(time()):+.1f}".replace("-", "−") if what(time()) > -40 else "under −40")
    return kit.section(
        "Behind glass",
        box(across([said(name) for name, *_ in shown]), scene, gap=6),
        kit.columns(
            box(drawing(cuts.meter_cut(METER, aside, hidden), 250),
                text(f"From {degrees(aside):.0f}° to the right the needle hides a place {-hidden:.1f} to the left of where it stands, and 0 is read as {wrong:+.1f} dB. ".replace("-", "−") +
                     "Its image in the strip under the scale is as far off the other way: where the two lie on each other, the eye is square to the card.",
                     classes="caption"),
                text("A pane is seen by what it mirrors. The second has the ring of its ground edge and nothing more: all that stands round this room is far off, "
                     "and a flat pane seen straight on shows one point of that. The window stands 300 away, and so has edges.", classes="caption"), gap=8),
            box(kit.chart(series, threshold, x=(0, meter.LOOP), y=(-24, 10), marked="needle", at=computed(lambda: time() % meter.LOOP), height=250,
                          y_ticks=[-20, -10, 0, 6], x_tick_format=lambda at: f"{at:g} s"),
                kit.table([("Played", "what is given", now(lambda at: -60 if meter.played(at) is None else meter.played(at) - meter.range_at(at))),
                           ("Needle", f"99% of the way in {meter.RISE:g} s, and {meter.OVERSHOOT:.2%} past", now(lambda at: meter.reading(meter.needle_at(at)))),
                           ("Peak", f"the loudest of the last {meter.HOLD:g} s, of no mass", now(meter.peak_at)),
                           ("OVER", f"a lamp, lit while the peak is {meter.OVER:+.0f} dB or more", computed(lambda: "lit" if meter.over_at(time()) else "dark"))],
                          heads=("Now", "", "dB"), left=(1,), marked=1, grid_template_columns="90px minmax(0px, 1fr) 80px"), gap=10), spans=(4, 8)),
        note="Bursts of 300, 100, 20 and 10 ms are played, each as loud or louder. The needle shows the first in full and hardly the last. "
             "The peak reading sees them all, and the lamp lights for the last alone.",
        code="needle_at(time), peak_at(time)")


def fit():
    buttons = [group(samples.fitted(gap, aside), position=(0, 0, 8)) for gap, aside in GAPS]
    heads = ((0.3, "Proud 0.3", "Its rim is lit, and throws a shade."), (0.0, "Level", "A line round it, and no shade."),
             (-0.5, "Sunk 0.5", "The cone shows round it, and shades it."))
    had = {2 * WINDOW_CORNER: "What the meter's window has.", 2 * READOUT_CORNER: "What the window of the readout has."}
    corners = [(tool / 2, f"Cutter of {tool}", had.get(tool, "Slow, and it breaks.")) for tool in (1, 3, 6)]
    # A lamp low at the left, and narrow, so that the map of its shadow is all spent on three screws.
    side = {name: replace(BENCH[name], illuminance=300, shadows=False) for name in ("Over", "Strip", "Paper")}
    low = spot_light((-156, 26, 33), (0, 0, 0), color="#fff6ea", intensity=lumens(9000, 164), inner_cone_angle="6deg", outer_cone_angle="8deg", radius=3, range=400,
                     shadows=True, shadow_normal_bias=0.3)
    return kit.section(
        "Fit",
        box(across([said(f"{gap:g}" + (f", and {aside:g} aside" if aside else "")) for gap, aside in GAPS]),
            across([drawing(cuts.gap_cut(gap, aside), 92) for gap, aside in GAPS], column_gap=8),
            laid(buttons, 19.2, 18.8, turn=0, lean=5, tall=7, lamp=90),
            across([said(caption=words) for words in ("A hairline. It would show any error of centring.", "A line, as dark as ink.", "A groove. It draws the button from across a room.",
                                                      "A ditch, and it is seen before the button is.", "0.5 at one side and 0.1 at the other. An eye finds that first.")]), gap=6),
        kit.columns(
            *(box(across([said(name) for _, name, _ in group_]), across([drawing(cut(each), 92) for each, *_ in group_], column_gap=8),
                  laid([group(made(each), position=(0, 0, 7)) for each, *_ in group_], pitch, high, 670, **lit),
                  across([said(caption=words) for *_, words in group_]), gap=6)
              for group_, made, cut, pitch, high, lit in (
                  (heads, samples.held, cuts.screw_cut, 8.2, 7.9, dict(tall=14, turn=0, lean=34, panels=side, extra=low)),
                  (corners, samples.cornered, lambda radius: cuts.pocket_corner(2 * radius), 30, 28.9, dict(tall=7, turn=-10, lean=32)))),
            spans=(6, 6)),
        note="Round a button, a screw and a window, in millimetres. The dark in a gap is what says that two parts are two.", code=f"gap={INSTRUMENT.gap}")


APART = {"Screws": 176, "Range knob": 138, "Trim": 138, "Buttons": 138, "Panel": 92, "Spindles": 52, "Lamps": 52, "Socket": 52, "Readout": 158,
         "Glass, card and needle": 20, "Body": -40, "Feet": -40, "Back": -84}


def still_page():
    """The page of the readout as it stands while a steady 0 dB is played, for an instrument that is drawn once."""
    page = Tree(270, 90)
    page.render(readout(lambda: STEADY))
    return page


def apart():
    high, middle, edge = 510, HIGH / 2 + 5, f"edge {INSTRUMENT.edge:g}"
    # A part, what was done to it, its sizes, a place on it, and whether its number stands over the picture or under it.
    parts = (
        ("Screws, 8", "turn", "Ø5.8, M3 × 9", (97.2, middle + 33.2, 176), True), ("Range knob", INSTRUMENT.knob, f"Ø{2 * RANGE[2]:g} × {TALL:g}, knurl {INSTRUMENT.pitch:g}", (32, 66, 146), True),
        ("Trim knob", INSTRUMENT.knob, f"Ø{2 * TRIM[2]:g} × 11, straight", (83, 74, 144), True), ("Buttons, 2", INSTRUMENT.knob, "Ø8", (-26.5, 17, 138), False),
        ("Panel", INSTRUMENT.panel, f"{WIDE - 8.5:g} × {HIGH - 8.5:g} × 3, {edge}", (-66, 10.5, 92), False), ("Lamps, 3", "turn", "Ø7.8, a dome of 4.6", (-8, 76, 54), True),
        ("Socket", "turn", "Ø9.2, for a plug of 6.3", (-8.5, 23.5, 46.5), True), ("Readout", "", f"{READOUT[2] + 1:g} × {READOUT[3] + 1:g}, a page", (84, 33.6, 157), False),
        ("Spindles, 2", "turn", "Ø6, a bush of 7", (32, 57, 48), True), ("Movement", "", f"{METER.wide:g} × {METER.high:g}, needle {METER.radius:g}", (-60, 76, 14), True),
        ("Case", INSTRUMENT.body, f"{WIDE:g} × {HIGH:g} × {DEEP:g}, edge {INSTRUMENT.chamfer:g}", (-20, 89, -60), True), ("Feet, 4", "turn blast black", "Ø14 × 5", (-86, 1, -44), False),
        ("Back", INSTRUMENT.body + " engrave fill", "two sockets, slots for the air", (-60, 84, -131), True), ("Number plate", INSTRUMENT.number, "46 × 22 × 0.8, two rivets", None, True))
    whole = assembled(INSTRUMENT, needle=-meter.angle_of(0), ranged=-detent(0), page=still_page(), apart=APART, fine=3)
    space = stand(whole.body, eye((-900, 330, 660), (0, 34, 24), "10.8deg"), panels={name: each for name, each in LIGHTS.items() if name != "Rim"},
                  reach=150, height=high, width=WIDTH)
    marked = [(at, place, over) for at, (*_, place, over) in enumerate(parts, 1) if place]
    ends = seen_at(space, [place for _, place, _ in marked])

    def numbers(pen: Graphics):
        """A number for each part, in the order in which they stand across the picture, no two on one place."""
        pen.text_style(font_family=kit.SANS, font_size=11, font_weight=700)
        pen.text_align("center")
        for above, level, foot in ((True, 28, 45), (False, high - 43, high - 43)):
            taken_ = -100.0
            for x, y, at in sorted((x, y, at) for (at, _, over), (x, y) in zip(marked, ends()) if over == above):
                stands = taken_ = max(x, taken_ + 26)
                pen.stroke("rgb(255 255 255 / 0.8)")
                pen.stroke_width(0.8)
                pen.line(x, y, stands, foot)
                pen.no_stroke()
                pen.fill("#ffffff")
                pen.circle(x, y, 2)
                pen.rect(stands - 9, level, 18, 17)
                pen.fill(INK)
                pen.text(f"{at}", stands, level + 12.5)

    def behind():
        body = assembled(INSTRUMENT, needle=-meter.angle_of(0), ranged=-detent(0), page=still_page(), fine=3).body
        return stand(group(body, rotation=(0, pi, 0), position=(0, 0, -DEEP)), eye((-300, 210, 900), (0, 42, -23), "9.4deg"))

    def number():
        return stand(group(back(INSTRUMENT, 5), position=(0, HIGH / 2 + 5, 0)), eye((-190, 120, 420), (-69.6, 47, 0), "4.4deg"), reach=70)
    return kit.section(
        "Taken apart",
        box(space, canvas(numbers, position="absolute", inset=0), position="relative", height=high),
        kit.columns(
            box(kit.figure(still(behind, 440, 236), label="From behind"),
                kit.figure(still(number, 440, 236), index=len(parts), label="Number plate", caption="Riveted to the back, and made by a list of its own."), gap=18),
            kit.table([(kit.tag(f"{at}", name), text(steps or "bought in, if there were a shop", classes="code"), size) for at, (name, steps, size, *_) in enumerate(parts, 1)],
                      heads=("Part", "What was done to it, in order", "Millimetres"), left=(1,)), spans=(4, 8)),
        note="Every part is drawn out along one axis, the way it would come off. The case is hollowed from both sides, down to a floor that is left between.",
        code="assembled(INSTRUMENT, apart=APART)")


def changed():
    size = 325, 200
    less = {name: panel for name, panel in LIGHTS.items() if name != "Key"}

    def one(label: str, code: str, caption: str, making: Making = INSTRUMENT, seen=((-330, 262, 900), (-3, 41, -20), "9.6deg"), **words):
        body = assembled(making, needle=-meter.angle_of(1), ranged=-detent(10), over=False, page=still_page(), fine=2).body
        return kit.figure(still(lambda: stand(body, eye(*seen), turn=radians(-10), **words), *size), label=label, code=code, caption=caption)
    make = INSTRUMENT._replace
    black = "mill pocket blast black chamfer engrave fill"
    return kit.section(
        "One thing changed",
        kit.comparison(
            one("Another dye", 'body="... blast red chamfer"', "The edge does not care what it was cut through.", make(body="saw square mill pocket blast red chamfer")),
            one("Edge before the dye", 'body="... chamfer blast black"', "One word moved. The outline goes with it.", make(body="saw square mill pocket chamfer blast black")),
            one("A wider edge", "chamfer=2.4", "A second face all round.", make(chamfer=2.4)),
            one("A black panel", 'panel="... blast black ...", enamel="#e9e6dc"', "The words are filled pale, and the edges draw the openings.",
                make(panel=black, enamel="#e9e6dc")),
            one("The key left out", 'del LIGHTS["Key"]', "The table goes cold, and of three fans on a knob two are left.", panels=less),
            one("Rectangles alone", "spun=False", "The same light with no ball in it, and three fans run into one.", spun=False),
            one("In a white tent", "panels=TENT", "White in every mirror, and the knobs are flat discs.", panels=TENT, ground="#d6d3cc", wall="#c9c6bf"),
            one("From the table", "eye((-240, 22, 700), ...)", "The dark under it is laid by hand, and holds.", seen=((-240, 22, 700), (-3, 44, -20), "12deg")),
            columns=4),
        note="The whole of it, made again by the same call.", code="assembled(INSTRUMENT._replace(...))")


@sketch(size=(1440, 8170), capture_at=CAPTURE, pixel_ratio=2)
def metal_instrument():
    time = use_time()
    turn = computed(lambda: -radians(SWING) * sin(tau * time() / ROUND))
    needle = computed(lambda: -meter.angle_of(meter.needle_at(time())))
    ranged = computed(lambda: -detent(meter.range_at(time())))
    lit = computed(lambda: meter.over_at(time()))
    page = Tree(270, 90)
    page.render(readout(time))
    whole = assembled(INSTRUMENT, needle=needle, ranged=ranged, over=lambda on, off: computed(lambda: on if lit() else off), page=page, fine=6)
    space = stand(whole.body, *beside(), bright(PANE, EYE[0], 230, 15, 62), eye(*EYE), panels=LIGHTS, turn=turn, height=700)
    return kit.stage(
        box(space, named(space), position="relative", flex_shrink=0),
        in_what_order(),
        crossing(),
        how_wide(),
        the_knob(time, turn),
        engraved(),
        behind_glass(time),
        fit(),
        apart(),
        changed(),
        title="Metal, by what was done to it",
        subtitle=f"A surface looks like the last thing that was done to it. An audio level meter that nobody sells, "
                 f"made from a block in {len(INSTRUMENT.body.split())} words.",
        footer="Metal here mirrors the lamps and the room and never the part beside it: a knob is not seen in the panel it stands on. The dark under the instrument and behind "
               "its openings is laid by hand.",
        stylesheet=[
            kit.STYLESHEET,
            rule(".across", display="grid"),
            rule(".said", gap=2, padding_right=10, min_width=0),
            rule(".crossed", display="grid", grid_template_columns=f"{SIDE}px minmax(0px, 1fr)", align_items="start"),
            rule(".lead", font_size=14, line_height=1.35),
            rule(".code", font_size=9.5, white_space="pre-line"),
        ])
