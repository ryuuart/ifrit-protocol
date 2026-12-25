"""Paint that follows the type: an ink laid over a passage from its first cap top to its last baseline.

An ink's unit square is stretched over what it paints, across the widest
line and from the top of the first line's capitals to the baseline of the
last. So a chrome horizon crosses a wordmark's capitals at every size, the
same ramp spreads thin down a paragraph, and the top of a long run shows
only the top slice of its field. The square is ruled over the wordmarks, and
an ink stands bare beside each passage it paints, as high as what is seen of
the passage. Eight inks are then proved, bare, on a display word and on body
type at once, those with a pale part on a dark field and the rest on a light one.
Nothing moves.

EDIT THESE FIRST
  INKS — the eight inks, shown as they are written, and the field each stands on.
  MOMENT — the second every field is held at.
  SHOWN  — how many lines of the long run its window shows. The run itself stands at the end of the file.
"""

from typing import Any, NamedTuple

from sigil import Gradient, kit, sketch
from sigil.compositor import shader
from sigil.elements import Tree, box, canvas, rule, text
from sigil.text import hyphenate, layout

MOMENT = 6.4
SHOWN = 14

# A field is `ink(at, aspect, time, drift)`: a colour at a place in the unit square, over a passage `aspect` times as
# wide as it is high. The drift is a slow figure the fields sway along.
FIELD = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let at = (uv * frame.resolution / frame.pixel_ratio - params.origin) / params.extent;
    let drift = vec2(sin(params.time * 0.83), cos(params.time * 0.61));
    return vec4(clamp(ink(at, params.extent.x / params.extent.y, params.time, drift), vec3(0.0), vec3(1.0)), 1.0);
}
"""

# Blue deepening down the passage, bent by two waves, under fine bright caustics where they cross.
WATER = """
fn ink(at: vec2<f32>, aspect: f32, time: f32, drift: vec2<f32>) -> vec3<f32> {
    let bent = at + 0.035 * vec2(sin(at.y * 18.0 - time * 2.1 + drift.x), cos(at.x * 15.0 + time * 1.6 + drift.y));
    let blue = mix(vec3(0.015, 0.10, 0.30), vec3(0.02, 0.42, 0.68), smoothstep(-0.05, 0.72, bent.y));
    let color = mix(blue, vec3(0.08, 0.82, 0.80), 0.30 + 0.22 * sin(bent.x * 8.0 - time * 0.7));
    let crossing = sin((bent.x + bent.y) * 34.0 + time * 2.0) * cos((bent.x - bent.y) * 27.0 - time * 1.4);
    return color + vec3(0.30, 0.48, 0.40) * pow(max(0.0, crossing), 7.0);
}
"""

# Four colour regions meeting across the passage, with a violet bloom inside.
MESH = """
fn ink(at: vec2<f32>, aspect: f32, time: f32, drift: vec2<f32>) -> vec3<f32> {
    var bent = at;
    bent.x += (bent.y - 0.5) * 0.11 * drift.x + bent.y * (1.0 - bent.y) * 0.08 * drift.y;
    bent.y += (bent.x - 0.5) * 0.09 * drift.y - bent.x * (1.0 - bent.x) * 0.06 * drift.x;
    let across = smoothstep(-0.12, 1.12, bent.x);
    let top = mix(vec3(0.96, 0.20, 0.42), vec3(0.98, 0.67, 0.18), across);
    let bottom = mix(vec3(0.27, 0.12, 0.70), vec3(0.02, 0.78, 0.76), across);
    let bloom = 1.0 - smoothstep(0.0, 0.62, length(bent - vec2(0.52 + 0.18 * drift.x, 0.48 + 0.16 * drift.y)));
    return mix(mix(top, bottom, smoothstep(-0.12, 1.12, bent.y)), vec3(0.53, 0.30, 0.94), bloom * 0.34);
}
"""

# Points of light over a base, one at most in each square cell, a cell 22/70 of the passage's height.
SPARKLE = """
fn chance(cell: vec2<f32>, salt: f32) -> f32 {
    return fract(sin(dot(cell + salt, vec2(41.3, 289.1))) * 43758.5453123);
}
fn ink(at: vec2<f32>, aspect: f32, time: f32, drift: vec2<f32>) -> vec3<f32> {
    let lattice = at * vec2(aspect, 1.0) * 70.0 / 22.0 + vec2(time * 3.0, time * 1.3) / 22.0;
    let cell = floor(lattice);
    let reach = length(fract(lattice) - 0.5 - 0.7 * (vec2(chance(cell, 0.0), chance(cell, 41.0)) - 0.5));
    let radius = mix(0.035, 0.14, chance(cell, 11.0));
    let bright = chance(cell, 19.0);
    let rate = mix(1.1, 3.6, chance(cell, 5.0)) + drift.x * 0.15;
    let twinkle = smoothstep(0.0, 1.0, 0.5 + 0.5 * sin(time * rate + chance(cell, 27.0) * 6.2831853));
    let light = 1.0 - smoothstep(0.0, radius, reach) + 0.30 * (1.0 - smoothstep(0.0, radius * 5.5, reach));
    let shown = light * mix(0.6, 2.2, bright) * twinkle * step(0.6, chance(cell, 3.0));
    return params.base.rgb + mix(vec3(0.80, 0.88, 1.0), vec3(1.0, 0.92, 0.75), bright) * clamp(shown, 0.0, 1.0);
}
"""

# Point stars in five layers, the far ones finer and dimmer, over a haze of violet and teal.
STARS = """
fn scatter(cell: vec2<f32>, salt: f32) -> f32 {
    var landing = fract(dot(cell, vec2(0.7548776662, 0.5698402910)) + salt * 0.6180339887);
    landing = fract(landing * (landing * 173.31 + 47.13));
    return fract(landing * (landing * 211.79 + 13.97));
}
fn ink(at: vec2<f32>, aspect: f32, time: f32, drift: vec2<f32>) -> vec3<f32> {
    let place = at * vec2(aspect, 1.0);
    var light = vec3(0.0);
    for (var layer = 0; layer < 5; layer++) {
        let near = f32(layer + 1) / 5.0;
        let salt = f32(layer) * 8.0;
        let slide = near * (time * vec2(0.04, 0.006) + drift * 0.05) + salt * vec2(1.3, 0.7);
        let lattice = (place + slide) * mix(30.0, 6.0, near);
        let cell = floor(lattice);
        let seat = 0.5 * (vec2(scatter(cell, salt + 1.0), scatter(cell, salt + 2.0)) - 0.5);
        let reach = length(fract(lattice) - 0.5 - seat);
        let radius = mix(0.035, 0.09, scatter(cell, salt + 3.0));
        let glow = 1.0 - smoothstep(0.0, 0.25, reach);
        let strength = mix(0.25, 1.0, near * near) * mix(0.6, 1.8, scatter(cell, salt + 4.0));
        let twinkle = 0.78 + 0.22 * sin(time * mix(1.3, 3.9, scatter(cell, salt + 5.0))
                                        + scatter(cell, salt + 6.0) * 6.2831853);
        let tint = mix(vec3(0.66, 0.78, 1.0), vec3(1.0, 0.84, 0.64), scatter(cell, salt + 7.0));
        light += tint * (exp(-reach * reach / (radius * radius)) + glow * glow * 0.22) * strength * twinkle
                 * step(mix(0.6, 0.67, near), scatter(cell, salt));
    }
    let swayed = place + drift * 0.04;
    let violet = 0.5 + 0.5 * sin(swayed.x * 2.9 + sin(swayed.y * 2.1 + 1.3) * 1.6);
    let teal = 0.5 + 0.5 * sin(swayed.y * 3.7 - swayed.x * 1.4 + 2.2);
    return vec3(0.10, 0.10, 0.24) + vec3(0.34, 0.12, 0.40) * violet * violet + vec3(0.02, 0.24, 0.26) * teal * teal
           + light;
}
"""

# A sky deepening toward the top under one layer of cloud, lit from above and to one side.
CLOUDS = """
fn corner(cell: vec2<f32>) -> f32 {
    var landing = fract(dot(cell, vec2(0.5698402910, 0.7548776662)) + 0.31);
    landing = fract(landing * (landing * 157.37 + 61.19));
    return fract(landing * (landing * 229.43 + 17.71));
}
fn noise(at: vec2<f32>) -> f32 {
    let cell = floor(at);
    let within = fract(at);
    let ease = within * within * within * (within * (within * 6.0 - 15.0) + 10.0);
    return mix(mix(corner(cell), corner(cell + vec2(1.0, 0.0)), ease.x),
               mix(corner(cell + vec2(0.0, 1.0)), corner(cell + vec2(1.0, 1.0)), ease.x), ease.y);
}
fn octaves(place: vec2<f32>) -> f32 {
    var at = place;
    var total = 0.0;
    var strength = 0.5;
    for (var octave = 0; octave < 5; octave++) {
        total += strength * noise(at);
        at = vec2(cos(0.5) * at.x - sin(0.5) * at.y, sin(0.5) * at.x + cos(0.5) * at.y) * 2.07 + vec2(4.3, 1.9);
        strength *= 0.5;
    }
    return total;
}
fn ink(at: vec2<f32>, aspect: f32, time: f32, drift: vec2<f32>) -> vec3<f32> {
    let place = at * vec2(aspect, 1.0) * 2.5 + time * vec2(0.06, 0.01) + drift * 0.12;
    let billowed = place + 1.1 * (vec2(octaves(place * 0.7 + 3.1), octaves(place * 0.7 + 8.7)) - 0.5);
    let density = octaves(billowed);
    let lit = clamp(0.62 + (density - octaves(billowed + vec2(0.05, -0.09))) * 5.0, 0.0, 1.0);
    let shade = lit * mix(1.0, 0.78, smoothstep(0.47, 0.71, density));
    let sky = mix(vec3(0.13, 0.32, 0.66), vec3(0.60, 0.78, 0.94), smoothstep(0.0, 1.0, at.y));
    return mix(sky, mix(vec3(0.46, 0.52, 0.64), vec3(1.0, 0.98, 0.94), shade), smoothstep(0.41, 0.57, density));
}
"""

# Down a round tunnel: bright rings with dark gaps between, cut by seams that twist along the wall.
TUNNEL = """
fn ink(at: vec2<f32>, aspect: f32, time: f32, drift: vec2<f32>) -> vec3<f32> {
    let from_centre = (at - 0.5) * vec2(aspect, 1.0) - drift * 0.07;
    let away = max(length(from_centre), 0.001);
    let depth = 0.8 / away;
    let travelled = depth + time * 0.8;
    let ring = smoothstep(0.2, 0.8, 0.5 + 0.5 * cos(travelled * 6.2831853));
    let twisted = atan2(from_centre.y, from_centre.x) / 6.2831853 * 9.0 + depth * 0.9 + drift.x * 0.4;
    let seam = smoothstep(0.82, 1.0, abs(fract(twisted) - 0.5) * 2.0);
    let wall = mix(0.4, ring * (1.0 - 0.75 * seam), smoothstep(0.08, 0.22, away));
    let hue = mix(vec3(0.10, 0.55, 1.0), vec3(0.95, 0.30, 0.85), 0.5 + 0.5 * sin(floor(travelled) * 1.9));
    return hue * wall * mix(0.12, 1.25, smoothstep(0.0, 0.5, away)) + vec3(0.85, 0.75, 1.0) * exp(-away * 14.0) * 0.7
           + vec3(0.02, 0.025, 0.06);
}
"""

# A folded sheet of silver reflecting a studio: a ceiling, a bright strip along a dark horizon, and a lit floor.
SILVER = """
fn ink(at: vec2<f32>, aspect: f32, time: f32, drift: vec2<f32>) -> vec3<f32> {
    let lean = normalize(vec3(sin(at.x * 6.0 + at.y * 2.0) * 0.4176, sin(at.y * 7.0 - at.x * 2.0) * 0.58, 1.0));
    let seen = at - vec2(lean.x, -lean.y) * 0.16;
    let ceiling = mix(vec3(0.86, 0.88, 0.92), vec3(0.16, 0.20, 0.26), smoothstep(0.05, 0.50, seen.y));
    let ground = mix(vec3(0.22, 0.26, 0.32), vec3(0.84, 0.88, 0.93), smoothstep(0.54, 0.98, seen.y));
    let strip = (seen.y - 0.52) / 0.018;
    let panels = smoothstep(0.3, 0.9, 0.5 + 0.5 * cos(seen.x * 18.85 + 0.6));
    let studio = (select(ground, ceiling, seen.y < 0.52) + vec3(0.55, 0.60, 0.66) * exp(-strip * strip))
                 * (0.90 + 0.10 * panels);
    return mix(studio, vec3(0.74, 0.78, 0.84), 0.16);
}
"""

# Sky over a hard horizon over sand.
SUNSET = [("#eaf6ff", 0), ("#9ccff3", 0.12), ("#3c7fc0", 0.35), ("#0b2a52", 0.495),
          ("#7a4a1a", 0.505), ("#b98a46", 0.62), ("#e8ce9a", 0.82), ("#fdf6e3", 1)]


def field(program, **uniforms):
    """An ink that is a program over the unit square, held at the moment."""
    return lambda x, y, width, height: shader(FIELD + program, origin=(x, y), extent=(width, height), time=MOMENT,
                                              **uniforms)


def ramp(stops):
    """An ink that is a ramp down the unit square."""
    return lambda x, y, width, height: Gradient.linear(0, y, 0, y + height, stops)


# What each ink is called, the call that makes it, what it does to type, and whether its field is dark.
INKS = [
    ("Water", lambda: field(WATER), "Fine highlights in a blue field; at body size they read as grain.", False),
    ("Stars", lambda: field(STARS), "Layers of point stars over a violet haze; small type keeps its colour.", False),
    ("Tunnel", lambda: field(TUNNEL), "A high-contrast field; its bright rings break up whole words.", False),
    ("Mesh", lambda: field(MESH), "Four colour regions, crossed by the word and by the column alike.", True),
    ("Sparkle over a base", lambda: field(SPARKLE, base="#5a74ad"),
     "Points of light across the word. Each is cut off at the edge of a cell of its own.", True),
    ("Clouds", lambda: field(CLOUDS), "Broad, soft changes of value that hold an even grey.", True),
    ("Sunset chrome", lambda: ramp(SUNSET), "A hard horizon at half cap height; a column takes one band of it.", True),
    ("Silver chrome", lambda: field(SILVER), "Folded silver reflects a studio across the shaped text.", True),
]

PARAGRAPH = """\
A word is read by its outline; a page by its overall texture. The same ramp that crosses four capitals now crosses an \
entire column. Every line receives a small part of the field, and a crop shows only a fraction of its full extent."""
PROOF = """\
Small type makes a field visible as texture. Eight inks share the same words, face, measure and size; only the paint \
differs, and what each one does to a column of body type is what this proof is for."""

BOOK = "'Hoefler Text', Baskerville, serif"
GROTESQUE = "'Avenir Next', 'Helvetica Neue', 'Arial Black', sans-serif"

STYLESHEET = [kit.STYLESHEET, rule(".title.long", font_size=58), rule(".well", padding=20), rule(".listing", font_size=12)]


class Passage(NamedTuple):
    """Words laid out in lines, how high their capitals are, and the box an ink's unit square is stretched over."""

    setting: Any
    capital: float
    square: tuple[float, float, float, float]


