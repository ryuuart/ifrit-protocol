"""The character sheet of a game of 1998: a riveted plate of rusting steel with green tubes sunk into it.

Everything stands on the pixels of the game's screen, 640 by 480, so a unit
here is one of them. The sheet is being used, ten seconds over and over: the
cursor visits Strength, then runs down the skills to Small Guns, Doctor and
Melee Weapons. Three points go into that one, each press lighting the + key
and turning the drum of the SKILL POINTS on by a numeral, until CANCEL lights
and gives them back. A scrap of parchment tells of what the cursor is on.

The metal is one drawing of heights, lit from the upper left, and the brass
another of letters laid on it: `heights` and `lettering` say what stands where,
and `STEEL` wears it, bright on its edges and rusty where water stays. All that
glows is one tree of text, which `TUBE` draws in lines behind glass.

Beside this file, `character.json` holds every word and number of the sheet, and
`art.json` the numerals of the drums, a character a pixel, and the figure on the
card: one body, and the arms and the tool of each pose.

EDIT THESE FIRST
  fallout2_charsheet/character.json: who it is, and what each entry says.
  VISITS, PRESSES, CANCEL: what the cursor goes to and what is pressed, in seconds.
  PHOSPHOR, TAGGED, SELECTED, DEAD: the colours of the tubes.
  RUST, STEEL_DARK, STEEL_LIGHT, BRASS: the metal; `rust` in `metal` is how far it has gone.
"""

import json
from itertools import pairwise
from pathlib import Path as File

import numpy as np

from sigil import Gradient, Graphics, Path, io, motion, sketch, use_time
from sigil.compositor import shader, stack
from sigil.elements import Shadow, Tree, box, canvas, image, linear_gradient, radial_gradient, row, rule, text
from sigil.signals import computed

DATA = File(__file__).with_suffix("")
SHEET = json.loads((DATA / "character.json").read_text(encoding="utf-8"))
ART = json.loads((DATA / "art.json").read_text(encoding="utf-8"))

WIDTH, HEIGHT, FOOT = 640, 480, 40      # the screen, and the line under it that says what it is
LOOP = 10
VISITS = [(0.0, "special", 0), (1.6, "skills", 0), (3.0, "skills", 7), (4.2, "skills", 4)]
PRESSES, CANCEL = (4.8, 5.3, 5.8), 9.1
GAIN = 2                                # what a point adds to the skill it is put into
EASED = "sine-in-out"

PHOSPHOR, TAGGED, SELECTED, DEAD = "#3cf800", "#98a692", "#fcf860", "#22481a"
STEEL_DARK, STEEL_LIGHT, RUST, BRASS = "#33291d", "#77664a", "#8a4517", "#d2a94e"
INK = "#1c1206"

READOUT = "Menlo, Andale Mono, monospace"
STAMP = "Impact, DIN Condensed, sans-serif"
TYPED = "American Typewriter, Courier New, monospace"
SLAB = "Superclarendon, Rockwell, serif"

# Where things stand: left, top, width, height.
PLAQUES = {"name": (12, 1, 140, 26), "age": (155, 1, 82, 26), "sex": (240, 1, 78, 26)}
TABS = {"PERKS": (22, 326, 84, 34), "KARMA": (108, 331, 94, 29), "KILLS": (204, 331, 92, 29)}
SPECIAL, PITCH = (5, 33, 152, 234), 33  # the panel of the seven scores, and from one to the next
STATUS, DERIVED, LEVEL = (178, 34, 142, 122), (178, 166, 142, 144), (20, 274, 137, 38)
FOLDER, SKILLS = (20, 358, 296, 114), (366, 22, 252, 204)
POINTS, CARD = (338, 228, 290, 30), (345, 266, 279, 172)
BUTTONS = {"PRINT": 344, "DONE": 457, "CANCEL": 553}
ROWS = [38 + PITCH * index for index in range(len(SHEET["special"]))]     # the tops of the seven counters
GRADES = [(96, top + 3, 56, 19) for top in ROWS]
DISPLAYS = [STATUS, DERIVED, LEVEL, FOLDER, SKILLS, *GRADES]
COUNTERS = [*((57, top - 1, 30, 26) for top in ROWS), (522, 230, 30, 26)]


