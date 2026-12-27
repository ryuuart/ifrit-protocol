"""Any page on any body: a live map, a board, a clock and a tape worn by furniture, and what each does to the other.

A page is a drawing with a size of its own, and it knows nothing of what
wears it. A body is a shape, and knows nothing of what it shows. Between
them stands one word of a material, so either is swapped alone. What the
body does to the page is geometry: it is laid out flat or stretched, large
or small, the right way round or not. What the page does to the room is
light: a display throws its picture on what is near and is seen in what is
polished, where a print only gives back what falls on it.

Every page is drawn from one cause, the sun of one day, and one signal, the
hour. The map, the clock, the board, the lamps and the figures beside them
follow both. The furniture at the head is the desk of a bulletin about that
day, in metres. Under it each thing that a builder of such a stand asks is
shown by itself: what lies flat, how large the type comes out, what is seen
from behind, what a polished desk shows of the screens, how far off the
points of a screen are lost, what holds from one place alone.

EDIT THESE FIRST
  DAY       the date. Another has another map, board, clock and tape: try 21 June.
  PAGES     each a name and a size and how it is drawn, in scene_surfaces/pages.py. One more is a column of the crossing.
  BODIES    in scene_surfaces/bodies.py, each a call of a material, a width and a height. One more is a row.
  MADE_OF   what a face is made of, and HALLS the light it stands in: the second crossing.
  REPEATS   how many times a card goes round the ring.
  PITCHES   how far apart the lights of a screen are, and DISTANCES.
  LOOP      the seconds of a day, in which the eye goes once round the stand. START is the hour it begins at.
  SPREAD    how far the bodies of the crossing swing.
  Where each thing of the stand is, and PANELS, what lights it: scene_surfaces/stand.py.
"""

import re
from collections.abc import Callable
from datetime import date
from inspect import getsource
from math import asin, atan, cos, hypot, log10, pi, radians, sin, tau
from typing import NamedTuple

import numpy as np

from sigil import Frame, Graphics, curves, kit, scales, sketch, use_frame, use_time
from sigil.compositor import shader
from sigil.elements import Tree, box, canvas, column, row, rule, text
from sigil.kit import LightPanel
from sigil.signals import computed, signal
from sigil.world import camera, cuboid, curved_plane, cylinder, group, material, model, parametric, plane, sphere, texture

from scene_surfaces import cuts, mirror, stand as desk
from scene_surfaces.bodies import BODIES, Fan, gores, place_on, saddle, worst
from scene_surfaces.day import CITIES, Day, clock
from scene_surfaces.mirror import Sheet, View, lacquer
from scene_surfaces.pages import BOARD, DIAL, HOURS, TICKET, WALL, WHOLE, again, ruled, ticket
from scene_surfaces.stand import display, stand

DAY = Day(date(2026, 12, 21))
LOOP, START, STILL = 72, 17.5, 18.0             # seconds a day; the hour at the start; the hour of what stands still
PAGES = {"Map": WHOLE, "Hours": HOURS, "Board": BOARD, "Dial": DIAL, "Tape": TICKET}
SPREAD = 16
REPEATS = (2, 3, 5, 7, 10)
PITCHES, DISTANCES = (2.5, 5, 10), (2, 5, 10, 20)     # millimetres and metres
WIDE, HIGH = 1360, 760                          # the large picture
AIM, AWAY, EYES, LENS = (0.1, 1.62, 0.3), 11.2, 2.6, radians(25)
CELL, RED, INK, ASH = kit.PALETTE.cell, kit.PALETTE.warm, kit.PALETTE.foreground, kit.PALETTE.ash


def eye(turn: float) -> View:
    """What is seen from so many degrees round the stand to the right."""
    around = radians(turn)
    return View((AIM[0] + AWAY * sin(around), EYES, AIM[2] + AWAY * cos(around)), AIM, LENS)


def from_the_desk(over: float, away: float = 4.2, round_to: float = 12, fov: float = 21) -> View:
    """What is seen from so many degrees over the lacquer, a little to the right."""
    middle = (0.42, desk.DESK_TOP + 0.02, 1.30)
    level, turn = away * cos(radians(over)), radians(round_to)
    return View((middle[0] + level * sin(turn), desk.DESK_TOP + away * sin(radians(over)), middle[2] + level * cos(turn)), middle, radians(fov))


# The first crossing.

def standing(*things, high: float, view, floor: float = -0.56, reach: float = 2.4, ground=CELL, **said):
    """Things on the paper of the sheet, in the kit's studio."""
    return kit.studio(*things, view, reach=reach, floor=floor, ground=ground, width="100%", height=high, **{"background": ground, "tonemap": "none"} | said)


def fitted(page, wide: float = 1.5, high: float = 0.8) -> tuple[float, float]:
    """How large a page is where it has so much room."""
    across = min(wide, high * page.proportion)
    return across, across / page.proportion


def made_for(name: str, worn):
    return material(color_texture=worn, roughness=0.8, specular=0.4) if name == "Tape" else display(worn)


