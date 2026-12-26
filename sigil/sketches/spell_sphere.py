"""The Seven Wanderers. A suspended planetary spell, sealed once each turn.

Drag to orbit. Space holds time. Left and right step between planets, up and
down zoom. S holds the seal face on. R restores the moving view.

EDIT THESE FIRST
  PERIOD — seconds for one circuit of the week and a return to the opening.
  RISE — distance between the table and the heart of the sphere.
  BOW — how far each stroke of the star winds out of its plane.
"""

from dataclasses import replace
from math import cos, exp, floor, pi, sin, sqrt, tau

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
    instances,
    lathe,
    lumens,
    material,
    model,
    parametric,
    plane,
    point_light,
    rect_light,
    scene,
    sphere,
    texture,
)

from sigil import Graphics, Path, curves, shapes, sketch, solids

WIDTH, HEIGHT = 1600, 1280
PERIOD = 16
RISE = 3.59
BOW = 0.72
RADIUS = 1.65
STEP = tau / 7
FACE = "Baskerville, Iowan Old Style, Palatino, serif"
PLANETS = ("SATVRNVS", "IVPITER", "MARS", "SOL", "VENVS", "MERCVRIVS", "LVNA")
# Each day begins 24 places further round the seven planetary hours.
WEEK = tuple((day * 24) % 7 for day in range(7))

# The marks share the same nib and sit in a square 100 units across.
MARKS = (
    "M-31 -24 H4 M-15 -41 V20 C-5 -19 34 -23 24 4 C16 21 -1 30 11 40 Q18 46 29 35",
    "M-31 -12 C-43 -22 -31 -37 -18 -33 C12 -23 -14 7 -37 15 H38 M18 -37 V38 M6 38 H30",
    "M12 13 A25 25 0 1 1 -38 13 A25 25 0 1 1 12 13 M5 -5 L37 -36 M10 -36 H37 V-9",
    "M34 0 A34 34 0 1 1 -34 0 A34 34 0 1 1 34 0 M5 0 A5 5 0 1 1 -5 0 A5 5 0 1 1 5 0",
    "M25 -13 A25 25 0 1 1 -25 -13 A25 25 0 1 1 25 -13 M0 12 V43 M-16 29 H16",
    "M21 -8 A21 21 0 1 1 -21 -8 A21 21 0 1 1 21 -8 M-20 -43 Q0 -16 20 -43 M0 13 V42 M-16 28 H16",
    "M14 -37 C-40 -37 -40 37 14 37 C-19 22 -19 -22 14 -37 Z",
)

GILT = material("#f2bd69", metallic=0.91, roughness=0.26)
BRONZE = material("#92603b", metallic=0.85, roughness=0.37)
INK = material("#0b1822", metallic=0.43, roughness=0.26, clearcoat=0.43)
AMBER = material("#cd9133", metallic=0.76, roughness=0.31, emissive="#ff9631", emissive_strength=0.72)
FIRE = material("#ffdd92", emissive="#ffb64a", emissive_strength=5.1)
ICE = material("#a6fff4", emissive="#33edff", emissive_strength=3.6)


LENS = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let image = sample(input0, uv).rgb;
    let air = sample(input1, uv).rgb;
    let halo = sample(input2, uv).rgb;
    let corner = smoothstep(0.22, 0.75, length(uv - 0.5));
    let vapour = vec3<f32>(0.07, 0.52, 0.63) * max(halo.b - halo.r, 0.0);
    let sky = 0.55 * noise(uv * 5.0) + 0.32 * noise(uv * 11.0) + 0.13 * noise(uv * 34.0);
    let side = clamp(0.62 - 0.79 * uv.x + uv.y * 0.19, 0.0, 1.0);
    let smoke = vec3<f32>(0.046, 0.118, 0.145) * smoothstep(0.15, 0.86, sky) * side;
    let lit = image * 0.96 + 0.37 * air * air + 0.29 * halo + vapour + smoke;
    let hued = mix(lit, vec3<f32>(dot(lit, vec3<f32>(0.29, 0.58, 0.13))), 0.095);
    let grain = chance(floor(uv * frame.resolution)) - 0.5;
    return vec4<f32>(hued * (1.0 - 0.70 * corner) + grain * 0.014, 1.0);
}
"""

SLATE = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let p = (uv - 0.5) * params.size;
    let along = vec2<f32>(p.x * 1.4 + p.y * 0.65, p.y * 0.44 - p.x * 0.1);
    let splits = noise(along * 0.78) + 0.32 * noise(along * 2.1) + 0.089 * noise(p * 8.4);
    let vein = (1.0 - smoothstep(0.003, 0.019, abs(splits - 0.57))) * noise(p * 0.6);
    let body = noise(along * 0.33) * 0.46 + noise(p * 3.4) * 0.16 + noise(p * 83.0) * 0.18;
    let stone = mix(vec3<f32>(0.039, 0.046, 0.064), vec3<f32>(0.204, 0.236, 0.278), body);
    let worn = 0.13 + 0.87 * smoothstep(2.19, 2.47, length(p));
    return vec4<f32>((stone + vein * 0.11) * worn * (1.0 - smoothstep(4.0, 11.0, length(p))), 1.0);
}
"""


