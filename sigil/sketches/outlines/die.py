"""The die that cuts such a sheet: steel rules let into a board of birch, and a tool beside each of them for what it leaves.

Lengths are millimetres. A rule stands 23.8 high and goes through a board of 18, so 5.8 of it are seen. The rubber stands
higher than that. A press squeezes it, and when the press lets go it pushes the card up off the edges.
"""

from functools import lru_cache
from math import hypot, pi, sin, tau

import numpy as np

from outlines.drawn import INK, RED, drawing, filled, lined, placed, small
from outlines.measured import parted
from outlines.things import Balloon, Plate, Stamp, Tag, Ticket
from sigil import Image, Path, kit, paths, shapes, solids, use_time
from sigil.elements import Element, column, row, text
from sigil.signals import computed
from sigil.world import camera, cylinder, group, instances, material, model

UNIT = 0.02                                     # of the scene, to a millimetre
WIDE, HIGH, BOARD = 170, 96, 18                 # of the board
STANDS, THICK = 23.8, 0.71                      # a two point rule
SPONGE, CLEAR = 7, 2.2                          # how high the rubber stands above the board, which is higher than a rule, and how far inside one
FOAM = "#5b6a63"


def strips(outline: Path, thick: float = THICK) -> Path:
    """Rules bent to an outline: every piece of it as a strip as thick as a rule."""
    whole = Path()
    here = begun = (0.0, 0.0)
    for command, numbers in outline.segments():
        if command == "M":
            here = begun = numbers
            continue
        end = begun if command == "Z" else numbers[-2:]
        if hypot(end[0] - here[0], end[1] - here[1]) > 1e-6:
            piece = Path()
            piece.move_to(*here)
            {0: lambda: piece.line_to(*begun), 2: lambda: piece.line_to(*numbers), 4: lambda: piece.quadratic_curve_to(*numbers),
             6: lambda: piece.bezier_curve_to(*numbers)}[len(numbers)]()
            count = 2 if len(numbers) < 4 else 11
            places = [piece.point_at_length(at) for at in np.linspace(0, piece.length(), count)]
            sides = [[(x - side * thick / 2 * sin(turn), y + side * thick / 2 * np.cos(turn)) for x, y, turn in places] for side in (1, -1)]
            whole.extend(Path.polygon(sides[0] + sides[1][::-1]))
        here = end
    return whole


@lru_cache
def birch(seed: int = 5) -> tuple[Image, Image]:
    """The face of a board and its edge: long grain, and one ply across another."""
    chance = np.random.default_rng(seed)

    def grain(across: int, down: int, long: float, fine: float) -> np.ndarray:
        waves_x, waves_y = np.meshgrid(np.fft.fftfreq(across), np.fft.fftfreq(down))
        noise = np.fft.ifft2(np.fft.fft2(chance.normal(size=(down, across))) * np.exp(-(waves_x * long) ** 2 - (waves_y * fine) ** 2)).real
        return noise / np.abs(noise).max()
    figure = 0.7 * grain(1024, 576, 260, 3) + 0.5 * grain(1024, 576, 420, 26)
    face = np.array([206, 170, 118]) + figure[..., None] * np.array([46, 46, 42])
    ply = np.arange(108) // 12 % 2
    edge = np.where(ply[:, None, None] == 0, np.array([214, 178, 126]), np.array([140, 98, 58])) + 14 * grain(1024, 108, 30, 2)[..., None]

    def image(pixels: np.ndarray) -> Image:
        high, wide = pixels.shape[:2]
        return Image.from_rgba8(wide, high, np.concatenate([np.clip(pixels, 0, 255), np.full((high, wide, 1), 255)], -1).astype(np.uint8))
    return image(face), image(edge)


def _laid() -> list[tuple[Path, Path, Path]]:
    """What the die cuts, each as the rules that keep at another size, those that do not, and the whole outline."""
    tag, ticket, label = Tag(right=True), Ticket(), Plate(9, "bevel")
    balloon = Balloon(to=(4, 31), root=6)
    laid = []
    for thing, width, height, x, y in ((tag, 92, 42, 6, 6), (ticket, 60, 30, 104, 6), (label, 44, 34, 60, 55), (balloon, 46, 18, 7, 55)):
        outline = thing(width, height)
        parts = parted(outline, thing(width * 1.2 + 3, height * 1.2 + 3) if thing is not balloon else Balloon(to=(4, 34), root=6)(width + 9, 21))
        laid.append(tuple(placed(each, x, y) for each in (parts.keeps, parts.gives, outline)))
    return laid


def _steel():
    return material("#eceef0", metallic=1, roughness=0.17)


# Two white cards laid on the bench, before the board and at its right. A rule that is looked down on mirrors what lies there and not the lamps.
CARDS = {"Before": kit.LightPanel("-14deg", "-44deg", 6, 2.3, 1.5, illuminance=230), "Beside": kit.LightPanel("74deg", "-40deg", 6, 1.2, 3, illuminance=60)}


