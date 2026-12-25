"""Two Swiss concert posters on one wall: a table of arcs that draws itself, and a collage of film.

Both sheets are 90.5 by 128 cm, in one black ink on white stock, and a unit
on either of them is a millimetre of the printed thing. The left is flat
mass and the right is made of dots.

On the left is the "beethoven" of Josef Müller-Brockmann, 1955, set by
measure. Seven rings round one centre double in width from the inside out, a
quarter of the first apart, and the last of them leaves the sheet. Every arc
begins and ends on a thirty-second of a circle. The type hangs on the axes
of the circle: its columns part at the vertical through the centre and its
first line stands under the horizontal.

On the right is a concert that never was, in the manner Wolfgang Weingart
had with the process camera twenty years later. A loudspeaker and a drum kit,
lit from the left, are photographed through dot screens. The same speaker is
in a coarse film and, a step lower, in one of half the pitch; the drums are
in the finest. Capitals are exposed out of focus beside small type cut flush
to its strip. The hairlines are the circles of the left sheet, about the same
centre: they break into beads where they were screened with a picture and run
white through the black. The three evenings go down the edge as strips
between black bars, and the figure at the foot is a bar of music, one whole,
two halves, four quarters, cut by the edge of the print and cutting into the
drums.

Both have been folded and handled. The ink has cracked along the fold, most
where two masses meet, and is rubbed to the fibre at the corners.

The arcs are drawn at an even pace, each ring in twice the time of the one
inside it, while the films are laid down one after another. Then one fine
film goes on creeping over another, and a slow moiré goes through the tint.

EDIT THESE FIRST
  UNIT, HOLE, GAP — the width of the first ring, and the empty circle and the white line in units of it.
  ARCS — every run of the left sheet: its ring and its two angles.
  FIRST_RING — the seconds the innermost ring takes; every ring outward takes twice as long.
  COARSE, FINE, FINEST — how far a dot of each screen is from the next.
  LEFT to RIGHT, HEAD, FOOT — the verticals of the right sheet, and the head and foot of what is printed on it.
  EVENINGS — its programme: the day, the title, the players, the hour, the works.
"""

from dataclasses import dataclass
from math import atan, atan2, cos, exp, hypot, pi, radians, sin, sqrt, tau
from random import Random

from sigil import Gradient, Graphics, Path, motion, shapes, sketch, use_time
from sigil.compositor import shader, stack
from sigil.elements import Shadow, box, canvas, linear_gradient, radial_gradient, rule, text
from sigil.signals import computed
from sigil.text import layout
from sigil.world import camera, cuboid, cylinder, directional_light, group, lathe, material, plane, scene, sphere

SHEET = 905, 1280                               # millimetres
SCALE = 1080 / SHEET[1]
WALL = 1760, 1200
HANGS = 84, WALL[0] - 84 - SHEET[0] * SCALE     # the left edge of each sheet
TOP = 44
ROUNDING = 2.5, 5, 3, 4                         # millimetres worn off the corners of a sheet, from its head's left

GROTESK = "Akzidenz-Grotesk Next, Helvetica"    # the letter of both sheets, and what stands in for it elsewhere

# The left sheet.
STOCK, INK = "#eaeae4", "#11191c"
CENTER = 0.2698 * SHEET[0], 0.7156 * SHEET[1]
UNIT, HOLE, GAP = 0.0134 * SHEET[0], 26, 0.25
FIRST_RING, BLANK = 0.12, 0.15                  # seconds, the second of them of bare paper before it begins
ARCS = [                                        # ring, and two angles in degrees counter-clockwise from the right
    (0, -33.75, 22.50),
    (0, -146.25, -135.00),
    (1, -22.50, 45.00),
    (1, -157.50, -90.00),
    (2, 0.00, 78.75),
    (2, -135.00, -45.00),
    (3, -157.50, 90.00),
    (4, -157.50, 45.00),
    (5, -157.50, 101.25),
    (6, 45.00, 67.50),
]
TITLE = "beethoven"
IMPRINT = [                                     # groups half a line apart, of lines that hang under one another
    [("tonhalle", "grosser saal"), ("", "dienstag, den 22. februar 1955,"), ("", "20.15 uhr"),
     ("", "4. extrakonzert"), ("", "der tonhalle-gesellschaft")],
    [("leitung", "carl schuricht"), ("solist", "wolfgang schneiderhan")],
    [("beethoven", "ouverture zu «coriolan», op. 62"), ("", "violinkonzert in d-dur, op. 61"),
     ("", "siebente sinfonie in a-dur, op. 92")],
    [("vorverkauf", "tonhalle-kasse, hug, jecklin,"), ("", "kuoni"), ("", "karten zu fr. 3.50 bis 9.50")],
]
LEADING = 0.0125 * SHEET[1]

