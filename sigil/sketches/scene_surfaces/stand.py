"""The desk of a sky bulletin, in metres: every screen in it wears a page, and the pages light it and are seen in its lacquer.

Everything that stands over the desk is made by one call, since it is made
twice: once to be seen, and once in a room of its own for the eye that the
lacquer puts under the desk. A display is said three times, for no one word
is all of it: a face that shows the page, lamps before the face that light
what is near, and the picture that the lacquer shows.
"""

from collections.abc import Callable, Mapping
from math import cos, pi, radians, sin

import numpy as np

from sigil import Graphics, Path, curves, kit, paths, solids
from sigil.elements import Tree, box
from sigil.kit import LightPanel
from sigil.signals import computed
from sigil.world import (
    camera, cuboid, curved_plane, cylinder, group, lathe, material, model, plane, point_light, rect_light, scene, texture,
)

from scene_surfaces import mirror
from scene_surfaces.day import CITIES, Day, clock
from scene_surfaces.mirror import Sheet
from scene_surfaces.pages import BOARD, DIAL, HOURS, TICKET, WALL, WHOLE, glow, set_in, tape

HALL = "#5d5e60"                                # the paper the stand is on
EXTENT = 3.4                                    # how far it comes from its middle
# A bank overhead and one key, both weak, so that the displays lead, and strips behind for an edge of light.
PANELS = {
    "Key": LightPanel("-38deg", "48deg", 3.2, 1.5, 1.5, "#fff3e4", 1250, shadows=True),
    "Bank": LightPanel("150deg", "66deg", 3, 3.2, 0.9, "#eef3ff", 700),
    "Left": LightPanel("-112deg", "24deg", 3.4, 0.5, 2.6, "#ffffff", 420),
    "Right": LightPanel("104deg", "22deg", 3.4, 0.5, 2.6, "#e8f0ff", 460),
}

WALL_WIDE, WALL_HIGH, WALL_BOW, WALL_AT = 6.2, 6.2 / WALL.proportion, 4.5, (0, 1.86, -1.7)
GLOBE, GLOBE_AT = 0.55, (-2.55, 2.32, 1.15)
DESK_TOP, DESK_BOW, DESK_BACK, DESK_HALF, DESK_MIDDLE = 0.95, 3.4, 2.2, radians(33), -1.45   # the height, two radii, and what they turn about
BAND_WIDE, BAND_BOW, BAND_HIGH = 3.4, 3.335, 0.42
TOTEM_WIDE, TOTEM_HIGH, TOTEM_AT, TOTEM_TURN = 0.9, 1.9, (3.05, 1.06, 0.75), radians(-14)
LECTERN_WIDE, LECTERN_AT = 0.78, (0.72, 1.24, 0.98)
RIBBON = 0.28
STOOLS = [(2.05, 2.15), (-0.75, 0.05)]

WHITE = 1000                                    # candela per square metre of a display where its page is white


def display(page, *, coat: float = 0.0, **said):
    """A face that gives off a page and has a sheet of glass, or none, over it."""
    return material("#030304", emissive_texture=page, emissive_strength=1, roughness=0.55, specular=0.3, clearcoat=coat,
                    clearcoat_roughness=0.03, **said)


def on_desk(turn: float, away: float, height: float = DESK_TOP) -> tuple[float, float, float]:
    """A place over the desk: so far round from its middle, in radians, and so far from what its edges turn about."""
    return away * sin(turn), height, DESK_MIDDLE + away * cos(turn)


def outline(inward: float = 0.0) -> Path:
    """The desk from above, the front of the hall down, its corners rounded."""
    inset = 0.24
    front, back = DESK_BOW - inset, DESK_BACK + inset
    half = [DESK_HALF - inset / radius for radius in (front, back)]
    points = [(front * sin(turn), DESK_MIDDLE + front * cos(turn)) for turn in np.linspace(-half[0], half[0], 41)]
    points += [(back * sin(turn), DESK_MIDDLE + back * cos(turn)) for turn in np.linspace(half[1], -half[1], 31)]
    return paths.offset(Path.polygons([points]), inset - inward, linejoin="round")


