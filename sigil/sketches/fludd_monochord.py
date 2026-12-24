"""The world as one string: an engraved monochord tuned by a hand out of a cloud, and a leaf that reads its intervals.

The engraving is Robert Fludd's, a scan whose dark is kept as ink and whose
paper is let go, so its hatching is printed on the sheet drawn here. A hair
of ink laid along the engraved string is plucked every twelve seconds and
falls quiet, sounding its first three partials by turns, with a faint red ring
at each place between its ends that stands still. The leaf on the right draws
the octave, the fifth and the fourth as the share of a string that sounds,
each under its Latin name set on a curve, and below them the three partials,
the one that sounds in red.

EDIT THESE FIRST
  EVERY, FADE — the seconds from pluck to pluck, and those in which a pluck falls to about a third.
  PITCH — how fast the first partial swings, in radians a second; the others swing two and three times as fast.
  SWING — how far the pluck throws the long string and the drawn partials.
  INTERVALS — each ratio on the leaf, its names and the share of the string that sounds.
"""

from math import pi
from pathlib import Path

import numpy as np

from sigil import Graphics, io, motion, shapes, sketch
from sigil.compositor import shader
from sigil.elements import Shadow, box, canvas, image, rule, text

EVERY, FADE, PITCH = 12, 2.5, 31
SWING = 2.4, 26
INTERVALS = [
    (138, "2 : 1", "Diapason", "Proportio dupla", 1 / 2),
    (328, "3 : 2", "Diapente", "Sesquialtera", 2 / 3),
    (517, "4 : 3", "Diatessaron", "Sesquitertia", 3 / 4),
]
PARTIALS = {1: 1148, 2: 1227, 3: 1306}      # how far down the leaf each is drawn

INK, DIM, RED = "#292920", "#646052", "#984d32"
SERIF, MONO = "Baskerville, Charter, Palatino, serif", "Menlo, SF Mono, Monaco, monospace"
LEAF = 648, 1530
MARGIN = 47
SCAN = io.image(Path(__file__).with_suffix("") / "monochord.jpeg")
PRINTED = 1180 / SCAN.width                 # units to a pixel of the scan
PLATE = 1180, SCAN.height * PRINTED
CORNER = np.array([61, 115])                # where the scan's corner lies on its sheet
STRING = CORNER + PRINTED * np.array([(423, 230), (392, 1114)])

NOISE = """
fn hash(p: vec2<f32>) -> f32 { return fract(sin(dot(p, vec2<f32>(127.1, 311.7))) * 43758.5453); }
fn noise(p: vec2<f32>) -> f32 {
    let i = floor(p);
    let f = fract(p) * fract(p) * (3.0 - 2.0 * fract(p));
    return mix(mix(hash(i), hash(i + vec2<f32>(1.0, 0.0)), f.x),
               mix(hash(i + vec2<f32>(0.0, 1.0)), hash(i + 1.0), f.x), f.y);
}
"""

# A dark table under a pool of light.
TABLE = NOISE + """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let p = uv * frame.resolution / frame.pixel_ratio;
    let pool = exp(-1.4 * length(uv - vec2<f32>(0.38, 0.42)));
    let grain = sin(p.y * 1.7) * 0.0017 + hash(floor(p)) * 0.005;
    return vec4<f32>(mix(vec3<f32>(0.057, 0.069, 0.062), vec3<f32>(0.17, 0.18, 0.154), pool) + grain, 1.0);
}
"""

# Laid paper: fibres, a few brown stains, and the shade where the leaf was bound.
PAPER = NOISE + """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let fibre = hash(floor(uv * vec2<f32>(1340.0, 1720.0))) * 0.011;
    let cloud = noise(uv * 13.0) * 0.013 + noise(uv * 49.0) * 0.009;
    let margin = pow(abs(uv.x - 0.5) * 2.0, 9.0) * 0.052;
    let gutter = exp(-28.0 * uv.x) * 0.063;
    let stain = pow(noise(uv * 25.0), 12.0) * 0.04 * vec3<f32>(0.35, 0.53, 0.8);
    return vec4<f32>(vec3<f32>(0.945, 0.927, 0.857) - fibre - cloud - margin - gutter - stain, 1.0);
}
"""

