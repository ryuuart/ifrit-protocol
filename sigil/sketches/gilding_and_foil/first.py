"""What is said before the sections: the three sheets flat in their colours, the shortest sketch there is, and where gold looks."""

from dataclasses import fields
from math import atan, atan2, cos, degrees, pi, sin

import numpy as np

from sigil import Graphics, finishing, kit
from sigil.elements import box, canvas, grid, image, text
from sigil.finishing import FOIL, Finish, sheet
from sigil.signals import computed
from sigil.world import camera, lumens, plane, rect_light

from gilding_and_foil import hero
from gilding_and_foil.artwork import (BLACK, FILMED, FINISHES, GILT, GLOSS, GRAINS, LEAF, NIGHT, PAPER, PRESSED, PUSHED, RAISED, RED, SHELL, case, spread, wrapper)
from gilding_and_foil.look import ASH, CREAM, INKED, filled, stroked, words
from gilding_and_foil.look import RED as ACCENT
from gilding_and_foil.shape import BOARD, CASE, FLAP, HIGH, PAGE, SPINE, THICK, TURN, WRAPPER
from gilding_and_foil.stocks import CLOTH_COLOR

NAMES = {
    GILT: ("foil", "FOIL"), RAISED: ("raised foil", "RAISED_FOIL"), FILMED: ("filmed foil", "FILMED_FOIL"), LEAF: ("burnished leaf", "BURNISHED_LEAF"),
    SHELL: ("shell gold", "METALLIC_INK"), GLOSS: ("varnish", "VARNISH"), PRESSED: ("pushed down", "DEBOSS"), PUSHED: ("pushed up", "BLIND_EMBOSS"),
    BLACK: ("ink, from type", "INK"), RED: ("red ink, from type", "INK"), NIGHT: ("ink, a solid", "INK"),
}


def as_written(name: str, made: Finish) -> str:
    """How a finish is made of a ready one, as code: only what it changes."""
    ready = getattr(finishing, name)
    changed = [f"{field.name}={'GRAINS' if getattr(made, field.name) is GRAINS else repr(getattr(made, field.name))}"
               for field in fields(made) if getattr(made, field.name) != getattr(ready, field.name)]
    return f"replace({', '.join([name, *changed])})" if changed else name


