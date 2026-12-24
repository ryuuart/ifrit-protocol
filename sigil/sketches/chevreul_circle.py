"""A colour circle engraved for a book of 1864: seventy-two blades of flat colour round a lettered medallion.

ROUGE stands at the foot of the plate and the scale runs anticlockwise:
twelve named colours, and between each and the next five mixtures numbered
1 to 5. Every blade is five degrees of the circle less a sliver of paper.
The grey limb round them is lettered from inside, each label with its head
toward the centre, so the scale reads upright at the foot and upside down
at the head. Nothing moves.

EDIT THESE FIRST
  SCALES: the twelve names, each with its own colour and the five that follow it.
  GAP: how many degrees of paper stand between two blades.
  BLADE_INNER, BLADE_OUTER, LIMB_INNER: where the rings meet, as shares of the circle's radius.
"""

from math import radians, tau

from sigil import arrange, fills, shapes, sketch
from sigil.elements import Shadow, box, canvas, row, rule, span, text
from sigil.glyphs import Move

SCALES = {
    "ROUGE": "#b03d56 #b44055 #b84154 #ba4653 #bd474c #bf4c4a",
    "ROUGE ORANGÉ": "#cc5849 #d5624a #d96443 #e16740 #e4683b #ed723b",
    "ORANGÉ": "#f57438 #fa7b38 #fa833b #f8883d #f68d44 #f49247",
    "ORANGÉ JAUNE": "#ef994b #eea151 #eca953 #ebaf53 #e8b650 #e6bd4d",
    "JAUNE": "#e3c34b #dcc94b #d7c64b #d0c44b #c7bf4a #c2c04e",
    "JAUNE VERT": "#b7bc4e #abb64c #9fb452 #90ac56 #87a45a #83a35e",
    "VERT": "#7d9d64 #759865 #699168 #608c68 #5c8a66 #57896a",
    "VERT BLEU": "#54886e #518471 #508579 #4a807b #478089 #41798b",
    "BLEU": "#3e738a #45748f #3f6887 #395d83 #385680 #3e5581",
    "BLEU VIOLET": "#3d4977 #424b79 #464773 #494a76 #4b4773 #49446e",
    "VIOLET": "#4f466e #54456d #56456d #5a476d #5b4467 #5c4265",
    "VIOLET ROUGE": "#6a4166 #773b60 #853b5d #873d5e #913a5c #ab3753",
}
COLOURS = [colour for scale in SCALES.values() for colour in scale.split()]
LABELS = [label for name in SCALES for label in (name.replace(" ", "\n"), *"12345")]
COUNT = len(COLOURS)

CENTRE, RADIUS = (600, 722), 496
PITCH = 360 / COUNT
GAP = 0.9
BLADE_INNER, BLADE_OUTER = 0.362, 0.946
LIMB_INNER = 0.953
MEDALLION = 0.344
LIMB_MIDDLE = RADIUS * (1 + LIMB_INNER) / 2

PLATE = dict(left=94, top=150, width=1012, height=1195)

PAPER, INK, HAIRLINE = "#f3eee2", "#2e2b27", "#8f8a80"

STYLESHEET = [
    rule(":root", background=PAPER, color=INK, font_family="Didot, 'Bodoni 72', Baskerville"),
    rule(".plate", position="absolute", padding=(0, 14), justify_content="space-between", background="#eee8da",
         stroke="#c9c2b2", stroke_align="center"),
    rule(".running", height=23, padding=(6, 2), border_bottom=(1, "solid", HAIRLINE)),
    rule(".credits", height=22, padding=(4, 2), border_top=(1, "solid", HAIRLINE), justify_content="space-between"),
    rule(".head", font_size=10, letter_spacing=0.6),
    rule(".credit", font_size=10, font_style="italic"),
    rule(".imprint", font_size=11, letter_spacing=0.3),
    rule(".layer", position="absolute", inset=0),
    rule(".label", position="absolute", width=tau * LIMB_MIDDLE / COUNT, text_align="center",
         translate_x="-50%", translate_y="-50%"),
    rule(".numeral", font_size=10.5),
    rule(".scale", font_size=6.6, letter_spacing=0.3),
    rule(".medallion", position="absolute", left=CENTRE[0], top=CENTRE[1], translate_x="-50%", translate_y="-50%",
         align_items="center", gap=7),
    rule(".shaded", font_weight=700, text_shadow=Shadow(1.4, 1.4, color="#a39e94")),
    rule(".ordinal", font_size=17),
    rule(".circle", font_family="Copperplate, 'Gill Sans'", font_size=19, letter_spacing=1.4),
    rule(".small", font_size=12, letter_spacing=1.5),
    rule(".author", font_family="Superclarendon, Rockwell", font_size=29, line_height=1.17, letter_spacing=1.5),
    # workaround: the family's italic of weight 400 is found where its upright is asked for, so the next weight is set.
    rule(".colours", font_family="'Avenir Next Condensed', 'Gill Sans'", font_size=20, font_weight=500,
         line_height=1.3, letter_spacing=1),
]