# What the hand does, at a time of the loop.


def cursor_row(time):
    """Which row of the skills the cursor is on. It slides from the one it was on, and is on its first at once."""
    row = 0
    for (_, before, left), (start, place, reached) in pairwise(VISITS):
        if place == "skills" and time >= start:
            row = motion.tween(time - start, left if before == "skills" else reached, reached, 0.22, easing=EASED)
    return row


def points_spent(time):
    """How far the drum has turned: on by a numeral at each press, and back by all of them at CANCEL."""
    if time < CANCEL:
        return sum(motion.tween(time - press, 0, 1, 0.16, easing=EASED) for press in PRESSES)
    return motion.tween(time - CANCEL, len(PRESSES), 0, 0.35, easing=EASED)


# The metal.

NOISE = """
fn chance(at: vec2<f32>) -> f32 { return fract(sin(dot(at, vec2<f32>(127.1, 311.7))) * 43758.5453); }
fn noise(at: vec2<f32>) -> f32 {
    let cell = floor(at);
    let part = fract(at) * fract(at) * (3.0 - 2.0 * fract(at));
    return mix(mix(chance(cell), chance(cell + vec2<f32>(1.0, 0.0)), part.x),
               mix(chance(cell + vec2<f32>(0.0, 1.0)), chance(cell + 1.0), part.x), part.y);
}
fn cloud(at: vec2<f32>) -> f32 {
    return 0.5 * noise(at) + 0.25 * noise(at * 2.1 + 5.0) + 0.15 * noise(at * 4.3 + 9.0) + 0.1 * noise(at * 8.7);
}
"""

