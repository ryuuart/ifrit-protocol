"""Two Swiss concert posters on one wall: a table of arcs that draws itself, and a collage of cut film.

On the left is the "beethoven" of Josef Müller-Brockmann, set by measure.
Its rings double in width from the inside out and every arc begins and ends
on a multiple of 11.25 degrees. Each arc is drawn at an even pace, and each
ring takes twice as long as the one inside it.

On the right is a concert that never was, in the manner Wolfgang Weingart
had with the process camera twenty years later: films of type and of dot
screens cut up, laid over one another and printed as they fell. The
headline is one line of type in five strips which slide out of register over
a red screen that slips behind them, and lettering creeps round the
diaphragm of a loudspeaker, over whatever film lies there.

EDIT THESE FIRST
  ARCS — every run of the left sheet: its ring, its two radii as shares of the sheet's width, its two angles.
  FIRST_RING — the seconds the innermost ring takes; every ring outward takes twice as long.
  SLIPS — how far each strip of the headline slides.
  SCREENS — each dot screen: how far a dot is from the next, how far the screen is turned, its tone at top and foot.
"""

from math import cos, radians, sin, tau

from sigil import Graphics, Path, motion, paths, shapes, sketch, use_time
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
SLIPS = 2, 9, 9, 9, 2
SCREENS = {                                     # units, degrees, and two shares of the film that are ink
    "sound": (5.5, 45, 0.03, 0.62),
    "fine": (3.7, 15, 0.04, 0.58),
    "red": (6.5, -15, 0.24, 0.62),
}
CUTS = {                                        # each cut film: left, top, width, height, and the outline stretched over them
    "ground": (153, 170, 847, 1050, "M0 0H850L940 104V760H640L610 1000H60L0 910Z"),
    "panel": (618, 567, 365, 610, "M0 0H260L390 640H0Z"),
    "paper band": (-120, 903, 457, 465, "M0 0H110L440 420H330Z"),
    "red band": (-41, 1053, 345, 347, "M0 0H70L450 410H370Z"),
}
PROGRAMME = [
    ("01 / PULS", "18. OKTOBER\nPERCUSSION\nENSEMBLE\n19.30 UHR"),
    ("02 / RAUM", "19. OKTOBER\nKAMMER-\nORCHESTER\n20.00 UHR"),
    ("03 / ZEIT", "20. OKTOBER\nELEKTRONISCHES\nSTUDIO\n18.00 UHR"),
]

# A tone from one share of ink at the top to another at the foot, in dots that swell till they close into holes.
SCREEN = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let p = uv * frame.resolution / frame.pixel_ratio;
    let turned = vec2<f32>(p.x * cos(params.angle) - p.y * sin(params.angle),
                           p.x * sin(params.angle) + p.y * cos(params.angle)) * 6.2831853 / params.pitch;
    let dots = 0.5 + 0.25 * (cos(turned.x) + cos(turned.y));
    let ink = mix(params.top, params.foot, uv.y);
    let soft = 1.6 / (params.pitch * frame.pixel_ratio);
    return params.ink * smoothstep(-soft, soft, dots - 1.0 + ink);
}
"""

STYLESHEET = [
    rule(":root", background="#3c3b39", font_family=GROTESK),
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


def screen(name, ink):
    """One of the dot screens in one ink, over the whole of whatever it fills."""
    pitch, angle, top, foot = SCREENS[name]
    return shader(SCREEN, ink=ink, pitch=pitch, angle=radians(angle), top=top, foot=foot)


def cut(name, *grounds):
    """A film cut to its outline."""
    left, top, width, height, outline = CUTS[name]
    return [box(classes="place", left=left, top=top, width=width, height=height, background=ground,
                border_shape=Path.from_svg(outline)) for ground in grounds]


def word(words, left, top, size, color=BLACK, **declared):
    """Heavy type set tight, straight on the sheet."""
    return text(words, classes="place heavy", left=left, top=top, font_size=size, color=color, **declared)


def note(words, left, top, size, color=BLACK):
    return text(words, classes="place", left=left, top=top, font_size=size, color=color, letter_spacing=0.1)


def strip(words, left, top, width, size, ink=BLACK, ground=PAPER):
    """Heavy type on a strip of film cut close to it."""
    return word(words, left, top, size, ink, width=width, height=size * 1.17, background=ground)


def draw_diaphragm(pen: Graphics):
    """A loudspeaker's cone in thirty-two fine rings, every fourth heavy, that swell where the light falls."""
    x, y = DISC
    pen.no_stroke()
    pen.fill(BLACK)
    pen.circle(x, y, 290)
    pen.fill(PAPER)
    with pen.state():
        pen.translate(x, y)
        pen.rotate(-0.6)
        for ring in range(32):
            radius, thinnest = 237 - 5.4 * ring, 2.4 if ring % 4 == 0 else 0.8
            hole = Path.ellipse(0, 0, radius - thinnest, radius - thinnest - 1.6)
            pen.path(paths.subtract(Path.circle(0, 0, radius), hole))
    for ink, radius in ((RED, 62), (BLACK, 25), (PAPER, 5)):
        pen.fill(ink)
        pen.circle(x, y, radius)
    pen.instances(Path.circle(0, 0, 4.5), [(x + 181 * cos(bolt * tau / 12), y + 181 * sin(bolt * tau / 12))
                                           for bolt in range(12)])
    pen.no_fill()
    pen.stroke(PAPER)
    pen.stroke_width(2)
    pen.circle(x, y, 284)


