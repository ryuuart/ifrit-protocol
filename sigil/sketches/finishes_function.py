"""One board with five finishes, and beside every new word of a surface and a light what was there without it.

The board is a plane with one material. What differs from place to place on it is
drawn: a drawing for its colours, and one for each amount. A lamp goes to and fro
before it, and what is varnished in the colour of its ground is seen as it passes.

EDIT THESE FIRST: board(), in_color() and the drawings after it, lamp_at().
"""

from math import cos, degrees, pi, radians, sin

from sigil import Gradient, Graphics, sketch, use_time
from sigil.elements import box, canvas, grid, row, rule, span, text
from sigil.signals import Readable, computed
from sigil.surface import amount, brushed, height, normal
from sigil.world import (
    camera, cuboid, cylinder, disk_light, environment, group, lumens, material, plane, point_light, rect_light, scene, sphere, spot_light, texture,
)

INK, RED, PAPER, FIELD, GREY, HAIR = "#141410", "#e4002b", "#f4f2ed", "#e2ded2", "#66625a", "#c9c4b8"
STEEL = "#cfccc4"
WIDE, HIGH = 899, 540  # the picture of the board, and the board itself at a hundred to a unit


@sketch(size=(1440, 1690), capture_at=1.5)
def finishes():
    time = use_time()
    turn = computed(lambda: lamp_at(time()))
    return page(turn, scene(board(), *lamps(turn), camera((0, 0, 9), fov=radians(33.4)), environment=room(),
                            tonemap="neutral", width=WIDE, height=HIGH))


def lamp_at(seconds: float) -> float:
    """How far round to the right the lamp before the board stands, in radians."""
    return radians(34) * sin(0.5 * seconds)


def board():
    """The board: a plane, a material, and a drawing for each thing that is not the same all over it."""
    return plane(WIDE / 100, HIGH / 100, material=material(
        color_texture=drawn(in_color), roughness_texture=drawn(in_roughness), metallic_texture=amount(drawn(in_metal)),
        clearcoat_texture=amount(drawn(in_varnish)), clearcoat_roughness=0.08,
        clearcoat_normal_texture=normal(height(drawn(in_ripples), shoulder=16), depth=3.5),
        anisotropy=0.92, anisotropy_texture=brushed(drawn(in_metal), shoulder=DISC[2]),
        iridescence_texture=amount(drawn(in_film)),
        iridescence_thickness=FILM[1], iridescence_thickness_texture=drawn(in_thickness)))


# What the board wears. Each covers the whole of it.

DISC, SEAL = (170, 165, 118), (450, 165, 118)  # the metal and the lacquer: across, down, radius
STRIP = (622, 47, 230, 236)                    # the film
FILM = (200, 800)                              # how thick it is from left to right, in nanometres


def drawn(what) -> Graphics:
    pen = Graphics(WIDE, HIGH)
    pen.no_stroke()
    pen.fill("white")
    what(pen)
    return pen


def word(pen: Graphics):
    pen.text_style(font_family="Helvetica Neue", font_size=296, font_weight=700, letter_spacing=-13)
    pen.text("Finish", 30, 508)


def in_color(pen: Graphics):
    pen.clear("#1f1f1b")
    pen.fill("#8f8c85")
    pen.circle(*DISC)
    pen.fill(RED)
    pen.circle(*SEAL)
    pen.fill("#0c0c0c")
    pen.rect(*STRIP)


def in_roughness(pen: Graphics):
    pen.clear("#d8d8d8")
    pen.fill("#484848")
    pen.circle(*DISC)
    pen.fill("#303030")
    pen.rect(*STRIP)


def in_metal(pen: Graphics):
    pen.circle(*DISC)


def in_varnish(pen: Graphics):
    word(pen)
    pen.circle(*SEAL)


def in_ripples(pen: Graphics):
    across, down, radius = SEAL
    pen.no_fill()
    pen.stroke("white")
    pen.stroke_width(14)
    for step in range(16, radius, 30):
        pen.circle(across, down, step)


def in_film(pen: Graphics):
    pen.rect(*STRIP)


def in_thickness(pen: Graphics):
    left, _, wide, _ = STRIP
    thin = round(255 * FILM[0] / FILM[1])
    pen.fill(Gradient.linear(left, 0, left + wide, 0, [(f"rgb({thin} {thin} {thin})", 0), ("white", 1)]))
    pen.rect(0, 0, WIDE, HIGH)


