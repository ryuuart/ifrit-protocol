"""Coats laid one over another, each ending short of the last, so that what a layer does to the one beneath can be seen.

A layered surface is a stack of things in an order: wood, a ground, black,
vermilion, a dyed lacquer; steel, primer, flake, candy. Here a coat is a body
of its own in a material of its own, laid over the one before and cut off
where it ends. So any material goes over any other, in either order, and
beside every covered part is the same thing bare.

The large picture is seven things that are layers: a tea jar and a half drop
of paint that show their steps, a tray whose red is worn through to its black,
a tumbler of ruby over clear glass, ground away, a leaf whose veins are a
second sheet, a jade disc and a candle, which light goes into. Beneath, the
first two are cut through and built up; five grounds are crossed with six
coats; three pairs are laid both ways round, and then told to one material,
which has an order of its own; four amounts run from little to much; four
things that light goes through stand with one lamp before, behind and within
them; and nine words stand alone, each on a thing that is what it is for,
beside the same thing without it.

EDIT THESE FIRST, a word or a number each
  JAR_COATS, DROP_COATS: what lies on each, from the thing itself outward: a name, a call, how far it goes, how thick a real one is.
  GROUNDS, COATS: the rows and columns of the crossing. One more is a column or a row more.
  PAIRS: what is laid over what, and the one material that is told both.
  AMBER, CANDY, in coats.py: what white light is once it has gone into one coat of each dye and out again.
  PLACES: where the lamp stands to each thing that light goes through.
  PANELS, in light.py: the studio, each panel said once. SWING, LOOP: how far it turns to each side, and the seconds of a round.
"""

from collections.abc import Callable
from dataclasses import replace
from math import atan, atan2, cos, hypot, pi, radians, sin, tan, tau

import numpy as np

from sigil import Frame, Graphics, kit, sketch, solids, use_frame, use_time
from sigil.compositor import shader
from sigil.elements import box, canvas, row, rule, text
from sigil.kit import LightPanel
from sigil.signals import computed
from sigil.surface import normal
from sigil.world import camera, cuboid, cylinder, group, lumens, material, model, plane, point_light, sphere

from surface_layers.coats import (
    AMBER, CANDY, GRIT, WOOD, clouds, dust, dyed, gold_leaf, part, satin, silver, velvet, wood, worn,
)
from surface_layers.cuts import cut
from surface_layers.forms import APART, DROP, JAR, Coat, Form, laid, skin, turned
from surface_layers.light import PANELS, lit, shade
from surface_layers.things import (
    candle, carded, cloth, ink, lantern, leaf, stained, sprig, stood_jade, stood_tray, stump, tumbler,
)

SWING, LOOP = 18, 16
WIDE, HIGH = 1360, 640

JAR_COATS = [
    Coat("Turned wood", lambda: wood("down"), 1),
    Coat("Foundation", lambda: material("#b9a88c", roughness=1, normal_texture=worn(normal(GRIT, depth=1.5))), 0.86, 100),
    Coat("Black", lambda: material("#0d0b0a", roughness=0.13), 0.72, 40),
    Coat("Vermilion", lambda: material("#c22a17", roughness=0.42), 0.57, 45),
    Coat("Amber", lambda: dyed(AMBER), 0.44, 30),
    Coat("Amber again", lambda: dyed(AMBER, coats=2), 0.29, 30),
]
DROP_COATS = [
    Coat("Bare steel", lambda: material("#c5c9ce", metallic=1, roughness=0.35, anisotropy=0.9), 1),
    Coat("Primer", lambda: material("#8f9294", roughness=0.95), 0.80, 35),
    Coat("Silver flake", lambda: silver(), 0.62, 15),
    Coat("Candy", lambda: dyed(CANDY), 0.42, 45),
]


# The large picture. Each thing has the name it goes by, and where that stands: over it, or before its foot.

JAR_HIGH = 1.785


def table():
    wire = group(cylinder(0.011, 1.0, position=(0, 0.5, -0.14), rotation=(0.13, 0, 0), material=ink()),
                 cylinder(0.12, 0.035, position=(0, 0.018, -0.2), material=ink()))
    return [
        ("Lacquer on wood", True, group(shade(2.0, 1.7, dark=0.9), laid(JAR, *JAR_COATS), position=(-1.02, 0, -0.35))),
        ("Red worn to black", False, group(cloth(), stood_tray(position=(0, 0.02, -0.08), rotation=(0, 0.42, 0), scale=0.82), position=(-1.98, 0, 0.9))),
        ("Candy over flake", False, group(shade(2.5, 1.5, (0, -0.05)), laid(DROP, *DROP_COATS), position=(0.42, 0, 1.0), rotation=(0, -0.22, 0),
                                          scale=0.86)),
        ("Ruby over clear", True, group(shade(1.3, 1.1), carded(1.15, 1.2, 0.115, position=(0.02, 0, -0.66)), tumbler(), position=(1.22, 0, -0.2), scale=0.95)),
        ("Veins over blade", True, group(shade(0.6, 0.5, (0, -0.2)), wire, leaf(position=(0, 1.02, 0), rotation=(-0.16, 0.12, -0.10), scale=0.8),
                                         position=(0.28, 0, -0.95), scale=1.28)),
        ("Light into jade", True, group(shade(1.1, 0.7), stood_jade(), position=(2.17, 0, -0.45), rotation=(0, -0.2, 0), scale=1.05)),
        ("Light into wax", False, group(shade(0.9, 0.8, dark=0.6), candle(), position=(2.55, 0, 0.78), scale=0.8)),
    ]


