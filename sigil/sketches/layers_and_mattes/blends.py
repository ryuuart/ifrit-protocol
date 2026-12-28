"""How two pictures meet: every blend of CSS on three grounds, what each leaves alone, and light told from pigment."""

from functools import cache

from sigil import Image, kit
from sigil.color import blend
from sigil.compositor import layer, shader, solid, stack
from sigil.elements import Element, box, image, text

from .look import INK, RED, pixel, shown, still
from .shot import HEIGHT, MOMENT, WIDTH, alone, cut, framed, glow, lamp, moment, of_her, pen, shade, strips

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
    """One small thing with all in it that a blend may meet: darks, lights, a colour, a soft edge, and places where it is clear."""
    drawing = pen(CELL[0] * 4, CELL[1] * 4)
    drawing.image(still(stack(framed(lamp), layer(framed(glow), blend_mode="plus-lighter", opacity=0.5)), WIDTH, HEIGHT), -130, -214, WIDTH, HEIGHT)
    drawing.image(of_her(790, 30, 300, 296), 190, 0)
    # workaround: color-dodge puts a colour out where it is as strong as its coverage and covers little, so every colour is kept a step below its coverage.
    return still(shader(UNDER, still(drawing, CELL[0] * 4, CELL[1] * 4)), CELL[0] * 4, CELL[1] * 4)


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
    return {"the street": cut(moment(), 640, 372, 2 * CELL[0], 2 * CELL[1]), "a grey": "#808080", "paper": "#ffffff"}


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

    return box(band(GROUPS[:4]), box(band(GROUPS[4:]), lined_up(), flex_direction="row", justify_content="space-between"), gap=18)


def as_light(one: int, other: int) -> int:
    """The number of a place lit by two lights, from the number of each: made into light, summed, and made a number again."""
    def light(number: int) -> float:
        share = number / 255
        return share / 12.92 if share <= 0.04045 else ((share + 0.055) / 1.055) ** 2.4
    both = min(1.0, light(one) + light(other))
    return round(255 * (12.92 * both if both <= 0.0031308 else 1.055 * both ** (1 / 2.4) - 0.055))


def true_uses() -> Element:
    size = 236, 150
    window = 560, 60, 2 * size[0], 2 * size[1]
    held = strips(MOMENT)
    room = still(stack(*(strip for name, strip in held.items() if name not in ("rain", "shade"))), WIDTH, HEIGHT)

    def through(*layers) -> Image:
        return cut(still(stack(room, *layers), WIDTH, HEIGHT), *window)

    def rained(**how) -> Image:
        """The rain in its own place, outside, laid another way."""
        laid = {**held, "rain": layer(wet, **how)}
        return cut(still(stack(*(strip for name, strip in laid.items() if name != "shade")), WIDTH, HEIGHT), *window)

    # Rain on black film, and the shade as it is drawn, on white.
    wet = still(stack(solid("black"), layer(alone("rain"), blend_mode="plus-lighter")), WIDTH, HEIGHT)
    corner = still(shade(), WIDTH, HEIGHT)
    halves = still(stack(solid("#808080"), layer(solid("#808080"), blend_mode="plus-lighter")), 8, 8)
    summed = pixel(halves, 4, 4)[0]

    def greys(number: int) -> Element:
        return box(box(background="#808080", flex_grow=1), box(background=f"rgb({number}, {number}, {number})", flex_grow=1), box(background="#808080", flex_grow=1),
                   flex_direction="row", width="100%", height=size[1] / 2 - 14)

    return kit.comparison(
        kit.figure(shown(rained(blend_mode="plus-lighter"), *size), label="Rain, added", code='blend_mode="plus-lighter"', caption="Shot on black, and the black adds nothing."),
        kit.figure(shown(rained(), *size), label="Laid over", code='blend_mode="normal"', caption="The black is as opaque as the rain, and puts the street out."),
        kit.figure(shown(through(layer(corner, blend_mode="multiply")), *size), label="Shade, multiplied", code='blend_mode="multiply"', caption="White lets all through and grey a share, each colour its own."),
        kit.figure(shown(through(layer(corner, opacity=0.6)), *size), label="Laid over", code='blend_mode="normal", opacity=0.6', caption="A fog, that lightens the darks as well."),
        kit.figure(box(greys(summed), text(f"128 + 128 = {summed}, as plus-lighter has it", classes="caption"), greys(as_light(128, 128)),
                       text(f"{as_light(128, 128)}, where two lamps shine that are each as bright", classes="caption"), gap=6),
                   label="Numbers, and light", caption="A colour's number is no amount of light. What adds numbers grows bright too soon."),
        grid_auto_columns=None, grid_template_columns=f"repeat(4, {size[0]}px) 1fr", grid_auto_flow="row")


def lined_up() -> Element:
    """Two strips of her laid with difference: black where they agree."""
    window, size = (800, 40, 260, 340), (168, 220)

    def compared(by: float, said: str) -> Element:
        above = pen(*window[2:])
        above.image(of_her(*window), by, 0)
        pictures = still(stack(solid("black"), of_her(*window)), *window[2:]), still(stack(solid("black"), above), *window[2:])
        return kit.figure(box(*(image(each, width=size[0], height=size[1], position="absolute", inset=0, mix_blend_mode=mode)
                                for each, mode in zip(pictures, ("normal", "difference"))), width=size[0], height=size[1], position="relative", overflow="hidden"),
                          caption=said)

    return kit.section("Do two strips line up?", kit.comparison(compared(0, "Laid with difference on itself she is black."), compared(1.5, "Moved by a unit and a half, every edge tells of it.")),
                       minor=True, width=356)