# The light.

def lamps(turn: Readable[float]):
    """A soft box that goes to and fro before the board, and a bulb that stays, for the metal: only the light of a point is drawn out by brushing."""
    return (
        rect_light(computed(lambda: (9 * sin(turn()), -0.4, 9 * cos(turn()))), width=5.4, height=9.5,
                   intensity=lumens(2500, 9, width=5.4, height=9.5)),
        point_light((-9, 6, 6), radius=0.2, intensity=lumens(2300, 11)),
    )


def room(**dialled):
    """What is round a scene: pale above, dark below, with two windows."""
    pen = Graphics(1024, 512)
    pen.no_stroke()
    pen.fill(Gradient.linear(0, 0, 0, 512, [("#dcdad4", 0), ("#8f8b82", 0.5), ("#4c4942", 1)]))
    pen.rect(0, 0, 1024, 512)
    pen.fill("white")
    pen.rect(60, 90, 90, 200)
    pen.rect(620, 60, 260, 120)
    return environment(pen, **{"intensity": 560, **dialled})


# The page around it: nothing below is needed for the scene.

STYLESHEET = [
    rule(":root", background=PAPER, color=INK, padding=(28, 40), gap=22, font_family="Helvetica Neue", font_size=13,
         line_height=1.35, font_variant_numeric="tabular-nums"),
    rule(".columns", grid_template_columns="repeat(12, 1fr)", column_gap=24),
    rule(".apart", justify_content="space-between", align_items="baseline"),
    rule(".band", border_top=(3, "solid", INK), padding_top=9),
    rule(".title", font_size=72, font_weight=700, line_height=1, letter_spacing=-3, margin_left=-1),
    rule(".huge", font_size=176, font_weight=700, line_height=0.76, letter_spacing=-4, color=RED),
    rule(".figure", font_size=30, font_weight=500, line_height=1, letter_spacing=-0.8),
    rule(".heading", font_weight=700),
    rule(".note", color=GREY, font_size=12),
    rule(".call", font_family="Menlo", font_size=11, color=GREY),
    rule(".three", grid_template_columns="repeat(3, minmax(0, 1fr))", gap=(9, 12)),
    rule(".two", grid_template_columns="repeat(2, minmax(0, 1fr))", gap=12),
    rule(".four", grid_column="span 4"), rule(".six", grid_column="span 6"), rule(".eight", grid_column="span 8"),
]


def page(turn: Readable[float], picture):
    return box(
        grid(
            text("Finishes", classes="title eight"),
            text("A surface is one material. What differs on it from place to place is drawn, an amount as a colour is. "
                 "Each word below stands beside the picture without it.", font_size=14, classes="four", margin_top=9),
            classes="columns",
        ),
        grid(
            box(titled("One board, five finishes", "plane(8.99, 5.4, material=material(…))"),
                box(picture, canvas(names, position="absolute", left=0, top=0, width=WIDE, height=HIGH),
                    position="relative", width=WIDE, height=HIGH),
                gap=10, classes="eight band"),
            box(titled("The lamp", "position=computed(…)"),
                text(computed(lambda: f"{degrees(turn()):.0f}°".replace("-", "−")), classes="huge", margin_left=-10,
                     margin_bottom=4),
                text("from the middle, more than 0 to the right. The word is as black as its ground, and is read where the lamp is mirrored."),
                text("What the board wears", classes="heading", border_top=(1, "solid", INK), padding_top=8),
                grid(*(worn(*each) for each in WORN),
                     box(text(str(len({what for _, what in WORN})), font_size=74, font_weight=700, line_height=0.8, color=RED),
                         text(f"drawings for {len(WORN)} maps", classes="note"), gap=8, justify_content="flex-end", height=83),
                     classes="three"),
                gap=9, classes="four band"),
            classes="columns",
        ),
        grid(
            figure("01", "A part in the shadows", "six", *shadows()),
            figure("02", "Surroundings, matte and mirrored", "six", *surroundings()),
            classes="columns",
        ),
        grid(
            figure("03", "A coat, in part and rippled", "six", *coats()),
            figure("04", "Brushing that follows what is drawn", "six", *brushings()),
            classes="columns",
        ),
        grid(
            figure("05", "A thin film", "four", *films()),
            figure("06", "Glass that splits colours", "four", *glasses()),
            figure("07", "Light from a disc", "four", *panels()),
            classes="columns",
        ),
        stylesheet=STYLESHEET,
    )