# The right sheet. Every film, step and line of type begins or ends on one of the verticals.
PAPER, BLACK = "#eae7e3", "#1d1c1b"
LEFT, LINES, THIRD, JOIN = 34, 117, 301, 418    # the margin, where lines begin, a step, where the two films meet
STEP, COLUMN, ENDS, RIGHT = 543, 680, 751, 868  # a step, where the evenings begin, where lines end, the margin
HEAD, FOOT = 24, 1242
COARSE, FINE, FINEST = 5.6, 2.8, 2.0
SPEAKER = 418, 690                              # its middle
EVENINGS = [
    ("Dienstag, 18. Oktober", "Puls", "Percussion-Ensemble", "19.30 Uhr",
     ["Varèse: Ionisation", "Cage: First Construction", "Xenakis: Persephassa"]),
    ("Mittwoch, 19. Oktober", "Raum", "Kammerorchester", "20.00 Uhr",
     ["Webern: Symphonie op. 21", "Strawinsky: Dumbarton Oaks", "Ives: The Unanswered Question"]),
    ("Donnerstag, 20. Oktober", "Zeit", "Elektronisches Studio", "18.00 Uhr",
     ["Stockhausen: Studie II", "Ligeti: Artikulation", "Berio: Thema"]),
]

# The black that comes in from the head and the right.
MASS = Path.polygon([(THIRD, HEAD), (RIGHT, HEAD), (RIGHT, 1066), (ENDS, 1066), (ENDS, 1010), (COLUMN, 1010),
                     (COLUMN, 500), (ENDS, 500), (ENDS, 274), (STEP, 274), (STEP, 232), (LINES, 232),
                     (LINES, HEAD + THIRD - LINES)])

