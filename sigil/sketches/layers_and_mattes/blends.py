"""How two pictures meet: every blend of CSS on three grounds, what each leaves alone, and light told from pigment."""

from functools import cache

from sigil import Image, kit
from sigil.color import blend
from sigil.compositor import layer, shader, solid, stack
from sigil.elements import Element, box, image, text
from sigil.masks import mask

from .daylight import against_the_light
from .form import shown as as_picture
from .leaf import Leaf
from .look import INK, RED, pixel, shown, still
from .shot import FINE, HEIGHT, MOMENT, WIDTH, alone, cut, growth, lantern, moment, net_thrown, pen, shine, sparks, strips

CELL = 112, 74
GROUPS = (
    ("Lies over", ("normal", "darken", "lighten")),
    ("Light", ("plus-lighter", "screen", "color-dodge")),
    ("Pigment", ("multiply", "color-burn")),
    ("To compare", ("difference", "exclusion")),
    ("Light in the lights, pigment in the darks", ("overlay", "hard-light", "soft-light")),
    ("Takes a part of the colour", ("hue", "saturation", "color", "luminosity")),
)
GREYS = ("#000000", "#808080", "#ffffff")


UNDER = "fn shade(uv: vec2<f32>) -> vec4<f32> { let seen = sample(input0, uv); return vec4<f32>(max(seen.rgb - 0.006, vec3<f32>(0.0)), seen.a); }"


@cache
def slide() -> Image:
    """The lantern before one lit leaf, with all in it that a blend may meet: darks, lights, colours, a soft edge, and places where it is clear."""
    size = CELL[0] * 4, CELL[1] * 4
    drawing = pen(*size)
    drawing.image(still(stack(layer(lantern(), blur=22, opacity=0.7), as_picture(growth()["lit"]), lantern()), WIDTH, HEIGHT, fine=FINE), -484, -72, WIDTH, HEIGHT)
    # workaround: color-dodge puts a colour out where it is as strong as its coverage and covers little, so every colour is kept a step below its coverage.
    return still(shader(UNDER, still(drawing, *size)), *size)


def leaves_alone(mode: str, grey: str) -> bool:
    """Whether a grey, blended so, changes nothing of whatever is beneath it."""
    grounds = "#c04020", "#2060a0", "#90a040", "#505050"
    return all(max(abs(one - other) for one, other in zip(blend(ground, grey, mode), blend(ground, "transparent"))) < 0.006 for ground in grounds)


def marks(mode: str) -> Element:
    """Black, grey and white, and a red line under each that this blend passes over."""
    return box(*(box(box(width=13, height=9, background=grey, border=(1, "solid", kit.PALETTE.sky)),
                     box(width=13, height=2.5, background=RED if leaves_alone(mode, grey) else "transparent"), gap=2) for grey in GREYS), flex_direction="row", gap=4)


@cache
def grounds() -> dict[str, object]:
    return {"the night": cut(moment(), 0, 150, 2.4 * CELL[0], 2.4 * CELL[1]), "a grey": "#808080", "paper": "#ffffff"}


def met(ground, mode: str) -> Element:
    """The slide on a ground, in a box of its own that holds both."""
    width, height = CELL
    beneath = image(ground, width=width, height=height) if isinstance(ground, Image) else box(background=ground, width=width, height=height)
    return box(beneath, image(slide(), width=width, height=height, position="absolute", inset=0, mix_blend_mode=mode),
               width=width, height=height, position="relative", overflow="hidden")