# input0 is the heights and input1 the same spread wide, input2 the letters and input3 those spread, input4 the light
# of the glass, spread.
STEEL = NOISE + """
fn dents(at: vec2<f32>) -> f32 { return cloud(at / 23.0) * 0.10 + noise(at * vec2<f32>(0.05, 2.4)) * 0.022; }

fn shade(uv: vec2<f32>) -> vec4<f32> {
    let unit = frame.pixel_ratio / frame.resolution;
    let at = uv / unit + params.origin;
    let x = vec2<f32>(0.4, 0.0);
    let y = vec2<f32>(0.0, 0.4);
    let sheet = sample(input0, uv);
    let here = sheet.r;
    let around = sample(input1, uv).r;
    let letter = sample(input2, uv).a;
    let near_letter = sample(input3, uv).a;

    // How the surface leans: by its steps, by the letters standing on it and by the dents it has taken.
    let step = vec2<f32>(sample(input0, uv + x * unit).r - sample(input0, uv - x * unit).r,
                         sample(input0, uv + y * unit).r - sample(input0, uv - y * unit).r);
    let relief = vec2<f32>(sample(input3, uv + x * unit).a - sample(input3, uv - x * unit).a,
                           sample(input3, uv + y * unit).a - sample(input3, uv - y * unit).a);
    let dent = vec2<f32>(dents(at + 2.0 * x) - dents(at - 2.0 * x), dents(at + 2.0 * y) - dents(at - 2.0 * y));
    let normal = normalize(vec3<f32>(-(step * 7.0 + relief * 2.6 * letter + dent * 2.4), 1.0));
    let light = normalize(vec3<f32>(-0.55, -0.70, 0.75));
    let lit = max(dot(normal, light), 0.0);
    let shine = max(dot(normal, normalize(light + vec3<f32>(0.0, 0.0, 1.0))), 0.0);

    // Hands polish what stands out; dirt and water stay in what lies low.
    let proud = smoothstep(0.02, 0.16, here - around);
    let low = smoothstep(0.02, 0.26, around - here);
    let run = noise(vec2<f32>(at.x / 2.6, at.y / 60.0)) - 0.5;
    let blotch = cloud(at / 34.0 + 3.0) + 0.34 * (cloud(at / 5.0) - 0.5) + 0.12 * run;
    let eaten = smoothstep(0.60 - 0.30 * params.rust, 0.78 - 0.24 * params.rust, blotch + 0.35 * low - 0.25 * proud);
    let pit = smoothstep(0.52, 0.80, cloud(at / 2.3)) * eaten;
    let grain = noise(at * vec2<f32>(0.09, 3.1)) * 0.6 + noise(at * vec2<f32>(0.4, 5.0)) * 0.4;
    let scratch = smoothstep(0.93, 0.99, noise(vec2<f32>(at.x * 0.035 + at.y * 0.012, at.y * 1.7 - at.x * 0.10)));

    let tone = 0.12 + 0.62 * smoothstep(0.30, 0.70, here) * (0.55 + 0.6 * grain);
    var color = mix(params.dark.rgb, params.pale.rgb, tone);
    color = mix(color, params.rusty.rgb * (0.42 + 0.75 * cloud(at / 4.0)), 0.78 * eaten);
    color *= 1.0 - 0.55 * pit;
    color += params.pale.rgb * (0.34 * proud * (0.5 + 0.8 * grain) + 0.14 * scratch * (1.0 - eaten));
    color *= 1.0 - 0.72 * low;
    let gleam = pow(shine, 26.0) * (0.10 + 0.16 * proud) * (1.0 - 0.8 * eaten);
    var bright = (0.30 + 1.05 * lit) * color + vec3<f32>(1.0, 0.86, 0.62) * gleam;

    // Brass, worn pale on its brinks, over the shadow it casts down and to the right.
    let shadow = sample(input3, uv - vec2<f32>(1.1, 1.3) * unit).a * (1.0 - letter);
    bright *= 1.0 - 0.72 * shadow - 0.22 * near_letter * (1.0 - letter);
    let tarnish = cloud(at / 6.0 + 17.0);
    let metal = params.brass.rgb * (0.56 + 0.56 * tarnish + 0.12 * grain);
    let gilt = metal * (0.22 + 1.05 * lit) + vec3<f32>(1.0, 0.90, 0.62) * (0.55 * pow(shine, 30.0) * (0.3 + tarnish));
    bright = mix(bright, gilt, letter);

    // The light of the tubes on the metal round them, and the room falling away from the lamp.
    let spill = sample(input4, uv).a;
    bright += vec3<f32>(0.10, 0.34, 0.04) * spill * (0.35 + lit) * 0.42;
    let away = distance(at / vec2<f32>(640.0, 480.0), vec2<f32>(0.42, 0.30));
    bright *= 1.16 - (0.60 - 0.22 * letter) * smoothstep(0.10, 0.95, away);
    return vec4<f32>(clamp(bright, vec3<f32>(0.0), vec3<f32>(1.0)), 1.0) * sheet.a;
}
"""


def metal(shape: Graphics, letters=None, glass=None, *, origin=(0, 0), rust=0.5):
    """A drawing of heights as steel, with letters of brass on it, beside glass that is lit."""
    letters, glass = (drawing or Graphics(shape.width, shape.height) for drawing in (letters, glass))
    return shader(STEEL, stack(shape).blurred(0.35), stack(shape).blurred(3), letters, stack(letters).blurred(0.7),
                  stack(glass).blurred(5),
                  dark=STEEL_DARK, pale=STEEL_LIGHT, rusty=RUST, brass=BRASS, origin=origin, rust=rust)


def steps(pen, place, *levels):
    """A rectangle within a rectangle, each `(inset, height)`, from 0, the deepest, to 1."""
    x, y, width, height = place
    for inset, level, radius in levels:
        pen.fill((level, level, level))
        pen.rect(x + inset, y + inset, width - 2 * inset, height - 2 * inset, radius)


def raised(pen, place):
    steps(pen, place, (-1.2, 0.18, 3), (0, 0.5, 2), (0.6, 0.6, 1.6), (1.2, 0.68, 1.2))