def passage(**setting) -> Passage:
    """Words set in a face, with the box from their first cap top to their last baseline, across their widest line."""
    face = {name: setting[name] for name in ("font_family", "font_size", "font_weight") if name in setting}
    *_, capital = layout("H", **face).outline().bounds()
    setting = layout(**setting)
    lines = setting.lines
    left, right = min(line.left for line in lines), max(line.left + line.width for line in lines)
    top = lines[0].baseline - capital
    bottom = lines[-1].baseline
    return Passage(setting, capital, (left, top, right - left, bottom - top))


def wordmark(size):
    return passage(text="SIGIL", font_family=GROTESQUE, font_weight=800, font_size=size, letter_spacing=size * 0.025)


def body(words, size, width):
    """How running text is set: a book face, justified with hyphens."""
    return passage(text=hyphenate(words), font_family=BOOK, font_size=size, width=width, line_height=1.32,
                   text_indent="1.6em each-line", text_align="justify", text_wrap="pretty")


def bare(pen, ink, *square):
    """An ink by itself, over the whole of its unit square."""
    pen.no_stroke()
    pen.fill(ink(*square))
    pen.rect(*square)


def inked(pen, ink, words, x, y):
    """A passage in an ink, its unit square's left edge at ``x`` and its first cap top at ``y``."""
    left, top, width, height = words.square
    pen.no_stroke()
    pen.fill(ink(x, y, width, height))
    pen.text_align("left", "top")
    pen.text(words.setting, x - left, y - top)