def crossed(hour, turned, touched: Callable):
    """A row for each body, in which it wears each page, and under each how far it stretches it."""
    worn, apart = {name: page.at(DAY, hour) for name, page in PAGES.items()}, 1.72
    heads = row(text("", width=150), *(column(text(name, classes="label"), text(f"{page.width:g} × {page.height:g}, {page.proportion:.3g} : 1", classes="tiny"),
                                               flex="1 1 0", align_items="center") for name, page in PAGES.items()))
    lines = []
    for body_name, body in BODIES.items():
        told, bodies = [], []
        for place, (name, page) in enumerate(PAGES.items()):
            wide, high = fitted(page)
            made = body(made_for(name, worn[name]), wide, high)
            if name == "Hours":
                made.on_click = lambda event, made=made: touched(place_on(made, event.point)[0])
            much = worst(made, page.proportion)
            low = high / 2 if body_name != "Globe" else max(point[1] for point in made.mesh.measures[0])
            lean = low + (0.06 * wide if body_name == "Ribbon" else 0)
            bodies.append(group(made, position=((place - 2) * apart, lean - 0.55, 0), rotation=(0, turned, 0)))
            fits = (name, body_name) == ("Map", "Globe")
            told.append(text("drawn for it" if fits else f"{much:.2f}" if much < 10 else f"{much:.0f}", classes="reading",
                             color=RED if much > 1.5 and not fits else ASH))
        show = standing(*bodies, high=134, view=camera((0, 1.9, 22), (0, -0.11, 0), fov=2 * atan(apart * 5 / 1210 * 134 / 2 / 22)),
                        samples=4)
        call = re.findall(r"return (?:model\()?([\w.]+)", getsource(body))[-1]
        lines.append(row(column(text(body_name, classes="label"), text(call, classes="code"), width=150, padding_top=8, gap=2, flex_shrink=0),
                         column(show, row(*told), flex="1 1 0", gap=3)))
    return column(heads, *lines, gap=10)


# What lies flat.

GRID = 0.1                                      # how wide a square of the ruled page is, on a body about one across


def cut_as(outline: Callable[[Graphics, float], None], wide: float, deep: float):
    """A sheet ruled in squares, with what is cut out of it drawn round in red. It is told the units of the page to one across."""
    sheet = ruled(round(wide / GRID), round(deep / GRID))

    def show(pen: Graphics):
        unit = min(pen.width / wide, pen.height / deep) - 2
        pen.translate((pen.width - wide * unit) / 2, (pen.height - deep * unit) / 2)
        with pen.state():
            pen.scale(wide * unit / sheet.width, deep * unit / sheet.height)
            pen.draw(sheet.source)
        pen.no_fill()
        pen.stroke(RED)
        pen.stroke_width(1.75)
        outline(pen, unit)
    return canvas(show, height=130)


def lying_flat():
    """Six sheets and what each is once it is on its body. The same squares are ruled on all of them."""
    def paper(wide, deep):
        return material(color_texture=ruled(round(wide / GRID), round(deep / GRID)), roughness=0.9, specular=0.3)

    def whole(wide, deep):
        return lambda pen, unit: pen.rect(0, 0, wide * unit, deep * unit)

    fan, ball = Fan(0.17, 0.43, 0.86), 0.42

    def fanned(pen, unit):
        rise = min(fan.flat(u, v)[1] for u in (0, 1) for v in (0, 1)) if fan.open < pi else fan.far * cos(fan.open / 2)
        edge = [fan.flat(u, 0) for u in np.linspace(0, 1, 40)] + [fan.flat(u, 1) for u in np.linspace(1, 0, 40)]
        pen.polygon([(unit * (x + fan.wide / 2), unit * (y - rise)) for x, y in edge])

    def gored(pen, unit):
        wide, deep, down = tau * ball * unit, pi * ball * unit, np.linspace(0, 1, 40)
        for number in range(12):
            half = wide / 24 * np.sin(pi * down)
            middle = (number + 0.5) * wide / 12
            pen.polygon([*zip(middle - half, deep * down), *zip((middle + half)[::-1], deep * down[::-1])])

    column_wide, column_high = 1.6, 0.9
    cases = [
        ("Flat", "plane", cut_as(whole(1.1, 0.8), 1.1, 0.8), [plane(1.1, 0.8, material=paper(1.1, 0.8))], 1.1 / 0.8, "As it was."),
        ("Rolled", "lathe", cut_as(whole(column_wide, column_high), column_wide, column_high),
         [BODIES["Column"](paper(column_wide, column_high), column_wide, column_high)], column_wide / column_high,
         "Bent one way at a time, so every length in the sheet is kept."),
        ("A cone, from a rectangle", "lathe", cut_as(whole(1.9, 0.9), 1.9, 0.9), [BODIES["Cone"](paper(1.9, 0.9), 1.9, 0.9)], 1.9 / 0.9,
         "Drawn together above, let out below."),
        ("A cone, from a fan", "Fan(…).mesh()", cut_as(fanned, fan.wide, fan.deep),
         [model(fan.mesh(), material=paper(fan.wide, fan.deep))], fan.wide / fan.deep, "The same cone. Cut to its shape a sheet lies flat."),
        ("A globe, edge to edge", "superellipsoid", cut_as(whole(tau * ball, pi * ball), tau * ball, pi * ball),
         [BODIES["Globe"](paper(tau * ball, pi * ball), 1, 1, ball)], 2, "Right along the middle alone. All of the top edge is one point."),
        ("A globe, in twelve gores", "gores(…)", cut_as(gored, tau * ball, pi * ball),
         [model(each, material=paper(tau * ball, pi * ball)) for each in gores(ball)], 2, "As a globe maker cuts it: nearly flat, and never whole."),
        ("A saddle", "parametric", cut_as(whole(1.0, 1.0), 1.0, 1.0),
         [saddle(paper(1, 1), 0.74, 0.74)], 1, "Bent both ways at once. No cut lays a sheet on it."),
    ]
    for name, call, sheet, bodies, proportion, said in cases:
        much = max(worst(body, proportion) for body in bodies)
        yield kit.figure(sheet, standing(group(*bodies, rotation=(0.12, -0.42, 0), position=(0, 0.02, 0)), high=172,
                         view=camera((0, 1.5, 12), (0, -0.04, 0), fov=0.112), reach=5),
                         text(f"{much:.2f}", classes="much", color=RED if much > 1.5 else INK), label=name, code=call, caption=said)


# How large.

RING, BAND = 1.0, 0.18