def desk_sheet() -> Sheet:
    """The rectangle round the desk's top, as a drawing on it lies."""
    left, top, wide, deep = outline(0.012).bounds()
    return Sheet((left, DESK_TOP, top), (wide, 0, 0), (0, 0, deep))


def slab(path: Path, bottom: float, top: float, made, *, parts=("front", "sides", "back"), bevel: float = 0.0):
    return model(solids.extrude(path, top - bottom, parts=parts, bevel_size=bevel), position=(0, (bottom + top) / 2, 0),
                 rotation=(-pi / 2, 0, 0), material=made)


def tube(x, bottom, top, z, radius, made):
    return cylinder(radius, top - bottom, position=(x, (bottom + top) / 2, z), material=made)


def on_wall(turn: float, off: float = 0.0) -> tuple[float, float]:
    """Across and back on the arc of the bowed wall, ``off`` before its face."""
    x, _, z = WALL_AT
    return x + (WALL_BOW - off) * sin(turn), z + WALL_BOW - (WALL_BOW - off) * cos(turn)


def arc_rail(y: float, thick: float, deep: float, off: float, made, wide: float = WALL_WIDE + 0.12):
    """A rail that goes along the wall."""
    half = wide / WALL_BOW / 2
    line = curves.curve([(x, y, z) for x, z in (on_wall(turn, off) for turn in np.linspace(-half, half, 25))])
    return model(curves.sweep(line, Path.rect(-deep / 2, -thick / 2, deep, thick), segments=2), material=made)


# What the pages throw on the room. A lamp has one colour, so a face is covered by several, each with that of the part before it.

def lamp(at, toward, wide: float, high: float, light: Callable[[], np.ndarray]):
    """A rectangle of light in the mean colour of what a display shows there, as bright as the display is."""
    def color():
        mean = light()
        share = np.clip(mean / max(mean.max(), 1e-6), 0, 1)
        return tuple(float(part) for part in 1.055 * np.maximum(share, 0.0031308) ** (1 / 2.4) - 0.055)

    return rect_light(at, toward, width=wide, height=high, color=computed(color),
                      intensity=computed(lambda: float(pi * WHITE * wide * high * light().max())), range=7)


def wall_lamps(day: Day, hour, columns: int = 8, rows: int = 2):
    """A row of lamps over the map, each told what of the earth is before it and how light it is there."""
    x, y, z = WALL_AT
    north, south, cells = 84, -56, 72 // columns
    for column in range(columns):
        turn = ((column + 0.5) / columns - 0.5) * WALL_WIDE / WALL_BOW
        for row in range(rows):
            top = north + (south - north) * row / rows
            across, back = on_wall(turn, 0.05)
            height = y + WALL_HIGH * (0.5 - (row + 0.5) / rows)
            part = computed(lambda column=column, top=top: glow(day, hour(), slice(cells * column, cells * (column + 1)), top,
                                                                top + (south - north) / rows), equals=np.array_equal)
            yield lamp((across, height, back), (across - sin(turn), height, back + cos(turn)), WALL_WIDE / columns, WALL_HIGH / rows, part)


def band_lamps(day: Day, count: int = 6):
    """Lamps along the front of the desk, whose page changes only in its red line."""
    means = HOURS.sized(BAND_WIDE / BAND_HIGH * 100, 100).mean(day, 12, count)
    for place, mean in enumerate(means):
        turn = ((place + 0.5) / count - 0.5) * BAND_WIDE / BAND_BOW
        x, _, z = on_desk(turn, BAND_BOW + 0.03)
        yield lamp((x, 0.53, z), (x + sin(turn), 0.53, z + cos(turn)), BAND_WIDE / count, BAND_HIGH, lambda mean=mean: mean)