def said(pen, words, x, y, color, align="left"):
    """A small line of words on a baseline."""
    pen.no_stroke()
    pen.fill(color)
    pen.text_style(kit.SANS, 11)
    pen.text_align(align, "alphabetic")
    pen.text(words, x, y)


def ruled(pen, x, end, top, height):
    """The top and the foot of a unit square, ruled across in the accent."""
    pen.stroke(kit.DARK.warm)
    pen.stroke_width(1)
    for y in (top, top + height):
        pen.line(x, y, end, y)


def four_sizes(pen):
    """One ramp bare, and in the wordmark at four sizes, with the top and the foot of its unit square ruled over each."""
    ink, start, large = ramp(SUNSET), 84, wordmark(200)
    top, height = 14, large.capital
    ruled(pen, start - 18, pen.width, top, height)
    pen.stroke(kit.DARK.sky)
    pen.line(start - 18, top + height / 2, pen.width, top + height / 2)
    bare(pen, ink, 0, top, 24, height)
    inked(pen, ink, large, start, top)
    for share, name in ((0, "cap top"), (0.5, "horizon"), (1, "baseline")):
        color = kit.DARK.ash if share == 0.5 else kit.DARK.warm
        said(pen, f"{share:g}", 33, top + height * share + 4, color)
        said(pen, name, pen.width, top + height * share - 5, color, "right")
    smalls = [(size, wordmark(size)) for size in (28, 48, 72)]
    foot = pen.height - 26
    for place, (size, small) in enumerate(smalls):
        x = start + place * (pen.width - start) / len(smalls)
        ruled(pen, x, x + small.square[2], foot - small.capital, small.capital)
        inked(pen, ink, small, x, foot - small.capital)
        said(pen, f"{size} px, {small.capital:.0f} high", x, foot + 18, kit.DARK.ash)


