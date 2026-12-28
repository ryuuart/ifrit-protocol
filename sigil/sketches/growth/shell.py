"""The rule of a shell: it grows at the lip alone, and each lip is the last one, turned and made larger, always by the same."""

from functools import cache
from math import atan, cos, degrees, log, pi, sin, sqrt, tau

import numpy as np

from sigil import Graphics, Path, curves, kit, shapes, solids
from sigil.compositor import shader
from sigil.elements import Element, box, canvas, text
from sigil.plot import dimension, dots, path, plot
from sigil.world import Mesh, camera, cuboid, group, material, model, sphere, texture

from growth.drawing import ASH, FAINT, INK, PHI, RED, broken, filled, line, pictured, stroked, studio, words
from growth.spread import LIPS, laid_down

WIDENS = (1.35, 1.9, 3.0, 9.0)                  # how many times wider a turn is than the one before it
CLIMBS = (0.0, 1.3, 3.6)                        # how far down the axis the lip goes for each unit that it goes out
NAUTILUS = 3.0


def wound(section: np.ndarray, widens: float, turns: float, steps: int = 72, start: float = 0.0) -> Mesh:
    """The surface that a lip leaves: the ``section``, pairs of a distance from the axis and a height, at every angle there was.

    At ``start`` turns before now the lip was as large as ``widens ** -start``, and so was all else, so the last turn is the whole.
    """
    turned = np.linspace(-turns, -start, max(3, round((turns - start) * steps)))
    size, angle = widens ** turned[:, None], tau * turned[:, None]
    out, up = section[:, 0][None] * size, section[:, 1][None] * size
    points = np.stack([out * np.cos(angle), up, out * np.sin(angle)], axis=-1)
    across = np.cross(np.gradient(points, axis=0), np.gradient(points, axis=1))
    normals = across / (np.linalg.norm(across, axis=-1, keepdims=True) + 1e-12)
    return Mesh.grid(points.tolist(), normals.tolist())


# The textile cone. Its marking is laid down at the lip as the shell is.

CONE = 1.22                                     # how many times wider a turn of it is
TURNS = 13
# It begins where the shoulder of the turn before stands, so no turn hangs clear of the last.
LIP = ((1 / CONE, -0.42 / CONE), (0.90, -0.352), (0.965, -0.370), (1.0, -0.42), (0.985, -0.62), (0.86, -1.2), (0.66, -1.95), (0.44, -2.75), (0.24, -3.4), (0.17, -3.55))


@cache
def lip(count: int = 80) -> np.ndarray:
    """The lip of the cone, from the seam to the tip, at even steps along it."""
    along = curves.curve([(out, up, 0) for out, up in LIP])
    return np.array([curves.on_curve(along, f"{100 * share}%").position[:2] for share in np.linspace(0, 1, count)])


@cache
def cone() -> Mesh:
    return wound(lip(), CONE, TURNS, 64)


@cache
def lining() -> Mesh:
    """Its inside, seen at the opening: the same lip, a little nearer the axis."""
    along = np.gradient(lip(), axis=0)
    inward = np.stack([along[:, 1], -along[:, 0]], axis=1) / np.linalg.norm(along, axis=1, keepdims=True)
    return wound((lip() + 0.022 * inward)[4:], CONE, 1.02, 80)