def crossing() -> Element:
    def band(groups) -> Element:
        words = [(name, mode) for name, modes in groups for mode in modes]
        heads = [box(text(name, font_size=11.5, font_weight=600), grid_column=f"span {len(modes)}", border_top=(1, "solid", INK), padding_top=4) for name, modes in groups]
        cells = [text(""), *heads, text("leaves alone", classes="caption")]
        cells += [box(text(mode, classes="code", color=INK, font_size=10.5), marks(mode), gap=5) for _, mode in words]
        for name, ground in grounds().items():
            cells += [text(name, classes="caption"), *(met(ground, mode) for _, mode in words)]
        return box(*cells, display="grid", grid_template_columns=f"76px repeat({len(words)}, {CELL[0]}px)", column_gap=8, row_gap=7)

    return box(band(GROUPS[:4]), band(GROUPS[4:]), gap=18)


def number_to_light(share: float) -> float:
    return share / 12.92 if share <= 0.04045 else ((share + 0.055) / 1.055) ** 2.4


def light_to_number(light: float) -> float:
    return 12.92 * light if light <= 0.0031308 else 1.055 * light ** (1 / 2.4) - 0.055


def as_light(one: int, other: int) -> int:
    """The number of a place lit by two lights, from the number of each: made into light, summed, and made a number again."""
    return round(255 * light_to_number(min(1.0, number_to_light(one / 255) + number_to_light(other / 255))))


TWO = 236, 150
ONE_LEAF, OTHER_LEAF = Leaf((14, 40, 0), 14, 190, curl=0, seed=1, fold=6), Leaf((222, 34, 0), 164, 190, curl=0, seed=2, fold=6, droop=-16)
READ_AT = (52, 66), (182, 62), (117, 76)          # on the one leaf, on the other and where they overlap


@cache
def two_leaves(blend_mode: str, opacity: float) -> Image:
    """Two leaves in line on a table of light, seen from before it."""
    return still(stack(solid("white"), *(layer(against_the_light(TWO, leaf), blend_mode=blend_mode, opacity=opacity) for leaf in (ONE_LEAF, OTHER_LEAF))), *TWO)


def in_line(blend_mode: str, opacity: float) -> Element:
    """The two, with a mark where each is read, and beneath it what is read there."""
    picture = two_leaves(blend_mode, opacity)
    marks = [box(position="absolute", left=x - 4, top=y - 4, width=8, height=8, border=(1.5, "solid", RED)) for x, y in READ_AT]
    seen = [", ".join(str(part) for part in pixel(picture, x, y)[:3]) for x, y in READ_AT]
    return box(box(image(picture, width=TWO[0], height=TWO[1]), *marks, width=TWO[0], height=TWO[1], position="relative"),
               box(*(text(f"{name}  {numbers}", classes="caption", white_space="nowrap") for name, numbers in zip(("one", "the other", "both"), seen)), gap=1), gap=6)


def through_both(blend_mode: str, opacity: float) -> str:
    """What light would come through both, from what comes through each: the two shares of light multiplied, and made a number again."""
    one, other = (pixel(two_leaves(blend_mode, opacity), *at)[:3] for at in READ_AT[:2])
    return ", ".join(str(round(255 * light_to_number(number_to_light(first / 255) * number_to_light(second / 255)))) for first, second in zip(one, other))