def ringed():
    """One card on one ring, so many times round it."""
    line = curves.curve([(RING * sin(turn), 0, RING * cos(turn)) for turn in np.linspace(-pi, pi, 24, endpoint=False)], closed=True, upright=True)
    inside = curves.curve(line.points[::-1], closed=True, upright=True)
    card = TICKET.at(DAY, STILL)
    asked = line.length() / (BAND * TICKET.proportion)
    best = min(REPEATS, key=lambda count: abs(log10(count / asked)))
    for count in REPEATS:
        band = [model(curves.ribbon(line, BAND, segments=16), material=material(color_texture=again(card, count), roughness=0.8)),
                model(curves.ribbon(inside, BAND, segments=16), material=material("#cfc7b6", roughness=0.9))]
        off = asked / count
        yield kit.figure(standing(*band, high=150, view=camera((0, 1.9, 9), (0, 0.0, 0.0), fov=0.145), floor=-0.1), label=f"{count} cards",
                         code=f"again(card, {count})", color=RED if count == best else None,
                         caption=f"What the length asks for is {asked:.1f}." if count == best else
                         f"{off:.1f} times too wide." if off > 1 else f"{1 / off:.1f} times too narrow.")


# The second crossing.

class Hall(NamedTuple):
    """The light a face stands in: how bright the walls are, in candela per square metre, and a window, if there is one."""

    said: str
    walls: float
    window: LightPanel | None = None
    exposure: float = 1.0

    @property
    def panels(self) -> dict:
        return {"Window": self.window} if self.window else {}

    def falls(self, turn: float) -> float:
        """How many lux reach a face that is turned so far to the right."""
        ahead = sin(turn), 0, cos(turn)
        lit = max(0, sum(part * way for part, way in zip(self.window.direction, ahead))) * self.window.illuminance if self.window else 0
        return pi * self.walls + lit

    def mirrored(self, turn: float) -> float:
        """How bright what a polished face shows to an eye before it is, in candela per square metre."""
        if self.window and hypot(self.window.azimuth - 2 * turn, self.window.elevation) < radians(12):
            return self.window.illuminance * self.window.distance ** 2 / (self.window.width * self.window.height)
        return self.walls


class Face(NamedTuple):
    """What a page is made of: the call, how bright its white shines, what share of light its white and its black give back, and if it is polished."""

    call: Callable
    shines: float
    white: float
    black: float
    polished: bool

    def contrast(self, hall: Hall, turn: float) -> float:
        lux = hall.falls(turn)
        lights = [shines + (share + 0.03) * lux / pi + (0.04 * hall.mirrored(turn) if self.polished else 0)
                  for shines, share in ((self.shines, self.white), (self.shines / 1000, self.black))]
        return round(lights[0] / lights[1], 6)