# The skin is drawn in spherical coordinates and turns independently of the cage.
# Its thin edge takes the light on the side away from the observer.
VEIL = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let a = (uv.x - 0.5) * 6.2831853;
    let b = (0.5 - uv.y) * 3.1415927;
    let p = vec3<f32>(sin(a) * cos(b), sin(b), cos(a) * cos(b));
    let incidence = abs(dot(p, params.eye));
    let rim = pow(max(0.0, 1.0 - incidence), 3.8);
    let q = p.xy * 1.63 + p.z * vec2<f32>(0.89, 1.45);
    let wind = vec2<f32>(noise(q * 2.0), noise(q * 2.8 + 2.0)) - 0.5;
    let thread = q + 0.41 * wind + 0.088 * vec2<f32>(noise(q * 7.0), noise(q * 10.0));
    let tide = 0.6 * noise(thread * 3.6) + 0.29 * noise(thread * 11.0) + 0.11 * noise(thread * 30.0);
    let wisp = smoothstep(0.49, 0.84, tide);
    let film = 0.11 + wisp * 0.51;
    let light = vec3<f32>(0.01,0.14,0.19) + vec3<f32>(0.12,0.61,0.59) * wisp + rim * vec3<f32>(0.10,0.58,0.56);
    let glint = pow(max(0.0, 1.0 - incidence), 15.0);
    let opacity = min(0.82, (film * 0.43 + rim * 0.46 + 0.35 * glint) * params.amount);
    return vec4<f32>((light + glint * vec3<f32>(0.21,0.38,0.26)) * opacity, opacity);
}
"""

OPAL = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let a = (uv.x - 0.5) * 6.2831853;
    let b = (0.5 - uv.y) * 3.1415927;
    let q = vec2<f32>(sin(a) * cos(b), sin(b));
    let band = length(q) + 0.072 * noise(q * 14.0) + 0.045 * noise(q * 27.0);
    let streak = noise(q * 4.0 + noise(q * 9.0)) * 0.74 + noise(q * 19.0) * 0.26;
    let fire = smoothstep(0.45, 0.89, streak) * smoothstep(0.20, 0.98, band);
    let centre = 1.0 - smoothstep(0.06, 0.19, band);
    let c = vec3<f32>(0.01,0.06,0.087) + vec3<f32>(0.05,0.83,0.88) * fire + vec3<f32>(0.42,0.92,1.0) * centre;
    return vec4<f32>(c, 1.0);
}
"""


def sanctuary():
    """Cool clerestory windows and a warm open doorway reflected in the polished edges."""
    panes = Graphics(768, 384)
    panes.clear("#070f19")
    panes.no_stroke()
    panes.fill("#363f4b")
    panes.rect(0, 0, 768, 78)
    panes.fill("#302017")
    panes.rect(0, 224, 768, 160)
    for x, y, w, ink in [(94, 65, 34, "#a7f5ff"), (530, 82, 24, "#ffd79c"), (347, 105, 15, "#89dae5")]:
        panes.fill(ink)
        for i in range(3):
            panes.rect(x + i * (w + 5), y, w, 113)
    return environment(panes, intensity=1060, specular=2.3, diffuse=0.36)


def polar(radius, angle, depth=0):
    return (radius * sin(angle), radius * cos(angle), depth)


