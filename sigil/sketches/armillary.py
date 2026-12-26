"""The brass sky. Turn the heavens over a terrestrial globe on a draughtsman's table.

Drag to orbit, or use the up and down arrows to move closer and further away.
Space holds the view and the mechanism. The left and right arrows step one
hour and the brackets step one day. N takes the Moon to the next node.
R returns to the opening view.

EDIT THESE FIRST
  LATITUDE — altitude of the pole above the horizon.
  OBLIQUITY — inclination of the zodiac to the equator.
  DAY — seconds for a mean solar day.
"""

import json
from math import cos, floor, pi, radians, sin, tau
from pathlib import Path as File

import numpy as np
from sigil.compositor import shader
from sigil.filters import blur
from sigil.world import (
    World,
    camera,
    cylinder,
    directional_light,
    environment,
    group,
    heightfield,
    lathe,
    lumens,
    material,
    model,
    parametric,
    plane,
    rect_light,
    scene,
    sphere,
    spot_light,
    texture,
    torus,
)

from sigil import Graphics, Path, io, shapes, sketch, solids

WIDTH, HEIGHT = 1600, 1200
LATITUDE, OBLIQUITY = radians(48), radians(23.44)
DAY = 48
SHOT = 16
CENTRE = 2.77
HEADING = 0.13
MOON_TILT = radians(5.15)
MOON_START, MONTH, YEAR = -1.75, 27.32, 365.25
PAPER_CENTRE = (-3.06, -0.62)
PAPER_ANGLE = -0.42
PAPER_SIZE = (2.4, 3.56)
SUN_TRACK, MOON_TRACK = 1.29, 0.90
ASSETS = File(__file__).with_suffix("")
SERIF = "Baskerville, Iowan Old Style, Palatino, serif"
SIGNS = ("ARIES", "TAVRVS", "GEMINI", "CANCER", "LEO", "VIRGO",
         "LIBRA", "SCORPIVS", "SAGITTARIVS", "CAPRICORNVS", "AQVARIVS", "PISCES")
WINDS = ("MERIDIES", "EVRVS", "ORIENS", "AQVILO", "SEPTENTRIO", "CAVRVS", "OCCIDENS", "AFRICVS")

# A band is rubbed most on its two edges. The dark oxides stay in the incisions.
TARNISH = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let q = uv * vec2<f32>(620.0, 11.0);
    let soft = noise(q * 0.28) * 0.58 + noise(q * 1.52) * 0.42;
    let pitting = noise(q * 4.7) * 0.65 + 0.35 * chance(floor(uv * frame.resolution));
    let drag = noise(q * vec2<f32>(0.14, 12.0));
    let oxide = smoothstep(0.56, 0.82, soft * 0.74 + pitting * 0.26);
    let polish = 1.0 - smoothstep(0.01, 0.15, min(uv.y, 1.0 - uv.y));
    let alloy = mix(vec3<f32>(0.92,0.78,0.53), vec3<f32>(1.0,0.92,0.67), polish);
    let worn = mix(alloy, vec3<f32>(0.29,0.31,0.20), oxide * (1.0 - polish));
    return vec4<f32>(worn * (0.72 + 0.27 * pitting + 0.12 * drag), 1.0);
}
"""

# Long pores bend through a plank. The boards differ across each joint, the stain runs over all of them.
WALNUT = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let pos = (uv - 0.5) * params.extent;
    let q = vec2<f32>(pos.x + 0.14 * pos.y, pos.y - 0.14 * pos.x);
    let row = q.y / 1.74 + 0.48;
    let plank = floor(row);
    let seed = chance(vec2<f32>(plank, 13.4));
    let pith = vec2<f32>((fract(row) - seed) * 1.74, 0.58 + q.x * 0.04);
    let curve = length(pith) + 0.08 * noise(q * vec2<f32>(0.42, 1.3)) + 0.006 * noise(q * 5.0);
    let ring = curve * 27.0 + 0.88 * noise(vec2<f32>(curve * 8.5, plank));
    let heart = 0.071 * sin(ring * 6.283) + 0.22 * noise(vec2<f32>(ring, plank));
    let bent = vec2<f32>(q.x, q.y + 0.045 * noise(q * 0.85) + 0.022 * sin(q.x * 0.8 + plank));
    let fibre = noise(bent * vec2<f32>(3.0, 155.0)) + 0.38 * noise(bent * vec2<f32>(35.0, 274.0));
    let stain = 0.15 * noise(q * 0.76) + 0.19 * seed;
    let light = clamp(0.13 + heart * 0.64 + fibre * 0.33 + stain, 0.0, 1.0);
    let crack = smoothstep(0.001, 0.006, min(fract(row), 1.0 - fract(row)));
    let wear = 1.0 - smoothstep(3.2, 9.4, length(pos));
    let shade = mix(1.0, 0.2 + 0.8 * smoothstep(1.01, 1.25, length(pos)), params.desk);
    let wood = mix(params.dark.rgb, params.pale.rgb, light) * (0.56 + 0.44 * crack);
    let p = pos - params.centre;
    let edge = abs(vec2<f32>(dot(p, params.along), dot(p, vec2<f32>(-params.along.y, params.along.x))));
    let paper = smoothstep(-0.04, 0.074, max(edge.x - params.page.x / 2.0, edge.y - params.page.y / 2.0));
    let contact = mix(1.0, 0.53 + 0.47 * paper, params.desk);
    let warmth = wood * mix(1.0, wear, params.desk) * shade * contact;
    let cool = vec3<f32>(0.012, 0.032, 0.044) * params.desk * (1.0 - wear);
    return vec4<f32>(warmth + cool, 1.0);
}
"""