MARKED = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let size = pow(params.widens, (uv.y - 1.0) * params.turns + params.age);
    let there = 3.0 * sample(input0, vec2(uv.x, clamp(size, 0.0, 1.0))).r;
    let grain = noise(vec2(uv.x * 30.0, size * 900.0)) - 0.5;
    let pale = mix(params.shell.rgb, params.stain.rgb, smoothstep(0.10, 0.62, there + 0.10 * grain));
    return vec4(mix(pale, params.edge.rgb, smoothstep(0.62, 1.05, there)) * (1.0 + 0.06 * grain), 1.0);
}
"""


def worn(name: str = "Tents", age: float = 0.0):
    """A marking as the cone wears it: a turn has as many rows of it as its lip went round, so an old turn has few."""
    drawn = shader(MARKED, laid_down(name), widens=CONE, turns=TURNS, age=age, shell="#f1e6cf", stain="#b8752f", edge="#4a1f0c")
    return texture(drawn, 640, 3072)


def cone_body(drawn, **placed):
    """The shell with its lining, its lip, the pillar it is wound about and the bead that it began as.

    The lip is a thin edge, which is what a tube of one radius is right for.
    """
    rim = curves.tube(curves.curve([(out, up, 0) for out, up in lip()[3::4]]), 0.018)
    pillar = solids.lathe([(0, -3.30), (0.035, -3.28), (0.07, -3.15), (0.12, -2.8), (0.19, -2.3), (0.26, -1.7)])
    first = CONE ** -TURNS
    pale = material("#efe3d4", roughness=0.3, double_sided=True)
    return group(
        model(cone(), material=material(color_texture=drawn, roughness=0.24, clearcoat=0.5, clearcoat_roughness=0.12, double_sided=True)),
        model(lining(), material=pale), model(pillar, material=pale),
        sphere(1.02 * first, position=(0, -0.62 * first, 0), scale=(1, 0.75, 1), material=material("#e6d3b4", roughness=0.24, clearcoat=0.5)),
        model(rim, material=material(RED, roughness=0.35)), **placed)


def six_cones() -> Element:
    """The six markings of the lip, each worn by the same shell, one under each of six columns."""
    height, high = 176, 1.76
    apart = high / height * (1360 + 20) / len(LIPS)
    bodies = [cone_body(worn(name), rotation=(0.30, 5.5, 1.40), scale=0.49, position=(apart * (index - (len(LIPS) - 1) / 2) - 0.76, 0.14, 0.58)) for index, name in enumerate(LIPS)]
    back = cuboid(40, 30, 0.1, position=(0, 0, -0.05), material=material("#d9d1c0", roughness=0.9))
    return kit.figure(studio(*bodies, back, camera((0, 0, 24), (0, 0, 0), orthographic=high), wide=24, reach=3.0, ground="#cfc6b4", background="#d9d1c0", height=height),
                      caption="A line of cells is the lip of a shell. Each line is laid down and is then still, so the marking of a cone shell is the whole history of its lip, from the point out. "
                              "The strips run from top to bottom in time. The first five are the last tenth of what the shells below wear, from lips that keep as many cells as they began with, so what is on them only widens. "
                              "The sixth is all of it, from a lip that gains cells as it lengthens, one now here, now there: a line that comes to have room for two divides. The lip is red.")


# Shells with a round lip, by two numbers.

CLOSEST = 0.97                                  # the thickest a round lip may be, as a share of how far off its middle is: at 1 it meets the axis


def touching(widens: float, climbs: float) -> float:
    """How thick a round lip must be to lie on the turn before it, as a share of how far off its middle is. Past 1 none can be."""
    return (widens - 1) / (widens + 1) * sqrt(1 + climbs * climbs)


def round_lip(widens: float, climbs: float, count: int = 40) -> np.ndarray:
    """A round lip as thick as it takes to lie on the turn before it, or as thick as one can be where that is not enough."""
    thick = min(CLOSEST, 1.03 * touching(widens, climbs))
    middle = 1 / (1 + thick)
    round_it = np.linspace(pi, -pi, count)
    return np.stack([middle * (1 + thick * np.cos(round_it)), middle * (thick * np.sin(round_it) - climbs)], axis=1)


SHELLED = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let age = (uv.y - 1.0) * params.turns;
    let bands = 0.5 * noise(vec2(age * 46.0, 3.0)) + 0.5 * noise(vec2(age * 150.0, 9.0));
    let young = smoothstep(-0.02, 0.0, age);
    return vec4(mix(mix(params.pale.rgb, params.stain.rgb, 0.75 * bands * bands), params.lip.rgb, young), 1.0);
}
"""


