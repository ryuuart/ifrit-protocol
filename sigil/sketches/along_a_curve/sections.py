"""Any section along any curve: five sections by four curves, each cell one call with two words in it."""

from math import cos, pi, sin, tau

import numpy as np

from sigil import curves, kit, shapes, solids
from sigil.elements import box, grid, text
from sigil.text import layout
from sigil.world import camera, group, material, model, plane, texture

from along_a_curve.hero import WALL, lettered, lit
from along_a_curve.look import pen, shown
from along_a_curve.track import INK, RED, turned

CELL = 5.5, 3.5                         # how wide and how high a cell is, in units of the scene
UNIT = 54                               # units of the page to one of those
STEEL = material("#d3d5d8", metallic=1, roughness=.27)
TURNED = {"Hill": (.16, .8), "Helix": (.2, .62), "Loop": (.16, .8), "Knot": (.1, .3)}     # radians each is tipped and turned, for its first cut to face the viewer


def coil():
    """Two turns of a helix that comes straight in from the front and leaves straight."""
    turns = np.linspace(pi, 5 * pi, 33)
    wound = np.stack([(turns / pi - 3) * .8, .82 * np.cos(turns), .82 * np.sin(turns)], 1)
    inwards, outwards = wound[1] - wound[0], wound[-1] - wound[-2]
    far = np.array([5, 3.5, 2, 1])[:, None]
    return [*(wound[0] - far * inwards).tolist(), *wound.tolist(), *(wound[-1] + far[::-1] * outwards).tolist()]


def knot(turn):
    """A trefoil, which goes three times through its middle while it goes twice round."""
    away = .97 + .45 * cos(1.5 * turn)
    return away * cos(turn), away * sin(turn), .5 * sin(1.5 * turn)


BEGUN = tau / 3 - 1.1                    # where the knot is begun: its first cut is then where it dives through its middle
CURVES = {
    "Hill": curves.curve([(-2.3, -.7, 0), (-1.5, -.6, 0), (0, .75, 0), (1.5, -.6, 0), (2.3, -.7, 0)], upright=True),
    "Helix": curves.curve(coil()),
    "Loop": curves.curve([(-2.3, -1.05, .3), (-1.2, -1.05, .28), *[(1.02 * sin(turn), -1.02 * cos(turn), .25 - .5 * turn / tau) for turn in (tau * at / 16 for at in range(17))],
                          (1.2, -1.05, -.28), (2.3, -1.05, -.3)]),
    "Knot": curves.curve([knot(BEGUN + 2 * tau * at / 48) for at in range(48)], closed=True),
}
SAID = {"Hill": "upright=True", "Helix": "carried", "Loop": "carried", "Knot": "closed=True, carried"}


def letter(said="R", size=.7):
    """A letter as it is drawn, its hole and all, about the middle of itself."""
    outline = layout(said, font_family=kit.SANS, font_size=size, font_weight=700).outline()
    left, top, wide, high = outline.bounds()
    return outline.transformed((1, 0, 0, 1, -left - wide / 2, -top - high / 2))


HEAD, FOOT, WEB = .26, .42, .07
SECTIONS = {
    "A round tube": ("shapes.circle(…)", shapes.circle(radius=.2)),
    "A rail": ("shapes.polygon(…)", shapes.polygon(
        [(-HEAD / 2, -.3), (HEAD / 2, -.3), (HEAD / 2, -.15), (WEB / 2, -.1), (WEB / 2, .19), (FOOT / 2, .24), (FOOT / 2, .3), (-FOOT / 2, .3),
         (-FOOT / 2, .24), (-WEB / 2, .19), (-WEB / 2, -.1), (-HEAD / 2, -.15)], corner_radius=.03)),
    "A band with words": ("curves.ribbon(line, .5)", None),
    "A star": ("shapes.star(…)", shapes.star(radius=.33, inner_radius=.15)),
    "A letter": ("layout(\"R\").outline()", letter()),
}
WORDS = "END TO END"


def cell(line, section):
    """A section along a curve, less a little of it at either end, where the curve itself comes out and the cut is red."""
    part = {"start": "7%", "end": "93%"}
    wire = [model(curves.tube(line, .022, radial_segments=8, start=start, end=end), material=INK) for start, end in ((0, "7%"), ("93%", "100%"))]
    if section is None:
        drawn = lettered("   ".join([WORDS] * round(line.length() * .86 / 3.3)), line.length() * .86, .5)
        return [wire, model(curves.ribbon(line, .5, segments=8, **part), material=material(color_texture=texture(drawn, density=2), double_sided=True, roughness=.7))]
    # An outline is drawn for one who looks along the curve, and so is what is pushed out of it when it is turned to face him.
    cuts = [model(solids.extrude(section, .02), material=RED, position=place.position, rotation=turned(place.right, place.up))
            for place in (curves.on_curve(line, at) for at in part.values())]
    return [wire, model(curves.sweep(line, section, segments=8, **part), material=STEEL), cuts]


def crossing():
    wide, high = CELL
    across, down = len(CURVES), len(SECTIONS)
    bodies = [group(cell(line, section), position=((column - (across - 1) / 2) * wide, ((down - 1) / 2 - row) * high, 0), rotation=(*TURNED[name], 0))
              for row, (_, section) in enumerate(SECTIONS.values()) for column, (name, line) in enumerate(CURVES.items())]
    tall = down * high
    wall = plane(60, 60, position=(0, 0, -4.4), material=material(WALL, emissive=WALL, emissive_strength=.32, roughness=1, specular=0), receive_shadow=False)
    away = 60.0
    seen = camera((0, 0, away), (0, 0, 0), fov=2 * tall / 2 / away)
    heads = [box(text(name, classes="label"), text(SAID[name], classes="code")) for name in CURVES]
    rows = [box(text(name, classes="label"), text(code, classes="code"), padding=(10, 0), border_width=(1, 0, 0, 0), border_color=kit.PALETTE.rule)
            for name, (code, _) in SECTIONS.items()]

    def ruled(graphics):
        pen(graphics, "#847f76")
        for row in range(1, down):
            graphics.line(0, row * high * UNIT, graphics.width, row * high * UNIT)
        for column in range(1, across):
            graphics.line(column * wide * UNIT, 0, column * wide * UNIT, graphics.height)

    return grid(
        text("curves.sweep(line, section)", classes="code", align_self="end"), grid(*heads, grid_template_columns=f"repeat({across}, 1fr)"),
        grid(*rows, grid_template_rows=f"repeat({down}, 1fr)"), shown(lit(*bodies, wall, seen, turned=1.5), tall * UNIT, ruled),
        grid_template_columns=f"minmax(0px, 1fr) {across * wide * UNIT}px", gap=(8, 16))