def circlet(radius, thickness, finish, depth=0):
    """A wire drawn in the plane of the seal with enough divisions to match its engraved face."""
    def section(u, v):
        return polar(radius + thickness * cos(tau * v), tau * u, depth + thickness * sin(tau * v))
    return parametric(section, width_segments=224 if radius > 1 else 96, height_segments=8, material=finish)


def annulus(radius, width, finish, depth=0):
    """Map the length of a line of type clockwise, starting at the north point."""
    def face(u, v):
        return polar(radius + (0.5 - v) * width, tau * u, depth)
    return parametric(face, width_segments=224, height_segments=1, material=finish)


def belt():
    writing = Graphics(4096, 88)
    writing.clear("black")
    writing.text_align("center", "middle")
    writing.no_stroke()
    writing.fill("#fff9d9")
    for i, name in enumerate(PLANETS):
        writing.text(name, (i + 0.5) * 4096 / 7, 44, font_family=FACE, font_size=48, letter_spacing=9)
        writing.path(shapes.star(4, inner_radius=0.24, radius=29, x=i * 4096 / 7 + 31, y=44))
    writing.stroke([("#a97949", 3)])
    writing.lines([(0, 6, 4096, 6), (0, 82, 4096, 82)])
    enamel = material("#111b23", metallic=0.21, roughness=0.60, specular=0.16, relief=writing, relief_depth=1.8,
                      emissive="#ffbb60", emissive_texture=writing, emissive_strength=1.6, double_sided=True)
    return [annulus(2.077, 0.235, enamel),
            circlet(1.95, 0.013, GILT), circlet(2.21, 0.013, GILT),
            circlet(2.236, 0.004, AMBER), circlet(1.926, 0.005, AMBER)]


def planet(index):
    """A gilt planetary character set into the face of a black enamel boss."""
    disk = Graphics(256, 256)
    disk.clear()
    disk.translate(128, 128)
    disk.no_stroke()
    disk.fill("#081117")
    disk.circle(0, 0, 127)
    disk.no_fill()
    disk.stroke([("#ffc986", 3.5)])
    disk.circle(0, 0, 109)
    disk.path(shapes.ticks(28, radius=107, inner_radius=0.95))
    disk.scale(2.05)
    disk.stroke([("white", 5.6)])
    disk.stroke_linecap("round")
    disk.stroke_linejoin("round")
    disk.path(Path.from_svg(MARKS[index]))
    seal = material(color_texture=disk, alpha_mode="mask", metallic=0.41, roughness=0.37, specular=0.23,
                    emissive_texture=disk, emissive="#ffcc74", emissive_strength=1.4)
    body = cylinder(0.196, 0.045, rotation=(pi / 2, 0, 0), material=BRONZE)
    portrait = plane(0.395, 0.395, position=(0, 0, 0.033), material=seal)
    return [body, portrait, circlet(0.199, 0.016, GILT), circlet(0.19, 0.006, AMBER, 0.032),
            sphere(0.164, position=(0, 0, -0.04), scale=(1, 1, 0.31), material=INK)]


def crown():
    """Seven tapered frames between the star and the circle of names."""
    leaf = Path.from_svg("M0 -0.337 Q0.122 -0.204 0.27 0 Q0.114 0.202 0 0.367 "
                         "Q-0.114 0.202 -0.27 0 Q-0.122 -0.204 0 -0.337 Z "
                         "M0 -0.309 Q0.106 -0.19 0.249 0 Q0.105 0.182 0 0.33 "
                         "Q-0.105 0.182 -0.249 0 Q-0.106 -0.19 0 -0.309 Z")
    mount = model(solids.extrude(leaf, 0.026, fill_rule="evenodd"), material=AMBER)
    rings = [circlet(1.80, 0.009, BRONZE), circlet(1.50, 0.011, GILT), circlet(1.465, 0.005, AMBER)]
    for index in range(7):
        angle = STEP * index
        rings.append(group(planet(index), mount, position=polar(RADIUS, angle), rotation=(0, 0, -angle)))
    return rings