def lamps(day: Day, hour, columns: int = 8, rows: int = 2):
    """What every display throws on the hall, the wall's by so many lamps."""
    globe = computed(lambda: glow(day, hour()), equals=np.array_equal)
    return [*wall_lamps(day, hour, columns, rows), *band_lamps(day),
            point_light(GLOBE_AT, radius=GLOBE, range=6, color="#c9d4e6",
                        intensity=computed(lambda: float(4 * pi * pi * GLOBE ** 2 * WHITE * globe().mean())))]


# The furniture.

def screens(worn: Mapping):
    """What gives off a page, over the desk."""
    dark, steel = material("#0b0b0d", roughness=0.4), material("#8b8d92", roughness=0.3, metallic=1)
    x, y, z = WALL_AT
    half = (WALL_WIDE + 0.12) / WALL_BOW / 2
    high = LECTERN_WIDE / BOARD.proportion
    totem = solids.extrude(Path.rounded_rect(-TOTEM_WIDE / 2 - 0.03, -TOTEM_HIGH / 2 - 0.03, TOTEM_WIDE + 0.06, TOTEM_HIGH + 0.06, 0.03),
                           0.09, bevel_size=0.008)
    lectern = solids.extrude(Path.rounded_rect(-LECTERN_WIDE / 2 - 0.012, -high / 2 - 0.012, LECTERN_WIDE + 0.024, high + 0.024, 0.02),
                             0.03, bevel_size=0.005)
    return [
        curved_plane(WALL_WIDE, WALL_HIGH, -WALL_WIDE / WALL_BOW, position=WALL_AT, material=display(worn["wall"])),
        curved_plane(WALL_WIDE * (1 + 0.07 / WALL_BOW), WALL_HIGH, WALL_WIDE / WALL_BOW, position=(x, y, z - 0.07), rotation=(0, pi, 0),
                     material=material(color_texture=worn["back"], roughness=1, specular=0.3)),
        [arc_rail(y + side * (WALL_HIGH / 2 + 0.04), 0.08, 0.12, -0.03, dark) for side in (-1, 1)],
        [tube(*(on_wall(turn, -0.03)[0], y - WALL_HIGH / 2 - 0.08, y + WALL_HIGH / 2 + 0.08, on_wall(turn, -0.03)[1]), 0.06, dark)
         for turn in (-half, half)],
        model(solids.superellipsoid((GLOBE, GLOBE, GLOBE), 2, width_segments=128, height_segments=64), position=GLOBE_AT,
              material=display(worn["globe"], coat=0.5)),
        tube(GLOBE_AT[0], GLOBE_AT[1] + GLOBE - 0.01, 6, GLOBE_AT[2], 0.012, steel),
        lathe([(0, 0.05), (0.07, 0.04), (0.10, -0.03)], position=(GLOBE_AT[0], GLOBE_AT[1] + GLOBE, GLOBE_AT[2]), material=steel),
        group(
            model(totem, material=dark),
            plane(TOTEM_WIDE, TOTEM_HIGH, position=(0, 0, 0.047), material=display(worn["dial"], coat=1)),
            plane(TOTEM_WIDE, TOTEM_HIGH, position=(0, 0, -0.047), rotation=(0, pi, 0), material=display(worn["board"], coat=1)),
            position=TOTEM_AT, rotation=(0, TOTEM_TURN, 0)),
        group(
            model(lectern, material=dark),
            plane(LECTERN_WIDE, high, position=(0, 0, 0.0165), material=display(worn["lectern"], coat=1)),
            group(cylinder(0.012, 0.16, material=steel), position=(0, -high / 2 + 0.04, -0.04)),
            position=LECTERN_AT, rotation=(radians(-8), radians(6), 0)),
        cylinder(0.11, 0.012, position=(LECTERN_AT[0], DESK_TOP + 0.006, LECTERN_AT[2] - 0.03), material=steel),
    ]