def scene(height: float, loop: float) -> Element:
    """The die on a bench. Its light goes to and fro, so that every rule is seen to be steel."""
    time = use_time()
    face, edge = birch()
    board = shapes.inset(WIDE, HIGH, corner_radius=3)
    cuts = _laid()
    keeps, gives, rubber = Path(), Path(), Path()
    for kept, given, outline in cuts:
        keeps.extend(strips(kept))
        gives.extend(strips(given))
        inner, core = (paths.offset(outline, -far, linejoin="round") for far in (CLEAR, CLEAR + 4.2))
        rubber.extend(paths.subtract(inner, core))
    ticket = Ticket()
    keeps.extend(placed(strips(Path.lines([(x0, y0 - 0.35, x1, y1 + 0.35) for x0, y0, x1, y1 in ticket.cuts(60, 30)])), 104, 6))
    tear = 104 + ticket.tears(60)               # the rubber leaves room for the tear line as it does for every rule
    rubber = paths.subtract(rubber, Path.rect(tear - CLEAR, 0, 2 * CLEAR, 40))
    stamp, pins = Stamp(), set()
    for across in (0, 1):
        pins |= {(round(110 + 24 * across + x, 3), round(52 + y, 3)) for x, y in stamp.holes(24, 36)}
    places = np.array([(x, BOARD / 2 + 2.9, y) for x, y in sorted(pins)])
    seen = STANDS - BOARD
    enamel = material("#e4002b", roughness=0.36, clearcoat=0.5, clearcoat_roughness=0.15)
    foam = material(FOAM, roughness=0.95, specular=0.3)
    whole = group(
        group(model(solids.extrude(board, BOARD, parts=("front", "back"), bevel_size=0.4), material=material(color_texture=face, roughness=0.55)),
              model(solids.extrude(board, BOARD, parts="sides", bevel_size=0.4), material=material(color_texture=edge, roughness=0.7)), rotation=(-pi / 2, 0, 0)),
        _bodied(keeps, seen, _steel(), 0.1), _bodied(gives, seen, enamel, 0.1), _bodied(rubber, SPONGE, foam, 0.5),
        instances(cylinder(stamp.pin / 2, 5.8, material=_steel()), places),
        scale=UNIT, position=(-WIDE / 2 * UNIT, BOARD / 2 * UNIT, -HIGH / 2 * UNIT))
    turn = computed(lambda: 0.22 * sin(tau * time() / loop))
    return kit.studio(whole, camera((0.42, 3.1, 3.0), (-0.05, 0.1, 0.22), fov="37deg"), reach=1.2, floor=0, turn=turn,
                      ground="#cfcabd", environment=kit.studio_surroundings({**kit.LIGHT_PANELS, **CARDS}, turn=turn, ground="#8f7a58"),
                      height=height, flex_shrink=0)


def _bodied(outline: Path, high: float, worn, bevel: float):
    return group(model(solids.extrude(outline, high, bevel_size=bevel, bevel_segments=1), material=worn), rotation=(-pi / 2, 0, 0), position=(0, BOARD / 2 + high / 2, 0))


def tools() -> Element:
    """Every tool of the die, with the one number that it has."""
    ring = paths.subtract(Path.circle(0, 0, 3.4), Path.circle(0, 0, 2.6))
    bent = Path.from_svg("M -7 3.4 L -2 3.4 C 1.2 3.4 3.4 1.2 3.4 -2 L 3.4 -6")
    bend = [*lined(bent, INK, 5), *lined(Path.from_svg("M -2 3.4 L -2 -2 L 3.4 -2"), RED, 1, stroke_dasharray=(3, 2))]
    teeth = Path.lines([(-7.7 + 2.8 * at, 0, -6.3 + 2.8 * at, 0) for at in range(6)])
    straight = Path.line(-8, 0, 8, 0)
    corner = shapes.inset(34, 26, corner_radius=4).transformed((1, 0, 0, 1, -7, -4))
    pad = paths.subtract(paths.offset(corner, -CLEAR, linejoin="round"), paths.offset(corner, -CLEAR - 4.2, linejoin="round"))

    def one(name: str, number: str, remark: str, *layers, keeps: bool = True) -> Element:
        return row(drawing(*layers, of=(-9, -5.6, 18, 11.2), height=88, width=140, flex_shrink=0),
                   column(row(text(name, classes="label"), text(number, font_size=20, font_weight=700, line_height=1, color=INK if keeps else RED), justify_content="space-between", align_items="baseline"),
                          small(remark), gap=5, flex_grow=1, min_width=0), gap=14)
    return column(
        one("Pin", "1 mm", "A hole. A larger stamp has more of them, 20 / 14 mm apart or as near that as comes out whole.", *filled(Path.circle(0, 0, 3.4))),
        one("Tube", "4.8 mm", "An eyelet. The string goes through it, so the string says how large it is.", *filled(ring)),
        one("Bent rule", "7 mm", "The room it is given. How sharp it is within that is another number, and is what cracks it: see Corners.", *bend),
        one("Toothed rule", "about 2 mm", "A line to tear along: a cut and a gap. A taller ticket has more of them.", *lined(teeth, INK, 5)),
        one("Straight rule", "any length", "It is sold by the metre and cut where you like. A larger label, tag or balloon asks for more of this and of nothing else.", *lined(straight, RED, 5), keeps=False),
        one("Rubber", f"{CLEAR} mm", f"It stands so far inside the rule, and {SPONGE - (STANDS - BOARD):.1f} mm higher. The press squeezes it, and it pushes the card off again.", *filled(pad, FOAM), *lined(corner, INK, 5)), gap=12)