def vault():
    """Set seven lancets on the far hemisphere. Their cusps nest between the points of the star."""
    lace = Graphics(4032, 458)
    lace.clear()
    lace.no_fill()
    lace.stroke_linecap("round")
    lace.stroke_linejoin("round")
    for i in range(7):
        lace.push()
        lace.translate(576 * i + 288, 0)
        for side in (1, -1):
            lace.push()
            lace.scale(side, 1)
            lace.stroke([("#a3d6d4", 5)])
            lace.path(Path.from_svg("M224 33 C216 119 173 183 109 201 Q120 144 82 158 "
                                    "C54 170 76 202 96 180 Q92 201 66 222 Q19 252 0 333"))
            lace.stroke([("#719ba6", 3)])
            lace.path(Path.from_svg("M198 54 Q181 135 128 167 M173 68 Q144 119 74 140 "
                                    "M144 215 Q42 213 0 381 M37 209 L0 272"))
            lace.stroke([("#c59c60", 4)])
            lace.circle(87, 174, 8)
            lace.pop()
        lace.stroke([("#d4e1ce", 4.5)])
        lace.circle(0, 93, 33)
        lace.circle(0, 93, 46)
        lace.line(0, 140, 0, 224)
        lace.line(-24, 178, 24, 178)
        lace.line(-11, 192, 11, 192)
        lace.push()
        lace.translate(0, 93)
        lace.stroke([("#ece6c0", 5.5)])
        lace.path(shapes.regular_polygon(3 + i, radius=24))
        lace.pop()
        lace.stroke([("#93c9d2", 4)])
        lace.circle(0, 397, 10)
        lace.pop()

    def arch(u, v):
        radius = 1.552 - 0.80 * v
        return polar(radius, tau * u, -sqrt(1.815**2 - radius**2))

    silver = material("#85a9b6", color_texture=lace, alpha_mode="blend", double_sided=True, unlit=True)
    return parametric(arch, width_segments=224, height_segments=36, material=silver, cast_shadow=False)


def star():
    """The same stroke lifted and sunk between its crossings, then repeated seven times."""
    start, end = np.array(polar(RADIUS, 0)), np.array(polar(RADIUS, STEP * 3))
    points = [start * (1 - t) + end * t + (0, 0, BOW * sin(tau * (t - 0.06) / 0.88))
              for t in np.linspace(0.06, 0.94, 49)]
    path = curves.curve(points)
    strand = model(curves.tube(path, 0.012, radial_segments=8, segments=3), material=AMBER)
    return path, [strand.replace(rotation=(0, 0, -STEP * index)) for index in WEEK]


def trace(path, step, fraction):
    """The head and trail advance by arc length, even where the cord turns away from the viewer."""
    angle = STEP * WEEK[step]
    place = curves.on_curve(path, path.length() * fraction)
    flare = min(1.0, 32 * fraction, 32 * (1 - fraction))
    light = sphere(0.048, position=place.position, scale=max(0.001, flare), material=ICE, cast_shadow=False)
    tail = [place]
    if fraction > 0:
        tail = curves.along(path, count=36, start=max(0, fraction - 0.16) * path.length(),
                            end=fraction * path.length())
    drops = instances(sphere(0.025, material=ICE), [p.position for p in tail],
                      scale=np.linspace(0.03, 1, len(tail)) * max(0.001, flare), cast_shadow=False)
    return group(light, drops, rotation=(0, 0, -angle))


def echoes(step, fraction):
    """Repeat the signal in the engraved week on the table."""
    start, end = (np.array(polar(685 * 2.09 / 1024, STEP * WEEK[i % 7], 0.191)) for i in (step, step + 1))
    here = start * (1 - fraction) + end * fraction
    stain = point_light((here[0], 0.34, -here[1]), intensity=lumens(4400, 0.32),
                        color="#46fce6", range=1.22, radius=0.12)
    return [stain, sphere(0.032, position=(here[0], 0.204, -here[1]), material=ICE)]


def embers():
    """Grains rise from the plate and spiral in towards the heart twice in one week."""
    random = np.random.default_rng(119)
    count = 162
    phase = random.random(count)
    bearing = STEP * random.integers(0, 7, count) + random.normal(0, 0.086, count)
    radii = np.clip(random.normal(1.35, 0.36, count), 0.16, 1.99)
    sizes = random.uniform(0.0029, 0.012, count)
    hot = sphere(1, material=material("#d98135", emissive="#ffb450", emissive_strength=2.1))

    def rise(cycle, height, opening):
        share = (phase + cycle * 2) % 1
        angle = bearing + share**2 * 1.84
        radius = radii * (1 - share) ** 0.67 + 0.16 * np.sin(share * tau + bearing)
        positions = np.column_stack([radius * np.sin(angle), 0.20 + share**1.5 * (height - 0.31),
                                     -radius * np.cos(angle)])
        scale = sizes * np.sin(pi * share) * (0.45 + 0.64 * opening)
        return instances(hot, positions, scale=np.maximum(0.0001, scale), cast_shadow=False)
    return rise