# Ink wherever the tone at a point is darker than the screen there: dots that swell, join at their corners into
# chains, and close to pinholes. An edge in the picture cuts through a dot, as it does under a contact screen.
FILM = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let p = uv * frame.resolution / frame.pixel_ratio;
    let q = vec2<f32>(p.x - p.y, p.x + p.y) * 0.70710678 / params.pitch;
    let source = sample(input0, uv);
    let light = dot(source.rgb, vec3<f32>(0.2126, 0.7152, 0.0722)) + 1.0 - source.a;
    let ink = clamp((params.white - light) / (params.white - params.black), 0.0, 1.0);
    let spot = 0.5 - 0.25 * (1.15 * cos(6.2831853 * q.x) + 0.85 * cos(6.2831853 * q.y));
    let soft = 0.9 / (params.pitch * frame.pixel_ratio);
    return params.ink * smoothstep(-soft, soft, spot - 1.0 + ink * (1.0 + 2.0 * soft) - soft);
}
"""

STYLESHEET = [
    rule(":root", color=BLACK, background=[
        radial_gradient("#ffffff70", "#ffffff00", at=(420, 120)),
        linear_gradient("to bottom right", "#dcdcd8", "#c6c6c2")]),
    rule(".place", position="absolute"),
    rule(".sheet", position="absolute", width=SHEET[0], height=SHEET[1], overflow="hidden",
         border_radius=ROUNDING),
    rule(".caption", position="absolute", font_family=GROTESK, font_size=11, letter_spacing=0.1, color="#3d3f3e",
         white_space="pre"),
]


# ---- type, set by its ink -------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Face:
    """A cutting of a grotesque, and the space between its letters in ems."""

    family: str
    weight: int
    spacing: float


BOOK = Face(GROTESK, 500, 0.012)
HEAVY = Face(GROTESK, 700, 0)


def lettering(words: str, face: Face, baseline: float, *, left: float | None = None, right: float | None = None,
              size: float | None = None) -> tuple[Path, float]:
    """Words as an outline whose ink, and not whose box, stands on the lines it is given, and the size of them.

    Between a `left` and a `right` with no `size` they are as large as fills it.
    """
    words = words.replace(", ", ",\u2009").replace(". ", ".\u2009")
    outline = layout(words, font_family=face.family, font_size=100, font_weight=face.weight,
                     letter_spacing=100 * face.spacing)
    shape, base = outline.outline(), outline.baseline
    x, _, width, _ = shape.bounds()
    if size is None:
        size = 100 * (right - left) / width
    scale = size / 100
    start = left - x * scale if left is not None else right - (x + width) * scale
    return shape.transformed((scale, 0, 0, scale, start, baseline - base * scale)), size


def set_type(pen: Graphics, ink: str, words: str, face: Face, baseline: float, **place) -> Path:
    """Prints a line and answers its outline."""
    shape, _ = lettering(words, face, baseline, **place)
    pen.no_stroke()
    pen.fill(ink)
    pen.path(shape)
    return shape


def set_sideways(pen: Graphics, ink: str, words: str, face: Face, x: float, foot: float, **place):
    """A line that reads from the bottom to the top, its baseline at `x`, the `right` of it so far over its `foot`."""
    with pen.state():
        pen.translate(x, foot)
        pen.rotate(-pi / 2)
        set_type(pen, ink, words, face, 0, left=0, **place)


# ---- ink and paper --------------------------------------------------------------------------------------------------

def print_marks(stock: str, seed: int, count: int):
    """What a large solid shows of the press, in the colour of the stock, so that it is seen on the ink alone.

    They are hickeys, where dust on the blanket kept the ink off.
    """
    def draw(pen: Graphics):
        chance = Random(seed)
        pen.no_stroke()
        for _ in range(count):
            x, y = chance.uniform(0, SHEET[0]), chance.uniform(0, SHEET[1])
            size, drawn_out = chance.uniform(0.5, 1.2), chance.choice((1, 1, 1.4, 3.5))
            with pen.layer(opacity=chance.uniform(0.18, 0.5)):
                pen.fill(stock)
                pen.ellipse(x, y, size * drawn_out, size * chance.uniform(0.6, 1))
                if drawn_out == 1 and size > 0.9:           # the speck that made it took ink of its own
                    pen.fill(INK)
                    pen.circle(x, y, size * 0.4)

    return drawn(draw)


def solid_ink(ink: str, thinner: str):
    """A large solid, which the rollers gave a little less ink on one side than on the other."""
    return Gradient.linear(0, 0, *SHEET, [(ink, 0), (thinner, 1)])


def film(pitch: float, focus: float = 0.25, white: float = 0.84, black: float = 0.1):
    """The filter that prints what an element shows through a dot screen, `focus` dots out of focus."""
    return lambda drawing: shader(FILM, stack(drawing).blurred(focus * pitch), ink=BLACK, pitch=pitch, white=white,
                                  black=black)


def cracks(chance: Random, length: float, strained: list[float]) -> list[list[tuple[float, float]]]:
    """Where the ink broke along a crease, as slivers about a line so long.

    They gather at its ends and where it was `strained`, and leave long
    stretches whole.
    """
    slivers, at = [], 0.0
    while at < length:
        strain = min(1.0, 0.05 + sum(exp(-((at - place) / 18) ** 2) for place in (0, *strained, length)))
        if chance.random() < strain:
            long = 0.8 + chance.expovariate(1 / (1 + 5 * strain))
            thick, off = 0.18 + strain * chance.expovariate(1 / 0.9), chance.gauss(0, 0.5 * strain)
            steps = 2 + int(long / 0.6)
            rims = [[(at + long * step / steps, off + side * thick * chance.uniform(0.1, 0.8) * sin(pi * step / steps))
                     for step in range(steps + 1)] for side in (-1, 1)]
            slivers.append(rims[0] + rims[1][::-1])
            at += long
        at += chance.expovariate(1 / (1 + 9 * (1 - strain)))
    return slivers


def rubbed(chance: Random, corner: int, reach: float) -> tuple[Path, Path]:
    """The fibre laid bare round a corner, counted clockwise from the head's left, and the thinner ink about it."""
    turn = ROUNDING[corner] * pi / 4
    x, y = (corner in (1, 2)) * SHEET[0], (corner in (2, 3)) * SHEET[1]
    across, down = 1 if x == 0 else -1, 1 if y == 0 else -1

    def inward(along: float, depth: float) -> tuple[float, float]:
        """A point so deep in the sheet from its rim, so far `along` it from the middle of the corner."""
        angle = min(max((along + turn) / (2 * turn), 0), 1) * pi / 2
        radius = ROUNDING[corner]
        left = max(radius - depth, 0)
        return (x + across * (radius - left * sin(angle) + max(0, -along - turn)),
                y + down * (radius - left * cos(angle) + max(0, along - turn)))

    rim, bare, thin, coarse, fibre = [], [], [], 0.0, 0.0
    for step in range(int(-2 * reach), int(2 * reach) + 1):
        along = step / 2
        coarse, fibre = 0.93 * coarse + chance.gauss(0, 0.37), 0.4 * fibre + chance.gauss(0, 0.5)
        worn = exp(-abs(along) / (reach / 4))
        rim.append(inward(along, -1))
        bare.append(inward(along, max(0, 0.1 + (1.1 + coarse + 0.5 * fibre) * 1.5 * worn)))
        thin.append(inward(along, max(0, 0.3 + (1.9 + coarse + fibre) * 2.4 * worn)))
    return Path.polygon(rim + bare[::-1]), Path.polygon(rim + thin[::-1])


def handled(stock: str, seed: int, fold: float, strained: list[float], corners: dict[int, float],
            ear: tuple[float, float] | None = None):
    """What hands did to a sheet: a fold across it, rubbed `corners` and how far each is, and one bent at the foot.

    The ink has cracked off the fold, most of all where it was `strained`,
    and light and shade part along it on the bare paper.
    """
    chance = Random(seed)
    width, height = SHEET
    waves = [(chance.uniform(0.4, 0.9), tau / chance.uniform(70, 420), chance.uniform(0, tau)) for _ in range(4)]

    def creased(x: float) -> float:
        return fold + sum(deep * sin(x * often + begin) for deep, often, begin in waves)

    broken = [[(x, creased(x) + off) for x, off in sliver] for sliver in cracks(chance, width, strained)]
    if ear:
        long = hypot(*ear)
        over, up = ear[0] / long, ear[1] / long
        broken += [[(width - ear[0] + over * at + up * off, height - up * at + over * off) for at, off in sliver]
                   for sliver in cracks(chance, long, [])]
    worn = [rubbed(chance, corner, reach) for corner, reach in corners.items()]
    crease = [(5 * step, creased(5 * step)) for step in range(int(width / 5) + 1)]

    def draw(pen: Graphics):
        pen.no_stroke()
        for away, shade in ((26, "#00000014"), (-7, "#ffffff10")):
            pen.fill(Gradient.linear(0, fold, 0, fold + away, [(shade, 0), (shade[:7] + "00", 1)]))
            pen.polygon([*crease, (width, fold + away), (0, fold + away)])
        if ear:
            pen.fill(Gradient.linear(width - ear[0] * 0.5, height - ear[1] * 0.5, width, height,
                                     [("#ffffff38", 0), ("#ffffff14", 0.5), ("#00000030", 1)]))
            pen.polygon([(width - ear[0], height), (width, height - ear[1]), (width, height)])
        for _, thin in worn:
            with pen.layer(opacity=0.12, blur=0.5):
                pen.fill("#3a372f")
                pen.path(thin)
            with pen.layer(opacity=0.35):
                pen.fill(stock)
                pen.path(thin)
        pen.fill(stock)
        for bare, _ in worn:
            pen.path(bare)
        pen.path(Path.polygons(broken))
    return drawn(draw)