LENS = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let plate = sample(input0, uv).rgb;
    let haze = sample(input1, uv).rgb;
    let glow = sample(input2, uv).rgb;
    let radial = length((uv - 0.5) * vec2<f32>(1.18, 1.0));
    let edge = smoothstep(0.24, 0.84, radial);
    let lit = mix(plate, haze, 0.042 + 0.20 * edge) + haze * haze * 0.17 + glow * 0.054;
    let density = dot(lit, vec3<f32>(0.28, 0.58, 0.14));
    let grade = mix(lit, vec3<f32>(density), 0.15) * (1.0 - 0.39 * edge);
    let shadow = vec3<f32>(0.027, 0.048, 0.060) * (1.0 - smoothstep(0.0, 0.50, density));
    let grain = chance(floor(uv * frame.resolution)) - 0.5;
    return vec4<f32>(grade + shadow + grain * (0.011 + density * 0.024), 1.0);
}
"""

BRASS = material("#dbb881", double_sided=True, color_texture=texture(shader(TARNISH), 2048, 96), metallic=0.81, roughness=0.36)
LIGHT = material("#f3cb7c", metallic=0.87, roughness=0.25)
PATINA = material("#634323", metallic=0.78, roughness=0.4)


def surroundings():
    """The smooth metal reflects a bank of narrow window panes and a second opening high behind."""
    pane = Graphics(1024, 512)
    pane.clear("#211e1a")
    pane.no_stroke()
    pane.fill("#65573e")
    pane.rect(0, 259, 1024, 253)
    pane.fill("#8b8682")
    pane.rect(0, 0, 1024, 82)
    for left, width, top, height, colour in [(125, 56, 111, 70, "#ffefd9"), (645, 80, 72, 60, "#d5ecff"),
                                              (887, 22, 144, 44, "#eccaa9")]:
        pane.fill(colour)
        for column in range(3):
            for row in range(3):
                pane.rect(left + column * (width + 7), top + row * (height + 6), width, height)
    return environment(pane, intensity=1050, diffuse=0.43, specular=1.45)


def globe():
    """Trace the coastline on a plate carrée chart with five units to a degree."""
    paper = Graphics(1800, 900)
    land, sea = "#d5b474", "#23474d"
    paper.clear(sea)
    paper.stroke([("#281d13", 2)])
    coast = json.loads((ASSETS / "ne_110m_land.geojson").read_text())
    for feature in coast["features"]:
        for index, outline in enumerate(feature["geometry"]["coordinates"]):
            paper.fill(land if index == 0 else sea)
            paper.polygon(np.asarray(outline) * (5, -5) + (900, 450))
    paper.no_fill()
    paper.stroke([("#ecd9a177", 1.8)])
    paper.lines([(x, 0, x, 900) for x in range(0, 1800, 75)] + [(0, y, 1800, y) for y in range(0, 900, 75)])
    paper.stroke([("#e7c582", 3.3)])
    tropic = 5 * np.degrees(OBLIQUITY)
    paper.lines([(0, y, 1800, y) for y in (450 - tropic, 450, 450 + tropic)])
    paper.no_stroke()
    paper.fill("#74462d")
    paper.text_align("center")
    for word, x, y in (("AMERICA", 392, 248), ("AFRICA", 995, 410), ("ASIA", 1350, 216)):
        paper.text(word, x, y, font_family=SERIF, font_size=24, letter_spacing=3)
    paper.fill("#ead097")
    paper.text("OCEANVS", 683, 288, font_family=SERIF, font_size=20, letter_spacing=2.8)
    paper.stroke([("#d9b76e", 1.7)])
    paper.fill(sea)
    paper.circle(715, 374, 32)
    paper.circle(715, 374, 26)
    paper.path(shapes.star(8, inner_radius=0.24, radius=30, x=715, y=374))
    paper.fill("#d5b474")
    paper.path(shapes.star(4, inner_radius=0.13, radius=40, x=715, y=374))
    colour = shader("""
    fn shade(uv: vec2<f32>) -> vec4<f32> {
        let tint = noise(uv * vec2<f32>(41.0, 20.5));
        let tooth = noise(uv * vec2<f32>(650.0, 325.0));
        return vec4<f32>((0.82 + 0.25 * tint + 0.16 * tooth) * sample(input0, uv).rgb, 1.0);
    }
    """, paper)
    finish = material(color_texture=colour, metallic=0.19, roughness=0.47, clearcoat=0.12)
    return lathe([(0.48 * sin(pi * i / 80), -0.48 * cos(pi * i / 80)) for i in range(81)],
                 segments=160, material=finish, rotation=(0, 0.40, 0))


def inscription(words, width):
    """Turn a strip of lettering and degree marks into an engraving on the outside of a hoop."""
    height = round(4096 * width / 10)
    strip = Graphics(4096, height)
    strip.clear("#be884d")
    strip.fill("#deb46d")
    strip.no_stroke()
    strip.rect(0, 8, 4096, height - 16)
    strip.stroke([("#452d14", 2.8)])
    strip.lines([(0, y, 4096, y) for y in (4, 10, height - 4, height - 10)])
    strip.lines([(i * 4096 / 360, 6, i * 4096 / 360, height * (0.36 if i % 5 == 0 else 0.2)) for i in range(360)])
    strip.no_stroke()
    strip.fill("#21150d")
    strip.text_align("center")
    for i, word in enumerate(words):
        x = 4096 * i / len(words)
        strip.rect(x - 1, 4, 2, height - 8)
        strip.text(word, x + 2048 / len(words), height * 0.78, font_family=SERIF,
                   font_size=min(44, height * 0.46), letter_spacing=1.5, font_weight=600)
    ink = shader("""
    fn shade(uv: vec2<f32>) -> vec4<f32> {
        let ink = sample(input0, uv).rgb;
        let stain = sample(input1, uv).rgb;
        return vec4<f32>(ink * (0.32 + 0.86 * stain), 1.0);
    }
    """, strip, shader(TARNISH))
    return material(color_texture=ink, roughness=0.42, metallic=0.78, relief=strip, relief_depth=1.2)


def hoop(radius, width, metal=BRASS, words=()):
    """An open brass band. Two beads soften its edges. The engraving wraps once between the lips."""
    half = width / 2
    inner = radius - 0.032
    blank = lathe([(radius, half), (inner, half), (inner, -half), (radius, -half)],
                  segments=192, material=metal)
    skin = lathe([(radius, -half), (radius, half)], segments=192,
                 material=inscription(words, width) if words else metal)
    return [blank, skin, *(torus(radius, min(0.009, width / 6), position=(0, y, 0), material=LIGHT)
                          for y in (-half, half))]


def walnut(dark, pale, extent, size, desk=False):
    """The foot and sheet shade the table close to their edges, even in scattered light."""
    surface = shader(WALNUT, dark=dark, pale=pale, extent=extent, desk=float(desk),
                     centre=PAPER_CENTRE, along=(cos(PAPER_ANGLE), -sin(PAPER_ANGLE)), page=PAPER_SIZE)
    return texture(surface, *size)


def stand():
    """Turn the base and post as one piece, with applied brass fillets."""
    post = [(0, 0), (0.99, 0), (1.04, 0.035), (1.058, 0.085), (1.05, 0.14), (0.97, 0.17),
            (0.97, 0.22), (0.91, 0.245), (0.88, 0.26), (0.83, 0.31), (0.78, 0.32), (0.64, 0.33),
            (0.56, 0.36), (0.52, 0.405), (0.36, 0.44), (0.33, 0.47), (0.34, 0.54), (0.26, 0.58),
            (0.23, 0.61), (0.25, 0.66), (0.28, 0.70), (0.27, 0.74), (0.19, 0.77), (0.18, 0.91),
            (0.22, 0.935), (0.21, 0.99), (0, 0.99)]
    veneer = walnut("#180e09", "#64371d", (5, 3), (1024, 512))
    blackwood = material(color_texture=veneer, roughness=0.44, clearcoat=0.19, clearcoat_roughness=0.31)
    return [lathe(post, segments=144, material=blackwood),
            *(torus(r, t, position=(0, y, 0), material=LIGHT) for r, t, y in
              [(1.045, 0.014, 0.055), (0.973, 0.021, 0.195), (0.835, 0.013, 0.303),
               (0.551, 0.009, 0.374), (0.35, 0.023, 0.519), (0.188, 0.025, 0.801), (0.192, 0.021, 0.889)]),
            cylinder(0.226, 0.08, position=(0, 0.951, 0), material=BRASS)]


def frame():
    """Carry a graduated horizon on four arms, with a meridian held upright in its bore."""
    horizon = group(hoop(2.02, 0.16, words=WINDS), rotation=(0, 3 * pi / 8, 0))
    horizon.append(lathe([(1.897, 0.068), (1.897, -0.05), (2.0, -0.05), (2.0, 0.068)],
                          segments=192, material=BRASS))

    def rim(u, v):
        angle = tau * (u - 0.5)
        radius = 1.897 + v * 0.10
        return radius * sin(angle), 0.068, radius * cos(angle)

    degrees = [str(min(i % 18, 18 - i % 18) * 10) for i in range(36)]
    horizon.append(parametric(rim, width_segments=192, height_segments=1, material=inscription(degrees, 0.107),
                              rotation=(0, -pi / 36, 0)))
    scale = group(hoop(1.87, 0.121, words=degrees), rotation=(0, pi / 2 - pi / 36, 0))
    cradle = group(scale, rotation=(pi / 2, 0, 0))
    arm = Path.from_svg(
        "M0.16 2.016 C1.21 1.958 1.923 1.16 1.909 0.06 L2.003 0.06 "
        "C2.07 0.41 2.185 0.60 2.01 1.01 C1.68 1.83 0.975 2.186 0.16 2.22 Z "
        "M0.45 2.049 Q1.025 1.938 1.45 1.476 Q1.534 1.406 1.49 1.529 "
        "Q1.216 1.999 0.45 2.126 Q0.265 2.115 0.45 2.049 Z "
        "M1.681 1.23 Q1.932 0.738 1.95 0.37 Q1.973 0.239 2.015 0.427 "
        "Q2.115 0.846 1.742 1.265 Q1.624 1.384 1.681 1.23 Z")
    bracket = model(solids.extrude(arm, 0.086, bevel_size=0.007, fill_rule="evenodd"), material=BRASS)
    shoulder = cylinder(0.092, 0.055, position=(1.944, -0.076, 0), material=LIGHT)
    pin = cylinder(0.061, 0.107, position=(1.636, -1.38, 0), rotation=(pi / 2, 0, 0), material=PATINA)
    stud = sphere(0.049, position=pin.position, scale=(1, 1, 1.5), material=LIGHT)
    mounts = [group(bracket, shoulder, pin, stud, rotation=(0, pi / 4 + i * pi / 2, 0)) for i in range(4)]
    for side in (-1, 1):
        mounts.append(cylinder(0.077, 0.105, position=(side * 1.89, 0, 0),
                               rotation=(0, 0, pi / 2), material=LIGHT))
    return group(horizon, cradle, mounts, position=(0, CENTRE, 0), rotation=(0, HEADING, 0))


def cage():
    """The great circles and two lesser circles of the solar year, measured from the equator."""
    rings = [hoop(1.62, 0.089, words=[f"{i:02}" for i in range(24)]),
             group(hoop(1.669, 0.053), rotation=(pi / 2, 0, 0)),
             group(hoop(1.669, 0.053), rotation=(pi / 2, pi / 2, 0)),
             group(hoop(1.73, 0.30, words=SIGNS[3:] + SIGNS[:3]), rotation=(OBLIQUITY, 0, 0))]
    for angle in (OBLIQUITY, -OBLIQUITY):
        rings.append(group(hoop(1.62 * cos(angle), 0.049), position=(0, 1.62 * sin(angle), 0)))
    # The pins pass through the parallels and both colures along radii of the sphere.
    for latitude in (-OBLIQUITY, 0, OBLIQUITY):
        for quarter in range(4):
            pin = cylinder(0.022, 0.091, position=(0, 1.633, 0), material=PATINA)
            head = sphere(0.031, position=(0, 1.672, 0), scale=(1, 0.54, 1), material=LIGHT)
            rings.append(group(pin, head, rotation=(pi / 2 - latitude, quarter * pi / 2, 0)))
    return rings


def carriers():
    """Two slender tracks fixed at the nodes. A gilded bead and a half-silvered bead ride on them."""
    gilt = material("#ffb32e", metallic=0.71, roughness=0.24, emissive="#f27e07", emissive_strength=0.31)
    silver = material("#fff6e7", metallic=0.44, roughness=0.31)
    eclipse = material("#343941", metallic=0.68, roughness=0.38)
    rails = [torus(SUN_TRACK, 0.014, material=LIGHT),
             torus(MOON_TRACK, 0.012, material=BRASS, rotation=(MOON_TILT, 0, 0))]
    head = material("#a5190b", metallic=0.2, roughness=0.21, clearcoat=0.64)
    tail = material("#105552", metallic=0.28, roughness=0.23, clearcoat=0.58)
    for side, stone in ((1, head), (-1, tail)):
        # Two contrasting settings mark the line common to the planes on the outer zodiac.
        seat = cylinder(0.084, 0.055, position=(side * 1.74, 0, 0), rotation=(0, 0, pi / 2), material=PATINA)
        lip = torus(0.068, 0.011, position=(side * 1.768, 0, 0), rotation=(0, 0, pi / 2), material=LIGHT)
        bead = sphere(0.061, position=lip.position, scale=(0.68, 1, 1), material=stone)
        rails.extend([seat, lip, bead])
        rails.append(cylinder(0.012, 0.813, position=(side * 1.30, 0, 0), rotation=(0, 0, pi / 2), material=LIGHT))
        for radius in (MOON_TRACK, SUN_TRACK, 1.62):
            rails.append(sphere(0.032, position=(side * radius, 0, 0), material=PATINA))
    sun = [sphere(0.139, material=gilt), torus(0.139, 0.006, material=LIGHT)]
    for side in (-1, 1):
        sun.append(sphere(0.029, position=(0, side * 0.137, 0), material=LIGHT))
    moon = [lathe([(0.097 * cos(angle), side * 0.097 * sin(angle))
                   for angle in np.linspace(0, pi / 2, 24)], material=finish)
            for side, finish in ((-1, eclipse), (1, silver))]
    return rails, sun, moon


def viewport(azimuth, height, detail):
    """Leave space beside the instrument for the print, then move in on the axis."""
    distance = 10.95 - 4.60 * detail
    centre = -0.95 * (1 - detail)
    target = (centre * cos(azimuth), 1.94 + (CENTRE - 0.13 - 1.94) * detail, -centre * sin(azimuth))
    offset = (sin(azimuth) * cos(height), sin(height), cos(azimuth) * cos(height))
    eye = tuple(t + distance * d for t, d in zip(target, offset))
    return camera(eye, target, fov=radians(34 - 8 * detail))


def sheet():
    """A single page curling at two corners."""
    print_face = Graphics(1232, 1846)
    print_face.image(io.image(ASSETS / "draco.jpg"), 0, 0, 1232, 1846, source_rect=(46, 43, 1232, 1846))
    paper = material(color_texture=print_face, roughness=0.92, double_sided=True)
    leaf = heightfield(*PAPER_SIZE, lambda u, v: 0.009 + 0.116 * ((1 - u) * v) ** 8 + 0.014 * cos(8 * u) ** 6,
                       width_segments=55, height_segments=32, rotation=(-pi / 2, 0, 0), material=paper)
    return group(leaf, position=(PAPER_CENTRE[0], 0, PAPER_CENTRE[1]), rotation=(0, PAPER_ANGLE, 0))


@sketch(size=(WIDTH, HEIGHT), duration=SHOT, capture_at=0, fps=24, time_step=1 / 120)
class Armillary:
    def setup(self):
        self.world = World(WIDTH, HEIGHT)
        self.room = surroundings()
        self.support = frame()
        grain = walnut("#211108", "#704b31", (22, 22), (4096, 4096), desk=True)
        desk = material(color_texture=grain, relief=grain, relief_depth=0.08, roughness=0.71, specular=0.11)
        self.fixed = [stand(), sheet(), plane(22, 22, rotation=(-pi / 2, 0, 0), material=desk),
                      plane(100, 100, position=(0, -0.02, 0), rotation=(-pi / 2, 0, 0),
                            material=material("#000000", unlit=True))]
        self.circles = cage()
        self.rails, self.sun, self.moon = carriers()
        self.axis = [globe(), cylinder(0.025, 3.91, material=BRASS)]
        cap = [(0, 1.623), (0.082, 1.623), (0.092, 1.663), (0.068, 1.718),
               (0.049, 1.733), (0.049, 1.8), (0.097, 1.827), (0.098, 1.866),
               (0.085, 1.881), (0.09, 1.902), (0.062, 1.916), (0.054, 1.955), (0, 1.966)]
        for side in (-1, 1):
            self.axis.extend([lathe([(r, side * y) for r, y in cap], material=BRASS),
                              sphere(0.081, position=(0, 1.994 * side, 0), material=LIGHT),
                              torus(0.093, 0.01, position=(0, 1.864 * side, 0), material=LIGHT),
                              cylinder(0.091, 0.04, position=(0, 0.488 * side, 0), material=LIGHT),
                              sphere(0.053, position=(0, 0.532 * side, 0), material=BRASS)])
        self.reset()

    def reset(self):
        self.playing = True
        self.held = None
        self.manual = False
        self.start = self.context.clock.time
        self.elapsed = self.days = 0.0
        self.azimuth, self.height, self.detail = -0.135, 0.645, 0.0

    def update(self):
        keys, pointer = self.context.keys, self.context.pointer
        now = self.context.clock.time
        if keys.just_pressed("r") or keys.just_pressed("R"):
            self.reset()
            return
        if keys.just_pressed(" "):
            self.playing = not self.playing
            self.start = now - self.elapsed
        for key, jump in [("ArrowLeft", -1 / 24), ("ArrowRight", 1 / 24), ("[", -1), ("]", 1)]:
            if keys.just_pressed(key):
                self.days += jump
                self.playing = False
        if keys.just_pressed("n") or keys.just_pressed("N"):
            # A node lies at each odd quarter turn. Count whole half turns from the ascending node.
            half_turns = (MOON_START - pi / 2) / pi + 2 * (self.elapsed / DAY + self.days) / MONTH
            self.days += (floor(half_turns + 1e-9) + 1 - half_turns) * MONTH / 2
            self.playing = False
        if self.playing:
            self.elapsed = now - self.start
        if not self.manual:
            phase = tau * self.elapsed / SHOT
            self.detail = (1 - cos(phase)) / 2
            self.azimuth = -0.135 + 0.49 * self.detail - 0.095 * sin(phase)
            self.height = 0.645 + 0.075 * self.detail
        if pointer.just_pressed:
            self.manual = True
            self.held = (pointer.x, pointer.y, self.azimuth, self.height)
        if not pointer.pressed:
            self.held = None
        if self.held is not None:
            x, y, angle, height = self.held
            self.azimuth = angle + (x - pointer.x) * tau / WIDTH
            self.height = min(1.45, max(0.36, height + (pointer.y - y) * pi / HEIGHT))
        for key, step in [("ArrowUp", 0.2), ("ArrowDown", -0.2)]:
            if keys.just_pressed(key):
                self.manual = True
                self.detail = min(1.0, max(0.0, self.detail + step))

    def draw(self):
        days = self.elapsed / DAY + self.days
        solar = 1.45 + tau * days / YEAR
        lunar = MOON_START + tau * days / MONTH
        sun = (SUN_TRACK * sin(solar), 0, SUN_TRACK * cos(solar))
        moon = (MOON_TRACK * sin(lunar), -MOON_TRACK * cos(lunar) * sin(MOON_TILT),
                MOON_TRACK * cos(lunar) * cos(MOON_TILT))
        # The silver face points at the Sun even where the two tracks rise apart.
        satellite = group(self.moon, position=moon, rotation=(pi / 2, solar, 0))
        orbits = group(self.rails, group(self.sun, position=sun), satellite, rotation=(OBLIQUITY, 0, 0))
        sky = group(self.circles, orbits, rotation=(0, 0.055 - tau * days * (1 + 1 / YEAR), 0))
        tilted = group(sky, self.axis, rotation=(0, 0, LATITUDE - pi / 2))
        instrument = group(tilted, position=(0, CENTRE, 0), rotation=(0, HEADING, 0))
        self.world.render(scene(
            self.fixed, self.support, instrument,
            rect_light((-4, 6, 4), (0, 2, 0), width=2, height=4, intensity=lumens(820, 7, width=2, height=4)),
            directional_light((0.7, -0.84, 0.17), intensity=1600, color="#ffe1af", shadows=True, angular_size="2.2deg"),
            spot_light((-5.6, 8.4, 2.1), (0, 2.2, 0), color="#ffecd4", intensity=lumens(3400, 8),
                       inner_cone_angle="8deg", outer_cone_angle="24deg", shadows=True, radius=0.2),
            rect_light((4, 5, -3), (0, 2, 0), width=3, height=5, color="#a1dbff",
                       intensity=lumens(2200, 6, width=3, height=5)),
            viewport(self.azimuth, self.height, self.detail),
            environment=self.room, samples=4, tonemap="aces",
        ))
        return shader(LENS, self.world, blur(self.world, 3.3), blur(self.world, 14))