# The dark of a scan as ink, taken a little unevenly by the paper's fibres.
PRESS = NOISE + """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let grey = dot(sample(input0, uv).rgb, vec3<f32>(0.25, 0.62, 0.13));
    let pressure = 0.89 + 0.11 * hash(floor(uv * frame.resolution / frame.pixel_ratio * 1.7));
    return vec4<f32>(0.095, 0.098, 0.076, 1.0) * smoothstep(0.13, 0.53, 0.88 - grey) * pressure;
}
"""

STYLESHEET = [
    rule(":root", background=shader(TABLE), color=INK, font_family=SERIF, font_size=18),
    rule(".under, .sheet, .whole, .engraving, .signature", position="absolute"),
    rule(".sheet", box_shadow=Shadow(11, 17, 24, color="#030605c0")),
    rule(".whole", inset=0),
    rule(".under", left=138, top=92, width=1303, height=1983, background="#c9c5b0"),
    rule(".plate", left=130, top=83, width=1300, height=1980),
    rule(".engraving", left=CORNER[0], top=CORNER[1], width=PLATE[0], height=PLATE[1]),
    rule(".leaf", left=1510, top=237, width=LEAF[0], height=LEAF[1]),
    rule(".signature", left=132, top=2124, font_family=MONO, font_size=12, color="#b7b7a5"),
]


def write(pen, words, x, y, size=18, color=DIM, **style):
    """Words whose baseline begins at a place, or is centred on it where the pen aligns text so."""
    pen.no_stroke()
    pen.fill(color)
    pen.text(words, x, y, font_size=size, **style)


def line(pen, x, y, to_x, width=0.6, color=DIM):
    pen.stroke(color)
    pen.stroke_width(width)
    pen.line(x, y, to_x, y)


def reading_leaf() -> Graphics:
    """All that stands still on the leaf."""
    pen = Graphics(*LEAF)
    pen.text_style(SERIF)
    right = LEAF[0] - MARGIN
    write(pen, "MUSICA MUNDANA  /  READING LEAF", 47, 53, 12, font_family=MONO)
    write(pen, "The world as a string", 47, 117, 38, INK)
    write(pen, "A tuning hand outside the world.", 49, 155, 21, font_style="italic")
    line(pen, MARGIN, 183, right, 0.7)
    for numeral, heading, y in (("I", "ONE STRING, SEVERAL WORLDS", 222), ("II", "PROPORTION BECOMES INTERVAL", 626),
                                ("III", "A PLUCK, THEN QUIET", 1000)):
        write(pen, numeral, 48, y, 17, RED)
        write(pen, heading, 91, y, 14, INK, font_family=MONO)
        line(pen, MARGIN, y + 21, right, color="#9c907b")

    for y, world, meaning in ((279, "Empyrean", "The tuning figure lies beyond the cosmos."),
                              (365, "Æthereal", "Planetary signs occupy the middle register."),
                              (451, "Elemental", "Fire, air, water and earth descend below.")):
        write(pen, world, 49, y, 25, INK, font_style="italic")
        write(pen, meaning, 50, y + 30)
    for y, words in ((539, "The stellar belt divides the luminous and material"),
                     (565, "registers. Curved inscriptions bind distance to ratio."),
                     (930, "The geometry above uses sounding-length ratios."),
                     (958, "Frequency runs inversely to the vibrating length.")):
        write(pen, words, 49, y)

    for interval in INTERVALS:
        draw_interval(pen, *interval)

    write(pen, "NATIVE HARMONIC STUDY", 49, 1091, 12, font_family=MONO)
    for partial, y in PARTIALS.items():
        line(pen, 72, y, LEAF[0] - 65, color="#8d877480")
        write(pen, str(partial), 49, y + 6, 15, font_family=MONO)
    line(pen, MARGIN, 1421, right)
    write(pen, "Engraving  /  Curved type  /  Harmonic motion", 49, 1457, 16, font_style="italic")
    write(pen, "ROBERT FLUDD · UTRIUSQUE COSMI HISTORIA", 49, 1490, 10, font_family=MONO)
    return pen