def meridian():
    """Two cuts for each of the 168 planetary hours of a week."""
    scale = Graphics(4032, 96)
    scale.clear()
    scale.stroke([("#fff6cb", 5)])
    scale.lines([(12 * i, 94, 12 * i, 7 if i % 12 == 0 else 37 if i % 3 == 0 else 69) for i in range(336)])
    divisions = material("#bf944b", metallic=0.8, roughness=0.29, alpha_mode="mask", double_sided=True,
                         color_texture=scale, emissive="#ffad49", emissive_strength=0.29)
    return [annulus(2.33, 0.129, divisions), circlet(2.27, 0.013, GILT), circlet(2.42, 0.009, AMBER),
            circlet(2.454, 0.004, GILT)]


def globe(radius, finish):
    return lathe([(radius * sin(a), -radius * cos(a)) for a in np.linspace(0, pi, 81)],
                 segments=160, material=finish, cast_shadow=False)


def heart():
    gem = texture(shader(OPAL), 768, 384)
    fire = material("#112e35", emissive_texture=gem, emissive="#b7fffe", emissive_strength=1.15,
                    metallic=0.39, roughness=0.23, clearcoat=0.44)
    return [globe(0.27, fire), circlet(0.287, 0.007, ICE), circlet(0.318, 0.005, AMBER),
            circlet(0.073, 0.006, GILT, 0.266), sphere(0.025, position=(0, 0, 0.279), material=ICE)]


def compass():
    """A moulded lance at each quarter and a short diamond at each half-quarter."""
    point = Path.from_svg("M0 -0.359 Q0.032 -0.167 0.128 0 Q0.032 0.081 0 0.213 "
                          "Q-0.032 0.081 -0.128 0 Q-0.032 -0.167 0 -0.359 Z "
                          "M0 -0.213 L0.094 0 L0 0.122 L-0.094 0 Z")
    finial = model(solids.extrude(point, 0.052, fill_rule="evenodd", bevel_size=0.006), material=AMBER)
    socket = sphere(0.066, material=BRONZE, scale=(1, 1, 0.5))
    seed = sphere(0.045, material=FIRE)
    sights = []
    for i in range(8):
        angle = tau * i / 8
        sights.append(group(finial, socket, seed, position=polar(2.43, angle, 0.043),
                            scale=0.58 if i % 2 else 1, rotation=(0, 0, -angle)))
    return sights


def engraving():
    """The same week in plan, the seven medallions left at the ends of the cords."""
    cut = Graphics(2048, 2048)
    cut.clear()
    cut.translate(1024, 1024)
    cut.no_stroke()
    cut.fill("#09101a")
    cut.circle(0, 0, 1023)
    cut.no_fill()
    for radius, weight in [(985, 5), (971, 2), (921, 3), (811, 5), (783, 2), (363, 3), (341, 5), (207, 2)]:
        cut.stroke([("#e5ae60", weight)])
        cut.circle(0, 0, radius)
    cut.stroke([("#f6d39e", 2.6)])
    cut.path(shapes.ticks(168, inner_radius=0.973, radius=971))
    cut.path(shapes.ticks(28, inner_radius=0.95, radius=971))
    for i, name in enumerate(PLANETS):
        cut.push()
        cut.rotate(STEP * i)
        cut.no_stroke()
        cut.fill("#ffe1af")
        cut.text_style(FACE, 48, letter_spacing=9)
        cut.text_on_path(name, Path.circle(0, 0, 847), "75%", text_anchor="middle")
        cut.translate(0, -685)
        cut.no_fill()
        cut.stroke([("#deb578", 4)])
        cut.circle(0, 0, 83)
        cut.circle(0, 0, 94)
        cut.scale(1.41)
        cut.path(Path.from_svg(MARKS[i]))
        cut.pop()
    cut.stroke([("#ffdfa6", 5)])
    seven = np.array([polar(685, i * STEP)[:2] for i in WEEK])
    seven[:, 1] *= -1
    cut.lines([(a * 0.93 + b * 0.07, b * 0.93 + a * 0.07) for a, b in zip(seven, np.roll(seven, -1, axis=0))])
    cut.stroke([("#c4865b", 3)])
    cut.path(shapes.regular_polygon(7, radius=579))
    cut.path(shapes.star(14, radius=326, inner_radius=0.64))
    cut.stroke([("#ffc06e", 4)])
    cut.circle(0, 0, 61)
    cut.circle(0, 0, 84)
    cut.path(shapes.ticks(56, radius=142, inner_radius=0.68))
    return cut