# One form in several states, side by side.

def in_a_row(things: list, apart: float, wide: float, height: int, up: float = 0.25, rise: float = 0.29, **said):
    """Things in a row in a studio so large that every panel is far from all of them, and each is lit like the next. The picture is
    ``wide`` units on the page and as wide in the scene as they are many, so each stands in the middle of its share of it."""
    middle, far = (len(things) - 1) / 2, 25
    stood = [group(thing, position=(apart * (index - middle), 0, 0)) for index, thing in enumerate(things)]
    sees = 2 * atan(apart * len(things) * height / wide / 2 / hypot(far, far * rise))
    return lit(*stood, camera((0, far * rise, far), (0, up, 0), fov=sees), height=height, larger=2.8, **{"samples": 16} | said)


def built_up(form: Form, coats: list[Coat], apart: float, wide: float, height: int, up: float, lines: int = 1):
    """The bare thing, and it again with one coat more each time, in so many ``lines``."""
    states = [group(shade(2.0, 1.6), laid(form, *coats[:count])) for count in range(1, len(coats) + 1)]
    names = [text(coat.name if index == 0 else f"+ {coat.name[0].lower()}{coat.name[1:]}", classes="reading") for index, coat in enumerate(coats)]
    many = len(coats) // lines
    return box(*(box(in_a_row(states[start:start + many], apart, wide, height, up, 0.21), row(*names[start:start + many]), gap=2)
                 for start in range(0, len(coats), many)), gap=4)


# The crossing.

GROUNDS = [
    ("Wood", lambda: wood()),
    ("Matte vermilion", lambda: material("#b3180f", roughness=0.6)),
    ("Silver flake", lambda: silver()),
    ("Black", lambda: material("#131210", roughness=0.5)),
    ("Velvet", lambda: velvet()),
]
COATS = [
    ("Nothing", None, "Each ground as it is."),
    ("Clear lacquer", lambda: material(transmission=1, roughness=0), "A sharp shine over whatever shine there was."),
    ("Amber lacquer", lambda: dyed(AMBER), "One coat. Light goes through its dye twice, in and out."),
    ("Pearl", lambda: material(transmission=1, roughness=0, iridescence=1, iridescence_ior=1.9, iridescence_thickness=215),
     "A film. Its colour is in what it mirrors, so it shows on dark."),
    ("Satin varnish", lambda: satin(), "It spreads the window to a haze, and the ground stays sharp. Flake, which spreads it already, hardly changes."),
    ("Dust", lambda: dust(), "It hides, a grain at a time, and mirrors nothing."),
]


def crossed(coat: Callable | None):
    """Every ground with one coat over its front half."""
    bodies = []
    for _, ground in GROUNDS:
        both = [Coat("", ground, 1), *([Coat("", coat, 0.52)] if coat else [])]
        bodies.append(group(shade(2.5, 1.5, (0, -0.05)), laid(DROP, *both), rotation=(0, -0.42, 0)))
    return in_a_row(bodies, 2.3, 1114, 132)


# Two orders, and one material.

FIRST, SECOND = (0.0, 0.64), (0.36, 1.0)       # where the one that is said first lies along the form, and the other
FILM = {"iridescence_ior": 1.9, "iridescence_thickness": 215}
INKY, RED, UMBER = "#0e0d0c", "#b3180f", "#33130c"


def body(made, start: float = 0.002, end: float = 0.998, out: float = 0.0, thick: float = 0.0):
    return model(skin(DROP, start, end, out, thick), material=made, cast_shadow=not made.transmission)


UNDER, SHELL, OVER = 0.0015, 0.003, 0.0045       # how far each stands from the ground: what a clear coat lies on, it, and what lies on it


def clear(made=None, **told):
    """A shell of clear lacquer, or of what is ``made``, over the first two thirds."""
    return body(made or material(transmission=1, roughness=0, **told), *FIRST, SHELL, SHELL)


def seam(start: float, end: float, **said):
    """A drawing on the drop whose ends lie where a coat of that reach would end."""
    return part(start, end, DROP.slant, **said)


def pearl_over():
    return (body(material(INKY, roughness=0.55, iridescence_texture=seam(FIRST[1], 1), **FILM)),
            clear(iridescence_texture=seam(*SECOND), **FILM))


def pearl_under():
    return body(material(INKY, roughness=0.55, iridescence_texture=seam(*SECOND), **FILM)), clear()


def pearl_told():
    return (body(material(INKY, roughness=0.55, clearcoat_texture=seam(*FIRST), clearcoat_roughness=0.02, iridescence_texture=seam(*SECOND), **FILM)),)


def dust_over():
    return body(material(UMBER, roughness=0.6)), clear(), body(dust(), *SECOND, OVER)


def dust_under():
    return body(material(UMBER, roughness=0.6)), body(dust(), *SECOND, UNDER), clear()


def dust_told():
    return (body(material(UMBER, roughness=0.6, clearcoat_texture=seam(*FIRST), clearcoat_roughness=0.02,
                          sheen_color_texture=seam(*SECOND, inside="#cfc6b2"), sheen_roughness=0.5)),)