WORD = passage(text="PAGE", font_family=BOOK, font_size=52)


def page_proof(ink, paragraph, run):
    """One ink across a word, a paragraph, and the top of a run far longer than its window, each beside the ink bare."""
    start = 69

    def beside(words, height, seen=1.0):
        def draw(pen):
            bare(pen, ink, 13, 1, 34, height)
            inked(pen, ink, words, start, 1)
            pen.fill(kit.DARK.warm)
            pen.rect(50, 1, 3, height * seen)
            said(pen, "0", 0, 9, kit.DARK.ash)
            said(pen, "1", 0, height + 1, kit.DARK.ash)

        return draw

    window = run.setting.lines[SHOWN - 1].bottom - run.square[1]
    seen = window / run.square[3]
    parts = [
        ("1", "A word", "52 px", f"{WORD.square[3]:.0f} px high", beside(WORD, WORD.square[3]), WORD.square[3] + 6),
        ("2", "A complete paragraph", "13 px", f"{paragraph.square[3]:.0f} px high",
         beside(paragraph, paragraph.square[3]), paragraph.square[3] + 8),
        ("3", "The top of a long run", "9 px", f"{window:.0f} of {run.square[3]:.0f} px", beside(run, window, seen), window + 2),
    ]
    return kit.well((kit.section(name, box(canvas(draw, height=height), overflow="hidden"), index=index, note=size, code=high,
                                 minor=True, gap=11) for index, name, size, high, draw, height in parts),
                    dark=True, padding=14, gap=18, align_items="stretch")