CELLED = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let cells = params.size.xy / params.pitch;
    let at = fract(uv * cells) - 0.5;
    let color = sample(input0, (floor(uv * cells) + 0.5) / cells).rgb;
    return vec4(color * (1.0 - smoothstep(0.34, 0.44, length(at))), 1.0);
}
"""


def celled(page):
    """The page in points, as a wall of lights has it."""
    return texture(shader(CELLED, page.source, size=(page.width, page.height), pitch=4), page.width, page.height, density=1.5)


MADE_OF = {
    "Display, glass": Face(lambda page: material("#030304", emissive_texture=page, roughness=0.6, clearcoat=1, clearcoat_roughness=0.01), 1000, 0.01, 0.01, True),
    "Display, matte": Face(lambda page: material("#060607", emissive_texture=page, roughness=0.5), 1000, 0.01, 0.01, False),
    "Wall of lights": Face(lambda page: material("#0a0a0b", emissive_texture=celled(page), emissive_strength=1.6, roughness=0.9), 1000, 0.02, 0.02, False),
    "Film, lit behind": Face(lambda page: material(color_texture=page, emissive_texture=page, emissive_strength=0.55, roughness=0.6), 550, 0.6, 0.02, False),
    "Print": Face(lambda page: material(color_texture=page, roughness=1, specular=0.4), 0, 0.85, 0.02, False),
    "Print, laminated": Face(lambda page: material(color_texture=page, roughness=1, clearcoat=1, clearcoat_roughness=0.01), 0, 0.85, 0.02, True),
}
TURN = radians(20)
HALLS = {
    "Dark": Hall("The walls give back 2 cd/m².", 2),
    "Lit for work": Hall("An even 500 lux.", 160, exposure=1.5),
    "A window it mirrors": Hall("Behind you, to the right.", 40, LightPanel("40deg", "2deg", 4, 0.62, 0.62, "#f2f6ff", 700)),
    "Sun from the side": Hall("A low sun through a door.", 300, LightPanel("80deg", "6deg", 4, 0.62, 0.62, "#fff1dc", 36000), 0.2),
}


def in_halls():
    """Each face in each hall: the same page, the same place, the same eye."""
    page = BOARD.at(DAY, STILL)
    wide, high = 1.35, 1.35 / BOARD.proportion

    def shown(face: Face, hall: Hall):
        tone = f"rgb({' '.join(f'{255 * (min(1, 0.45 * hall.exposure * hall.walls / 1000)) ** (1 / 2.2):.0f}' for _ in range(3))})"
        level = f"rgb({' '.join(f'{255 * (min(1, hall.walls / 1000)) ** (1 / 2.2):.0f}' for _ in range(3))})"
        around = kit.studio_surroundings(hall.panels, ground=level, ceiling=level, wall=level, white=1000, diffuse=1.0)
        slab = cuboid(wide + 0.04, high + 0.04, 0.04, position=(0, 0, -0.024), material=material("#101012", roughness=0.6))
        return kit.studio(group(slab, plane(wide, high, material=face.call(page)), rotation=(0, TURN, 0)),
                          camera((0, 0, 7), fov=2 * atan(0.53 / 7)), panels=hall.panels, reach=1, environment=around,
                          background=tone, tonemap="none", exposure=hall.exposure,
                          width="100%", height=124)

    heads, lines = [], []
    for name, face in MADE_OF.items():
        words = re.split(r"\), \d", getsource(face.call).split(f'"{name}": Face(lambda page: ')[-1])[0] + ")"
        heads.append(column(text(name, classes="label"), text(words, classes="code"), flex="1 1 0", gap=4))
    for name, hall in HALLS.items():
        cells = []
        for face in MADE_OF.values():
            much = face.contrast(hall, TURN)
            gone = face.shines == 0 and hall.walls < 10
            cells.append(column(shown(face, hall), text("too dark to read" if gone else f"{much:,.0f} : 1", classes="reading left",
                                                               color=RED if gone or much < 7 else ASH), flex="1 1 0", gap=3))
        lines.append(row(column(text(name, classes="label"), text(hall.said, classes="caption"), width=124, padding_top=6, gap=4, flex_shrink=0),
                         *cells, gap=12))
    return column(row(text("", width=124, flex_shrink=0), *heads, gap=12), *lines, gap=12)


def washed_out():
    """Contrast against light: a display's falls, a print's does not."""
    glass, sheet = MADE_OF["Display, matte"], MADE_OF["Print"]

    def of(face):
        return lambda exponent: face.contrast(Hall("", 10 ** exponent / pi), 0)

    marks = np.linspace(0, 5, 501)
    cross = marks[np.argmin([abs(log10(of(glass)(at) / of(sheet)(at))) for at in marks])]
    return kit.chart({"display": of(glass), "print": of(sheet)}, x=(0, 5), y=scales.log((1, 1000)), y_ticks=(1, 10, 100, 1000), marked="display", at=cross,
                     x_ticks={0: "1 lux", 1: "10", 2: "100", 3: "1,000", 4: "10,000", 5: "100,000"}, y_tick_format=",", height=250,
                     names_at={"display": 1.2, "print": 0.9}), 10 ** cross


# Two sides.

def two_sided():
    """Five ways of having a back, each from the front and turned half round."""
    page, other, card = BOARD.at(DAY, STILL), DIAL.sized(900, 580).at(DAY, STILL), TICKET.at(DAY, STILL)
    wide, high = 1.24, 1.24 / BOARD.proportion

    def one():
        return [plane(wide, high, material=display(page, double_sided=True))]

    def backed():
        return [plane(wide, high, position=(0, 0, 0.012), material=display(page)),
                plane(wide, high, position=(0, 0, -0.012), rotation=(0, pi, 0), material=display(other)),
                cuboid(wide + 0.03, high + 0.03, 0.02, material=material("#101012", roughness=0.6))]

    def cloth():
        def hangs(u, v):
            return wide * (u - 0.5), -high * (v - 0.5), 0.035 * sin(3.4 * tau * u) * (0.35 + v)
        return [parametric(hangs, width_segments=96, material=material(color_texture=ink_on_cloth(), diffuse_transmission=0.75, roughness=1, specular=0.2, double_sided=True))]

    def printed():
        line = curves.curve([(0.62 * wide * (share - 0.5) * 1.9, 0, 0.16 * sin(tau * share)) for share in np.linspace(0, 1, 9)], upright=True)
        back = curves.curve(line.points[::-1], upright=True)
        return [model(curves.ribbon(line, 0.21), material=material(color_texture=card, roughness=0.8)),
                model(curves.ribbon(back, 0.21), material=material(color_texture=turned_over(), roughness=0.8))]

    def once_twisted():
        """A band whose ends are joined after half a turn: one side, twice as long."""
        def band(u, v):
            turn, lean = tau * u, pi * u
            away = 0.52 + 0.15 * (v - 0.5) * 2 * sin(lean)
            return away * sin(turn), -0.15 * (v - 0.5) * 2 * cos(lean), away * cos(turn)
        count = 3
        return [parametric(band, width_segments=220, height_segments=8, rotation=(0.42, 0, 0),
                           material=material(color_texture=again(card, count), roughness=0.8, double_sided=True))]

    cases = [("One sheet", "double_sided=True", one, "The page is seen from behind as through glass, and reads backward."),
             ("Two sheets", "rotation=(0, pi, 0)", backed, "A back that reads is a second body with a page of its own."),
             ("One cloth", "diffuse_transmission=0.75", cloth, "Lit from behind it glows, and the print shows through, backward."),
             ("One tape, two prints", "curve(points[::-1])", printed, "The second band goes along the same way walked backward."),
             ("One tape, half a turn", "parametric(band)", once_twisted, "It has one side. The print comes round upside down, once.")]
    for name, code, made, said in cases:
        views = [group(*made(), rotation=(0, turn, 0), position=(x, 0, 0)) for x, turn in ((-0.74, radians(16)), (0.74, radians(16) + pi))]
        yield kit.figure(standing(*views, high=132, view=camera((0, 1.5, 12), (0, 0.0, 0), fov=0.128), floor=-0.44, samples=4, reach=5),
                         row(text("from the front", classes="tiny",
                             flex="1 1 0", text_align="center"), text("from behind", classes="tiny", flex="1 1 0", text_align="center")),
                         label=name, code=code, caption=said)


def ink_on_cloth():
    """The board's date on thin cloth, for light to come through."""
    pen = Graphics(900, 580)
    pen.clear("#efe7d6")
    pen.no_stroke()
    pen.fill("#141410")
    pen.text_style(font_family=kit.SANS, font_size=210, font_weight=700)
    pen.text(f"{DAY.date.day}", 50, 240)
    pen.text_style(font_family=kit.SANS, font_size=120, font_weight=700)
    pen.text(f"{DAY.date:%B}", 56, 400)
    pen.fill(RED)
    pen.circle(730, 150, 92)
    return texture(pen)


def turned_over():
    """What the back of a tape says: another city's card."""
    pen = Graphics(TICKET.width, TICKET.height)
    ticket(CITIES[-1])(pen, DAY, STILL)
    return texture(pen)


# How far.