# ---- 1955 -----------------------------------------------------------------------------------------------------------

def ring_edges(ring: int) -> tuple[float, float]:
    """The inner and the outer radius of a ring: each is twice as wide as the last, and a white line parts them."""
    inner = HOLE + (2 ** ring - 1) + GAP * ring
    return inner * UNIT, (inner + 2 ** ring) * UNIT


def white_line(ring: int) -> float:
    """The radius of the middle of the white line inside a ring."""
    return ring_edges(ring)[0] - GAP * UNIT / 2


def arc_poster(time):
    """The measured arcs, and the imprint in two columns that meet at the vertical through their centre."""
    still = BLANK + FIRST_RING * 2 ** ARCS[-1][0]
    shown = computed(lambda: min(time(), still))
    x, y = CENTER
    fold = 0.952 * SHEET[1]

    def arcs(pen: Graphics):
        pen.no_stroke()
        pen.fill(solid_ink(INK, "#182124"))
        for ring, start, end in ARCS:
            drawn = motion.tween(shown(), 0, end - start, duration=FIRST_RING * 2 ** ring, delay=BLANK, easing="linear")
            if drawn:
                inner, outer = ring_edges(ring)
                pen.path(shapes.sector(x=x, y=y, radius=outer, inner_radius=inner / outer,
                                       start=radians(-end), end=radians(drawn - end)))

    def imprint(pen: Graphics):
        labels = x - 0.0105 * SHEET[0]
        _, size = lettering(TITLE, BOOK, 0, left=labels - 0.2094 * SHEET[0], right=labels)
        set_type(pen, INK, TITLE, BOOK, 0.6555 * SHEET[1], right=labels, size=size)
        size /= 3
        baseline = y + 0.0072 * SHEET[1]
        for lines in IMPRINT:
            for label, entry in lines:
                if label:
                    set_type(pen, INK, label, BOOK, baseline, right=labels, size=size)
                set_type(pen, INK, entry, BOOK, baseline, left=x, size=size)
                baseline += LEADING
            baseline += LEADING / 2
        set_sideways(pen, STOCK, "nach josef müller-brockmann 1955   gezeichnet in sigil", BOOK, 0.9525 * SHEET[0],
                     0.895 * SHEET[1], size=6.4)

    return [canvas(arcs, classes="place", inset=0), print_marks(STOCK, 5, 46), drawn(imprint),
            handled(STOCK, 3, fold, [x + side * sqrt(white_line(ring) ** 2 - (fold - y) ** 2)
                                     for ring in (4, 5) for side in (-1, 1)], {0: 40, 1: 90, 2: 60, 3: 80}, (44, 37))]


# ---- 1977 -----------------------------------------------------------------------------------------------------------

def grey(value: float, roughness: float = 0.5, **more):
    return material((value, value, value), roughness=roughness, **more)


FACING = pi / 2, 0, 0                           # what stands along y, turned to face the camera