def altar():
    stone = texture(shader(SLATE, size=19), 2560, 2560)
    face = engraving()
    inlay = material(color_texture=face, alpha_mode="mask", metallic=0.49, roughness=0.43, relief=face, relief_depth=2.7,
                     emissive_texture=face, emissive="#ffae58", emissive_strength=0.69, specular=0.38)
    foot = lathe([(0, 0), (2.232, 0), (2.27, 0.044), (2.22, 0.066), (2.211, 0.095), (2.17, 0.109),
                  (2.14, 0.148), (2.143, 0.17), (2.10, 0.185), (0, 0.185)], segments=208, material=INK)
    top = plane(4.18, 4.18, position=(0, 0, 0.187), material=inlay)
    well = [circlet(0.125, 0.009, GILT, 0.201), circlet(0.068, 0.006, ICE, 0.202),
            sphere(0.042, position=(0, 0, 0.207), material=ICE)]
    return [foot, group(top, well, rotation=(-pi / 2, 0, 0)),
            plane(100, 100, position=(0, -0.02, 0), rotation=(-pi / 2, 0, 0),
                  material=material("#000000", unlit=True)),
            *(group(circlet(r, t, GILT, y), rotation=(-pi / 2, 0, 0)) for r, t, y in
              [(2.249, 0.012, 0.037), (2.214, 0.007, 0.083), (2.142, 0.019, 0.161)]),
            plane(19, 19, position=(0, -0.003, 0), rotation=(-pi / 2, 0, 0),
                  material=material(color_texture=stone, roughness=0.72, relief=stone, relief_depth=0.34,
                                    specular=0.19))]