def gold_over():
    return body(material(RED, roughness=0.6)), clear(dyed(AMBER)), body(gold_leaf(), *SECOND, OVER)


def gold_under():
    return body(material(RED, roughness=0.6)), body(gold_leaf(), *SECOND, UNDER), clear(dyed(AMBER))


def gold_told():
    gilt = seam(*SECOND)
    return (body(material(color_texture=seam(*SECOND, inside="#f3b95a", outside=RED), metallic_texture=gilt,
                          roughness_texture=seam(*SECOND, inside="#4d4d4d", outside="#999999"), clearcoat_texture=seam(*FIRST), clearcoat_roughness=0.02)),)


PAIRS = [                                       # a row a pair: what is laid, then what lies on the ground from it outward, for the cut
    [(pearl_over, INKY, ("lacquer", "pearl"), "Pearl on lacquer", "ground, lacquer, pearl",
      "A film on a mirror: the window itself is coloured."),
     (pearl_under, INKY, ("pearl", "lacquer"), "Pearl under lacquer", "ground, pearl, lacquer",
      "A film on a dull ground: a bloom of colour, under a white window."),
     (pearl_told, INKY, ("pearl", "clear coat"), "Both told to one material", "material(clearcoat=…, iridescence=…)",
      "The film goes under the coat. There is no word for the other way round.")],
    [(dust_over, UMBER, ("varnish", "dust"), "Dust on varnish", "ground, varnish, dust",
      "The window is whole at its clean end. Past that, each grain hides the shine under it."),
     (dust_under, UMBER, ("dust", "varnish"), "Dust under varnish", "ground, dust, varnish",
      "The grains are the same ones, and the window lies whole and white across them."),
     (dust_told, UMBER, ("clear coat", "sheen"), "Both told to one material", "material(clearcoat=…, sheen_color=…)",
      "The sheen goes over the coat. It has no grains, and dulls the window evenly.")],
    [(gold_over, RED, ("amber", "leaf"), "Gold leaf on amber", "ground, amber, leaf",
      "The gold is its own colour, and the amber shows beside it and in its gaps."),
     (gold_under, RED, ("leaf", "amber"), "Gold leaf under amber", "ground, leaf, amber",
      "The dye is on the gold as on the red. Lacquer over leaf so is called byakudan."),
     (gold_told, RED, ("leaf", "clear coat"), "Both told to one material", "material(metallic_texture=…, clearcoat=…)",
      "A coat has no colour, so there is no amber: a clear shine lies over both.")],
]
LAYERS = {                                      # how each looks when it is cut, how thick it is drawn, and which two thirds it lies on
    "lacquer": ("#d9d3c4", 9, FIRST), "varnish": ("#d9d3c4", 9, FIRST), "clear coat": ("#d9d3c4", 9, FIRST), "amber": ("#b9691f", 9, FIRST),
    "pearl": ("#5a8f86", 3, SECOND), "dust": ("#7a705c", 4, SECOND), "sheen": ("#a59c88", 2, SECOND), "leaf": ("#d6a03c", 3, SECOND),
}
STANDS, LOOKS, SEES, TALL = (0, 3.25, 8.75), (0, 0.21, 0), radians(7), 208


def ordered(make: Callable):
    """The studio is turned so that the key is mirrored across the place where the coat at the right begins."""
    return lit(shade(2.5, 1.5, (0, -0.05)), *make(), camera(STANDS, LOOKS, fov=SEES), larger=1.25, height=TALL, samples=16, turn=radians(24))


def on_page(way: float) -> float:
    """How far to the right of the middle of such a picture the foot of the drop is, where a coat of that reach ends."""
    x, y, z = (float(part) for part in DROP.at(way + DROP.slant / 2 * sin(pi * way) ** 0.5, 1))
    ahead = np.subtract(LOOKS, STANDS)
    return x / (np.subtract((x, y, z), STANDS) @ ahead / np.linalg.norm(ahead)) * TALL / 2 / tan(SEES / 2)


def order_cut(ground: str, layers: tuple[str, str]):
    """The two as they lie from the ground outward, cut through right under the picture, each from where it begins on the drop to where it ends."""
    def drawn(pen: Graphics):
        middle, foot = pen.width / 2, pen.height - 9
        left, right = middle + on_page(0), middle + on_page(1)
        ends = [middle + on_page(way) for way in (SECOND[0], FIRST[1])]
        pen.no_stroke()
        pen.fill(ground)
        pen.rect(left, foot, right - left, 9)
        height = [0, 0, 0]
        for name in layers:
            color, thick, lies = LAYERS[name]
            pen.fill(color)
            for third, (start, end) in enumerate(((left, ends[0]), ends, (ends[1], right))):
                if third != (2 if lies == FIRST else 0):
                    height[third] += thick
                    pen.rect(start, foot - height[third], end - start, thick)
        pen.fill(kit.PALETTE.ash)
        for end in ends:
            pen.rect(end - 0.375, 0, 0.75, foot - height[1] - 2)
        pen.text_style(font_family=kit.SANS, font_size=10.5)
        for name in layers:
            pen.text_align("left" if LAYERS[name][2] == FIRST else "right")
            pen.text(name, left if LAYERS[name][2] == FIRST else right, foot - 15)
    return canvas(drawn, height=38)


# How much of it.

