"""Two Swiss concert posters on one wall: a table of arcs that draws itself, and a collage of cut film.

On the left is the "beethoven" of Josef Müller-Brockmann, set by measure.
Its rings double in width from the inside out and every arc begins and ends
on a multiple of 11.25 degrees. Each arc is drawn at an even pace, and each
ring takes twice as long as the one inside it.

On the right is a concert that never was, in the manner Wolfgang Weingart
had with the process camera twenty years later: films of type and of coarse
dot screens cut up, laid over one another and printed as they fell. A disc
is screened in rings, and the sound that leaves it in dots. The headline is
one line of type in five strips which slide out of register, the lettering
creeps round the disc and a red screen slips over both.

EDIT THESE FIRST
  ARCS — every run of the left sheet: its ring, its two radii as shares of the sheet's width, its two angles.
  FIRST_RING — the seconds the innermost ring takes; every ring outward takes twice as long.
  SLIPS — how far each strip of the headline slides.
  PITCH — how far one dot of the large screen is from the next.
"""

from math import cos, radians, sin, tau

from sigil import Gradient, Graphics, Path, motion, shapes, sketch, use_time
from sigil.compositor import shader
from sigil.elements import Shadow, box, canvas, row, rule, text
from sigil.fills import turbulence
from sigil.signals import computed

HEIGHT, GAP = 760, 64                           # both sheets hang this tall, this far apart
GROTESK = "Akzidenz-Grotesk, Helvetica Neue, Helvetica, Arial"

# The left sheet, in shares of its width and its height.
WIDTH = HEIGHT / 1.4144
CENTER = 0.2693 * WIDTH, 0.7156 * HEIGHT
CREAM, INK = "#f5f3ee", "#11100f"
FIRST_RING, BLANK = 0.12, 0.15                  # seconds, the second of them of bare paper before it begins
ARCS = [                                        # ring, inner and outer radius, degrees counter-clockwise from the right
    (0, 0.3480, 0.3607, -33.75, 22.50),
    (0, 0.3480, 0.3607, -146.25, -135.00),
    (1, 0.3640, 0.3913, -22.50, 45.00),
    (1, 0.3640, 0.3913, -157.50, -90.00),
    (2, 0.3940, 0.4473, 0.00, 78.75),
    (2, 0.3940, 0.4473, -135.00, -45.00),
    (3, 0.4500, 0.5560, -150.00, 90.00),
    (4, 0.5600, 0.7770, -150.00, 45.00),
    (5, 0.7820, 1.2070, -150.00, 101.25),
]
IMPRINT = [
    ("tonhalle",
     "grosser saal\ndienstag, den 22. februar 1955,\n20.15 uhr\n4. extrakonzert\nder tonhalle-gesellschaft"),
    ("leitung", "carl schuricht"),
    ("solist", "wolfgang schneiderhan"),
    ("beethoven",
     "ouverture zu «coriolan», op. 62\nviolinkonzert in d-dur, op. 61\nsiebente sinfonie in a-dur, op. 92"),
    ("vorverkauf", "tonhalle-kasse, hug, jecklin,\nkuoni\nkarten zu fr. 3.50 bis 9.50"),
]

# The right sheet, in units of its own, a thousand across.
SHEET = 1000, 1400
PAPER, BLACK, RED = "#eae6d8", "#17201f", "#d94b31"
DISC = 344, 808
PITCH = 9
SLIPS = 2, 9, 9, 9, 2
PROGRAMME = [
    ("01 / PULS", "18. OKTOBER\nPERCUSSION\nENSEMBLE\n19.30 UHR"),
    ("02 / RAUM", "19. OKTOBER\nKAMMER-\nORCHESTER\n20.00 UHR"),
    ("03 / ZEIT", "20. OKTOBER\nELEKTRONISCHES\nSTUDIO\n18.00 UHR"),
]