@sketch(size=(WIDTH, HEIGHT), duration=PERIOD, fps=24, capture_at=0, time_step=1 / 120)
class SpellSphere:
    def setup(self):
        self.world = World(WIDTH, HEIGHT, scale=1.25)
        self.room = sanctuary()
        self.embers = embers()
        self.table = altar()
        self.meridian = [meridian(), compass()]
        self.belt = group(belt(), rotation=(0, 0, STEP / 2))
        self.crown = crown()
        self.vault = vault()
        self.path, self.star = star()
        halo = circlet(0.223, 0.010, ICE)
        self.halos = [halo.replace(position=polar(RADIUS, STEP * i, 0.034)) for i in WEEK]
        self.core = heart()
        self.shell = globe(1.912, material(alpha_mode="blend", unlit=True))
        self.reset()

    def reset(self):
        self.held = None
        self.playing = True
        self.sighted = False
        self.start = self.context.clock.time
        self.elapsed = 0.0
        self.yaw = self.pitch = self.zoom = 0.0

    def update(self):
        keys, pointer = self.context.keys, self.context.pointer
        now = self.context.clock.time
        if keys.just_pressed("r") or keys.just_pressed("R"):
            self.reset()
            return
        if keys.just_pressed(" "):
            self.playing = not self.playing
            self.start = now - self.elapsed
        if keys.just_pressed("s") or keys.just_pressed("S"):
            self.held = None
            self.sighted = not self.sighted
            self.yaw = self.pitch = self.zoom = 0.0
        for key, step in [("ArrowLeft", -1), ("ArrowRight", 1)]:
            if keys.just_pressed(key):
                self.elapsed = (floor(step * self.elapsed * 7 / PERIOD + 1e-8) + 1) * step * PERIOD / 7
                self.playing = False
        for key, change in [("ArrowUp", -0.12), ("ArrowDown", 0.12)]:
            if keys.just_pressed(key):
                self.zoom = min(0.38, max(-0.54, self.zoom + change))
        if pointer.just_pressed:
            self.held = (pointer.x, pointer.y, self.yaw, self.pitch)
        if not pointer.pressed:
            self.held = None
        if self.held is not None:
            x, y, angle, height = self.held
            self.yaw = angle + (x - pointer.x) * tau / WIDTH
            self.pitch = min(1.05, max(-0.26, height + (pointer.y - y) * pi / HEIGHT))
        if self.playing:
            self.elapsed = now - self.start

    def draw(self):
        cycle = self.elapsed / PERIOD % 1
        turn = tau * cycle
        # When the rings align the camera looks down the axis of the seal and the curved wires project as lines.
        spread = 0.0 if self.sighted else max(0.0, (cos(turn) + 0.954) / 1.954)
        opening = spread * spread * (3 - 2 * spread)
        centre = (0, RISE + 0.91 * (1 - opening), 0)
        sway = sin(turn) * opening
        hours = group(self.belt, rotation=(1.11 * opening, -0.30 * sway, -0.39 * opening + 0.54 * sway))
        outer = group(self.meridian, rotation=(0.29 * opening, -0.63 * opening, 0.46 * opening + 0.82 * sway))
        position = round(cycle * 7, 10) % 7
        step = floor(position)
        fraction = position - step
        fraction -= 0.78 * sin(tau * fraction) / tau
        # Brightest in the middle of a stroke, the wire cools as the spark reaches the next planet.
        chords = []
        for i, (wire, halo) in enumerate(zip(self.star, self.halos)):
            distance = (cycle * 7 - i - 0.5 + 3.5) % 7 - 3.5
            strength = 0.43 + 0.88 * (1 - opening) + 1.77 * exp(-3.7 * distance**2)
            chords.append(replace(wire, material=replace(AMBER, emissive_strength=strength)))
            offset = (step + fraction - i + 3.5) % 7 - 3.5
            flash = replace(ICE, color="#4d3116", metallic=0.76, emissive_strength=4.6 * exp(-60 * offset**2))
            chords.append(replace(halo, material=flash))
        spark = trace(self.path, step, fraction)
        sky = (-0.13 * opening, 0.39 * opening, 0.45 * sway - 0.30 * opening)
        inner = group(self.crown, chords, spark, rotation=sky)
        rear = group(self.vault, rotation=(0.38 * opening, -0.21 * opening, -0.48 * sway))
        seal = group(hours, outer, inner, self.core, rear, rotation=(-0.36, 0, 0), position=centre)
        angle = -0.08 * opening + 0.81 * sway + self.yaw
        height = 0.36 + 0.037 * opening + self.pitch
        shift = 0.39 * opening
        target = (-shift * cos(angle), centre[1] - 0.89 * opening, shift * sin(angle))
        eye = (target[0] + 11 * sin(angle) * cos(height), target[1] + 11 * sin(height),
               target[2] + 11 * cos(angle) * cos(height))
        spin = turn + 0.35
        look = (sin(angle - spin) * cos(height), sin(height), cos(angle - spin) * cos(height))
        light = texture(shader(VEIL, eye=look, amount=0.42 + 0.72 * opening), 1536, 768)
        veil = replace(self.shell, position=centre, material=replace(self.shell.material, color_texture=light))
        view = camera(eye, target, orthographic=(6.38 + 1.58 * opening) * (1 + self.zoom))
        self.world.render(scene(
            self.table, seal, veil.replace(rotation=(0, spin, 0)), view, echoes(step, fraction),
            self.embers(cycle, centre[1], opening),
            directional_light((0.53, -0.77, -0.28), color="#ffe2bd", intensity=1680, shadows=True, angular_size="3deg"),
            rect_light((-3, 6, -3), centre, width=2, height=4, color="#69caff",
                       intensity=lumens(4200, 5, width=2, height=4)),
            point_light(centre, color="#20dafa", intensity=lumens(3400, 1.63), radius=0.45),
            point_light((0, 0.49, 0), color="#2ec9db", intensity=lumens(1100, 0.51), radius=0.21, range=2),
            environment=self.room, samples=4, bloom=0.139, tonemap="aces", background="#000000",
        ))
        return shader(LENS, self.world, blur(self.world, 5), blur(self.world, 28))