def draw_score(pen: Graphics):
    """Ruled film in perspective, laid across the disc and the screens."""
    pen.stroke(BLACK)
    pen.stroke_width(2)
    pen.lines([(639 - 7.3 * line, 615 + 23.5 * line, 944, 615 + 23.5 * line) for line in range(13)])
    pen.stroke_width(1.5)
    pen.lines([(708 + 43 * line, 612, 624 + 43 * line, 925) for line in range(8)])


def film(draw):
    """A sheet-sized film that one function draws."""
    return canvas(draw, classes="place", inset=0)


def headline(time):
    """One line of type in five strips, each a window on it that slides by itself."""
    def strips(**declared):
        return [box(word("rhythmus", 3, -37 * (index + 1), 201), classes="place", left=65, top=281 + 37 * index,
                    width=900, height=40 if index < 4 else 37, overflow="hidden",
                    translate_x=computed(lambda index=index, slip=slip: slip * sin(1.1 * time() + 0.8 * index)),
                    **declared) for index, slip in enumerate(SLIPS)]

    # A strip runs three units on under the next, and the type is laid again over all the grounds: an edge that falls
    # between two pixels then has ink on both sides of it and no light line through a letter.
    return strips(background=PAPER), strips()


def collage_poster(time):
    """The films in the order they were laid down, then those that move."""
    def draw_lettering(pen: Graphics):
        pen.no_stroke()
        pen.fill(PAPER)
        pen.text_style(GROTESK, 22, font_weight=700, letter_spacing=-1)
        pen.text_on_path("PULS / IMPULS / RAUM / KLANG / ZEIT / KÖRPER / " * 2, Path.circle(*DISC, 266),
                         start_offset=f"{0.015 * time():%}", text_length="100%")

    # The grain lies on the hung sheet, not in the units of the films: scaled with them it would beat with the pixels.
    grain = box(classes="place", inset=0, mix_blend_mode="soft-light", opacity=0.3,
                background=turbulence("#404040", "#c0c0c0", type="fractalNoise", base_frequency=0.5, num_octaves=2))
    return box(
        cut("ground", PAPER),
        word("tonhalle\nzürich", 35, 24, 37, PAPER),
        note("NEUE MUSIK\n18—20 OKTOBER\nKONZERTREIHE 04", 731, 33, 14, PAPER),
        word("ZEIT WIRD FORM", 309, 91, 65, PAPER),
        word("FORM", 559, 206, 138, "transparent", text_stroke=(1.6, BLACK)),
        box(classes="place", left=153, top=246, width=623, height=641, background=screen("sound", BLACK)),
        box(classes="place", left=555, top=164, width=445, height=90, background=screen("fine", BLACK)),
        cut("panel", PAPER, screen("fine", BLACK)),
        strip("DREI TAGE / EIN TAKT", 209, 457, 668, 33),
        strip("percussion. elektronik. kammerorchester.", 239, 495, 690, 19),
        strip("04", 664, 936, 310, 252, RED, PAPER),
        word("EINTRITT / 19.30 UHR", 836, 785, 17, width=294, height=31, rotate="-90deg"),
        film(draw_diaphragm),
        film(draw_score),
        strip("RAUM", 665, 652, 278, 64, BLACK, PAPER),
        strip("KLANG", 624, 741, 321, 64, PAPER, BLACK),
        strip("KÖRPER", 596, 828, 351, 64, BLACK, PAPER),
        cut("paper band", PAPER),
        cut("red band", RED),
        box(classes="place", left=346, top=1190, width=627, height=181, background=PAPER),
        strip("PULS", 30, 1044, 231, 73, BLACK, PAPER),
        strip("IMPULS", 30, 1118, 309, 71, BLACK, PAPER),
        [(word(title, 363 + 201 * column, 1203, 21),
          box(classes="place", left=363 + 201 * column, top=1239, width=174, height=3, background=RED),
          note(details, 363 + 201 * column, 1256, 14)) for column, (title, details) in enumerate(PROGRAMME)],
        note("RHYTHMUS / EINE TYPOGRAFISCHE PARTITUR", 348, 1377, 11, PAPER),
        film(draw_lettering),
        box(classes="place", left=178, top=268, width=775, height=74, background=screen("red", RED),
            mix_blend_mode="multiply", translate_x=computed(lambda: 6 * sin(0.62 * time()))),
        headline(time),
        classes="place", width=SHEET[0], height=SHEET[1], background=BLACK,
        scale=HEIGHT / SHEET[1], transform_origin="0 0",
    ), grain


def hung(poster, left, width, maker, *lines):
    """A poster on the wall, over the label that says what it is."""
    return [
        box(poster, classes="sheet", left=left, width=width),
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