def ribbon_line(points):
    return curves.curve(points, upright=True)


RIBBON_LINE = ribbon_line([(4.02, 0.2, -0.75), (3.98, 1.4, -0.7), (3.3, 2.85, -0.35), (1.3, 3.45, 0.1), (-1.2, 3.4, 0.55), (-2.9, 3.25, 0.6),
                           (-3.75, 2.7, 1.1), (-3.2, 1.75, 1.95), (-2.05, 1.55, 2.1), (-1.8, 1.0, 2.5), (-2.25, 0.5, 2.95), (-2.95, 0.26, 2.9)])


def ribbon(day: Day, line=RIBBON_LINE, width: float = RIBBON):
    """A band printed on both sides: two bands of one side each, the second along the same way walked backward.

    How many tickets there are on it is what its length asks for.
    """
    count = round(line.length() / (width * TICKET.proportion))
    cities = [CITIES[place % len(CITIES)] for place in range(count)]
    print_of = material(color_texture=tape(cities, day), roughness=0.75, specular=0.3)
    back = ribbon_line(line.points[::-1])
    return [model(curves.ribbon(each, width, segments=24), material=print_of) for each in (line, back)]


def on_the_desk(worn: Mapping):
    """What says how large it all is."""
    steel, china = material("#9a9ca2", roughness=0.28, metallic=1), material("#ece7dc", roughness=0.25, clearcoat=1)
    dark = material("#101012", roughness=0.5)
    x, _, z = on_desk(radians(-13), 2.72)
    neck = curves.curve([(x, DESK_TOP, z), (x + 0.01, DESK_TOP + 0.2, z), (x + 0.04, DESK_TOP + 0.36, z - 0.02), (x + 0.10, DESK_TOP + 0.42, z - 0.12)])
    mug_x, _, mug_z = on_desk(radians(-22), 2.86)
    sheets = [on_desk(radians(turn), 2.62) for turn in (-5, -1)]
    return [
        cylinder(0.055, 0.02, position=(x, DESK_TOP + 0.01, z), material=dark),
        model(curves.tube(neck, 0.006), material=steel),
        model(solids.superellipsoid((0.018, 0.018, 0.04), 2.6), position=(x + 0.108, DESK_TOP + 0.425, z - 0.15), rotation=(0.35, -0.5, 0), material=dark),
        lathe([(0, 0.004), (0.036, 0), (0.04, 0.008), (0.042, 0.095), (0.039, 0.097), (0.037, 0.09), (0.035, 0.012), (0, 0.01)],
              position=(mug_x, DESK_TOP, mug_z), material=china),
        [plane(0.21, 0.297, position=(at[0], DESK_TOP + 0.003 + 0.002 * place, at[2]), rotation=(-pi / 2, 0.0, 0.12 - 0.22 * place),
               material=material(color_texture=worn["paper"], roughness=0.9)) for place, at in enumerate(sheets)],
    ]


def stool(x: float, z: float, turned: float = 0.0):
    steel, seat = material("#9a9ca2", roughness=0.25, metallic=1), material("#1c1b1a", roughness=0.55, sheen_color="#33302c")
    return group(
        lathe([(0, 0.735), (0.15, 0.74), (0.178, 0.725), (0.182, 0.70), (0.17, 0.675), (0, 0.67)], material=seat),
        cylinder(0.022, 0.66, position=(0, 0.34, 0), material=steel),
        lathe([(0, 0.035), (0.05, 0.03), (0.20, 0.012), (0.205, 0), (0, 0)], material=steel),
        model(curves.tube(curves.curve([(0.13 * cos(turn), 0.27, 0.13 * sin(turn)) for turn in np.linspace(0, 2 * pi, 12, endpoint=False)], closed=True), 0.009),
              material=steel),
        position=(x, FLOOR_TOP, z), rotation=(0, turned, 0))


