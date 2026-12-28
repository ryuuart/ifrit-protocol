"""A house number in steel: one drawing says where it is, and ``brushed`` reads off its outline which way each part was brushed."""

from dataclasses import replace

from sigil import Graphics, solids
from sigil.compositor import shader
from sigil.elements import row
from sigil.kit import SANS
from sigil.surface import brushed
from sigil.text import layout
from sigil.world import group, material, model, plane

from surface_lobes.pressed import step, stood
from surface_lobes.things import LEANS

SAID, BOARD, TALL = "2", 1000, 860              # what the number is, how large its drawing is, and how tall it stands in that
LARGE, THICK = 2.62, 0.10                       # how large the drawing is in the scene, and how thick the steel
STROKE = 176                                    # how wide the numeral's stroke is, in units of the drawing


def outline(large: float, tall: float):
    """The numeral so tall, in the middle of a square so large, or round nothing where that is 0."""
    cut = layout(SAID, font_family=SANS, font_size=1000, font_weight=700).outline()
    left, top, wide, high = cut.bounds()
    size = tall / high
    return cut.transformed((size, 0, 0, size, large / 2 - size * (left + wide / 2), large / 2 - size * (top + high / 2)))


def numeral() -> Graphics:
    pen = Graphics(BOARD, BOARD)
    pen.no_stroke()
    pen.fill("white")
    pen.path(outline(BOARD, TALL))
    return pen


NUMERAL = numeral()
FLAT = shader("fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4(1.0, 0.5, sample(input0, uv).a, 1.0); }", NUMERAL)
ON_BLACK = shader("fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4(vec3(sample(input0, uv).a), 1.0); }", NUMERAL)
STEEL = material("#c9cbcf", metallic=1, roughness=0.28)
# A drawing says which way the brush went, and the shine is drawn out the way it says. A scratch throws light out across itself,
# so that is turned by a quarter.
ALONG = replace(STEEL, anisotropy=0.9, anisotropy_rotation="90deg")
EDGE, WHOLE = (brushed(NUMERAL, shoulder=wide) for wide in (STROKE / 8, STROKE / 2))
STEPS = [
    ("What is sawn", "NUMERAL", ON_BLACK, "White is steel. Bare, its lobe is round, and the light is one soft patch that "
     "crosses it as the lamp does.", STEEL),
    ("Brushed level", 'anisotropy=0.9, anisotropy_rotation="90deg"', FLAT, "A belt went one way over all of it. A scratch throws light out "
     "across itself, so the lobe is turned by a quarter. All of it lights up at once, or none of it.", ALONG),
    ("Brushed at the edge", f"anisotropy_texture=brushed(NUMERAL, shoulder={STROKE / 8:g})", EDGE, "The way is read off the nearest outline, and "
     "that is looked for no farther off than the shoulder. The middle stays level.", replace(ALONG, anisotropy_texture=EDGE)),
    ("Brushed along the stroke", f"anisotropy_texture=brushed(NUMERAL, shoulder={STROKE / 2:g})", WHOLE, "Half the stroke for a shoulder reaches "
     "the middle. The way turns with the bend, and as the lamp swings the light runs round it.", replace(ALONG, anisotropy_texture=WHOLE)),
]


def shown(drawing) -> Graphics:
    """A drawing at the size of the page. A graphics that a composition reads is as large in it as it is, so it is scaled as a whole."""
    pen = Graphics(196, 196)
    pen.scale(196 / BOARD)
    pen.image(drawing, 0, 0, BOARD, BOARD)
    return pen


def sawn(made):
    """The numeral on its foot, leaning so far back that the lamp passes straight over it."""
    solid = solids.extrude(outline(0, LARGE * TALL / BOARD), THICK)
    return group(model(solid, material=replace(STEEL, roughness=0.4)),
                 plane(LARGE, LARGE, position=(0, 0, THICK / 2 + 0.002), material=replace(made, color_texture=NUMERAL, alpha_mode="mask")), rotation=LEANS)


def numerals(environment, lamps):
    """The drawings over the number as each brushes it. ``lamps`` answers the lights for one picture."""
    return row(*(step(name, code, shown(drawn), said, stood(sawn(made), environment=environment, lamps=lamps()), source=drawn is ON_BLACK)
                 for name, code, drawn, said, made in STEPS), justify_content="space-between")