# A picture of greys turned into one ink: in dots that swell till they close into holes, or in rings that thicken.
SCREEN = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let p = uv * frame.resolution / frame.pixel_ratio - params.center;
    let turned = vec2<f32>(p.x * cos(params.angle) - p.y * sin(params.angle),
                           p.x * sin(params.angle) + p.y * cos(params.angle)) * 6.2831853 / params.pitch;
    let dots = 0.5 + 0.25 * (cos(turned.x) + cos(turned.y));
    let rings = 0.5 + 0.5 * cos(length(p) * 6.2831853 / params.pitch);
    let ink = 1.0 - sample(input0, uv).r;
    let soft = 1.6 / (params.pitch * frame.pixel_ratio);
    return params.ink * smoothstep(-soft, soft, select(dots, rings, params.round > 0.5) - 1.0 + ink);
}
"""

STYLESHEET = [
    rule(":root", background="radial-gradient(circle at 50% 30%, #46443f, #2e2d2a)", font_family=GROTESK),
    rule(".sheet", position="absolute", top=40, height=HEIGHT, overflow="hidden",
         box_shadow=[Shadow(0, 1, 2, color="#0008"), Shadow(0, 10, 26, color="#0008")]),
    rule(".place", position="absolute"),
    rule(".label", position="absolute", top=HEIGHT + 58, gap=4, color="#c2beb6", font_size=12, letter_spacing=0.4),
    rule(".maker", font_size=14, letter_spacing=0.6),
    rule(".heavy", font_weight=700, letter_spacing="-0.045em"),
]


def arc_poster(time):
    """The measured arcs, and under the title the imprint in two columns that meet at one line."""
    unit = WIDTH / 720
    last_ring = ARCS[-1][0]
    shown = computed(lambda: min(time(), BLANK + FIRST_RING * 2 ** last_ring))

    def arcs(pen: Graphics):
        pen.no_stroke()
        pen.fill(INK)
        for ring, inner, outer, start, end in ARCS:
            drawn = motion.tween(shown(), 0, end - start, duration=FIRST_RING * 2 ** ring, delay=BLANK, easing="linear")
            if drawn:
                pen.path(shapes.sector(x=CENTER[0], y=CENTER[1], radius=outer * WIDTH, inner_radius=inner / outer,
                                       start=radians(-end), end=radians(drawn - end)))

    return box(
        canvas(arcs, classes="place", inset=0),
        text("beethoven", classes="place", left=0.055 * WIDTH, top=0.6 * HEIGHT, font_size=38 * unit),
        box((row(text(label, width=56 * unit, text_align="end"), text(entries), gap=7 * unit)
             for label, entries in IMPRINT),
            classes="place", left=0.175 * WIDTH, top=0.69 * HEIGHT, gap=9 * unit),
        classes="place", inset=0, background=CREAM, color=INK, font_size=11.5 * unit, letter_spacing=0.2 * unit,
    )


def greys(*stops):
    """The stops of a gradient, each an amount of ink from 0 to 1 and its place."""
    return [(f"rgb({1 - ink:%} {1 - ink:%} {1 - ink:%})", place) for ink, place in stops]


def swell(height, top, foot):
    """A tone that runs from one amount of ink to another down a film."""
    return Gradient.linear(0, 0, 0, height, greys((top, 0), (foot, 1)))


def print_screen(pen, tone, ink, pitch, x, y, width, height, angle=0, rings=False):
    """A tone printed in one ink through a screen of dots, or of rings about the middle of the film."""
    film = Graphics(width, height)
    film.no_stroke()
    film.fill(tone)
    film.rect(0, 0, width, height)
    center = (width / 2, height / 2) if rings else (0, 0)
    pen.image(shader(SCREEN, film, ink=ink, pitch=pitch, angle=radians(angle), center=center, round=float(rings)),
              x, y, width, height)


def word(words, left, top, size, color=BLACK, **declared):
    """Heavy type set tight, straight on the sheet."""
    return text(words, classes="place heavy", left=left, top=top, font_size=size, color=color, **declared)


def note(words, left, top, size, color=BLACK):
    return text(words, classes="place", left=left, top=top, font_size=size, color=color, letter_spacing=0.1)


def strip(words, left, top, width, size, ink=BLACK, ground=PAPER):
    """Heavy type on a strip of film cut close to it."""
    return word(words, left, top, size, ink, width=width, height=size * 1.17, background=ground)


def draw_ground(pen: Graphics):
    pen.no_stroke()
    pen.fill(PAPER)
    pen.path(Path.from_svg("M153 170H1003L1093 274V930H793L763 1170H213L153 1080Z"))


def draw_screens(pen: Graphics):
    """The sound that leaves the disc, in coarse dots, under two finer films."""
    sound = Gradient.radial(191, 562, 88, greys((0.06, 0), (0.7, 0.5), (0.06, 1)), spread_method="repeat")
    print_screen(pen, sound, BLACK, PITCH, 153, 246, 623, 641, angle=45)
    print_screen(pen, swell(90, 0.05, 0.6), BLACK, 5, 555, 164, 445, 90, angle=15)
    with pen.layer(clip=Path.from_svg("M618 567H878L1008 1207H618Z")):
        pen.no_stroke()
        pen.fill(PAPER)
        pen.rect(618, 567, 390, 640)
        print_screen(pen, swell(610, 0.05, 0.6), BLACK, 5, 618, 567, 365, 610, angle=15)


def draw_disc(pen: Graphics):
    """A disc turned on a lathe, its light in the thickness of the rings, with its bolts and its red middle."""
    x, y = DISC
    pen.no_stroke()
    pen.fill(BLACK)
    pen.circle(x, y, 290)
    shine = [(0.94, 0), (0.62, 0.07), (0.08, 0.15), (0.08, 0.24), (0.62, 0.33), (0.75, 0.4)]
    sheen = greys(*((ink, turn + place) for turn in (0, 0.5) for ink, place in shine), (0.94, 1))
    with pen.layer(clip=Path.circle(x, y, 238)):
        print_screen(pen, Gradient.conic(240, 240, -1.4, tau - 1.4, sheen), PAPER, 10.8, x - 240, y - 240, 480, 480,
                     rings=True)
    for ink, radius in ((BLACK, 69), (RED, 62), (BLACK, 25), (PAPER, 5)):
        pen.fill(ink)
        pen.circle(x, y, radius)
    bolts = [(x + 181 * cos(bolt * tau / 12), y + 181 * sin(bolt * tau / 12)) for bolt in range(12)]
    for ink, radius in ((BLACK, 9), (PAPER, 4.5)):
        pen.fill(ink)
        pen.instances(Path.circle(0, 0, radius), bolts)
    pen.no_fill()
    pen.stroke(PAPER)
    pen.stroke_width(2)
    pen.circle(x, y, 285)


def draw_score(pen: Graphics):
    """Ruled film in perspective, laid across the disc and the screens."""
    pen.stroke(BLACK)
    pen.stroke_width(2)
    pen.lines([(639 - 7.3 * line, 615 + 23.5 * line, 944, 615 + 23.5 * line) for line in range(13)])
    pen.stroke_width(1.5)
    pen.lines([(708 + 43 * line, 612, 624 + 43 * line, 925) for line in range(8)])


def draw_bands(pen: Graphics):
    pen.no_stroke()
    for ink, corners in ((PAPER, [(-120, 903), (-10, 903), (320, 1323), (210, 1323)]),
                         (RED, [(-41, 1053), (29, 1053), (409, 1463), (329, 1463)]),
                         (PAPER, [(346, 1190), (973, 1190), (973, 1371), (346, 1371)])):
        pen.fill(ink)
        pen.polygon(corners)


def film(draw):
    """A sheet-sized film that one function draws."""
    return canvas(draw, classes="place", inset=0)


def collage_poster(time):
    """The films in the order they were laid down, then those that move."""
    def draw_lettering(pen: Graphics):
        pen.no_stroke()
        pen.fill(PAPER)
        pen.text_style(GROTESK, 22, font_weight=700, letter_spacing=-1)
        pen.text_on_path("PULS / IMPULS / RAUM / KLANG / ZEIT / KÖRPER / " * 2, Path.circle(*DISC, 266),
                         start_offset=f"{0.015 * time():%}", text_length="100%")

    def draw_red(pen: Graphics):
        print_screen(pen, swell(74, 0.3, 0.62), RED, 9, 0, 0, 775, 74, angle=-15)

    return box(
        film(draw_ground),
        word("tonhalle\nzürich", 35, 24, 37, PAPER),
        note("NEUE MUSIK\n18—20 OKTOBER\nKONZERTREIHE 04", 731, 33, 14, PAPER),
        word("ZEIT WIRD FORM", 309, 91, 65, PAPER),
        film(draw_screens),
        word("FORM", 559, 172, 138, PAPER, text_stroke=(1.6, BLACK)),
        strip("DREI TAGE / EIN TAKT", 209, 457, 668, 33),
        strip("percussion. elektronik. kammerorchester.", 239, 495, 690, 19),
        strip("04", 664, 936, 310, 252, RED, PAPER),
        word("EINTRITT / 19.30 UHR", 834, 762, 17, width=294, height=31, rotate="-90deg"),
        film(draw_disc),
        film(draw_lettering),
        film(draw_score),
        strip("RAUM", 665, 652, 278, 64, BLACK, PAPER),
        strip("KLANG", 624, 741, 321, 64, PAPER, BLACK),
        strip("KÖRPER", 596, 828, 351, 64, BLACK, PAPER),
        film(draw_bands),
        strip("PULS", 30, 1044, 231, 73, BLACK, PAPER),
        strip("IMPULS", 30, 1118, 309, 71, BLACK, PAPER),
        [(word(title, 363 + 201 * column, 1203, 21),
          box(classes="place", left=363 + 201 * column, top=1239, width=174, height=3, background=RED),
          note(details, 363 + 201 * column, 1256, 14)) for column, (title, details) in enumerate(PROGRAMME)],
        note("RHYTHMUS / EINE TYPOGRAFISCHE PARTITUR", 348, 1377, 11, PAPER),
        (box(word("rhythmus", 3, -37 * (index + 1), 201), classes="place", left=65, top=281 + 37 * index,
             width=900, height=38, background=PAPER, overflow="hidden",
             translate_x=computed(lambda index=index, slip=slip: slip * sin(1.1 * time() + 0.8 * index)))
         for index, slip in enumerate(SLIPS)),
        canvas(draw_red, classes="place", left=178, top=268, width=775, height=74, mix_blend_mode="multiply",
               translate_x=computed(lambda: 6 * sin(0.62 * time()))),
        classes="place", width=SHEET[0], height=SHEET[1], background=BLACK,
        scale=HEIGHT / SHEET[1], transform_origin="0 0",
    )


def hung(poster, left, width, maker, *lines):
    """A poster on the wall, with the grain of its stock, over the label that says what it is."""
    stock = turbulence("#404040", "#c0c0c0", type="fractalNoise", base_frequency=0.5, num_octaves=2)
    return [
        box(poster, canvas(lambda pen: pen.image(stock, 0, 0, width, HEIGHT), classes="place", inset=0,
                           mix_blend_mode="soft-light", opacity=0.3), classes="sheet", left=left, width=width),
        box(text(maker, classes="maker"), *lines, classes="label", left=left),
    ]


@sketch(size=(1280, 900), capture_at=4.5,
        tags=("Studies/Graphic Design", "Typography/Posters", "Typography/Paths", "Materials/Print"))
def tonhalle_posters():
    time = use_time()
    collage_width = HEIGHT * SHEET[0] / SHEET[1]
    left = (1280 - WIDTH - GAP - collage_width) / 2
    return box(
        hung(arc_poster(time), left, WIDTH, "josef müller-brockmann", "beethoven — tonhalle zürich, 1955",
             "measured arc table · rings double 1:2:4:8:16"),
        hung(collage_poster(time), left + WIDTH + GAP, collage_width, "after wolfgang weingart",
             "rhythmus — kunstkredit basel 1976/77", "cut register strips · layered dot screens"),
        stylesheet=STYLESHEET,
    )