def rod(long: float, high: float) -> Form:
    """Half a rod that lies on the ground, a little rounded at its ends."""
    def at(u, v):
        round_off = high * np.maximum(1 - np.abs(2 * u - 1) ** 60, 0) ** 0.5
        return long * (u - 0.5), round_off * np.sin(pi * v), -round_off * np.cos(pi * v)
    return Form(at, along="u", fine=(400, 80))


NANOMETRES = 1000


MANY = 1, 2, 3, 5, 8


def deeper():
    """The same amber once and more and more times over the same flake."""
    bodies = [group(shade(2.5, 1.5, (0, -0.05)), laid(DROP, Coat("", lambda: silver(150), 1), Coat("", lambda count=count: dyed(AMBER, count), 0.70)),
                    rotation=(0, -0.42, 0)) for count in MANY]
    return in_a_row(bodies, 2.2, 670, 104, 0.2)


def film():
    """A slip of black glass with a film on it that is thicker and thicker to the right, tipped so that all of it mirrors one panel."""
    ramp = shader("fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4(vec3(uv.x), 1.0); }")
    made = material("#0a0a0b", roughness=0.04, iridescence=1, iridescence_ior=1.9, iridescence_thickness=NANOMETRES,
                    iridescence_thickness_texture=worn(ramp))
    sky = {"Over": LightPanel("0deg", "58deg", 5, 30, 7, "#ffffff", 2600, shadows=True)}
    slip = plane(3.6, 0.36, position=(0, 0.2, 0), rotation=(radians(-33.5), 0, 0), material=made)
    return lit(slip, camera((0, 1.6, 9), (0, 0.17, 0), fov=2 * atan(3.6 * 104 / 670 / 2 / 9.1)), panels=sky, height=104)


FLAKE = 420, 260, 170, 105, 60                  # how many lie across a form


def sizes():
    """Flake from fine to coarse, all of it tipped alike."""
    bodies = [group(shade(2.5, 1.5, (0, -0.05)), laid(DROP, Coat("", lambda count=count: silver(count), 1), Coat("", COATS[1][1], 0.52)),
                    rotation=(0, -0.42, 0)) for count in FLAKE]
    return in_a_row(bodies, 2.2, 670, 104, 0.2)


def tracing():
    """Tracing paper over print: it touches along its left edge and lifts away to the right. One is told its gap, and one is not."""
    printed = Graphics(1300, 300)
    printed.clear("#efebe2")
    printed.fill("#161514")
    printed.text_style(font_family=kit.SANS, font_weight=700, letter_spacing=-2)
    for x in (30, 680):
        printed.text("Under a sheet", x, 124, font_size=80)
        for line in range(4):
            printed.rect(x + 4, 160 + 34 * line, 560 - 90 * (line % 3), 11)
    printed.fill("#e4002b")
    for x in (34, 684):
        printed.rect(x, 36, 560, 8)

    def lifted(u, v):
        return 2.5 * u, 1.1 * (0.5 - v), 0.006 + 0.62 * u * np.abs(u)

    def sheet(x, **told):
        made = material("#f7f3ea", transmission=0.78, specular=0, thickness=0, double_sided=True, **told)
        return model(skin(Form(lifted, along="u"), 0, 1), position=(x, -0.02, 0), material=made, cast_shadow=False)
    gap = shader("fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4(vec3(0.02 + 0.6 * pow(uv.x, 1.1)), 1.0); }")
    return lit(group(plane(6.5, 1.5, material=material(color_texture=printed, roughness=1, specular=0)),
                     sheet(-2.95, roughness_texture=worn(gap)), sheet(0.30, roughness=0.33), position=(0, 1, 0), rotation=(-0.25, 0, 0), scale=0.5),
               camera((0, 1.6, 9), (0, 1.0, 0), fov="4.62deg"), height=154, samples=16)


# Light through, from one warm lamp in a dark room.

PLACES = {"Before": (0.75, 1.15, 1.7), "Behind": (-0.35, 0.62, -1.15), "Within": None}
DARK = {name: replace(panel, illuminance=0.03 * panel.illuminance, shadows=False) for name, panel in PANELS.items()}


def by_lamp(thing: Callable, place: str, within: tuple, strength: float = 1.0):
    """A thing that light goes through and one lamp, which stands before it, behind it or within it."""
    near = place == "Within"
    lamp = point_light(PLACES[place] or within, color="#ffb067", intensity=lumens((900 if near else 4600) * strength, 0.5 if near else 2.0),
                       radius=0.03 if near else 0.07, range=7, shadows=True)
    return lit(thing(), lamp, camera((0, 1.35, 6), (0, 0.55, 0), fov="12.6deg"), panels=DARK, height=226)


def on_a_stalk():
    return group(leaf(position=(0, 0.72, 0), scale=0.62), cylinder(0.008, 0.72, position=(0, 0.36, -0.05), material=ink()),
                 cylinder(0.09, 0.03, position=(0, 0.015, -0.05), material=ink()))