def round_shell(widens: float, climbs: float, **placed):
    turns = min(9.0, log(260) / log(widens))
    drawn = shader(SHELLED, turns=turns, pale="#f4ead8", stain="#a8764a", lip=RED)
    return model(wound(round_lip(widens, climbs), widens, turns, 90), material=material(color_texture=texture(drawn, 8, 2048), roughness=0.3, clearcoat=0.4, double_sided=True), **placed)


#: What a shell of two numbers is like, where a living thing or a fossil is known to be like it: which column, which row.
NAMES = {(0, 0): "a ram's horn snail", (1, 0): "an ammonite", (2, 0): "a nautilus", (3, 0): "an argonaut", (0, 1): "a sundial shell", (1, 1): "a round-mouthed snail",
         (2, 1): "a moon snail", (0, 2): "a wentletrap"}
ACROSS, DOWN = 2.62, 2.2                        # of one place on the plate


def cabinet() -> Element:
    """Every widening by every climb, pinned on one plate in one light."""
    wide, high = ACROSS * len(WIDENS), DOWN * len(CLIMBS)
    bodies = []
    for row, climbs in enumerate(CLIMBS):
        for column, widens in enumerate(WIDENS):
            thick = round_lip(widens, climbs)
            tall, reach = -thick[:, 1].min(), 1 + 1 / sqrt(widens)
            size = min(1.8 / reach, 1.62 / max(tall, 1.0)) if climbs else 1.75 / reach
            shell = round_shell(widens, climbs, scale=size, rotation=(1.30, 0, 0) if climbs == 0 else (0.12, 0, 0))
            x, y = ACROSS * (column + 0.5) - wide / 2, high / 2 - DOWN * (row + 0.5)
            bodies.append(group(shell, position=(x - size * (1 - 1 / sqrt(widens)) / 2, y + (size * tall / 2 if climbs else 0.0), size + 0.1 if climbs else -size * thick[:, 1].min() + 0.12)))
    back = cuboid(40, 30, 0.1, position=(0, 0, -0.05), material=material("#d9d1c0", roughness=0.9))
    height = 640

    def notes(pen: Graphics) -> None:
        across, down = pen.width / len(WIDENS), pen.height / len(CLIMBS)
        for row, climbs in enumerate(CLIMBS):
            words(pen, f"climbs {climbs:g}", 14, down * row + 20, 11, INK, 700)
            for column in range(len(WIDENS)):
                open_ = touching(WIDENS[column], climbs) > 1
                if name := "an open coil" if open_ else NAMES.get((column, row)):
                    words(pen, name, across * column + 14, down * (row + 1) - 12, 11, RED if open_ else INK)
    space = studio(*bodies, back, camera((0, 0, 24), (0, 0, 0), orthographic=high), wide=24, reach=3.0, ground="#cfc6b4", background="#d9d1c0",
                       position="absolute", inset=0)
    count = sum(touching(widens, climbs) > 1 for widens in WIDENS for climbs in CLIMBS)
    heads = box(*(text(f"A turn {widens:g} times wider", classes="label", padding=(0, 0, 0, 14)) for widens in WIDENS), display="grid", grid_template_columns=f"repeat({len(WIDENS)}, 1fr)")
    return kit.figure(heads, box(space, canvas(notes, position="absolute", inset=0), position="relative", height=height, overflow="hidden"),
                      caption=f"From left to right a turn is so many times wider than the last. From top to bottom the lip goes so far down the axis for each unit out. The lip is round, and as thick as it takes to "
                              f"lie on the turn before. In {count} of the twelve no round lip is thick enough: it would have to reach past the axis. So they stand open, and a shell that is to widen so fast "
                              "and climb so far must have a lip of another shape. Red is the lip as it is now. The names are "
                              "likenesses that were looked for in photographs, and none fits to the number.")