def recess(pen, place, rim=3.2):
    steps(pen, place, (-rim - 0.8, 0.3, 4.5), (-rim, 0.6, 4), (-0.7 * rim, 0.74, 3.6), (-0.35 * rim, 0.62, 3.2),
          (-0.2, 0.2, 3), (0.2, 0.05, 2.8))


def screw(pen, x, y, radius=3.0):
    """A domed head in a countersunk hole, its slot turned as it was left."""
    with pen.state():
        pen.translate(x, y)
        pen.rotate(motion.random((int(x), int(y)), 0, 3.14))
        pen.fill((0.25, 0.25, 0.25))
        pen.circle(0, 0, radius + 0.7)
        pen.fill(Gradient.radial(0, 0, radius, [((0.95,) * 3, 0), ((0.85,) * 3, 0.6), ((0.5,) * 3, 1)]))
        pen.circle(0, 0, radius)
        pen.fill((0.42, 0.42, 0.42))
        pen.rect(-radius, -0.45, 2 * radius, 0.9)


def heights() -> Graphics:
    """The whole plate as a drawing in greys, the darker the deeper."""
    pen = Graphics(WIDTH, HEIGHT)
    pen.no_stroke()
    steps(pen, (0, 0, WIDTH, HEIGHT), (0, 0.12, 0), (2.5, 0.4, 4), (3.2, 0.48, 4))

    # The seams between its sheets, riveted down.
    for x, y, width, height in ((326, 0, 8, 480), (163, 30, 7, 244), (5, 316, 321, 7)):
        raised(pen, (x, y, width, height))
        for at in range(12, max(width, height) - 6, 24):
            screw(pen, *((x + at, y + height / 2) if width > height else (x + width / 2, y + at)), 2.2)

    for place in (*PLAQUES.values(), SPECIAL, POINTS, TABS["KARMA"], TABS["KILLS"], TABS["PERKS"]):
        raised(pen, place)
    for x, y, width, height in (SPECIAL, POINTS):
        for across in (x + 5, x + width - 5):
            for down in (y + 5, y + height - 5):
                screw(pen, across, down)

    # Louvres beside the skills.
    for y in range(40, 214, 9):
        steps(pen, (342, y, 14, 4.5), (-0.8, 0.62, 2), (0, 0.05, 2))

    for place in (STATUS, DERIVED, LEVEL, FOLDER, SKILLS):
        recess(pen, place)
    for place in GRADES:
        recess(pen, place, rim=2)
    for place in COUNTERS:
        recess(pen, place, rim=1.4)
    for x in BUTTONS.values():
        for radius, level in ((9.4, 0.25), (8.6, 0.72), (7.0, 0.6), (6.2, 0.05)):
            pen.fill((level, level, level))
            pen.circle(x + 6, 461, radius)
    for y in (360, 458):
        raised(pen, (318, y, 10, 12))
    return pen


def stamped(words, size, place, **declared):
    """A word of the plate in the middle of a rectangle."""
    x, y, width, height = place
    return row(text(words), left=x, top=y, width=width, height=height, font_size=size, classes="stamped", **declared)


def lettering() -> Tree:
    """All that is brass."""
    brass = Tree(WIDTH, HEIGHT, stylesheet=STYLESHEET)
    brass.render([
        [stamped(SHEET[key], 23, place) for key, place in PLAQUES.items()],
        [stamped(tab, 21 if tab == "PERKS" else 19, (x, y, width, 26), opacity=1 if tab == "PERKS" else 0.7)
         for tab, (x, y, width, _) in TABS.items()],
        [stamped(stat["stat"] + "-", 28, (15, top - 3, 42, 30)) for stat, top in zip(SHEET["special"], ROWS)],
        stamped("SKILLS", 20, (372, 0, 72, 19)),
        stamped("SKILL POINTS", 23, (392, 229, 124, 28)),
        [stamped(name, 22, (x + 18, 448, 80, 26), justify_content="flex-start") for name, x in BUTTONS.items()],
        [box(left=320.5, top=top, width=5, height=4, background=BRASS, border_shape=Path.polygon(corners))
         for top, corners in ((364, [(0, 1), (0.5, 0), (1, 1)]), (462, [(0, 0), (1, 0), (0.5, 1)]))],
    ])
    return brass