THROUGH = [                                     # where the lamp stands within each, and how strong it is before, behind and within
    ("Leaf", lambda: on_a_stalk(), (0.02, 0.70, -0.2), (0.9, 0.9, 0.9), "diffuse_transmission=0.8, veins 0",
     "Two sheets. The veins let nothing through: pale from before, dark from behind. A leaf has no inside, so there the lamp is close behind it."),
    ("Paper", lambda: group(lantern(), sprig(scale=0.55, position=(0, -0.02, 0.06)), position=(0, 0.55, 0)), (0, 0.55, -0.12), (1.0, 1.0, 1.0),
     "diffuse_transmission=0.85", "Where a gore lies over the next there are two sheets, and half the light of one. The sprig is inside."),
    ("Wax", lambda: stump(), (0, 0.74, 0), (1.0, 0.5, 1.6), "diffuse_transmission=0.8",
     "Pale at its rim and its lip, where there is little wax to come through, and deep in the middle. Within is where a wick has burnt down to."),
    ("Jade", lambda: stood_jade(), (0, 0.59, -0.02), (1.0, 0.8, 1.0), "diffuse_transmission=0.85",
     "Lighter where it is carved thin. Within is in its hole."),
]


# One word at a time, each on a thing that is what the word is for.

def scratches(frequency, seed=3):
    return clouds(("#3a3a3a", 0.35), ("#7a7a7a", 0.65), frequency=frequency, octaves=3, seed=seed)


def near(*things, up: float = 0.42, sees: float = 9.5, rise: float = 1.7, **said):
    return lit(*things, camera((0, rise, 7), (0, up, 0), fov=f"{sees}deg"), **{"height": 200, "samples": 16} | said)


def lid(told, bare):
    """The lid of a tin, turned on a lathe, tipped to the camera, and a quarter of it in another material."""
    tip, radius = radians(48), 0.52
    form = turned([(0.0, 0.0), (0.2, 0.0), (0.48, 0.0), (0.515, -0.012), (0.52, -0.05), (0.52, -0.16), (0.3, -0.16), (0.0, -0.16)], fine=(120, 160))
    return group(model(skin(replace(form, side=(0.5, 1.25)), 0, 1), material=told), model(skin(replace(form, side=(0.25, 0.5)), 0, 1), material=bare),
                 position=(0, radius * sin(tip) + 0.09, 0), rotation=(tip, 0, 0))


def in_two(form: Form, at: float, told, bare):
    """A form that is one material up to a place along it, and another past there."""
    return group(model(skin(form, 0, at), material=told), model(skin(form, at, 1), material=bare))


def steel(way: str, **told):
    return material("#a9adb3", metallic=1, roughness_texture=worn(scratches((0.001, 0.5) if way == "round" else (0.002, 0.5))), **told)


def wedge():
    """A clear slip and four of one dyed glass, each thicker, before a ruled card. How far light goes through each is said by hand."""
    def slip(count: int):
        thick, dye = 0.09 * max(count, 1), {"attenuation_color": "#6fc3b0", "attenuation_distance": 0.11} if count else {}
        return cuboid(0.38, 1.0, thick, position=(0.42 * (count - 2), 0.52, thick / 2), cast_shadow=False,
                      material=material(transmission=1, roughness=0, thickness=thick, **dye))
    return near(carded(2.5, 1.35, 0.125, position=(0, 0, -0.25)), *(slip(count) for count in range(5)), shade(2.4, 0.6, (0, 0.1)), up=0.5, sees=10)


TOP = turned([(0.0, 0.62), (0.035, 0.61), (0.045, 0.45), (0.06, 0.30), (0.30, 0.245), (0.47, 0.17), (0.485, 0.12), (0.40, 0.04), (0.20, -0.12),
              (0.06, -0.25), (0.0, -0.31)], fine=(260, 160))


def top():
    """A wooden top painted in rings on the lathe, with a clear coat on its left half alone."""
    rings = shader("""
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let wood = sample(input0, uv).rgb;
    var color = wood;
    for (var index = 0; index < 5; index++) {
        let ring = params.rings[index];
        color = mix(color, params.colors[index].rgb, step(ring.x, uv.y) * step(uv.y, ring.y));
    }
    return vec4(color * (0.90 + 0.2 * sample(input1, uv).r), 1.0);
}
""", WOOD["along"], clouds(frequency=(0.004, 0.5), octaves=3, seed=6), rings=[(0.0, 0.10), (0.30, 0.41), (0.44, 0.47), (0.49, 0.62), (0.70, 0.76)],
                   colors=["#1c1b1a", "#c22a17", "#e6dcc4", "#1f4f56", "#c22a17"])
    painted = {"color_texture": worn(rings), "roughness": 0.75}
    lies = 0.725                                # as far over as brings its rim to the ground beside its point
    return group(group(model(skin(replace(TOP, side=(0, 0.52)), 0, 1), material=material(**painted, clearcoat=1, clearcoat_roughness=0.03)),
                 model(skin(replace(TOP, side=(0.52, 1)), 0, 1), material=material(**painted)), rotation=(lies, 0, 0)),
                 position=(-0.05, 0.31 * cos(lies), -0.2), rotation=(0, 0.6, 0))