# Two spirals, and the squares.

def even_and_constant() -> list[Element]:
    turns = 3
    even, constant = shapes.spiral(turns, start="0deg"), shapes.spiral(turns, start="0deg", growth=NAUTILUS, inner_radius=NAUTILUS ** -turns)
    reached = {"even": [each / turns for each in range(turns + 1)], "constant": [NAUTILUS ** (each - turns) for each in range(turns + 1)]}

    def marked(curve: Path, radii: list[float], gaps: tuple[str, ...], pole: bool = True) -> Element:
        spans = [dimension(words_, (start, 0), (end, 0), offset=0, anchor="bottom", color=RED, font_weight=700)
                 for words_, start, end in zip(gaps, radii, radii[1:]) if end - start > 0.12]
        return kit.well(plot(path(curve, stroke=INK, stroke_width=1.8), path(Path.line(0, 0, 1.06, 0), stroke=FAINT, stroke_width=0.8), *spans,
                             dots([(0, 0)], radius=2), view_box=(-1.05, -1.02, 2.13, 2.04)), height=236, padding=6, place="stretch")
    return [
        kit.figure(marked(even, reached["even"], ("1", "1", "1")), label="An even spiral", code="spiral(3)",
                   caption="A clock spring. Every gap is as wide as the last, since what is laid down is. Its angle to the ray goes on opening."),
        kit.figure(marked(constant, reached["constant"], ("1", "3", "9")), label="A constant angle", code="spiral(3, growth=3, inner_radius=3 ** -3)",
                   caption=f"A nautilus. Each gap is three times the last, the inmost too fine to mark. It meets every ray at {angle_of(NAUTILUS):.1f}°."),
    ]


def angle_of(widens: float) -> float:
    """The angle, in degrees, at which a spiral that widens so much a turn meets every ray."""
    return degrees(atan(tau / log(widens)))


SQUARES = 12


def squares() -> tuple[list[tuple[float, float, float]], tuple[float, float, float, float], Path, tuple[float, float]]:
    """Squares of 1, 1, 2, 3, 5 and on as (left, top, side), the block they fill, the quarter circles across them, and the point they wind about."""
    x, y, wide, high = 0.0, 0.0, 1.0, 1.0
    laid, arcs, blocks = [(0.0, 0.0, 1.0)], "M 0 0 A 1 1 0 0 0 1 1", [(x, y, wide, high)]
    for at in range(SQUARES - 1):
        side = max(wide, high)
        # Laid to the right of the block, above it, to its left, below it.
        left, top = ((x + wide, y), (x, y - side), (x - side, y), (x, y + high))[at % 4]
        end = ((left + side, top), (left, top), (left, top + side), (left + side, top + side))[at % 4]
        laid.append((left, top, side))
        arcs += f" A {side} {side} 0 0 0 {end[0]} {end[1]}"
        far_x, far_y = max(x + wide, left + side), max(y + high, top + side)
        x, y = min(x, left), min(y, top)
        wide, high = far_x - x, far_y - y
        blocks.append((x, y, wide, high))
    # The diagonals of two blocks, one the other turned, cross at the point that every square stands about.
    (ax, ay, aw, ah), (bx, by, bw, bh) = blocks[-1], blocks[-2]
    slope, other = (1 if SQUARES % 2 == 0 else -1) * ah / aw, (-1 if SQUARES % 2 == 0 else 1) * bh / bw
    start, from_ = (ay if slope > 0 else ay + ah) - slope * ax, (by if other > 0 else by + bh) - other * bx
    pole_x = (from_ - start) / (slope - other)
    return laid, blocks[-1], Path.from_svg(arcs), (pole_x, slope * pole_x + start)


