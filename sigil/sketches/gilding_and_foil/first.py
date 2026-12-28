"""What is said before the sections: the three sheets flat in their colours, the shortest sketch there is, and where gold looks."""

from dataclasses import fields
from math import atan, atan2, cos, degrees, sin

from sigil import Graphics, finishing, kit
from sigil.elements import box, canvas, grid, image, text
from sigil.finishing import FOIL, Finish, sheet
from sigil.signals import computed
from sigil.world import camera, lumens, plane, rect_light

from gilding_and_foil import hero
from gilding_and_foil.artwork import (BLACK, FILMED, FINISHES, GILT, GLOSS, GRAINS, LEAF, NIGHT, PAPER, PRESSED, PUSHED, RAISED, RED, SHELL, case, spread, wrapper)
from gilding_and_foil.look import ASH, INKED, filled, stroked, words
from gilding_and_foil.look import RED as ACCENT
from gilding_and_foil.shape import BOARD, CASE, FLAP, HIGH, PAGE, SPINE, WRAPPER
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
    sheets = [("The case, on cloth", case(), CLOTH_COLOR, HIGH, [("turn-in", CASE["back"]), ("back board", BOARD), ("", CASE["spine"] - CASE["back"] - BOARD), ("spine", SPINE),
                                                                 ("", CASE["front"] - CASE["spine"] - SPINE), ("front board", BOARD), ("turn-in", CASE["back"])]),
              ("The title, on a laid sheet", spread(), "#efe7d6", PAGE[1], [("plate", PAGE[0]), ("title", PAGE[0])]),
              ("The wrapper, on a smooth sheet", wrapper(), "#f1eadc", HIGH, [("flap", FLAP), ("back", BOARD), ("spine", SPINE), ("front", BOARD), ("flap", FLAP)])]
    long = CASE["long"] + 2 * PAGE[0] + WRAPPER["long"]
    gap = 22
    scale = (1360 - 2 * gap) / long                 # units of the page to one of the scene

    def folded(parts, high: float):
        def lines(pen: Graphics) -> None:
            at = 0.0
            for name, wide in parts:
                stroked(pen, ACCENT, 0.7)
                pen.line(at, high, at, high + 16)
                if at:
                    stroked(pen, ACCENT, 0.7, (3, 3))
                    pen.line(at, 0, at, high)
                if name and wide * scale > 26:
                    words(pen, name, at + wide * scale / 2, high + 12, 10, INKED, 500, "center")
                    words(pen, f"{100 * wide:.0f}", at + wide * scale / 2, high + 24, 9.5, ASH, align="center")
                at += wide * scale
            stroked(pen, ACCENT, 0.7)
            pen.line(at, high, at, high + 16)
        return lines

    shown = []
    for name, tree, stock, high, parts in sheets:
        wide, tall = sum(each for _, each in parts) * scale, high * scale
        shown.append(box(text(name, classes="small"), box(image(tree, width=wide, height=tall, background=stock), canvas(folded(parts, tall), position="absolute", left=0, top=0, width=wide + 1, height=tall + 28),
                                                         position="relative", width=wide, height=tall + 28), gap=6))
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
    return kit.listing(IMPORTS + "\n" + written, font_size=9.6, line_height=1.45, marked=("FOIL", "sheet", "rect_light")), box(gilt(time), height=167)


def where_it_looks(time):
    """The book from above, as it stands in the picture: the eye, where its board sends the line of sight, and the lamp."""
    lamp = hero.PANELS["Lamp"]
    at = (hero.STOOD[0] + 0.6, hero.STOOD[2] + 0.5)
    spread_of = atan(lamp.width / 2 / lamp.distance)

    def now() -> tuple[float, float, float]:
        """How far round the board faces, where it sends the line of sight, and where the lamp stands."""
        sway = hero.sway(time())
        faces = hero.TURNED + sway
        toward = atan2(hero.EYE[0] - at[0], hero.EYE[2] - at[1])
        return faces, 2 * faces - toward, lamp.azimuth + hero.PANELS_TURN * sway

    def apart() -> str:
        _, sent, stands = now()
        return f"{abs(degrees(sent - stands)):.0f}°"

    def plan(pen: Graphics) -> None:
        faces, sent, stands = now()
        toward = 2 * faces - sent
        x, y, long = 86, 34, 210
        meets = abs(sent - stands) < spread_of

        def place(turned: float, far: float) -> tuple[float, float]:
            return x + far * sin(turned), y + far * cos(turned)

        filled(pen, kit.PALETTE.cell)
        pen.polygon([(x, y), place(stands - spread_of, long), place(stands + spread_of, long)])
        stroked(pen, INKED, 1)
        pen.line(x, y, *place(toward, long))
        stroked(pen, ACCENT if meets else INKED, 2 if meets else 1)
        pen.line(x, y, *place(sent, long - 6))
        stroked(pen, ASH, 0.8, (3, 3))
        pen.line(x, y, *place(faces, 176))
        filled(pen, CLOTH_COLOR)
        half, thick = 44, 21
        ends = [(-half, 0), (half, 0), (half, -thick), (-half, -thick)]
        pen.polygon([(x + along * cos(faces) + out * sin(faces), y - along * sin(faces) + out * cos(faces)) for along, out in ends])
        stroked(pen, "#d9a520", 2)
        pen.line(x - half * cos(faces), y + half * sin(faces), x + half * cos(faces), y - half * sin(faces))
        stroked(pen, ACCENT, 6)
        pen.line(*place(stands - spread_of, long), *place(stands + spread_of, long))
        filled(pen, INKED)
        pen.circle(*place(toward, long + 8), 4)
        words(pen, "eye", place(toward, long)[0] + 12, place(toward, long)[1] + 12, 11, INKED, 500)
        words(pen, "lamp", place(stands, long)[0] - 4, place(stands, long)[1] + 24, 11, ACCENT, 500)
        words(pen, "the board", place(faces, 176)[0], place(faces, 176)[1] + 13, 10.5, ASH, align="center")
        words(pen, "faces here", place(faces, 176)[0], place(faces, 176)[1] + 26, 10.5, ASH, align="center")

    return (kit.numeral(computed(apart), font_size=92), text("between the lamp and where the front board sends the line of sight, at its middle", classes="caption"),
            canvas(plan, height=262),
            text(f"Seen from above. The lamp is {2 * degrees(spread_of):.0f} degrees wide in it, so the board burns where the two are closer than half of that. "
                 "Ink sends the same to every eye; gold sends each eye what stands there.", classes="caption"))