FLOOR_TOP, FLOOR_WIDE = 0.03, 4.9


def below(worn: Mapping, top, pressed: Callable | None = None, floor: str = "#77787b"):
    """The desk under its top, the feet of what stands on the floor, and the floor."""
    dark, black = material("#0b0b0d", roughness=0.4), material("#060607", roughness=0.18)
    x, y, z = WALL_AT
    band = curved_plane(BAND_WIDE, BAND_HIGH, BAND_WIDE / BAND_BOW, position=on_desk(0, BAND_BOW, 0.53), material=display(worn["hours"], coat=1))
    if pressed:
        band.on_click = lambda event: pressed(band, event.point)
    return [
        band,
        slab(outline(0.012), DESK_TOP - 0.02, DESK_TOP, top, parts="front"),
        slab(outline(0.0), DESK_TOP - 0.055, DESK_TOP - 0.0005, black, bevel=0.012),
        slab(outline(0.075), 0.14, DESK_TOP - 0.05, dark, parts="sides"),
        slab(outline(0.17), 0.0, 0.15, material("#020202", roughness=1), parts="sides"),
        [slab(outline(0.055), 0.53 + side * (BAND_HIGH / 2 + 0.012) - 0.01, 0.53 + side * (BAND_HIGH / 2 + 0.012) + 0.01, black) for side in (-1, 1)],
        arc_rail((y - WALL_HIGH / 2 - 0.08) / 2, y - WALL_HIGH / 2 - 0.08, 0.34, -0.12, material("#141416", roughness=0.6)),
        group(cylinder(0.03, 0.12, position=(0, FLOOR_TOP + 0.05, 0), material=dark), cylinder(0.34, 0.02, position=(0, FLOOR_TOP + 0.01, 0), material=dark),
              position=(TOTEM_AT[0], 0, TOTEM_AT[2])),
        [stool(x, z) for x, z in STOOLS],
        lathe([(0, FLOOR_TOP), (FLOOR_WIDE - 0.01, FLOOR_TOP), (FLOOR_WIDE, FLOOR_TOP - 0.01), (FLOOR_WIDE, 0)], segments=160,
              position=(0, 0, 0.45), material=material(floor, roughness=0.42, specular=0.6)),
        paper(),
        cuboid(0.38, 0.16, 0.07, position=(4.02, FLOOR_TOP + 0.08, -0.75), material=dark),      # what holds the foot of the tape
    ]


def paper():
    """The ground: level under the stand, and turned up all round it into a wall, with no edge anywhere."""
    turn = [(9 + 7 * sin(radians(angle)), 7 * (1 - cos(radians(angle)))) for angle in range(0, 91, 3)]
    return lathe([(0, 0), *turn, (16, 11)], segments=128, cast_shadow=False,
                 material=material(HALL, roughness=1, specular=0, double_sided=True))


def cloth(day: Day):
    """What is printed on the back of the wall."""
    pen = Graphics(1440, 560)
    pen.clear("#ded8cb")
    pen.no_stroke()
    pen.fill("#141410")
    set_in(pen, 168, 700)
    pen.text("The shortest day", 54, 206)
    set_in(pen, 60, 500)
    pen.text(f"{day.date.day} {day.date:%B %Y}", 62, 296)
    left, room, line = 64, 1312, 420
    pen.rect(left, line, room, 4)
    for hours in range(0, 25, 6):
        at = left + room * hours / 24
        pen.rect(at - 2, line, 4, 22)
        set_in(pen, 24, 500, "center" if 0 < hours < 24 else "left" if not hours else "right")
        pen.text(f"{hours} h of day" if not hours else f"{hours}", at, line + 54)
    pen.fill("#e4002b")
    free = [-1e9] * 4                           # how far each of the rows of names is taken
    for city in sorted(CITIES, key=day.length):
        at = left + room * day.length(city) / 24
        row = next(place for place, taken in enumerate(free) if taken < at - 4)
        free[row] = at + 17 * len(city.name)
        pen.rect(at - 3, line - 26 - 30 * row, 6, 26 + 30 * row)
        set_in(pen, 25, 700)
        pen.text(city.name, at + 9, line - 12 - 30 * row)
    return texture(pen)