def ray_angles(curve: Path, pole: tuple[float, float], since: float = 0.0) -> list[tuple[float, float]]:
    """How many turns have been gone and the angle, in degrees, at which a curve meets the ray from its pole, all along it."""
    found, before, gone = [], None, 0.0
    length = curve.length()
    for share in np.geomspace(0.004, 0.999, 420):
        x, y, heading = curve.point_at_length(share * length)[:3]
        ray = np.arctan2(y - pole[1], x - pole[0])
        if before is not None:
            gone += abs((ray - before + pi) % tau - pi) / tau
        before = ray
        between = degrees(abs((heading - ray + pi / 2) % pi - pi / 2))
        found.append((gone, between))
    return [(turns, angle) for turns, angle in found if turns >= since]


def of_squares() -> list[Element]:
    laid, block, arcs, pole = squares()
    # The one spiral of constant angle that widens as the squares do. It is turned to pass where the last arc ends.
    last_x, last_y = arcs.point_at_length(arcs.length())[:2]
    radius, turned = np.hypot(last_x - pole[0], last_y - pole[1]), degrees(np.arctan2(last_y - pole[1], last_x - pole[0]))
    turns = 2.6
    true = shapes.spiral(turns, growth=PHI ** 4, inner_radius=PHI ** (-4 * turns), start=f"{-turned - 360 * turns}deg").transformed(
        lambda x, y: (pole[0] + radius * x, pole[1] - radius * y))
    left, top, wide, high = block

    def draw(pen: Graphics) -> None:
        unit = min((pen.width - 28) / wide, (pen.height - 28) / high)
        pen.translate((pen.width - unit * wide) / 2, (pen.height - unit * high) / 2)
        pen.scale(unit)
        pen.translate(-left, -top)
        for x, y, side in laid:
            stroked(pen, ASH, 0.8 / unit)
            pen.square(x, y, side)
            if side >= 34:
                words(pen, f"{side:.0f}", x + 5 / unit, y + 13 / unit, 11 / unit, ASH)
        stroked(pen, INK, 2.4 / unit)
        pen.path(arcs)
        stroked(pen, RED, 1.2 / unit)
        pen.path(true)
        filled(pen, RED)
        pen.circle(*pole, 2.4 / unit)
    widening = PHI ** 4
    curves_ = {"the squares": ray_angles(arcs, pole), "constant": [(0, angle_of(widening)), (2.5, angle_of(widening))],
               "nautilus": [(0, angle_of(NAUTILUS)), (2.5, angle_of(NAUTILUS))],
               "even": [(turn, degrees(atan(tau * turn))) for turn in np.linspace(0.19, 2.5, 60)]}
    curves_["the squares"] = [(turns, angle) for turns, angle in curves_["the squares"] if turns <= 2.5]
    return [
        kit.figure(pictured(draw, 236), label="The squares of Fibonacci", code="1, 1, 2, 3, 5, 8, 13, 21, 34, 55, 89, 144",
                   caption=f"Each is laid on the block of those before it, a quarter turn on. Black is a quarter circle in each, red the spiral of {angle_of(widening):.1f}° that "
                           f"widens as they do, {widening:.2f} times a turn. A nautilus widens about {NAUTILUS:g} times: it is not this one."),
        kit.figure(kit.chart(curves_, marked="constant", names_at={"the squares": 1.02}, x=(0, 2.5), y=(50, 90), y_ticks=(50, 60, 70, 80, 90), x_ticks={0: "0", 1: "1 turn", 2: "2 turns"},
                             y_tick_format=".0f", height=236), label="The angle to the ray, in degrees",
                   caption="The arcs of the squares join without a corner, but their angle to the ray turns back at every joint, about 73°. They are drawn, and no lip lays a line down so."),
    ]


# One shell at three ages.