def speaker():
    """A loudspeaker in its rack, a tenth of a metre to the unit, about its own middle."""
    roll = [(2.3 - 0.42 * step / 10, 0.1 + 0.26 * sin(pi * step / 10)) for step in range(11)]
    cone = [(1.88 - 1.2 * share, 0.1 - 0.78 * share ** 0.85 + 0.05 * cos(12 * pi * share))
            for share in (step / 48 for step in range(49))]
    chassis = group(
        lathe([(2.86, -0.9), (2.86, 0.2), (2.78, 0.27), (2.36, 0.27), (2.3, 0.1)], material=grey(0.42, 0.35)),
        lathe(roll, material=grey(0.1, 0.35)), lathe(cone, material=grey(0.17, 0.5, double_sided=True)),
        position=(0, 0, 0.9), rotation=FACING)
    screws = [group(cylinder(0.12, 0.12, rotation=FACING, material=grey(0.85, 0.3)),
                    cuboid(0.18, 0.035, 0.03, position=(0, 0, 0.065), rotation=(0, 0, turn * 3), material=grey(0.03)),
                    position=(2.58 * cos(turn), 2.58 * sin(turn), 1.2))
              for turn in (tau * (screw + 0.5) / 8 for screw in range(8))]
    return [
        plane(24, 24, position=(0, 0, -0.25), material=grey(0.86, 0.9)),
        cuboid(6, 6, 0.25, radius=0.04, position=(0, 0, -0.12), material=grey(0.62, 0.8)),
        chassis, sphere(0.72, position=(0, 0, 0.12), scale=(1, 1, 0.62), material=grey(0.3, 0.45)), *screws,
        lathe([(1.0, -0.2), (1.0, 0.24), (0.8, 0.24), (0.3, 0.02)], position=(-2.05, 3.95, 0), rotation=FACING,
              material=grey(0.2, 0.35, double_sided=True)),
        sphere(0.27, position=(-2.05, 3.95, 0.1), material=grey(0.08, 0.12)),
        cuboid(0.5, 12, 0.5, position=(-3.5, 0, 0), material=grey(0.24)),
        cuboid(9, 0.34, 0.6, position=(-0.5, -3.3, 0), material=grey(0.2)),
        [cylinder(0.09, 3.4, position=(1.6, 3.5 + 0.42 * bar, 0.12), rotation=(0, 0, pi / 2), material=grey(0.6, 0.3))
         for bar in range(3)],
    ]


def drum_head(across: float, seed: int):
    """What a batter head shows: light that falls off to one side, a patch the sticks wore dull, and their marks."""
    pen, chance = Graphics(300, 300), Random(seed)
    pen.no_stroke()
    pen.fill(Gradient.radial(90, 80, 330, [("#a4a4a4", 0), ("#525252", 1)]))
    pen.circle(150, 150, 150)
    for reach, strength in ((62, 0.25), (40, 0.3), (22, 0.25)):
        with pen.layer(opacity=strength, blur=9):
            pen.fill("#1c1c1c")
            pen.ellipse(124, 150, reach * 1.2, reach)
    pen.stroke("#2a2a2a")
    pen.stroke_width(3)
    for _ in range(26):
        x, y, turn = chance.gauss(124, 34), chance.gauss(150, 28), chance.uniform(-0.9, -0.2)
        pen.line(x, y, x + 14 * cos(turn), y + 14 * sin(turn))
    return plane(across, across, rotation=(-pi / 2, 0, 0),
                 material=material(color_texture=pen, roughness=0.8, alpha_mode="mask"))


def drum(radius: float, deep: float, shell: float, **placed):
    """A drum about its middle: two hoops, and eight lugs with the rods that draw the hoops together."""
    tensioned = []
    for turn in (tau * (lug + 0.35) / 8 for lug in range(8)):
        out = radius + 0.1
        tensioned.append(group(cuboid(0.2, 0.42 * deep, 0.26, radius=0.05, material=grey(0.85, 0.25)),
                               cylinder(0.045, deep + 0.16, position=(0, 0, 0.1), material=grey(0.75, 0.3)),
                               position=(out * sin(turn), 0, out * cos(turn)), rotation=(0, turn, 0)))
    hoop = [(radius - 0.05, 0), (radius + 0.12, 0), (radius + 0.12, 0.22), (radius - 0.05, 0.22), (radius - 0.05, 0)]
    return group(
        cylinder(radius, deep, material=grey(shell, 0.25)),
        group(drum_head(1.96 * radius, int(radius * 10)), position=(0, deep / 2 + 0.03, 0)),
        [lathe(hoop, position=(0, side * deep / 2 - 0.11, 0), material=grey(0.72, 0.25, double_sided=True))
         for side in (-1, 1)],
        tensioned, **placed)


def leg(x: float, z: float, foot_x: float, foot_z: float, top: float, thick: float = 0.06):
    """A straight leg from a height down to its rubber foot on the boards."""
    over, along = foot_x - x, foot_z - z
    flat, long = hypot(over, along), sqrt(over ** 2 + along ** 2 + top ** 2)
    turn = atan2(over, along)
    return group(cylinder(thick, long, material=grey(0.7, 0.3)),
                 cylinder(2.2 * thick, 0.3, position=(0, -long / 2, 0), material=grey(0.03)),
                 position=((x + foot_x) / 2, top / 2, (z + foot_z) / 2), rotation=(-atan2(flat, top), turn, 0))