def plate():
    """The platemark, with a running head over a rule at its head and the three credits under one at its foot."""
    return box(
        row(text("CHEVREUL.", classes="head"), classes="running"),
        row(text("Digeon sc.", classes="credit"),
            text("Publié par J.B. BAILLIÈRE et FILS, à Paris.", classes="imprint"),
            text("Lamoureux Imp.", classes="credit"), classes="credits"),
        classes="plate", **PLATE,
    )


def draw_circle(graphics):
    """The blades, the limb ruled into a cell for each, and the medallion's two discs, about one centre."""
    graphics.translate(*CENTRE)
    graphics.no_stroke()
    half = radians(PITCH - GAP) / 2
    blade = shapes.sector(start=-half, end=half, inner_radius=BLADE_INNER / BLADE_OUTER, radius=RADIUS * BLADE_OUTER)
    graphics.instances(blade, [(0, 0)] * COUNT, rotate=[radians(90 - PITCH * index) for index in range(COUNT)],
                       fill=COLOURS)
    graphics.fill("#d9d5cb")
    graphics.path(shapes.sector(inner_radius=LIMB_INNER, radius=RADIUS))
    graphics.fill("#6e6a6373")
    graphics.circle(0, 0, 2 * RADIUS * BLADE_INNER)

    graphics.stroke(HAIRLINE)
    graphics.stroke_width(0.8)
    graphics.fill("#eae6dc")
    graphics.circle(0, 0, 2 * RADIUS * MEDALLION)
    graphics.no_fill()
    graphics.circle(0, 0, 2 * RADIUS * LIMB_INNER)
    graphics.stroke_width(1)
    graphics.circle(0, 0, 2 * RADIUS)
    graphics.stroke_width(0.6)
    graphics.path(shapes.ticks(COUNT, inner_radius=LIMB_INNER, start=radians(PITCH / 2), radius=RADIUS))


def labels():
    """Every label at the middle of its cell, dealt anticlockwise from the foot and facing that way."""
    places = arrange.ring(*CENTRE, LIMB_MIDDLE, COUNT, start="90deg", end=radians(90 - 360 + PITCH),
                          offset_rotate="reverse")
    return (text(label, classes=("label", "numeral" if label.isdigit() else "scale"),
                 left=place.x, top=place.y, rotate=place.angle)
            for label, place in zip(LABELS, places))


def raised(height, letters):
    """A move that lifts the letters of these numbers above the line."""
    return lambda piece: Move((0, -height)) if piece.index in letters else None


def title():
    return box(
        text("1", span("er", font_size=11), move=raised(7, (1, 2)), classes="ordinal"),
        text("CERCLE CHROMATIQUE", classes="circle shaded"),
        text("DE", classes="small"),
        text("M", span("r", font_size=16), " CHEVREUL", move=raised(10, (1,)), classes="author shaded"),
        text("RENFERMANT", classes="small"),
        text("LES·COULEURS FRANCHES.", classes="colours"),
        box(width=96, height=1.4, margin_top=6, background=INK),
        classes="medallion",
    )


@sketch(size=(1200, 1500), capture_at=0.05, tags=("Materials/Color",))
class ChevreulCircle:
    def setup(self):
        paper = fills.turbulence("#575757", "#a8a8a8", type="fractalNoise", base_frequency=0.013, num_octaves=4,
                                 seed=11)
        return box(
            plate(),
            canvas(draw_circle, classes="layer"),
            labels(),
            title(),
            box(classes="layer", background=paper, mix_blend_mode="multiply", opacity=0.07),
            stylesheet=STYLESHEET,
        )