def cut_shell(ages: tuple[float, ...] = (0.0, 0.62, 1.24)) -> Element:
    """A nautilus cut through, at three ages, and the three laid over one another at one size."""
    chambers = 16

    def outline(age: float) -> list[np.ndarray]:
        """The lines of the cut shell when it was so many turns younger, about its middle, 1 being its reach now."""
        def at(turn, share=1.0):
            size = NAUTILUS ** (turn - age) * (share + (1 - share) / NAUTILUS)
            return np.stack([size * np.cos(tau * (turn - age)), size * np.sin(tau * (turn - age))], axis=-1)
        lines = [at(np.linspace(-3.2, 0, 260))]
        for wall in range(6, chambers * 2 + 6):
            share = np.linspace(0, 1, 12)
            # A wall is a dish, open toward the lip.
            lines.append(at(-wall / chambers - 0.045 * np.sin(pi * share), share))
        lines.append(at(np.zeros(2), np.array([0.0, 1.0])))
        return lines

    def drawn(pen: Graphics, lines, x: float, y: float, size: float, turned: float, color, width: float) -> None:
        with pen.state():
            pen.translate(x, y)
            pen.rotate(turned)
            stroked(pen, color, width)
            for each in lines:
                line(pen, each * size)

    def draw(pen: Graphics) -> None:
        oldest, *younger = ages
        # The two young ones, each as large as it was, in a column of its own.
        size = 104
        for index, age in enumerate(younger):
            y = pen.height * (0.24, 0.68)[index]
            drawn(pen, outline(age), 46, y, size, tau * age, (ASH, FAINT)[index], 1.1)
            words(pen, f"{age:g} turns ago", 14, y + 0.72 * size * NAUTILUS ** -age + 20, 10, ASH)
        # And all three at the size of the oldest, the youngest the widest so that each shows on both sides of the next.
        x, y = pen.width - 118, pen.height / 2 + 8
        for age, color, width in zip((*reversed(younger), oldest), (FAINT, ASH, RED), (7.5, 4.2, 1.1)):
            drawn(pen, outline(age), x, y, size * NAUTILUS ** age, tau * age, color, width)
    return kit.figure(pictured(draw, 214), label="A shell keeps its shape", code="size = 3 ** (turn - age)",
                      caption="One nautilus cut through at three ages. At the left it is as small as it was. At the right the young ones are made larger and turned, and lie under the red one of today: "
                              "they are the same line. So nothing of a shell need ever be mended.")


def unwound() -> Element:
    """What a tube of one width makes: a coil with even gaps, and one whose turn wanders."""
    thick = 0.115
    coil = curves.curve([((0.16 + 2 * thick * turn) * cos(tau * turn), (0.16 + 2 * thick * turn) * sin(tau * turn), 0) for turn in np.linspace(0, 3.6, 90)])
    lost = curves.curve([((0.72 + 0.17 * cos(4 * turn)) * cos(turn), 0.40 * sin(4 * turn), (0.72 + 0.17 * cos(4 * turn)) * sin(turn)) for turn in np.linspace(0.2, 0.2 + 1.9 * pi, 120)])
    chalk = material("#e9ddc9", roughness=0.42)
    back = cuboid(20, 12, 0.1, position=(0, 0, -0.45), material=material("#d9d1c0", roughness=0.9))
    space = studio(model(curves.tube(coil, thick), position=(-0.92, 0, 0), material=chalk), model(curves.tube(lost, thick), position=(0.98, 0, 0.7), scale=0.86, rotation=(0.55, 0.3, 0), material=chalk),
                       back, camera((0, 0, 12), (0, 0, 0), orthographic=2.95), wide=18, reach=1.7, ground="#cfc6b4", background="#d9d1c0", height=230)
    return broken(kit.well(space, padding=0), label="It does not widen", code="curves.tube(line, radius)",
                  caption="A tube of one width: a worm's, with even gaps. At the right its turn wanders as well, as in a fossil from Japan that went to and fro and never lay on itself.")


def section() -> list[Element]:
    return [kit.comparison(*even_and_constant(), *of_squares()), kit.columns(cabinet(), box(cut_shell(), unwound(), gap=18), spans=(9, 3))]