def ink_proof(ink, dark):
    """One ink bare, then in the display word, whose unit square has the same shape, then in body type."""
    def draw(pen):
        word = wordmark(85)
        _, _, width, height = word.square
        bare(pen, ink, 0, 0, width, height)
        inked(pen, ink, word, 0, height + 12)
        inked(pen, ink, body(PROOF, 10, pen.width), 0, 2 * height + 34)

    return kit.well(draw, dark=dark, height=236, padding=14)


def proofs(inks):
    return kit.comparison(kit.figure(ink_proof(call(), dark), label=name, code=kit.source(call), caption=note)
                          for name, call, note, dark in inks)


@sketch(size=(1200, 1798))
class TextPaints:
    def setup(self):
        paragraph, run = body(PARAGRAPH, 13, 453), body(LONG_RUN, 9, 453)
        # What one line's capitals cross of the unit square stretched over the whole passage.
        shares = [each.capital / each.square[3] for each in (WORD, paragraph, run)]
        self.tree = Tree(*self.context.size, stylesheet=STYLESHEET)
        self.tree.render(kit.stage(
            kit.columns(
                kit.section("The unit square of an ink", kit.well(four_sizes, dark=True, height=330),
                            note="Bare at the left; in red, its top and its foot.", code="ramp(SUNSET)"),
                kit.section("What one line gets of it", kit.numeral(
                    f"{shares[2]:.1%}", font_size=160,
                    caption="of the ink falls on a line of the long run, from cap top to baseline"),
                    kit.table([(kit.tag(index, name), f"{len(each.setting.lines)}", f"{each.square[3]:.0f} px", f"{share:.1%}")
                               for index, (name, each, share) in enumerate(zip(("A word", "A paragraph", "A long run"),
                                                                               (WORD, paragraph, run), shares), 1)],
                              heads=("passage", "lines", "height", "one line"), marked=2),
                    kit.listing("top = lines[0].baseline - capital", "bottom = lines[-1].baseline", marked=("top", "bottom")), gap=14),
                spans=(8, 4)),
            kit.columns(
                kit.section("A hard horizon", page_proof(ramp(SUNSET), paragraph, run),
                            text("The word shows the whole horizon; a paragraph spreads it over its lines; the run's top slice never "
                                 "reaches it.", classes="caption"),
                            note="In red, how much of the ink is seen.", code="ramp(SUNSET)"),
                kit.section("A broad colour field", page_proof(field(MESH), paragraph, run),
                            text("The same four regions cover every run. A long passage samples them far more slowly "
                                 "down the page.", classes="caption"),
                            note="In red, how much of the ink is seen.", code="field(MESH)")),
            kit.section("Eight inks, bare, on a word and on body type", proofs(INKS[:4]), proofs(INKS[4:]),
                        note="An ink with a pale part stands on a dark field, where that reads, and the rest on a light one.", gap=20),
            title="Paint that follows the type",
            subtitle="An ink runs from the first cap top to the last baseline: a horizon follows the size of a word, and a "
                     "column stretches it.",
            footer=f"The programs are held at {MOMENT} s; a ramp has no time. Every ink is stated once and laid over each "
                   "passage's own box.",
        ))

    def draw(self):
        return self.tree