def draw_interval(pen, x, ratio, name, proportion, sounding):
    """A string across a circle, the part of it that sounds in red, under the proportion on a curve."""
    left, stop = x - 65, x - 65 + 130 * sounding
    with pen.state():
        pen.no_fill()
        pen.stroke("#736d5a")
        pen.stroke_width(0.8)
        pen.circle(x, 743, 70)
        line(pen, left, 753, x + 65, 1.1)
        line(pen, left, 753, stop, 2.4, RED)
        pen.no_stroke()
        pen.fill(RED)
        pen.circle(stop, 753, 2.5)
        pen.text_align("center")
        write(pen, ratio, x, 794, 21, INK)
        write(pen, name, x, 856, 24, INK, font_style="italic")
        pen.fill(DIM)
        pen.text_style(font_size=18, font_style="italic")
        pen.text_on_path(proportion, shapes.sector(start="199deg", end="341deg", inner_radius=1, radius=81, x=x, y=741),
                         "50%", text_anchor="middle", baseline_shift=2)


@sketch(size=(2310, 2190), capture_at=0.36, tags=("Studies/Manuscripts", "Typography/Curved", "Motion/Waves"))
class FluddMonochord:
    def setup(self):
        self.reading = reading_leaf()
        self.plate = Graphics(*PLATE)
        self.plate.image(SCAN, 0, 0, *PLATE)

    def draw(self):
        plucks, since = divmod(self.context.clock.time, EVERY)
        self.partial = 1 + int(plucks) % len(PARTIALS)
        self.loudness = motion.decay(since, FADE)
        return box(
            box(classes="under"),
            box(image(shader(PAPER), classes="whole"), image(shader(PRESS, self.plate), classes="engraving"),
                canvas(self.long_string, classes="whole"), classes="sheet plate"),
            box(image(shader(PAPER), classes="whole"), image(self.reading, classes="whole"),
                canvas(self.partials, classes="whole"), classes="sheet leaf"),
            text("ROBERT FLVDD  /  THE WORLD AS A STRING", classes="signature"),
            stylesheet=STYLESHEET)

    def swing(self, partial):
        """How far a partial is through its swing, from -1 to 1."""
        return np.sin(self.context.clock.time * PITCH * partial)

    def long_string(self, pen):
        """The string laid along the engraved one, with a little of the partial three times as high in it."""
        along = np.linspace(0, 1, 240)
        places = STRING[0] + (STRING[1] - STRING[0]) * along[:, None]
        places[:, 0] += SWING[0] * self.loudness * (
            np.sin(self.partial * pi * along) * self.swing(self.partial)
            + 0.19 * np.sin(3 * self.partial * pi * along) * self.swing(3 * self.partial))
        pen.no_fill()
        pen.stroke(INK)
        pen.stroke_width(0.72)
        pen.polygon(places, closed=False)
        pen.stroke("#984d3280")
        pen.stroke_width(0.85)
        for still in range(1, self.partial):
            pen.circle(*(STRING[0] + (STRING[1] - STRING[0]) * still / self.partial), 4.5)
        write(pen, "A living string, read beside the engraved world", 91, 1916, font_style="italic")
        write(pen, f"PARTIAL {self.partial}   /   {self.partial} : 1", 91, 1944, 13, font_family=MONO)

    def partials(self, pen):
        """Each partial along a string of its own: the one that sounds in red as it swings, the others at rest."""
        left, right = 72, LEAF[0] - 65
        for partial, y in PARTIALS.items():
            sounds = partial == self.partial
            height = SWING[1] * self.loudness * self.swing(partial) if sounds else 5.85
            along = np.linspace(0, 1, 160)
            pen.no_fill()
            pen.stroke(RED if sounds else "#64786f85")
            pen.stroke_width(1.7 if sounds else 1)
            pen.polygon(np.stack([left + (right - left) * along, y - height * np.sin(partial * pi * along)], axis=1),
                        closed=False)
            pen.no_stroke()
            pen.fill(INK if sounds else "#9b9789")
            for still in np.linspace(left, right, partial + 1):
                pen.circle(still, y, 2.25)
        write(pen, f"Partial {self.partial} · its nodes remain still as the string moves", 49, 1391,
              font_style="italic")