def true_uses() -> Element:
    size = TWO
    held = strips(MOMENT)

    def shot_with(name: str, strip, window: tuple[float, float], upto: str | None = None) -> Image:
        """The shot with one strip laid another way, cut at a window."""
        laid = {**held, name: strip}
        names = list(laid)[:list(laid).index(upto) + 1] if upto else list(laid)
        return cut(still(stack(solid("black"), *(laid[each] for each in names)), WIDTH, HEIGHT), *window, 2 * size[0], 2 * size[1])

    film, card = sparks(MOMENT), net_thrown()
    above_it, beside_it = (580, 6), (444, 6)
    summed = pixel(still(stack(solid("#808080"), layer(solid("#808080"), blend_mode="plus-lighter")), 8, 8), 4, 4)[0]

    def greys(number: int) -> Element:
        return box(box(background="#808080", flex_grow=1), box(background=f"rgb({number}, {number}, {number})", flex_grow=1), box(background="#808080", flex_grow=1),
                   flex_direction="row", width="100%", height=size[1] / 2 - 14)

    def one(picture, name: str, code: str, said: str) -> Element:
        return kit.figure(shown(picture, *size) if isinstance(picture, Image) else picture, label=name, code=code, caption=said)

    return box(
        kit.comparison(
            one(shot_with("sparks", layer(film, blend_mode="plus-lighter"), above_it), "Sparks, added", 'blend_mode="plus-lighter"', "They were drawn on black, and the black adds nothing."),
            one(shot_with("sparks", layer(film), above_it), "Laid over", 'blend_mode="normal"', "The black is as opaque as the sparks, and puts the night out."),
            one(shot_with("sparks", layer(mask(film, film, mode="luminance", size=(WIDTH, HEIGHT))), above_it), "Cut by their light, laid over", 'mask(…, mode="luminance")', "The black is gone, but the light is counted twice: once in the matte, once in the colour. They are dull."),
            one(in_line("multiply", 1), "Two leaves in line, multiplied", 'blend_mode="multiply"', f"On a table of light. What comes through both is the product of the two: worked out as light it is {through_both('multiply', 1)}."),
            kit.figure(box(greys(summed), text(f"128 + 128 = {summed}, as plus-lighter has it", classes="caption"), greys(as_light(128, 128)),
                           text(f"{as_light(128, 128)}, where two lamps shine that are each as bright", classes="caption"), gap=6),
                       label="Numbers, and light", caption="A colour's number is no amount of light. A product may be taken of the numbers, and comes out nearly as it does of light. A sum may not, and grows bright too soon."),
            grid_auto_columns=None, grid_template_columns=f"repeat(4, {size[0]}px) 1fr", grid_auto_flow="row"),
        kit.comparison(
            one(shot_with("net", held["net"], beside_it, "net"), "The net's shadow, multiplied", 'blend_mode="multiply"', "White lets all through and grey a share, each colour its own. Behind what is left of the skin it is orange."),
            one(shot_with("net", layer(card, opacity=0.6), beside_it, "net"), "Laid over", 'blend_mode="normal", opacity=0.6', "A fog, that lightens the darks as well."),
            one(shot_with("glow", layer(shine(), blend_mode="multiply"), above_it), "A glow, multiplied", 'blend_mode="multiply"', "Light taken for pigment. Where it does not shine it is black, and all is put out."),
            one(in_line("normal", 0.5), "In line, at half opacity", 'blend_mode="normal", opacity=0.5', f"Where both are it is half of the nearer leaf, a quarter of the farther and a quarter of the table. No leaf does that: through two so pale would come {through_both('normal', 0.5)}."),
            lined_up(),
            grid_auto_columns=None, grid_template_columns=f"repeat(4, {size[0]}px) 1fr", grid_auto_flow="row"), gap=22)


def lined_up() -> Element:
    """The lit leaf laid on itself with difference: black where the two agree."""
    window, size = (478, 6, 236, 300), (122, 155)

    def compared(by: float, said: str) -> Element:
        leaf = cut(as_picture(growth()["lit"]), *window, fine=2)
        above = pen(*window[2:])
        above.image(leaf, by, 0, *window[2:])
        pictures = (still(stack(solid("black"), each), *window[2:], fine=2) for each in (leaf, above))
        return box(box(*(image(each, width=size[0], height=size[1], position="absolute", inset=0, mix_blend_mode=mode)
                         for each, mode in zip(pictures, ("normal", "difference"))), width=size[0], height=size[1], position="relative", overflow="hidden"),
                   text(said, classes="caption"), gap=6, width=size[0])

    return kit.figure(box(compared(0, "Laid on itself the leaf is black."), compared(1.5, "Moved by 1.5, every edge and vein tells of it."), flex_direction="row", gap=12),
                      label="Do two strips line up?", code='blend_mode="difference"')