CRACKS = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let at = uv * params.across + 0.35 * vec2(noise(uv * 40.0), noise(uv * 40.0 + 7.0));
    var first = 9.0;
    var second = 9.0;
    for (var index = 0; index < 9; index++) {
        let cell = floor(at) + vec2(f32(index % 3), f32(index / 3)) - 1.0;
        let away = distance(at, cell + vec2(chance(cell), chance(cell + 17.0)));
        if (away < first) { second = first; first = away; } else if (away < second) { second = away; }
    }
    return vec4(vec3(smoothstep(0.0, 0.07, second - first)), 1.0);
}
"""


def glazed():
    """A bowl whose glaze is crazed at its left and whole at its right. The clay under it is smooth all over."""
    bowl = turned([(0.0, 0.10), (0.25, 0.115), (0.48, 0.27), (0.60, 0.50), (0.615, 0.515), (0.63, 0.50), (0.52, 0.24), (0.30, 0.07), (0.27, 0.05), (0.27, 0.0),
                   (0.0, 0.0)], fine=(160, 160))
    celadon = {"color": "#8fae9b", "roughness": 0.6, "clearcoat": 1, "clearcoat_roughness": 0.03}
    crazed = worn(normal(shader(CRACKS, across=(26, 13)), depth=5), (2048, 1024))
    return group(model(skin(replace(bowl, side=(0, 0.52)), 0, 1), material=material(**celadon, clearcoat_normal_texture=crazed)),
                 model(skin(replace(bowl, side=(0.52, 1)), 0, 1), material=material(**celadon)))


def balls():
    """Two balls of one glass before a ruled card, one of which is told that it bends blue further than red."""
    def ball(x, **told):
        return sphere(0.44, position=(x, 0.46, 0), cast_shadow=False, material=material(transmission=1, roughness=0, ior=1.5, thickness=0.88, **told))
    return near(carded(2.6, 1.25, 0.13, position=(0, 0, -0.62)), ball(-0.52, dispersion=1.6), ball(0.52), shade(0.7, 0.4, (-0.52, 0)), shade(0.7, 0.4, (0.52, 0)), up=0.5, sees=9)


DOME = Form(lambda u, v: (-0.92 * np.cos(pi * u) * (1 + 0.06 * np.cos(pi * u)), 0.40 * np.sin(pi * u) ** 0.8 * np.sin(pi * v) + 0.03,
                          -0.50 * np.sin(pi * u) ** 0.7 * np.cos(pi * v)), body=(0.004, 0.996), along="u", fine=(120, 60))


def leg(x: float, side: int, swing: float):
    """Three joints that go up, out and down to the ground, in one plane that is turned about the body."""
    joints = [(0.06, 0.30), (0.20, 0.62), (0.02, 0.86), (0.01, 1.0)]
    bones = [cylinder(thick, hypot(up - low, out - near_by), position=(0, (low + up) / 2, side * (near_by + out) / 2),
                      rotation=(atan2(side * (out - near_by), up - low), 0, 0), material=ink("#120b0b"))
             for (low, near_by), (up, out), thick in zip(joints, joints[1:], (0.032, 0.020, 0.012))]
    return group(*bones, position=(x, 0, 0), rotation=(0, side * swing, 0))


def beetle():
    """Two wing cases that meet along the back, one of which is told the word and one not, the plate behind the head, and the head."""
    told, not_told = ({"roughness": 0.2, "ior": 2.4} | more for more in ({"specular_color": "#ff3d1c"}, {}))
    far, near_by = (replace(DOME, side=side) for side in ((0.0, 0.497), (0.503, 1.0)))
    plate, head = solids.superellipsoid((0.25, 0.25, 0.40), 2.4), solids.superellipsoid((0.17, 0.13, 0.20), 2.2)
    black = material("#0c0708", roughness=0.35)
    return group(model(skin(far, 0.004, 0.86), material=material("#12070a", **not_told)),
                 model(skin(near_by, 0.004, 0.86), material=material("#12070a", **told)),
                 model(plate, position=(0.72, 0.09, 0), material=black), model(head, position=(1.02, 0.10, 0), material=black),
                 *(leg(x, side, swing) for x, swing in ((0.66, 0.75), (0.25, -0.15), (-0.12, -0.75)) for side in (-1, 1)),
                 rotation=(0, 0.35, 0), scale=0.86)


def curtain():
    """Velvet that hangs in wide pleats, so that its pile is seen from every side, and the same cloth without its pile."""
    def pleated(u, v):
        fold = 13 * pi * u + 0.7 * np.sin(5 * u) + 0.35 * v
        return 3.0 * (u - 0.5), 1.5 - 1.5 * v, 0.14 * np.sin(fold) * (0.75 + 0.25 * v)
    return in_two(Form(pleated, along="u", fine=(420, 24)), 0.62, velvet((9, 2)), material("#260720", roughness=1, specular=0))


def heated():
    """A bar of polished steel that was heated at its left end: the oxide is thickest there, and there is none on the last third."""
    grown = shader("fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4(vec3(pow(clamp(1.0 - 1.5 * uv.x, 0.0, 1.0), 0.8)), 1.0); }")
    polished = {"color": "#b5b0ab", "metallic": 1, "roughness": 0.2}
    return in_two(BAR, 0.66, material(**polished, iridescence_thickness_texture=worn(grown), iridescence_ior=1.9, iridescence_thickness=230, iridescence=0.8),
                  material(**polished))


BAR = rod(2.1, 0.27)


def lying(bar):
    """A bar on the ground, seen from a little over it so that it mirrors the panels and not the dark between them."""
    return near(bar, shade(3.2, 1.0), up=0.12, sees=8.4, rise=2.6)


WORDS = [
    ("Clearcoat", lambda: near(top(), shade(1.1, 1.0, (0.1, 0)), up=0.36), "clearcoat=1, clearcoat_roughness=0.03",
     "A painted top. Its left half has a clear coat over the dull paint: a hard window, and the paint as dull as it was."),
    ("Clearcoat, crazed", lambda: near(glazed(), shade(1.3, 0.9), up=0.24, rise=3.2), "clearcoat=1, clearcoat_normal_texture=CRACKS",
     "The left of the bowl has cracks in its glaze and not in the clay: they break the shine alone."),
    ("Sheen", lambda: near(curtain(), up=0.72, sees=9), "sheen_color_texture=NAP, sheen_roughness=0.45",
     "Velvet: a pleat is light where it turns away and dark where it faces you. The cloth at the right has no pile."),
    ("Anisotropy, turned", lambda: near(lid(steel("round", anisotropy=0.9), steel("round")), shade(1.4, 0.9, (0, 0.1)), up=0.45), "anisotropy=0.9",
     "Scratched round and round. The shine is drawn out across the scratches into a fan. One quarter is not told so."),
    ("Anisotropy, drawn", lambda: lying(in_two(BAR, 0.62, steel("along", anisotropy=0.9, anisotropy_rotation="90deg"), steel("along"))),
     "anisotropy=0.9, anisotropy_rotation=\"90deg\"", "Scratched along, and each light is a line. The right third has the scratches and not the word."),
    ("Iridescence", lambda: lying(heated()), "iridescence=0.8, iridescence_thickness_texture=GROWN",
     "Steel that was heated at the left, where its oxide is thickest. The right third is bare."),
    ("Specular", lambda: near(beetle(), shade(2.3, 1.5), up=0.12, sees=8.6, rise=6.2), "specular_color=\"#ff3d1c\", ior=2.4",
     "A beetle is black, and what it mirrors is red. Its other wing case is not told so."),
    ("Transmission, attenuation", wedge, "transmission=1, thickness=…, attenuation_color=…",
     "A clear slip, and four of one dyed glass, each thicker by the first: its colour once more over."),
    ("Dispersion", balls, "transmission=1, thickness=0.88, dispersion=1.6",
     "Two balls of one glass. The left one bends blue further than red, so every line it shows has coloured edges."),
]


BY_HAND = [
    ("A coat's own colour, and its thickness", "A coat is a body of glass, laid over, with a dye in it. It is told the way in and the way out as one."),
    ("One dye at any size", "The studio is made larger round a small thing. A body scaled down is paler."),
    ("Which layer is on top", "The layer is a body of its own. In one material the order is fixed."),
    ("Deeper dye toward the rim, and where it pools", "Not shown. The dye goes by one number for the body, whatever the angle."),
    ("A dull varnish over a sharp ground", "A smooth clear body with no shine, and the dull shine in a coat over it. A rough clear body blurs its ground too."),
    ("Frost that clears where it touches", "The gap is worked out and drawn into the roughness. The sheet has no shine, which would be dulled along with it."),
    ("How far light has come through jade", "Drawn into the colour, from the same drawing that carves it."),
    ("How far light has come through wax", "Drawn into the colour, from the turned line: the chord a level look goes through. It is the same wherever the lamp is."),
    ("Two sheets of paper where gores lap", "Drawn into the colour, by where the gores are. It is as dark from before, where real paper would be paler."),
    ("Veins that stop light", "A second sheet. How much a sheet lets through wears no drawing."),
    ("The far side of the tumbler", "One more body. Glass does not show a second part of itself."),
    ("Coloured light under glass", "A red stain on the ground, turned with the panels. Glass throws the shadow of a stone or, here, none."),
    ("Wet wood, darker under its varnish", "Not shown. A coat adds its shine and leaves the ground as it was."),
    ("The light of a panel, drawn out by scratches", "Not shown. The room that is mirrored is drawn out, and a panel's own shine is not."),
    ("The shade about a foot", "A soft dark spot, laid on the ground."),
]


@sketch(size=(1440, 6150), capture_at=1.5, pixel_ratio=2)
def surface_layers():
    time = use_time()
    turn = computed(lambda: radians(SWING) * sin(tau * time() / LOOP))
    stood = table()
    space = lit(*(thing for *_, thing in stood), stained(turn, position=(1.22, 0, -0.2), scale=0.95), camera((0, 3.1, 8.6), (0.02, 0.66, 0), fov="20.5deg"), samples=16, back=-4.2,
                turn=turn, position="absolute", inset=0)
    names = [(text(name, classes="name" if over else "name before"), over, thing) for name, over, thing in stood]

    @use_frame
    def follow(frame: Frame):
        for name, over, thing in names:
            least, middle, most = thing.bounds.min, thing.bounds.center, thing.bounds.max
            x, y = space.to_local(*space.project((middle[0], most[1], least[2]) if over else (middle[0], 0, most[2]))[:2])
            name.translate_x, name.translate_y = x - 80, y - 26 if over else y + 4

    def told(name: str, call: Callable | None):
        return box(text(name, classes="label"), text(kit.source(call), classes="tiny") if call else None, gap=3)

    pictures = len(GROUNDS) * len(COATS)
    thick = 200_000 * APART / JAR_HIGH
    real = [coat.micrometres for coat in JAR_COATS[1:] if not coat.call().transmission]
    return kit.stage(
        box(space, *(name for name, *_ in names), position="relative", width=WIDE, height=HIGH, flex_shrink=0, overflow="hidden",
            color=kit.DARK.foreground),
        kit.section("What lies on what", kit.columns(
            box(built_up(JAR, JAR_COATS, 1.86, 670, 158, 0.86), canvas(cut(JAR_COATS, 0.62), height=230), gap=14),
            box(built_up(DROP, DROP_COATS, 2.2, 440, 106, 0.24, lines=2), canvas(cut(DROP_COATS, 0.62), height=154), gap=14),
            box(kit.numeral(len(JAR_COATS) - 1, caption="coats on the jar, about "
                        f"{sum(coat.micrometres for coat in JAR_COATS) / 1000:.2f} mm in all. Were the jar on the table 20 cm high, each of its "
                        f"coats that are not clear would be {thick / 1000:.1f} mm, {thick / max(real):.0f} to {thick / min(real):.0f} times too thick, for its "
                        "edge to be seen."),
                kit.numeral(len(DROP_COATS) - 1, minor=True, caption="coats of paint, about "
                            f"{sum(coat.micrometres for coat in DROP_COATS) / 1000:.2f} mm. The one that glitters is the thinnest."), gap=22),
            spans=(6, 4, 2)), note="One coat more each time, and the same coats cut through. Each stops short of the last. Thicknesses are "
                                   "about what is usual, and are not those of one jar or one car."),
        kit.section("Any coat over any ground", box(
            box(box(), *(told(name, call) for name, call in GROUNDS), classes="crossing"),
            *(row(box(told(name, call), text(said, classes="caption"), width=226, gap=5, flex_shrink=0), crossed(call), gap=20, align_items="center")
              for name, call, said in COATS), gap=8),
            text(f"{pictures} pictures from {len(GROUNDS)} grounds and {len(COATS)} rows. The front half is covered and the back is bare. "
                 "A coat more is a row more.", classes="caption"),
            note="Down, what is laid on. Across, what it is laid on. Each is one call, and neither knows of the other."),
        kit.section("Which lies on top", *(kit.comparison(*(
            kit.figure(ordered(make), order_cut(ground, layers), label=label, code=code, caption=said)
            for make, ground, layers, label, code, said in three)) for three in PAIRS),
            note="Two layers, each on two thirds of the thing, so that each is seen alone and over or under the other between."),
        kit.section("How much of it", kit.comparison(
            kit.figure(deeper(), row(*(text(f"{count}", classes="reading") for count in MANY)), label="Coats of amber over silver flake",
                       code="dyed(AMBER, coats=count)", caption="Each coat takes the same share of what is left, so gold goes to orange, to red, to brown."),
            kit.figure(film(), kit.timeline([(share / 10, f"{share * NANOMETRES // 10}") for share in range(11)]),
                       label="A film on black glass, in nanometres", code="iridescence_thickness_texture=RAMP",
                       caption="The colours come round again, each time paler, as more and more of the waves of light fit in it."),
            kit.figure(sizes(), row(*(text(name, classes="reading") for name in (f"{90 / count:.2f} mm" for count in FLAKE))),
                       label="Flake, from fine to coarse", code="silver(across=count)",
                       caption="All are tipped alike. Small ones run together into a grey metal, large ones are seen one by one. Sizes are for a drop 18 cm long."),
            kit.figure(tracing(), row(text("told its gap", classes="reading"), text("told one roughness", classes="reading")),
                       label="Tracing paper that lifts off its print", code="roughness_texture=GAP",
                       caption="Paper blurs by how far it is from the print. The sheet at the right is equally rough all over, and blurs what it touches."),
            columns=2)),
        kit.section("Light through", *(
            row(text(place, classes="label", width=60, flex_shrink=0),
                *(box(by_lamp(thing, place, within, strengths[index]), flex="1 1 0", min_width=0) for _, thing, within, strengths, *_ in THROUGH),
                gap=16, align_items="center") for index, place in enumerate(PLACES)),
            row(box(width=60, flex_shrink=0), *(box(text(name, classes="label"), text(code, classes="code"), text(said, classes="caption"), gap=3, flex="1 1 0",
                                                    min_width=0) for name, *_, code, said in THROUGH), gap=16),
            note="One lamp, before each thing, behind it and within it. diffuse_transmission is the share of what falls on the back that comes out at the front."),
        kit.section("One word each", kit.comparison(*(kit.figure(make(), label=name, code=code, caption=said) for name, make, code, said in WORDS),
                                                      columns=3), note="Each on a thing that is what the word is for, with a part of it left bare."),
        kit.section("What was done by hand here", kit.table(BY_HAND, heads=("What a layer does", "How it is shown"), left=[1], grid_template_columns="1fr 1fr"),
                    note="A material is one surface with a fixed stack of layers. What that has no word for is a body or a drawing here, or is not here."),
        title="Surface layers",
        subtitle="Each coat stops short, to show what it does to the one beneath.",
        stylesheet=[
            kit.STYLESHEET,
            rule(".name", position="absolute", left=0, top=0, width=160, text_align="center", font_size=12.5, font_weight=700),
            rule(".before", color=kit.PALETTE.foreground),
            rule(".tiny", font_family=kit.MONO, font_size=9, line_height=1.3, color=kit.PALETTE.ash),
            rule(".reading", flex="1 1 0", text_align="center", font_size=11, font_variant_numeric="tabular-nums"),
            rule(".crossing", display="grid", grid_template_columns="226px repeat(5, 1fr)", gap=(0, 20)),
        ],
    )