def windows() -> Graphics:
    """The glass of every tube, as light as what it mirrors of the room."""
    pen = Graphics(WIDTH, HEIGHT)
    pen.no_stroke()
    for x, y, width, height in DISPLAYS:
        reach = min(width, height)
        pen.fill(Gradient.linear(x, y, x + 0.9 * reach, y + 1.3 * reach,
                                 [((1, 1, 1), 0), ((0.25,) * 3, 0.42), ((0, 0, 0), 0.44)]))
        pen.rect(x, y, width, height, 3)
    return pen


# The tubes.

# input0 is what is lit, input1 and input2 its light near and far, input3 the glass, input4 the glass spread.
TUBE = NOISE + """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let unit = frame.pixel_ratio / frame.resolution;
    let at = uv / unit;
    let glass = sample(input3, uv);
    if (glass.a < 0.004) { return vec4<f32>(0.0); }
    let deep = smoothstep(0.42, 1.0, sample(input4, uv).a);         // 0 at the rim of a tube, 1 well inside it
    let lines = 0.60 + 0.40 * smoothstep(0.15, 0.55, abs(fract(at.y) - 0.5) * 2.0);
    let drawn = sample(input0, uv);
    let near = sample(input1, uv);
    let far = sample(input2, uv);

    let beam = fract(at.y / 244.0 - frame.time / 4.0);              // it takes four seconds to cross the tall one
    let roll = smoothstep(0.80, 0.985, beam) * (1.0 - smoothstep(0.985, 1.0, beam));
    let hum = 0.975 + 0.025 * sin(frame.time * 47.0) * sin(frame.time * 9.1);

    var color = mix(vec3<f32>(0.006, 0.016, 0.005), vec3<f32>(0.026, 0.075, 0.018), deep);
    color += vec3<f32>(0.03, 0.10, 0.02) * roll;
    color += (drawn.rgb * 1.02 + near.rgb * 0.50 + far.rgb * 0.55) * (1.0 + 0.35 * roll) * hum;
    color *= lines;
    color += (chance(floor(at * 2.0) + floor(frame.time * 24.0)) - 0.5) * 0.012;
    color += vec3<f32>(0.80, 1.0, 0.78) * glass.r * 0.085 * (0.4 + 0.6 * deep);
    color *= 0.35 + 0.65 * deep;
    return vec4<f32>(clamp(color, vec3<f32>(0.0), vec3<f32>(1.0)), 1.0) * glass.a;
}
"""


def listed(place, lines, *, pitch, inset, value_at=0):
    """Rows of a label and a value, `(label, value, classes)`, that begin some way inside a display."""
    x, y, width, _ = place
    return box([row(text(label, classes="flow", width=value_at or None), text(value, classes="flow"), height=pitch,
                    classes=["line", classes])
                for label, value, classes in lines],
               left=x + inset[0], top=y + inset[1], width=width - inset[0] - 6)


def headed(words):
    """A word in the middle of a line."""
    rails = [box(classes="flow", height=1, flex_grow=1, background="currentcolor") for _ in range(2)]
    return row(rails[0], text(words, classes="flow"), rails[1], classes="line", height=12, gap=4)


# What the cursor carries.


def slider(down, fade, pressed):
    """A little plate beside the row the cursor is on, with its two keys; the + lights under the finger."""
    pen = Graphics(40, 28)
    pen.no_stroke()
    pen.translate(2, 2)
    raised(pen, (0, 0, 36, 24))
    for y in (2, 13):
        steps(pen, (20, y, 13, 9), (-0.6, 0.3, 2), (0, 0.8, 2), (0.8, 0.9, 1.5))
    return box(image(metal(pen, origin=(200, 40), rust=0.2), classes="whole"),
               box(left=5, top=8, width=13, height=12, border_radius=1.5, background="#050a04",
                   box_shadow=[Shadow(0, 0, 0, 0.7, "#150e07"), Shadow(0.5, 0.7, 0, 0.7, "#c9b07a80")]),
               [stamped(sign, 12, (22, top, 13, 9), color=INK) for sign, top in (("+", 4), ("−", 15))],
               box(left=22, top=4, width=13, height=9, border_radius=2, background="#ffe070", opacity=pressed,
                   mix_blend_mode="plus-lighter", box_shadow=Shadow(0, 0, 6, color="#ffd040")),
               left=598, top=17, width=40, height=28, translate_y=down, opacity=fade,
               filter="drop-shadow(1px 1.5px 1.5px #000000b0)")