def note(day: Day):
    """A sheet of paper with the board on it."""
    pen = Graphics(210, 297)
    pen.clear("#f3efe6")
    pen.no_stroke()
    pen.fill("#141410")
    set_in(pen, 17, 700)
    pen.text(f"{day.date.day} {day.date:%B}", 18, 34)
    for row, city in enumerate(CITIES):
        set_in(pen, 10, 500)
        pen.text(city.name, 18, 66 + 18 * row)
        set_in(pen, 10, 500, "right")
        pen.text(clock(day.rises(city) + city.ahead) if day.length(city) else "—", 192, 66 + 18 * row)
    return texture(pen)


def dressed(day: Day, hour) -> dict:
    """The pages that the stand wears, each made once however many bodies show it."""
    return {
        "wall": WALL.at(day, hour), "globe": WHOLE.at(day, hour), "hours": HOURS.sized(BAND_WIDE / BAND_HIGH * 240, 240).at(day, hour),
        "dial": DIAL.sized(450, 450 * TOTEM_HIGH / TOTEM_WIDE).at(day, hour), "board": BOARD.sized(450, 450 * TOTEM_HIGH / TOTEM_WIDE).at(day, hour),
        "lectern": BOARD.at(day, hour), "back": cloth(day), "paper": note(day),
    }


def seen_by(view):
    """A camera that has a view, or follows a signal of one."""
    if not callable(view):
        return camera(view.eye, view.target, fov=view.fov)
    return camera(computed(lambda: view().eye), computed(lambda: view().target), fov=view.peek().fov)


def stand(day: Day, hour, view, *, worn: dict | None = None, mirrored: bool = True, lit: tuple[int, int] | None = (8, 2), rough: float = 0.0,
          size: tuple[float, float] = (1020, 570), panels: Mapping = PANELS, around=None, floor: str = "#77787b", pressed=None, **said):
    """The whole of it in the hall, as a view has it. ``mirrored`` is whether the lacquer shows it, ``lit`` by how many lamps
    the wall lights it, or ``None`` for pages that give no light. ``floor`` is its colour,
    and ``pressed`` is told of the desk's band and the point where it is clicked."""
    hour = hour if callable(hour) else (lambda fixed=hour: fixed)
    worn = worn or dressed(day, hour)
    around = around or kit.studio_surroundings(panels, ground=HALL, wall="#5c5d60", ceiling="#2c2d30", diffuse=1.0, specular=0.55)
    if mirrored:
        looks = view if callable(view) else lambda: view
        under = computed(lambda: looks().below(DESK_TOP))
        picture = Tree(*size)
        picture.render(box(scene(*screens(worn), *ribbon(day), *on_the_desk(worn), seen_by(under) if callable(view) else seen_by(view.below(DESK_TOP)),
                                 kit.studio_lamps(panels, reach=EXTENT, target=(0, 1, 0)), environment=around, background=around, tonemap="none"),
                           width="100%", height="100%"))
        sheet = desk_sheet()
        top = material("#050506", roughness=1, specular=0, emissive_strength=1,
                       emissive_texture=computed(lambda: texture(mirror.through(picture, under(), sheet, share=None, rough=rough), *size)))
    else:
        top = material("#050506", roughness=0.04)
    return kit.studio(*screens(worn), *ribbon(day), *on_the_desk(worn), *below(worn, top, pressed, floor), *(lamps(day, hour, *lit) if lit else ()), seen_by(view),
                      panels=panels, reach=EXTENT, target=(0, 1, 0), environment=around, **{"tonemap": "none"} | said)