def drum_kit():
    """A snare drum with its sticks across it, a floor tom and a cymbal, on the bare boards of a stage."""
    def stick(**placed):
        return lathe([(0, -2), (0.075, -1.98), (0.075, 1), (0.035, 1.75), (0.065, 1.86), (0.05, 1.97), (0, 2)],
                     material=grey(0.88, 0.5), **placed)

    boards = Random(4)
    bell = [(0.02, 0.32), (0.3, 0.27), (0.42, 0.1)]
    bow = [(0.42 + 1.63 * share, 0.1 - 0.3 * share ** 1.4 + 0.012 * cos(22 * pi * share))
           for share in (step / 60 for step in range(61))]
    stand = 0.0, -2.1
    return [
        group([cuboid(1.42, 0.2, 40, position=(1.46 * (board - 9), -0.1, 0),
                      material=grey(boards.uniform(0.3, 0.44), 0.7)) for board in range(19)], rotation=(0, 0.42, 0)),
        plane(60, 60, position=(0, -0.15, 0), rotation=(-pi / 2, 0, 0), material=grey(0.01)),
        drum(1.8, 1.35, 0.1, position=(-1.25, 0.8, 1.0)),
        stick(position=(-0.95, 1.68, 1.45), rotation=(pi / 2, pi + 1.02, 0)),
        stick(position=(-0.8, 1.70, 1.0), rotation=(pi / 2, pi + 1.3, 0)),
        drum(1.55, 2.1, 0.22, position=(3.25, 1.75, -0.2)),
        [leg(3.25 + 1.72 * cos(turn), -0.2 + 1.72 * sin(turn), 3.25 + 1.85 * cos(turn), -0.2 + 1.85 * sin(turn), 1.9)
         for turn in (0.5, 2.6, 4.7)],
        group(lathe(bell + bow, material=grey(0.3, 0.25, double_sided=True)),
              cylinder(0.13, 0.12, position=(0, 0.4, 0), material=grey(0.05)),
              cylinder(0.045, 0.7, position=(0, 0.5, 0), material=grey(0.8, 0.3)),
              [cuboid(0.13, 0.36, 0.07, radius=0.03, position=(side * 0.17, 0.66, 0), rotation=(0, 0, -side * 0.75),
                      material=grey(0.9, 0.3)) for side in (-1, 1)],
              position=(stand[0], 2.35, stand[1]), rotation=(0.34, 0, 0.1)),
        cylinder(0.06, 2.35, position=(stand[0], 1.17, stand[1]), material=grey(0.7, 0.3)),
        [leg(*stand, stand[0] + 1.3 * cos(turn), stand[1] + 1.3 * sin(turn), 1.3, 0.05) for turn in (0.3, 2.4, 4.5)],
    ]


def photograph(things, light, eye, target, height, ambient: float = 900):
    """The things as a camera sees them from `eye`, with `height` of their units from top to foot of the picture."""
    away = hypot(*(there - here for there, here in zip(eye, target, strict=True)))
    return scene(things, directional_light(light, intensity=9500, shadows=True),
                 camera(eye, target, fov=2 * atan(height / 2 / away)), ambient_intensity=ambient, background="#ffffff")


def window(left: float, top: float, width: float, height: float, *content, stock: str | None = None, **declared):
    """A cut of film: what of the whole sheet, drawn in the sheet's own millimetres, is seen through it.

    On a `stock` it hides what was laid down before it, and without one its
    dots fall among those.
    """
    cut = box(box(content, classes="place", left=-left, top=-top, width=SHEET[0], height=SHEET[1]),
              classes="place", inset=0, overflow="hidden", **declared)
    return box(cut, classes="place", left=left, top=top, width=width, height=height, background=stock)


def drawn(draw):
    return canvas(draw, classes="place", inset=0)


def hairlines(ink: str, radii: list[float], width: float = 0.9, clip: Path | None = None):
    """Circles about the centre of the left sheet."""
    def draw(pen: Graphics):
        pen.no_fill()
        pen.stroke(ink)
        pen.stroke_width(width)
        with pen.layer(clip=clip):
            for radius in radii:
                pen.circle(*CENTER, radius)
    return drawn(draw)


def draw_mass(pen: Graphics):
    """The one black shape: in from the head and the right, stepped, with one corner cut at 45 degrees."""
    pen.no_stroke()
    pen.fill(solid_ink("#1b1a19", "#23211f"))
    pen.path(MASS)


def draw_bars(pen: Graphics):
    """A bar of music at 39 degrees off the vertical: one whole, two halves, four quarters.

    It is cut by the edges of what is printed, and where it lies on a
    picture a channel as wide as the gaps between its notes goes round it.
    """
    width, whole = 80, 290
    gap = width / 8
    notes = []
    for lane, count in enumerate((1, 2, 4)):
        long = (whole - (count - 1) * gap) / count
        notes += [(-note * (long + gap) - long, lane * (width + gap), long, width) for note in range(count)]
    with pen.layer(clip=Path.rect(LEFT, HEAD, RIGHT - LEFT, FOOT - HEAD)):
        pen.translate(160, 1032)
        pen.rotate(radians(39 - 90))
        pen.no_stroke()
        for spread, ink in ((gap, PAPER), (0, BLACK)):
            pen.fill(ink)
            for along, across, long, wide in notes:
                pen.rect(along - spread, across - spread, long + 2 * spread, wide + 2 * spread)


def draw_evenings(pen: Graphics):
    """The programme as strips cut flush to their type, with bars of black between them that are never alike."""
    pen.no_stroke()
    y = 560
    for (day, title, players, hour, works), bar in zip(EVENINGS, (31, 19, 36), strict=True):
        for words, size, height, below in ((day, 15, 21, 2.5), (f"{title}: {players}", 13, 17, 0), (hour, 13, 17, 9),
                                           *((work, 11, 14.5, 1.2) for work in works)):
            baseline = y + height / 2 + 0.36 * size
            shape, _ = lettering(words, HEAVY, baseline, left=COLUMN + 7, size=size)
            x, _, width, _ = shape.bounds()
            pen.fill(PAPER)
            pen.rect(COLUMN, y, x + width + 1.5 - COLUMN, height)
            set_type(pen, BLACK, words, HEAVY, baseline, left=COLUMN + 7, size=size)
            y += height + below
        y += bar