# The card.

PARCHMENT = NOISE + """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let size = frame.resolution / frame.pixel_ratio;
    let at = uv * size;
    let inside = min(min(at.x, size.x - at.x), min(at.y, size.y - at.y)) - 5.0;
    let edge = inside + 7.0 * (cloud(at / 9.0) - 0.5) + 3.0 * (noise(at / 1.7) - 0.5);
    let sheet = smoothstep(-0.4, 0.4, edge);
    let stain = cloud(at / 46.0 + 11.0);
    let fibre = noise(at * vec2<f32>(0.35, 2.2)) * 0.5 + noise(at * 1.9) * 0.5;
    var color = mix(vec3<f32>(0.80, 0.63, 0.38), vec3<f32>(0.60, 0.40, 0.18), smoothstep(0.38, 0.66, stain));
    color = mix(color, vec3<f32>(0.90, 0.76, 0.52), smoothstep(0.52, 0.72, cloud(at / 27.0 + 40.0)) * 0.6);
    color *= 0.90 + 0.18 * fibre;

    // Where it was folded, once across and once down, it is worn pale on one side and dirty on the other.
    let fold = vec2<f32>(at.x - 0.508 * size.x, at.y - 0.49 * size.y) + 1.6 * (noise(at / 7.0) - 0.5);
    let crease = exp(-fold * fold / 1.2) - 0.8 * exp(-(fold - 1.7) * (fold - 1.7) / 2.4);
    color *= 1.0 + 0.13 * (crease.x + crease.y);
    color *= mix(vec3<f32>(0.30, 0.17, 0.08), vec3<f32>(1.0), smoothstep(-1.0, 13.0, edge + 5.0 * (stain - 0.5)));
    color *= 0.94 + 0.10 * (1.0 - uv.y);
    return vec4<f32>(color, 1.0) * sheet;
}
"""

FIGURES = {pose: Path.from_svg(f"{ART['figure']['body']} {lines}")
           for pose, lines in ART["figure"].items() if pose != "body"}


# The drums.


def numerals():
    """The ten numerals one under another, each in the middle of a face of 13 by 24 pixels."""
    strip = np.zeros((240, 13, 4), np.uint8)
    for digit, rows in ART["digits"].items():
        top = 24 * int(digit) + 3
        strip[top:top + 18, 1:11][np.array([[mark == "#" for mark in line] for line in rows])] = 244, 240, 224, 255
    return io.image(strip)


NUMERALS = numerals()


def counter(place, tens, ones):
    """Two drums in a window. Each is turned to a numeral, or to between two of them, which shows both."""
    return row((box(image(NUMERALS, classes="strip", translate_y=turn), box(classes="round"), classes="drum")
                for turn in (tens, ones)), left=place[0], top=place[1], classes="counter")