# The long run, set whole: how deep it comes to is the height its ink is stretched over.
LONG_RUN = """\
A page of running text behaves nothing like a single word set large. A word is a shape; a page is a texture. The eye \
reads a word by its outline and a page by its overall grey, and the two ask opposite things of whatever paints them. \
A fill that flatters five capitals across a poster can vanish entirely across four hundred lines of eight-point \
body, because the same gradient that swept from one letter to the next now has a whole column to cross and moves a \
hundredth as fast per glyph. The reverse is just as common: a field of fine noise that reads as texture on a \
headline turns the same body copy into static, since its features are now smaller than the strokes they sit inside. \
Neither failure shows up in a specimen that only ever paints one word.
Printers knew this long before anyone wrote a shader. A forme of type was inked by a roller that had to leave the \
same film on a capital as on a comma, and every trade manual spends its patience on evenness rather than on \
brilliance. Too much ink and the counters fill, the page goes muddy and the descenders bleed into the line beneath; \
too little and the letters break up, the serifs drop out and the reader's eye starts to hunt. The compositor's \
answer was never a clever ink. It was a measured one, applied at a coverage the whole forme could carry, judged by \
holding the sheet at arm's length and squinting until the words dissolved and only the grey remained. That test \
still works, and nothing has replaced it.
Measure is the other half. A line long enough to hold eighteen words is a line the eye can lose its place in on the \
return sweep, and a line short enough to hold four is a line that breaks every phrase in the wrong place and leaves \
the right edge in tatters. Somewhere between sixty and seventy-five characters the two problems trade places, which \
is why so many books of very different centuries and very different faces arrive at nearly the same column. The \
number is not magic; it follows from how far a reader's eye can jump accurately and how much a single fixation takes \
in. Narrow the measure and the leading has to come down with it, or the column turns into a ladder of stripes.
Justification is where a page shows its manners. Setting both edges flush means the difference between the natural \
width of a line and the measure has to be spent somewhere, and the only places to spend it are the word gaps, the \
space between the letters, and the letters themselves. Spend it all on the gaps and a loose line opens holes that \
stack down the column into a river; spend it on the letters and the texture changes weight from line to line, which \
is worse, because the reader feels it without seeing why. A good setting spends a little in each place and asks the \
line breaker to find a set of breaks that keeps the whole paragraph even rather than making each line locally as \
full as it can be.
The grey a page settles at is a real quantity, not a metaphor. It is coverage: the fraction of the column's area \
that carries ink, averaged over an area large enough to include several lines. Type size, leading, measure, \
tracking, the weight of the face and the fit of its sidebearings all move it, and they can be traded against each \
other. A heavier face at a wider leading can reach the same grey as a lighter one set tight, and the two pages will \
read as equally dark from across a room while looking nothing alike up close. Anything laid over the text — a tint, \
a gradient, a field of noise, a photograph — is competing with that grey, and it usually wins.
Painting the glyphs themselves rather than the space behind them is the harder of the two. A background can be as \
busy as it likes so long as it stays far enough from the text in value; the letters keep their own contrast and the \
reader keeps their place. Paint inside the letterforms and every variation in the fill becomes a variation in the \
stroke, and a stroke a fraction of a millimetre wide has no room to carry a gradient at all. What the reader sees \
instead is a change of weight: pale letters look lighter, dark ones look bolder, and a passage that should be one \
voice starts to sound like three.
The mapping matters as much as the fill. If a material's unit square is laid over the whole block of text — from the \
cap top of the first line to the baseline of the last — then a ramp authored to cross the capitals of a wordmark now \
crosses four hundred lines instead, and the first paragraph gets the top three per cent of it. Every line is nearly \
one colour, and that colour drifts so slowly down the page that no reader would ever call it a gradient. Map the \
square to each line instead and the ramp repeats down the column like wallpaper. Map it to each glyph and the page \
turns into confetti. There is no default that is right for all three, which is exactly why a page has to be looked \
at.
Fields that move add a further problem, because a page of text is a great many small apertures onto the same moving \
thing. A ripple travelling across a headline is a legible motion: the word is wide, the wave is wide, and the eye \
follows one crest. The same ripple behind body copy is sampled by ten thousand disconnected strokes, and what the \
reader gets is not a wave but a shimmer — every letter changing value on its own schedule, none of them agreeing, \
the whole column boiling. The fix is never a faster shader. It is a slower wave, or a longer one, or an amplitude \
small enough that the change in value stays under what the eye notices while reading.
There is a threshold, and it is lower than most people expect. A reader will tolerate a good deal of colour \
variation in display type and almost none in a passage they are actually reading, because reading is a motor task as \
much as a visual one and anything that changes between fixations costs a re-fixation. Ten per cent of value swing \
across a paragraph is decoration. Thirty is a distraction. Beyond that the text stops being read and starts being \
looked at, which may well be the intention, but it should be the intention rather than an accident of a fill that \
was never tested at this size.
So a sheet like this one exists to be squinted at. Each panel takes the same passage, sets it in the same face at \
the same size in the same measure, and hands it to one preset paint. Nothing else differs. What the panels show is \
not whether a shader compiles — a test settles that in a millisecond and does — but what each fill does to a page: \
which ones hold their grey, which ones stripe, which ones dissolve into shimmer, and which ones are so dark in their \
lower half that the last lines of the column disappear into the paper.
Some of the answers are predictable and worth having written down anyway. A ramp in unit space is nearly flat here \
by construction, since the square it is mapped through is now the height of the whole block. A field with fine \
features will alias, because the strokes it is drawn inside are a pixel or two wide and the field has no idea. A \
field that is mostly transparent needs something under it, or the text simply is not there. A field with a strong \
dark region will eat whichever paragraph lands in it, and which paragraph that is depends on how long the passage is \
— which means the same paint on a different page is a different paint.
That last point is the one that argues for a page rather than a word. A wordmark's fill is a fixed composition: the \
same five letters, the same proportions, the same result every time it is drawn. A page's fill is a function of the \
text. Add a sentence and every line after it moves; the block grows taller, the unit square stretches, and the band \
of the gradient that was crossing the third paragraph is now crossing the fourth. Nothing in the code changed. A \
specimen that never sets more than a word cannot catch that, and a plate that sets a long passage catches it the \
first time anyone looks.
Paper is a participant, not a backdrop. A dark ground under light letters thickens them optically: the pale strokes \
bleed outward into the surrounding dark, and the same face reads half a weight heavier than it does black on white. \
Printers compensated by choosing a lighter cut for reversed setting, and screens have the same problem for the same \
reason. It matters here because the fills that cross the letters range from near-white to near-black, so a single \
passage can look under-set at the top of a panel and over-inked at the bottom without a single glyph having changed. \
Judging the ink means judging it against the paper it was pulled on, which is why an ink with a pale end to it is \
pulled on a dark ground here, and one that is dark from end to end on a light one.
Leading is the quietest of the controls and the one a fill notices most. The space between the lines is where the \
ground shows through, and a column set tight offers the paint fewer and thinner windows onto the page beneath it \
than the same column set open. Open the leading and the block grows taller, which stretches whatever square the fill \
is mapped through and slows every gradient in it; close it and the block shortens, the gradient quickens, and bands \
that were spread over a page start landing inside single paragraphs. So the leading is not a neutral setting to be \
adjusted after the ink has been chosen. It is part of the composition, and a sheet that varies it while varying the \
paint has learned nothing about either.
What a good result looks like is easy to state and hard to reach: from a step back the panel should read as an even \
grey rectangle with no bands, no rivers and no bright or dark patches, and from close up the fill should still be \
visible as a fill. Those two demands pull against each other, and every preset here resolves the tension \
differently. The most successful are the ones whose variation is large in scale and small in amplitude — a slow \
drift the eye reads as a tint rather than as an image. The least successful are not the ugliest; they are the ones \
that look best on a single word, because that is the specimen everyone reaches for and the one that flatters the \
widest range of mistakes.
None of this can be settled by an assertion. A shader that resolves to a non-null value has proved that it resolves, \
and nothing more; the question of what it does to four hundred lines of eight-point type is a question about a \
picture, and pictures are settled by looking at them and by keeping the one that was looked at, so that the next \
change to any of it has something to be different from. That is what this sheet is: eight pulls, one forme, one ink \
apiece, held at a moment where every moving field has drifted far enough from its start to show what it will do and \
not so far that it has left the interesting part behind."""