def artwork():
    """The three sheets at one scale, each on its stock, with the lines they are folded along and how long each part is."""
    sheets = [("The case, on cloth", case(), CLOTH_COLOR, CASE["high"], [("turn-in", CASE["back"]), ("back board", BOARD), ("joint", CASE["spine"] - CASE["back"] - BOARD), ("spine", SPINE),
                                                                        ("joint", CASE["front"] - CASE["spine"] - SPINE), ("front board", BOARD), ("turn-in", CASE["back"])]),
              ("The title, on a laid sheet", spread(), "#efe7d6", PAGE[1], [("plate", PAGE[0]), ("title", PAGE[0])]),
              ("The wrapper, on a smooth sheet", wrapper(), "#f1eadc", HIGH, [("flap", FLAP), ("back", BOARD), ("spine", SPINE), ("front", BOARD), ("flap", FLAP)])]
    long = CASE["long"] + 2 * PAGE[0] + WRAPPER["long"]
    gap = 22
    scale = (1360 - 2 * gap) / long                 # units of the page to one of the scene

    def folded(parts, high: float, over: float):
        def lines(pen: Graphics) -> None:
            at = 0.0
            for name, wide in parts:
                stroked(pen, ACCENT, 0.7)
                pen.line(at, high, at, high + 16)
                if at:
                    stroked(pen, ACCENT, 0.7, (3, 3))
                    pen.line(at, 0, at, high)
                # A part too narrow for its name has it a line lower.
                lower, middle = (0 if wide * scale > 26 else 25), at + wide * scale / 2
                if lower:
                    stroked(pen, ACCENT, 0.7)
                    pen.line(middle, high + 4, middle, high + 26)
                words(pen, name, middle, high + 12 + lower, 10, INKED, 500, "center")
                words(pen, f"{100 * wide:.0f}", middle, high + 24 + lower, 9.5, ASH, align="center")
                at += wide * scale
            stroked(pen, ACCENT, 0.7)
            pen.line(at, high, at, high + 16)
            if over:
                # What is turned in at head and tail, with the corners cut off so that no more than two lie on one another.
                side, long = parts[0][1] * scale, at
                filled(pen, kit.PALETTE.background)
                for x, way in ((0, 1), (long, -1)):
                    for y, down in ((0, 1), (high, -1)):
                        pen.polygon([(x - way, y - down), (x + way * (side - 3), y - down), (x - way, y + down * (over - 3))])
                stroked(pen, ACCENT, 0.7, (3, 3))
                for y in (over, high - over):
                    pen.line(0, y, long, y)
                for y in (over / 2, high - over / 2):
                    words(pen, f"turn-in, {100 * over / scale:.0f}", side + 5, y + 3.2, 9, CREAM)
                # How high a board is stands beside it, along the fold of the turn-in.
                filled(pen, CREAM)
                pen.push()
                pen.translate(side / 2 + 3.2, high / 2)
                pen.rotate(-pi / 2)
                words(pen, f"{100 * (high - 2 * over) / scale:.0f} high", 0, 0, 9, CREAM, align="center")
                pen.pop()
        return lines

    shown = []
    for name, tree, stock, high, parts in sheets:
        wide, tall, over = sum(each for _, each in parts) * scale, high * scale, TURN * scale if stock == CLOTH_COLOR else 0
        shown.append(box(text(name, classes="small"), box(image(tree, width=wide, height=tall, background=stock), canvas(folded(parts, tall, over), position="absolute", left=0, top=0, width=wide + 1, height=tall + 52),
                                                         position="relative", width=wide, height=tall + 52), gap=6))
    entries = grid(*(box(box(background=color, width=26, height=26, flex_shrink=0),
                         box(text(NAMES[color][0], classes="small"), text(as_written(NAMES[color][1], finish), classes="code", font_size=9.4, line_height=1.3), gap=1),
                         flex_direction="row", gap=9) for color, finish in FINISHES.items()),
                   box(box(background=PAPER, border=(1, "solid", kit.PALETTE.rule), width=26, height=26, flex_shrink=0),
                       box(text("letters left out of a solid", classes="small"), text("no finish: the colour it is drawn in", classes="code", font_size=9.4), gap=1), flex_direction="row", gap=9),
                   grid_template_columns="repeat(4, 1fr)", gap=(12, 18))
    return box(box(*shown, flex_direction="row", justify_content="space-between"), entries, gap=14)


IMPORTS = """from math import cos, sin
from sigil import Graphics, kit, sketch, use_time
from sigil.finishing import FOIL, sheet
from sigil.signals import computed
from sigil.world import camera, lumens, plane, rect_light
"""


def gilt(time):
    title = Graphics(440, 110)
    title.text("Gold foil", 22, 82, font_family="Didot", font_size=92)
    turn = computed(lambda: 0.56 * sin(0.4 * time()))
    lamp = rect_light(computed(lambda: (4 * sin(turn()), 0, 4 * cos(turn()))),
                      width=1.6, height=4,
                      intensity=lumens(900, 4, width=1.6, height=4))
    return kit.studio(plane(4.4, 1.1, material=sheet((title, FOIL))), lamp,
                      camera((0, 0, 4), fov=0.273))


def fewest(time):
    # The listing is whole: what is above the function and what hands it the clock stand with it.
    written = kit.source(gilt).replace("def gilt(time):", "@sketch(size=(1100, 275))\ndef gilt():\n    time = use_time()")
    return kit.listing(IMPORTS + "\n" + written, font_size=9.6, line_height=1.45, marked=("FOIL", "sheet", "rect_light")), box(
        box(gilt(time), height=167),
        grid(*(box(box(gilt(lambda at=at: at), height=53), text(f"at {at:g} s", classes="tiny"), gap=2) for at in (0, 2, 4)), grid_template_columns="repeat(3, 1fr)", gap=8), gap=8)