STYLESHEET = [
    rule("*", position="absolute"),
    rule(".flow", position="static"),
    rule(".whole", inset=0),
    rule(".stamped", align_items="center", justify_content="center", font_family=STAMP, letter_spacing=0.3,
         horizontal_scale=0.88, line_height=1, white_space="nowrap"),
    rule(".lit", font_family=READOUT, font_weight=700, font_size=8.4, horizontal_scale=0.86, color=PHOSPHOR,
         white_space="nowrap"),
    rule(".dead", color=DEAD),
    rule(".tagged", color=TAGGED),
    rule(".selected", color=SELECTED),
    rule(".line", position="relative", align_items="center"),
    rule(".cursor", left=368, top=25, width=248, height=11, background=linear_gradient(
        "to right", "#80ff4000", ("#80ff4020", 0.08), ("#80ff4020", 0.92), "#80ff4000")),
    rule(".counter", width=30, height=26, padding=1, gap=1, background="#000000", border_radius=1.5),
    rule(".drum", position="relative", width=13.5, height=24, overflow="hidden", border_radius=1,
         background=linear_gradient("to right", "#0c0b09", ("#262420", 0.2), ("#262420", 0.8), "#0c0b09")),
    rule(".strip", left=0.25, top=0, width=13, height=240, image_rendering="pixelated"),
    rule(".round", inset=0, background=linear_gradient(
        "#000000e6", ("#00000000", 0.3), ("#ffffff1c", 0.36), ("#00000000", 0.44), ("#00000000", 0.62), "#000000f0")),
    rule(".lamp", width=12, height=12, border_radius=6, top=455, background=[
        radial_gradient(("#ffd8c8cc", 0), ("#ffd8c800", 0.22), at="34% 28%", shape="circle"),
        radial_gradient("#c8382a", ("#8a1409", 0.45), "#2a0301", at="40% 34%", shape="circle")]),
    rule(".glare", left=BUTTONS["CANCEL"] - 34, top=421, width=80, height=80, mix_blend_mode="plus-lighter",
         background=radial_gradient("#fff0d0", ("#ff7048", 0.07), ("#f0301090", 0.12), ("#d0200828", 0.4),
                                    ("#d0200000", 1), shape="circle", size="closest-side")),
    rule(".chosen", left=12, width=142, height=31, border_radius=3, border=(1, "solid", "#fcfc7ce0"),
         box_shadow=[Shadow(0, 0, 5, color="#fcfc7c90"), Shadow(0, 0, 4, color="#fcfc7c60", inset=True)]),
    rule(".card", left=CARD[0] - 4, top=CARD[1] - 4, width=CARD[2] + 8, height=CARD[3] + 8, color=INK,
         font_family=TYPED, font_weight=600, font_size=7.6),
    rule(".entry", left=12, top=8, width=265, align_items="baseline", gap=8, white_space="nowrap"),
    rule(".title", font_family=SLAB, font_weight=900, font_size=19, letter_spacing=-0.2, line_height=1.2),
    rule(".blurb", left=12, top=45, width=172, line_height="11px"),
    rule(".foot", left=0, top=HEIGHT, width=WIDTH, height=FOOT, background="#0b0d08", color="#8aa67c",
         font_family=TYPED, font_size=6.5),
]