FAR = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let pitch = params.pitch / params.pixel;
    let at = (uv - 0.5) * params.size;
    let cell = floor(at / pitch);
    let off = at - (cell + 0.5) * pitch;
    let on_wall = params.middle + (cell + 0.5) * params.pitch / params.wall;
    let color = sample(input0, on_wall).rgb;
    let point = 1.0 - smoothstep(0.36 * pitch - 0.35, 0.36 * pitch + 0.35, length(off));
    return vec4(color * mix(1.0, point, smoothstep(0.9, 2.2, pitch)), 1.0);
}
"""


def from_afar():
    """What the same small angle of a wall holds, for every pitch from every distance. Two units of the sheet are one minute of arc."""
    wall, minute = WALL.at(DAY, STILL), 2.0
    wide, high = 288, 92
    lines = [row(text("", width=150, flex_shrink=0), *(column(text(f"{metres} m away", classes="label"), flex="1 1 0") for metres in DISTANCES), gap=14)]
    for pitch in PITCHES:
        cells = []
        for metres in DISTANCES:
            pixel = metres * 1000 * radians(1 / 60) / minute                    # millimetres of the wall in a unit of the sheet
            seen = pitch / (metres * 1000) / radians(1 / 60)
            show = shader(FAR, wall.source, pitch=pitch, pixel=pixel, size=(wide, high), middle=(0.533, 0.262),
                          wall=(desk.WALL_WIDE * 1000, desk.WALL_HIGH * 1000))
            cells.append(column(box(background=show, height=high, width="100%"),
                                text(f"{seen:.1f}′ from light to light" if seen > 1 else f"{seen:.2f}′, and one picture", classes="reading left",
                                    color=RED if seen > 1 else ASH), flex="1 1 0", gap=3))
        lines.append(row(column(text(f"{pitch:g} mm", classes="label"), text(f"one picture from {pitch / radians(1 / 60) / 1000:.0f} m", classes="caption"),
                                width=150, padding_top=6, gap=2, flex_shrink=0), *cells, gap=14))
    return column(*lines, gap=12)


# From one place.

SPOT, PANEL, TALL = (0.0, 2.1, 5.2), 1.5, 1.35


def room_behind():
    """What seems to stand behind the corner: a floor and two walls ruled in squares, and the globe."""
    side = PANEL * sin(pi / 4)
    lines = material(color_texture=ruled(20, 20, ink="#7d776b", paper="#cfc8b8"), roughness=1, specular=0.2)
    behind = material(color_texture=ruled(20, 11, ink="#7d776b", paper="#cfc8b8"), roughness=1, specular=0.2)
    return [
        plane(3, 3, position=(0, 0.0, -side), rotation=(-pi / 2, 0, 0), material=lines),
        plane(3, 1.65, position=(0, 0.825, -2 * side), material=behind),
        group(BODIES["Globe"](display(WHOLE.at(DAY, STILL), coat=1), 1, 1, 0.36), position=(0, 0.64, -0.86)),
        cylinder(0.012, 3, position=(0, 2.4, -0.86), material=material("#8b8d92", metallic=1, roughness=0.3)),
    ]


def from_one_place():
    """The corner from the spot its pictures were made for and from two others, and the pictures by themselves."""
    side = PANEL * sin(pi / 4)
    spot = View(SPOT, (0, 0.7, -0.5), radians(30))
    picture = Tree(900, 900)
    picture.render(box(kit.studio(*room_behind(), camera(spot.eye, spot.target, fov=spot.fov), reach=1.4, target=(0, 0.6, -0.8), background="#8f887a"),
                       width="100%", height="100%"))
    sheets = [Sheet((-side, TALL, -side), (side, 0, side), (0, -TALL, 0)), Sheet((0, TALL, 0), (side, 0, -side), (0, -TALL, 0))]
    shows = [texture(mirror.through(picture, spot, sheet), 900, 900) for sheet in sheets]

    def from_a(turn):
        away = hypot(SPOT[2] + 0.5, 0)
        at = away * sin(radians(turn)), SPOT[1], away * cos(radians(turn)) - 0.5
        panels = [plane(PANEL, TALL, position=(edge * side / 2, TALL / 2, -side / 2), rotation=(0, edge * pi / 4, 0),
            material=material(color_texture=show, unlit=True))
                  for edge, show in zip((-1, 1), shows)]
        return standing(*panels, high=212, view=camera(at, (0, 0.6, -0.5), fov=radians(21)), floor=-0.02, reach=6)

    for turn, name, said in ((0, "From the spot", "A room with a depth, and nothing in it bends at the corner."),
        (20, "20° aside", "The globe leans and the floor breaks."),
                             (45, "45° aside", "One panel is seen square, and is a leaning picture.")):
        yield kit.figure(from_a(turn), label=name, code=f"from_a({turn})", caption=said)

    def flat(pen: Graphics):
        across = (pen.width - 6) / 2
        for place, show in enumerate(shows):
            with pen.state():
                pen.translate(place * (across + 6), (pen.height - across * TALL / PANEL) / 2)
                pen.scale(across / 900, across * TALL / PANEL / 900)
                pen.image(show.source, 0, 0, 900, 900)
    yield kit.figure(kit.well(flat, height=212, padding=12), label="What is on the two", code="through(picture, spot, sheet)",
                     caption="Each shows what a window in its place would show from the spot.")


# Touched.

def touched_figure(hour):
    """A line that sweeps over a bowed face, where it meets it, and the place of the page that this is."""
    wide, high = 2.2, 2.2 / HOURS.proportion
    face = curved_plane(wide, high, "80deg", material=display(HOURS.at(DAY, STILL)), position=(0, 0, 0))
    ball = sphere(0.032, material=material(RED, unlit=True))
    start = (-0.95, 0.62, 2.1)
    beam = cylinder(0.006, 1, material=material(RED, unlit=True))
    space = standing(face, ball, beam, sphere(0.05, position=start, material=material(INK, roughness=0.4)), high=226,
        view=camera((1.3, 1.5, 6.0), (-0.06, 0.06, 0.45), fov=0.17), floor=-0.34, reach=5)
    found, met_at = signal((0.5, 0.5)), signal((0.0, 0.0, 0.0))

    @use_frame
    def sweep(frame: Frame):
        toward = np.array((0.66 * sin(0.5 * frame.time - 0.9), 0.16 * sin(0.83 * frame.time), 0.0)) - start
        met = space.raycast(start, tuple(map(float, toward / np.linalg.norm(toward))))
        met = [each for each in met if each.body is face]
        if not met:
            return
        point = np.array(tuple(met[0].point))
        found.set(place_on(face, tuple(point)))
        met_at.set(tuple(map(float, point)))
        ball.position = tuple(map(float, point))
        between, away = (point + start) / 2, point - start
        long = float(np.linalg.norm(away))
        beam.position, beam.scale = tuple(map(float, between)), (1, long, 1)
        axis = np.cross((0, 1, 0), away / long)
        half = asin(min(1, float(np.linalg.norm(axis)))) if away[1] >= 0 else pi - asin(min(1, float(np.linalg.norm(axis))))
        axis = axis / max(np.linalg.norm(axis), 1e-9) * sin(half / 2)
        beam.quaternion = (*map(float, axis), cos(half / 2))

    page = HOURS.on_paper(DAY, STILL)

    def flat(pen: Graphics):
        across = pen.width
        deep = across / HOURS.proportion
        with pen.state():
            pen.scale(across / HOURS.width, deep / HOURS.height)
            pen.draw(page)
        x, y = found()[0] * across, found()[1] * deep
        pen.no_fill()
        pen.stroke(RED)
        pen.stroke_width(2)
        pen.circle(x, y, 8)
        cuts.lined(pen, [(x, deep), (x, deep + 10)], RED, 1.5)
        cuts.words(pen, (min(max(x, 40), across - 40), deep + 24), clock(24 * found()[0]), color=RED, align="center", weight=700)
    return space, canvas(flat, height=150), found, met_at


# The sheet.

LOOKS = {"D": desk.TOTEM_TURN, "G": desk.TOTEM_TURN + pi, "A": 0, "H": pi, "C": 0, "E": 0}      # which way the face it speaks of looks
TAGGED = {                                      # where each letter of the large picture is, on what it speaks of
    "A": (-2.55, 2.88, desk.on_wall(-2.55 / desk.WALL_BOW)[1] + 0.05), "B": (desk.GLOBE_AT[0], desk.GLOBE_AT[1] + 0.02, desk.GLOBE_AT[2] + 0.56),
    "C": desk.on_desk(-0.40, desk.BAND_BOW + 0.02, 0.79), "D": (3.0, 2.13, 0.84),
        "E": (0.30, 1.60, 1.0), "F": tuple(curves.along(desk.RIBBON_LINE, 101)[31].position),
    "G": (2.75, 2.13, 0.66), "H": (0, 3.0, -1.8),
}


def schedule():
    """A row for each body of the stand: what it wears, how large, and from how far its smallest type is read."""
    def line(letter, name, call, page, wide, high, type_high):
        cap = 0.72 * type_high
        return kit.tag(letter), name, call, f"{wide:.2f} × {high:.2f}", f"{wide / high / page.proportion:.2f}", f"{100 * cap:.1f} cm", f"{200 * cap:.0f} m"

    totem = BOARD.sized(450, 450 * desk.TOTEM_HIGH / desk.TOTEM_WIDE)
    lectern = desk.LECTERN_WIDE / BOARD.proportion
    band = HOURS.sized(desk.BAND_WIDE / desk.BAND_HIGH * 240, 240)
    totem_line = (totem.height * (1 - 0.105) - 0.6 * 0.055 * totem.width) / 12 / totem.height * desk.TOTEM_HIGH
    lectern_line = (1 - 0.16 - 0.6 * 0.035 * BOARD.proportion) / 12 * lectern
    count = round(desk.RIBBON_LINE.length() / (desk.RIBBON * TICKET.proportion))
    return [
        line("A", "Map", "curved_plane", WALL, desk.WALL_WIDE, desk.WALL_HIGH, 4.6 / 360 * desk.WALL_WIDE),
        line("B", "Map, whole", "superellipsoid", WHOLE, tau * desk.GLOBE, pi * desk.GLOBE, 4.6 / 360 * tau * desk.GLOBE),
        line("C", "Hours", "curved_plane", band, desk.BAND_WIDE, desk.BAND_HIGH, 0.13 * desk.BAND_HIGH),
        line("D", "Dial", "plane", totem, desk.TOTEM_WIDE, desk.TOTEM_HIGH, 0.066 * desk.TOTEM_WIDE),
        line("E", "Board", "plane", BOARD, desk.LECTERN_WIDE, lectern, 0.62 * lectern_line),
        line("F", "Tape", "curves.ribbon", TICKET.sized(TICKET.width * count, TICKET.height), desk.RIBBON_LINE.length(), desk.RIBBON, 0.30 * desk.RIBBON),
        line("G", "Board, tall", "plane", totem, desk.TOTEM_WIDE, desk.TOTEM_HIGH, 0.46 * totem_line),
        line("H", "Cloth", "curved_plane", WALL, desk.WALL_WIDE, desk.WALL_HIGH, 24 / 560 * desk.WALL_HIGH),
    ]


def lettered(hall, view):
    """A letter over each thing of the picture for as long as nothing stands before it."""
    tags = {letter: box(text(letter), classes="letter") for letter in TAGGED}

    @use_frame
    def follow(frame: Frame):
        for letter, tag in tags.items():
            x, y, ahead = hall.project(TAGGED[letter])
            met = hall.raycast(x, y) if ahead else []
            away = np.linalg.norm(np.array(view().eye) - TAGGED[letter])
            across, down = hall.to_local(x, y)
            tag.translate_x, tag.translate_y = across - 9, down - 9
            turn = LOOKS.get(letter)
            shown = turn is None or sin(turn) * (view().eye[0] - TAGGED[letter][0]) + cos(turn) * (view().eye[2] - TAGGED[letter][2]) > 0
            tag.opacity = 1 if shown and (not met or met[0].distance > away - 0.25) else 0
    return tags.values()


def as_drawn():
    """The pages before anything wears them, to one scale."""
    scale = 0.188

    def flat(name, page):
        def show(pen: Graphics):
            pen.scale(scale, scale)
            if page.draw is None:
                pen.image(page.at(DAY, STILL).source, 0, 0, page.width, page.height)
            else:
                pen.draw(page.on_paper(DAY, STILL))
        return column(canvas(show, width=page.width * scale, height=page.height * scale),
            text(f"{name}, {page.width:g} × {page.height:g}", classes="tiny"), gap=5)
    return box(text("The pages, to one scale", classes="label"), row(flat("Map", WALL), flat("Hours", HOURS), gap=20, align_items="end"),
               row(flat("Board", BOARD), flat("Dial", DIAL), flat("Tape", TICKET), gap=20, align_items="end"), gap=14, flex_direction="column", padding_top=14)


def from_eight_sides():
    """The stand at eight hours of the day, from where the eye is by then."""
    for place in range(8):
        turn = 24 + 45 * place
        yield kit.figure(stand(DAY, (STILL - 3 * place) % 24, eye(turn), mirrored=False, samples=4, width="100%", height=180),
                         index=place + 1, label=f"{(turn + 180) % 360 - 180}°".replace("-", "−"),
                             caption=f"{clock((STILL - 3 * place) % 24)}. Faces it: {cuts.faced(eye(turn).eye)}")


def in_the_lacquer():
    """One view of the desk with what it mirrors changed, and one desk from three heights."""
    def near(view, **said):
        return stand(DAY, STILL, view, samples=4, width="100%", height=214, size=(880, 428), **said)

    low = from_the_desk(17)
    yield kit.figure(near(low, mirrored=False), label="The panels alone", code="material(roughness=0.04)",
                     caption="A surface mirrors what is round the scene and its lamps, and no body in it. The screen leaves no trace.")
    yield kit.figure(near(low), label="And what stands on it", code="mirror.through(picture, under, sheet)",
                     caption="The stand is made twice, and seen a second time from under the desk.")
    yield kit.figure(near(low, rough=0.035), label="Satin", code="through(…, rough=0.035)",
                     caption="Each point gives back a patch of the picture and not a point.")
    for over in (10, 30, 60):
        yield kit.figure(near(from_the_desk(over)), label=f"From {over}° over it", code=f"lacquer({over})",
                         caption=f"{lacquer(over):.0%} comes back. " + {10: "Almost a mirror.", 30: "The white of the page is left.", 60: "Hardly more than black."}[over])


def lighting_a_floor():
    """The wall by itself in the dark over a white floor with three white things on it: with no lamp, with one, and with one for each part."""
    dark = kit.studio_surroundings({}, ground="black", ceiling="black", wall="black", diffuse=0)
    chalk = material("#efece4", roughness=0.95, specular=0.2)
    view = View((6.0, 3.9, 4.9), (0.1, 0.78, -0.1), radians(33))

    def night(hour=STILL, lit=(8, 2)):
        wall = curved_plane(desk.WALL_WIDE, desk.WALL_HIGH, -desk.WALL_WIDE / desk.WALL_BOW, position=desk.WALL_AT,
                            material=material("black", emissive_texture=WALL.at(DAY, hour), emissive_strength=0.15, roughness=1, specular=0))
        things = [plane(16, 16, rotation=(-pi / 2, 0, 0), material=chalk)]
        things += [sphere(0.42, position=(-1.9, 0.42, 0.9), material=chalk), cylinder(0.3, 0.9, position=(0, 0.45, 1.2), material=chalk),
                   cuboid(0.7, 0.7, 0.7, position=(1.9, 0.35, 0.9), rotation=(0, 0.6, 0), material=chalk)]
        return kit.studio(wall, *things, *(desk.wall_lamps(DAY, lambda: hour, *lit) if lit else ()), desk.seen_by(view),
            panels={}, reach=4, environment=dark, background="black",
                          tonemap="none", exposure=9, samples=4, width="100%", height=150)

    yield kit.figure(night(lit=None), label="Seen, and giving none", code="emissive_texture=page",
                     caption="The word for a face that shines. Nothing near it is lighter.")
    yield kit.figure(night(lit=(1, 1)), label="One lamp, its mean", code="wall_lamps(…, 1, 1)", caption="As much light, and one colour.")
    yield kit.figure(night(), label="Sixteen, each its part", code="wall_lamps(…, 8, 2)", caption="America has the day, and the left of the floor.")
    for hour, said in ((2, "Asia has it, and the right."), (10, "Africa and Europe: the middle."), (22, "The Pacific: both ends, in blue.")):
        yield kit.figure(night(hour), label=clock(hour), code=f"hour = {hour}", caption=said)


def section_of_the_desk(pen: Graphics):
    cuts.mirrored_eye(pen, (3.1, 1.75), 158)


@sketch(size=(1440, 8190), capture_at=1.5, pixel_ratio=2)
def scene_surfaces():
    time = use_time()
    begun = signal(START)
    hour = computed(lambda: (begun() + 24 * time() / LOOP) % 24)
    view = computed(lambda: eye(24 - 360 * time() / LOOP))

    def touched(share: float):
        """A page of hours was pressed so far along it. That is the hour now, and the day runs on from there."""
        begun.set(24 * share - 24 * time() / LOOP)

    hall = stand(DAY, hour, view, pressed=lambda body, point: touched(place_on(body, point)[0]), position="absolute", inset=0, samples=4)
    swung = computed(lambda: radians(SPREAD) * sin(tau * (time() + 1.5) / 12))
    contrast, crossing = washed_out()
    sweeping, unrolled, found, met_at = touched_figure(hour)

    return kit.stage(
        box(hall, *lettered(hall, view), position="relative", width=WIDE, height=HIGH, flex_shrink=0, overflow="hidden"),
        kit.columns(
            kit.section("The stand, to scale", canvas(lambda pen: cuts.from_the_front(pen, 60), height=236),
                        canvas(lambda pen: cuts.from_above(pen, 60, view()), height=620),
                        note="An arc is where a face is seen by less than 60° off square. In red, the eye."),
            kit.section("The hour", kit.numeral(computed(lambda: clock(hour())), caption=computed(
                lambda: f"in Greenwich, on {DAY.date.day} {DAY.date:%B %Y}. The sun stands over {abs(DAY.north):.1f}° {'south' if DAY.north < 0 else 'north'}, "
                        f"{abs(DAY.overhead(hour())):.0f}° {'west' if DAY.overhead(hour()) < 0 else 'east'}. The stand, its lamps and the pages below on every body follow it. Press C for another hour. What stands still is at {clock(STILL)}.")),
                kit.table(schedule(), heads=("", "Page", "Body", "Metres", "Stretch", "Smallest", "Read from"), left=[1, 2], classes="schedule",
                          grid_template_columns="32px minmax(0, 1fr) auto auto auto auto auto"),
                text("Stretch is the body's proportion over the page's: 1.00 is type as it was drawn. Smallest is the height of its smallest capitals, "
                     "which are read from 200 times as far. B is a map that is stretched as a globe asks. How many tickets F has follows from its length.", classes="caption"),
                as_drawn()),
            spans=(7, 5)),
        kit.section("From eight sides", kit.comparison(from_eight_sides(), columns=4),
                    note="Every face with a back of its own reads from there too, and no page is met the wrong way round."),
        kit.section("Any page on any body", crossed(hour, swung, touched), code="BODIES[name](display(PAGES[name].at(day, hour)), wide, high)",
                    note="Under each, how many times longer than wide a circle on it comes out, over all but the worst twentieth. Press the hours."),
        kit.section("What lies flat", kit.comparison(lying_flat()),
                    note="The sheet, what is cut out of it in red, and the body that wears it. A circle that stays a circle says 1.00."),
        kit.section("How large", kit.comparison(ringed()), code="length / (width × proportion)",
                    note="One card, one ring. A page is laid from edge to edge, so the count is worked out or the type is wrong."),
        kit.section("Display or print, in what light", in_halls(),
                    note="One page in one place, and a camera opened to suit each hall. Under each, its white over its black, worked out from what it gives and what falls on it."),
        kit.columns(
            kit.section("Where the two cross", contrast, text("White over black, against the light on the face. At about "
                                                              f"{round(crossing, -2):,.0f} lux the display is no better than paper.", classes="caption")),
            kit.section("In the desk", canvas(section_of_the_desk, height=350),
                        note="The light turns back as steeply as it came, so the desk shows what an eye as far under it would see."),
            spans=(4, 8)),
        kit.section("What the lacquer shows", kit.comparison(in_the_lacquer(), columns=3),
                    note="The same call of the same stand, with one word changed."),
        kit.section("What a screen lights", kit.comparison(lighting_a_floor()),
                    note="A dark hall with a white floor. The camera is open for the floor, and the wall is drawn darker than it is so as not to burn out."),
        kit.section("Two sides", kit.comparison(two_sided()), note="Each from the front, and turned half round."),
        kit.section("How far", from_afar(), note="A little over two degrees of the wall A, as large to the eye as it is from there. An eye tells one minute of arc apart, a sixtieth of one."),
        kit.section("From one place", kit.comparison(
            *from_one_place(), kit.figure(kit.well(lambda pen: cuts.of_a_corner(pen, SPOT, PANEL, 23), height=212, padding=0), label="From above",
                code="SPOT", caption="Each panel is told by its four corners where to look in the one picture.")),
            note="Two flat panels at a corner. The room is seen once, from one spot, and each panel is told its part."),
        kit.columns(
            kit.section("Touched where it is seen", sweeping,
                        note="A ray meets a bowed face at a point in space. The page has to be told which of its own points that is."),
            kit.section("The way back", unrolled, kit.output({
                "in space": computed(lambda: ", ".join(f"{round(part, 2) + 0.0:.2f}" for part in met_at())), "on the page": computed(lambda: "{:.3f}, {:.3f}".format(*found())),
                "in its units": computed(lambda: f"{found()[0] * HOURS.width:.0f}, {found()[1] * HOURS.height:.0f}")}),
                code="place_on(face, point)"),
            spans=(8, 4)),
        title="Scene surfaces", subtitle="Any page on any body. What it does to the page, and what the page does to the room.",
        footer="By hand: the second stand under the lacquer, the lamps before each screen, how a page is wrapped, and the way back from a point to a page. "
               "Not shown: the screens in the floor and on the stools, since each mirror is a stand made again, and the shadows of what the screens light.",
        stylesheet=[
            kit.STYLESHEET,
            rule(".letter", position="absolute", left=0, top=0, width=18, height=18, border_radius=9,
                background="#f4f2ed", color="#141410", font_size=11,
                 font_weight=700, align_items="center", justify_content="center"),
            rule(".tiny", font_size=10, color=ASH), rule(".code", font_size=9.5, overflow_wrap="anywhere"),
            rule(".reading", flex="1 1 0", text_align="center", font_size=11, font_variant_numeric="tabular-nums"),
            rule(".reading.left", text_align="left", flex="0 0 auto"),
            rule(".much", font_size=22, font_weight=700, letter_spacing=-0.5), rule(".schedule", font_size=11),
        ])