def where_it_looks(time):
    """The book from above, as it stands in the picture and to scale: the eye, where three places of the board send the line of sight, and the lamp."""
    lamp = hero.LAMPS["Lamp"]
    spread_of = atan(lamp.width / 2 / lamp.away)
    places = 0.10, BOARD / 2, BOARD - 0.10

    def now():
        """How far round the board faces, where the lamp is, and from each of the three places where it sends the line of sight and how far aside of the lamp."""
        sway = hero.sway(time())
        faces, stands, rays = hero.TURNED + sway, lamp.stands(hero.LAMP_TURN * sway), []
        for across in places:
            at = hero.stood((across, HIGH / 2, THICK / 2), hero.STOOD, faces)
            sent = hero.mirrored(hero.EYE, at, faces)[0]
            rays.append((at, sent, sent - atan2(stands[0] - at[0], stands[2] - at[2])))
        return faces, stands, rays

    def apart() -> str:
        return f"{abs(degrees(now()[2][1][2])):.0f}°"

    def plan(pen: Graphics) -> None:
        faces, stands, rays = now()
        scale = (pen.width - 40) / 9.2
        left, top = 46 - scale * hero.STOOD[0], 50 - scale * hero.STOOD[2]

        def on(x: float, _, z: float) -> tuple[float, float]:
            return left + scale * x, top + scale * z

        for at, sent, aside in rays:
            meets = abs(aside) < spread_of
            # As far as the lamp, or to the edge of the drawing where that is nearer.
            far = min(np.hypot(stands[0] - at[0], stands[2] - at[2]), ((pen.width - left) / scale - at[0]) / sin(sent))
            stroked(pen, ASH, 0.8)
            pen.line(*on(*hero.EYE), *on(*at))
            stroked(pen, ACCENT if meets else INKED, 2 if meets else 1)
            pen.line(*on(*at), *on(at[0] + far * sin(sent), 0, at[2] + far * cos(sent)))
        filled(pen, CLOTH_COLOR)
        corners = [(0, THICK / 2), (BOARD, THICK / 2), (BOARD, -THICK / 2), (0, -THICK / 2), (-0.17, 0)]
        pen.polygon([on(*hero.stood((x, 0, z), hero.STOOD, faces)) for x, z in corners])
        stroked(pen, "#d9a520", 2.5)
        pen.line(*on(*hero.stood((0, 0, THICK / 2), hero.STOOD, faces)), *on(*hero.stood((BOARD, 0, THICK / 2), hero.STOOD, faces)))
        middle = lamp.at
        toward = atan2(middle[0] - stands[0], middle[2] - stands[2])
        half = lamp.width / 2
        stroked(pen, ACCENT, 6)
        pen.line(*on(stands[0] - half * cos(toward), 0, stands[2] + half * sin(toward)), *on(stands[0] + half * cos(toward), 0, stands[2] - half * sin(toward)))
        filled(pen, INKED)
        pen.circle(*on(*hero.EYE), 4)
        words(pen, "eye", on(*hero.EYE)[0] + 10, on(*hero.EYE)[1] + 4, 11, INKED, 500)
        words(pen, "lamp", on(*stands)[0] + 4, on(*stands)[1] + scale * half + 20, 11, ACCENT, 500, "right")

    return (kit.numeral(computed(apart), font_size=92), text("between the lamp and where the front board sends the line of sight, at its middle", classes="caption"),
            canvas(plan, height=376),
            text(f"From above, to scale. The lamp is {2 * degrees(spread_of):.0f} degrees wide seen from the board, so a place of it burns where the two are closer than half of that, in red. "
                 "The rest is brown, for there the gold has only a dark room to show.", classes="caption"))