WORN = [  # a drawing, what takes it, and how it is shown here
    ("color", in_color), ("roughness", in_roughness), ("metallic", in_metal),
    ("clearcoat", in_varnish), ("clearcoat_normal", in_ripples), ("anisotropy", in_metal),
    ("iridescence", in_film), ("iridescence_thickness", in_thickness),
]


def worn(name: str, what):
    def show(pen: Graphics):
        pen.scale(pen.width / WIDE)
        pen.image(drawn(what), 0, 0)

    return box(canvas(show, height=83, background=INK), text(name, classes="call", font_size=10), gap=2)


def names(pen: Graphics):
    """What each part of the board is, written over the picture of it."""
    pen.text_style(font_size=12, font_weight=500)
    pen.fill(PAPER)
    for name, across, down in (("Brushed round", 52, 30), ("Lacquer, rippled", 332, 30), ("Film", 622, 30),
                               ("Varnish", 48, 526), ("Paper", 818, 526)):
        pen.text(name, across, down)
    left, top, wide, tall = STRIP
    pen.text_style(font_size=11)
    for step in range(4):
        thick = FILM[0] + (FILM[1] - FILM[0]) * step // 3
        pen.text_align("left" if step == 0 else "right" if step == 3 else "center")
        pen.text(f"{thick}" + (" nm" if step == 3 else ""), left + wide * step / 3, top + tall + 18)


def titled(heading: str, code: str):
    return row(text(heading, classes="heading"), text(code, classes="call"), classes="apart")


def figure(number: str, heading: str, wide: str, code: str, note: str, *samples):
    """A numbered figure: the picture as it was, and beside it what each word makes of it."""
    return box(
        row(text(number, " ", heading, classes="heading"), text(code, classes="call"), classes="apart"),
        grid(*(box(box(picture, height=170), text(value, classes="figure", color=INK if at == 0 else RED),
                   text(says, classes="call"), gap=8)
               for at, (value, says, picture) in enumerate(samples)), classes="three" if len(samples) == 3 else "two"),
        text(note, classes="note"), gap=10, classes=f"{wide} band")


# The figures. A small scene each: a floor, a lamp, and the one thing that differs.

ROOM = room()


def lamp(lux: float = 2300):
    return spot_light((-3, 9, 4), radius=0.7, inner_cone_angle=0.4, outer_cone_angle=0.6, intensity=lumens(lux, 10.3),
                      shadows=True)


def stand(*things, light=None, around=None, units: float = 2.8, above: float = 0.45, floor=None):
    """Things on a floor, seen from above without perspective."""
    level = plane(16, 16, position=(0, -0.8, 0), rotation=(-pi / 2, 0, 0),
                   material=floor or material(FIELD, roughness=1, specular=0))
    seen = camera((0, 10 * sin(above) - 0.1, 10 * cos(above)), (0, -0.1, 0), orthographic=units)
    return scene(*things, level, light or lamp(), seen, environment=around or ROOM, tonemap="neutral", height=170)


def ball(**made):
    return sphere(0.8, material=material(**{"color": RED, "roughness": 0.75, **made}))


def shadows():
    def lit(ball_says={}, block_says={}):
        return stand(sphere(0.42, position=(-0.1, 0.75, 0.75), material=material(RED, roughness=0.6), **ball_says),
                     cuboid(1.1, 0.5, 1.1, radius=0.04, position=(-0.1, -0.55, 0), material=material(STEEL, roughness=0.8),
                            **block_says), units=2.7, above=0.6)

    return ("body, instances, group", "The ball shades the block and the floor, then nothing. Last, the block is not shaded, "
            "and the floor still is.",
            ("both", "sphere(…), cuboid(…)", lit()),
            ("casts none", "sphere(…, cast_shadow=False)", lit(ball_says={"cast_shadow": False})),
            ("takes none", "cuboid(…, receive_shadow=False)", lit(block_says={"receive_shadow": False})))


def surroundings():
    def among(**dialled):
        return stand(ball(clearcoat=1, clearcoat_roughness=0.02, roughness=0.9), light=lamp(500), around=room(**dialled))

    return ("environment(…)", "Of the same surroundings, what a surface scatters and what it mirrors, each weighed by itself.",
            ("1 and 1", "intensity=560", among()), ("3 and 1", "diffuse=3", among(diffuse=3)),
            ("1 and 3", "specular=3", among(specular=3)))