def draw_lines(pen: Graphics):
    """The small type that was set and not screened, each line on the strip it was cut from."""
    pen.no_stroke()
    pen.fill(PAPER)
    pen.rect(THIRD, 432, ENDS - THIRD, 40)
    pen.rect(ENDS + 38, 262, 38, 248)
    set_type(pen, BLACK, "Drei Tage Neue Musik, ein Takt", HEAVY, 461, left=THIRD + 4, right=ENDS)
    set_sideways(pen, BLACK, "Vorverkauf: Tonhalle-Kasse, Hug,", HEAVY, ENDS + 53, 506, right=242)
    set_sideways(pen, BLACK, "Jecklin, Kuoni. Karten zu Fr. 4.50", HEAVY, ENDS + 70, 506, right=242)


def draw_date(pen: Graphics):
    """The hall and the three days, white out of a second stepped black, and under it what the whole of it is."""
    pen.no_stroke()
    pen.fill(BLACK)
    pen.polygon([(JOIN, 868), (COLUMN + 0.6, 868), (COLUMN + 0.6, 985), (JOIN, 985), (JOIN, 1012), (THIRD, 1012),
                 (THIRD, 985), (LINES, 985), (LINES, 926), (JOIN, 926)])
    set_type(pen, PAPER, "Grosser Saal", HEAVY, 912, left=JOIN + 5, right=COLUMN - 5)
    set_type(pen, PAPER, "18. bis 20. Oktober 1977", HEAVY, 973, left=LINES + 5, right=COLUMN - 5)
    for line, words in enumerate(("Rhythmus", "eine typografische", "Partitur")):
        set_type(pen, BLACK, words, HEAVY, 1016 + 16 * line, left=LEFT, size=13)


def draw_printer(pen: Graphics):
    set_sideways(pen, BLACK, "nach wolfgang weingart   gezeichnet in sigil", BOOK, RIGHT + 12, FOOT, size=6.4)


def soft(words: str, ink: str, ground: str, cut: tuple[float, ...], baseline: float, focus: float, **place):
    """A word exposed `focus` dots out of focus on a ground of its own, upright or, over a `foot`, sideways."""
    def draw(pen: Graphics):
        (set_sideways if "foot" in place else set_type)(pen, ink, words, HEAVY, baseline, **place)
    return window(*cut, drawn(draw), stock=PAPER, background=ground, filter=film(FINE, focus))


def picture_of_speaker(pitch: float, line: float, down: float, left: float, top: float, width: float, height: float):
    """What one cut of film shows of the speaker and of the hairlines over it, the speaker so far `down`."""
    across, high = COLUMN - LEFT, 790
    middle = (LEFT + across / 2 - SPEAKER[0]) / 100, (SPEAKER[1] - 232 - high / 2) / 100, 0
    seen = photograph(speaker(), (0.75, -0.8, -1), (3, 2.2, 14), middle, high / 100)
    return window(left, top, width, height,
                  box(seen, classes="place", left=LEFT, top=232 + down, width=across, height=high),
                  hairlines("#111111", [white_line(ring) for ring in range(1, 7)], line),
                  background="#ffffff", filter=film(pitch))


def picture_of_drums(left: float, top: float, width: float, height: float):
    seen = photograph(drum_kit(), (0.8, -0.75, 0.35), (-0.6, 6.5, 13), (0.35, 1.45, 0), 4.7)
    return window(left, top, width, height, box(seen, classes="place", left=left, top=top, width=width, height=height),
                  background="#ffffff", filter=film(FINEST))


def stave() -> list[float]:
    """The sixth ring's white line and three more, which part that ring into quarters."""
    return [white_line(5) + 8 * UNIT * quarter for quarter in range(4)]


def tint(time):
    """Two flat films whose pitches are a twentieth apart, and the moiré between them as the upper one creeps."""
    pitch = 1.05 * FINE
    # Half a millimetre a second, a twentieth at a time: a step is under a tenth of a unit, and between two of them
    # nothing on the wall changes, so nothing is painted.
    crept = computed(lambda: int(10 * time()) * 0.05 % (pitch * sqrt(2)))
    upper = window(LEFT - 20, HEAD, THIRD - LEFT + 20, 208, background="#a6a6a6", filter=film(pitch))
    return [window(LEFT, HEAD, THIRD - LEFT, 208, hairlines("#111111", stave(), 2.2), filter=film(FINE),
                   background=linear_gradient("200deg", "#c8c8c8", "#8f8f8f")),
            window(LEFT, HEAD, THIRD - LEFT, 208,
                   box(upper, classes="place", inset=0, translate_x=crept))]