@sketch(size=(WIDTH, HEIGHT + FOOT), pixel_ratio=4, capture_at=6, duration=LOOP, tags=("Interfaces/Game",))
def fallout2_charsheet():
    clock = use_time()
    time = computed(lambda: clock() % LOOP)
    visit = computed(lambda: max(index for index, (start, _, _) in enumerate(VISITS) if time() >= start))
    place = computed(lambda: VISITS[visit()][1:])
    entry = computed(lambda: SHEET[place()[0]][place()[1]])
    on_skill = computed(lambda: place()[0] == "skills")
    presses = computed(lambda: sum(press <= time() for press in PRESSES) if time() < CANCEL else 0)
    since = computed(lambda: time() - VISITS[visit()][0])           # how long the cursor has been where it is

    shown = computed(lambda: motion.tween(since(), 0, 1, 0.3, easing=EASED))
    down = computed(lambda: 11 * cursor_row(time()))
    first = min(start for start, where, _ in VISITS if where == "skills")
    fade = computed(lambda: on_skill() * motion.tween(time() - first, 0, 1, 0.2))
    pressed = computed(lambda: sum(motion.decay(time() - press, 0.1) for press in PRESSES if press <= time()))
    drum = computed(lambda: -24 * (SHEET["skillPoints"] - points_spent(time())))
    cancelled = computed(lambda: motion.envelope(time() - CANCEL, 0.25, attack=0.04, release=0.5))

    def skill(index, entry):
        chosen = computed(lambda: place() == ("skills", index))
        value = computed(lambda: f"{entry['value'] + GAIN * presses() * chosen()}%")
        return entry["name"], value, {"tagged": entry.get("tagged", False), "selected": chosen}

    lit = Tree(WIDTH, HEIGHT, stylesheet=STYLESHEET)
    lit.render(box(
        box(classes="cursor", translate_y=down, opacity=fade),
        listed(SKILLS, [skill(*each) for each in enumerate(SHEET["skills"])], pitch=11, inset=(12, 3), value_at=190),
        listed(STATUS, [("Hit Points", SHEET["hitPoints"], {}),
                        *((name, None, {"dead": True}) for name in SHEET["conditions"])],
               pitch=13, inset=(8, 8), value_at=76),
        listed(DERIVED, [(*pair, {}) for pair in SHEET["derived"]], pitch=13, inset=(8, 7), value_at=94),
        listed(LEVEL, [(line, None, {}) for line in SHEET["level"]], pitch=11, inset=(7, 3)),
        [listed(display, [(stat["grade"], None, {})], pitch=19, inset=(4, 0))
         for display, stat in zip(GRADES, SHEET["special"])],
        box([(headed(kind.upper()), [text(entry, classes="flow", height=12) for entry in SHEET[kind]])
             for kind in ("perks", "traits")], left=FOLDER[0] + 10, top=FOLDER[1] + 4, width=276),
        classes="whole lit"))
    glass = windows()
    tubes = shader(TUBE, lit, stack(lit).blurred(1), stack(lit).blurred(4), glass, stack(glass).blurred(2.5))

    def figure(pen: Graphics):
        """The figure in the pose the entry asks for, every line of it drawn at once from its beginning."""
        drawn = motion.tween(since(), 0, 1, 0.7, easing="quad-in-out")
        pen.no_fill()
        pen.stroke(INK)
        pen.stroke_width(1.1)
        pen.stroke_linecap("round")
        pen.stroke_linejoin("round")
        for line in FIGURES[entry().get("figure", "thumbs")].subpaths():
            pen.stroke_dasharray((line.length() * drawn, line.length() + 1))
            pen.path(line)

    aside = computed(lambda: entry()["formula"] if on_skill() else f"{entry()['value']} · {entry()['grade']}")
    return box(
        image(metal(heights(), lettering(), glass), width=WIDTH, height=HEIGHT),
        [counter(window, *(-24 * digit for digit in divmod(stat["value"], 10)))
         for window, stat in zip(COUNTERS, SHEET["special"])],
        counter(COUNTERS[-1], 0, drum),
        image(tubes, width=WIDTH, height=HEIGHT),
        box(classes="chosen", top=computed(lambda: 34 if on_skill() else 34 + PITCH * place()[1]),
            opacity=computed(lambda: 0 if on_skill() else shown())),
        slider(down, fade, pressed),
        box(image(shader(PARCHMENT), classes="whole", filter="drop-shadow(1.5px 2px 3px #000000d0)"),
            box(row(text(computed(lambda: entry()["name"]), classes="flow title"),
                    text(aside, classes="flow", font_size=8.4), classes="entry"),
                box(left=12, top=33, width=265, height=2, background=INK),
                text(computed(lambda: entry()["blurb"]), classes="blurb"),
                canvas(figure, left=180, top=40, width=100, height=132),
                classes="whole", opacity=shown, mix_blend_mode="multiply"),
            classes="card"),
        [box(classes="lamp", left=x) for x in BUTTONS.values()],
        box(classes="glare", opacity=cancelled),
        box(text("FALLOUT 2 · THE CHARACTER SHEET", left=14, top=8, font_family=SLAB, font_size=10.5,
                 letter_spacing=0.7, color="#c8a450"),
            text("Black Isle Studios, 1998 · 640×480 in indexed colour, rebuilt as steel, glass and paper", left=14,
                 top=24),
            classes="foot"),
        stylesheet=STYLESHEET, background="#050604")