def coats():
    stripes, dents = Graphics(640, 320), Graphics(640, 320)
    for pen in (stripes, dents):
        pen.no_stroke()
        pen.fill("white")
    for at in range(0, 640, 80):
        stripes.rect(at, 0, 40, 320)
    for down in range(10, 320, 20):
        for across in range(10, 640, 20):
            dents.circle(across + 10 * (down // 20 % 2), down, 7)

    def coated(**made):
        return stand(ball(color="#2a2925", clearcoat_roughness=0.03, **made), around=room(specular=2))

    return ("material(clearcoat_…)", "The paint under the coat is as matte in all three.",
            ("none", "roughness=0.75", coated()),
            ("half", "clearcoat_texture=stripes", coated(clearcoat_texture=amount(stripes))),
            ("rippled", "clearcoat_normal_texture=dents",
             coated(clearcoat_normal_texture=normal(height(dents, shoulder=6), depth=3))))


def brushings():
    disc = Graphics(400, 400)
    disc.no_stroke()
    disc.circle(200, 200, 199)

    def metal(**made):
        return stand(cylinder(0.985, 0.12, position=(0, -0.3, 0), rotation=(0.25, 0, 0), material=material(INK, roughness=0.7)),
                     plane(2, 2, position=(0, -0.3 + 0.062 * cos(0.25), 0.062 * sin(0.25)), rotation=(0.25 - pi / 2, 0, 0),
                           cast_shadow=False, receive_shadow=False,
                           material=material(STEEL, metallic=1, roughness=0.28, color_texture=disc, alpha_mode="mask", **made)),
                     units=2.6, above=0.75, light=group(
                         lamp(700), point_light((0, 2.7, -1.0), intensity=lumens(620, 3), radius=0.12)))

    return ("material(anisotropy=0.92, …)", "The shine lies across the way a metal is brushed: over rounds it runs out from "
            "the middle.",
            ("not", "anisotropy=0", metal()), ("one way", "anisotropy=0.92", metal(anisotropy=0.92)),
            ("round", "anisotropy_texture=brushed(disc)", metal(anisotropy=0.92, anisotropy_texture=brushed(disc, shoulder=199))))


def films():
    def steel(**made):
        return stand(ball(color=STEEL, metallic=1, roughness=0.22, **made))

    return ("material(iridescence=1)", "Light from both faces of the film meets, and one colour is lost.",
            ("none", "metallic=1", steel()),
            ("400 nm", "iridescence_thickness=400", steel(iridescence=1, iridescence_ior=1.6, iridescence_thickness=400)))


def glasses():
    lines = Graphics(480, 360)
    lines.no_stroke()
    lines.clear(PAPER)
    lines.fill(INK)
    for at in range(0, 480, 40):
        lines.rect(at, 0, 14, 360)

    def glass(**made):
        return scene(plane(4.8, 3.6, position=(0, 0, -2), material=material(color_texture=lines, unlit=True)),
                     sphere(1.15, material=material(roughness=0, transmission=1, thickness=2.3, ior=1.5, **made)),
                     camera((0, 0, 10), orthographic=2.8), environment=ROOM, tonemap="none", height=170)

    return ("material(transmission=1, thickness=2.3)", "Blue is bent further than red. The word is 20 over the Abbe number.",
            ("0", "dispersion=0", glass()), ("8", "dispersion=8", glass(dispersion=8)))


def panels():
    polished = material("#3a3835", roughness=0.1, metallic=1)

    def lit(light):
        return stand(sphere(0.35, position=(0.55, -0.45, 0.5), material=material(RED, roughness=0.6)), light=light,
                     floor=polished, units=3.0)

    place, toward = (0, 1.1, -4.2), (0, -0.8, 0)
    return ("disk_light(position, target)", "Mirrored in polished metal as it is: a face with an edge.",
            ("2 by 2", "width=2, height=2",
             lit(rect_light(place, toward, width=2, height=2, intensity=lumens(1500, 5.4, width=2, height=2)))),
            ("1 round", "radius=1",
             lit(disk_light(place, toward, radius=1, intensity=lumens(1500, 5.4, radius=1)))))