def collage_poster(time):
    """The films from the lowest to the topmost, and when each was laid down."""
    def laid(begin: float, x: float, y: float, *films):
        """Films that come to rest a third of a second after `begin`, from a little way off."""
        def settling(way):
            return computed(lambda: motion.tween(time(), way, 0, 0.34, delay=begin, easing="cubic-out"))
        return box(films, classes="place", inset=0, translate_x=settling(x), translate_y=settling(y),
                   opacity=computed(lambda: float(time() >= begin)))

    white, wide = "#ffffff", ENDS - LINES
    return [
        laid(0.3, 0, -14, tint(time)),
        laid(0.8, -12, 0, picture_of_speaker(COARSE, 2.4, 0, LEFT, 232, JOIN - LEFT, 760)),
        laid(1.3, 12, 0, picture_of_speaker(FINE, 1.4, 34, JOIN, 440, COLUMN - JOIN, 545)),
        laid(1.8, 0, 12, picture_of_drums(THIRD, 985, RIGHT - THIRD, FOOT - 985)),
        laid(2.1, 0, -10, soft("TONHALLE", "#1a1a1a", "#dedede", (LINES, 214, JOIN - LINES, 70), 272, 0.9,
                               left=LINES + 4, right=JOIN - 4)),
        laid(2.3, 0, -10, soft("ZÜRICH", white, "#8a8a8a", (JOIN, 232, ENDS - JOIN, 96), 320, 0.9,
                               left=JOIN + 6, right=ENDS - 4)),
        laid(0.55, 0, -16, drawn(draw_mass), hairlines(PAPER, stave(), 1, MASS)),
        laid(2.6, 14, 0, soft("RHYTHMUS", white, "#747474", (LINES, 330, wide, 104), 424, 1.3,
                              left=LINES + 6, right=ENDS - 4)),
        laid(3.0, -8, 0, soft("Konzertreihe 4", white, "#6a6a6a", (LINES, 432, THIRD - LINES, 40), 461, 0.3,
                              left=LINES + 4, right=THIRD - 5)),
        laid(3.1, 8, 0, soft("Percussion, Elektronik, Kammerorchester", white, "#6a6a6a",
                             (THIRD, 472, ENDS - THIRD, 34), 496, 0.25, left=THIRD + 4, right=ENDS)),
        laid(3.2, 0, 12, soft("Kasse ab 17 Uhr", white, "#6a6a6a", (ENDS, 262, 38, 248), ENDS + 31, 0.3,
                              foot=506, right=242)),
        laid(2.9, 0, 8, drawn(draw_lines)),
        laid(3.3, 0, 10, drawn(draw_date)),
        laid(3.5, -10, 0, drawn(draw_bars)),
        laid(3.7, 10, 0, drawn(draw_evenings)),
        drawn(draw_printer),
        print_marks(PAPER, 11, 40),
        handled(PAPER, 8, 156, [LEFT, THIRD + HEAD - 156, SHEET[0] / 2, RIGHT], {1: 70, 3: 60}),
    ]


# ---- the wall -------------------------------------------------------------------------------------------------------

def hung(poster, left: float, stock: str):
    """A sheet pasted at its head, so that its foot stands a hair off the wall and its shadow opens to the right."""
    width, height = SHEET[0] * SCALE, SHEET[1] * SCALE

    def shadow(pen: Graphics):
        pen.no_stroke()
        for blur, away, ink in ((1.2, 1.5, "#0006"), (5, 5, "#0004")):
            with pen.layer(blur=blur):
                pen.fill(ink)
                foot = height + 0.8 * away
                pen.polygon([(2, 2), (width + 0.4 * away, 1), (width + away, foot), (4, foot)])

    return [
        canvas(shadow, classes="place", left=left, top=TOP, width=width + 40, height=height + 40),
        box(poster, classes="sheet", left=left, top=TOP, background=stock, scale=SCALE, transform_origin="0 0",
            box_shadow=[Shadow(0.7, 0.7, color="#ffffffb0", inset=True),          # the light along the cut edges
                        Shadow(-0.7, -0.7, color="#0000002c", inset=True)]),
    ]


@sketch(size=WALL, pixel_ratio=2, capture_at=6,
        tags=("Studies/Graphic Design", "Typography/Posters", "Worlds/Studio", "Materials/Print"))
def tonhalle_posters():
    time = use_time()
    widths = ", ".join(f"{2 ** ring * UNIT:.0f}" for ring in range(5))
    under = TOP + SHEET[1] * SCALE + 22
    return box(
        hung(arc_poster(time), HANGS[0], STOCK),
        hung(collage_poster(time), HANGS[1], PAPER),
        text("after Josef Müller-Brockmann, 1955", classes="caption", left=HANGS[0], top=under),
        text(f"Each ring is twice as wide as the one inside it: {widths} and {2 ** 5 * UNIT:.0f} mm.",
             classes="caption", left=HANGS[0] + CENTER[0] * SCALE, top=under),
        text("after Wolfgang Weingart, the 1970s", classes="caption", left=HANGS[1], top=under),
        text(f"One black, through screens of {COARSE}, {FINE} and {FINEST} mm.", classes="caption",
             left=HANGS[1] + JOIN * SCALE, top=under),
        stylesheet=STYLESHEET,
    )
